import { expect, test } from "@playwright/test";
import { reviewLabel } from "../src/lib/review-label";
import { specCounts } from "../src/lib/spec-counts";
import { computeStages, nextAction, type StageData } from "../src/lib/stages";
import type { Feature, SpecLine, SpecSummary } from "../src/lib/types";

// The two small pieces of screen logic, with no browser: the stage rail's statuses and the Spec counters.
// They only add up what the API sent, so these tests feed them made-up API answers.

const file = (evidence: number) => ({ file_index: 0, filename: "a.csv", source_type: "ticket", evidence, status: "ready" as const, error: null, duplicate_count: 0, duplicates: [] });
const feature = (id: string, status: Feature["status"]) => ({ id, status } as Feature);
const spec = (feature_id: string, accepted_version: number | null, pending: Record<string, number> = {}) => ({ feature_id, accepted_version, pending } as SpecSummary);
const data = (over: Partial<StageData>): StageData => ({ files: null, problems: null, features: null, specs: null, prd: null, design: null, prototype: null, ...over });
const byName = (s: ReturnType<typeof computeStages>, slug: string) => s.stages.find((x) => x.slug === slug)!;

test("a new project: only Inputs is open, and every later stage says why it is locked", () => {
  const s = computeStages(data({}));
  expect(s.stages.map((x) => x.state)).toEqual(["current", "locked", "locked", "locked", "locked", "locked", "locked"]);
  expect(byName(s, "problems").reason).toBe("Add a file first");
  expect(s.unlock).toBe("Problems unlock when you add a file.");
});

test("PRD unlocks when every accepted feature has an accepted spec, and says how many are left", () => {
  const features = ["FT-1", "FT-2", "FT-3", "FT-4", "FT-5"].map((id) => feature(id, "accepted"));
  const s = computeStages(data({ files: [file(20)], problems: [{ stale: false } as never], features, specs: [spec("FT-1", 1), spec("FT-2", 1), spec("FT-3", null, { decision: 4 })] }));
  // Accepted, not written: 3 specs exist, 2 are accepted, so Spec waits on you with 3 to go and the PRD says so.
  expect(byName(s, "spec")).toMatchObject({ state: "review", count: 3, meta: "2 of 5 accepted" });
  expect(byName(s, "prd")).toMatchObject({ state: "locked", reason: "Accept 3 specs first" });
  expect(s.unlock).toBe("PRD unlocks when all 5 specs are accepted. 3 to go.");
});

test("nothing written yet: Spec is still 0 of 5 accepted and waits on you, and the PRD says to accept all 5", () => {
  const features = ["FT-1", "FT-2", "FT-3", "FT-4", "FT-5"].map((id) => feature(id, "accepted"));
  const s = computeStages(data({ files: [file(20)], problems: [{ stale: false } as never], features, specs: [] }));
  expect(byName(s, "spec")).toMatchObject({ state: "review", count: 5, meta: "0 of 5 accepted" });
  expect(byName(s, "prd")).toMatchObject({ state: "locked", reason: "Accept 5 specs first" });
});

test("a newer unaccepted version does not undo an accepted one: the API gate counts the accepted version", () => {
  const features = [feature("FT-1", "accepted")];
  const s = computeStages(data({ files: [file(20)], problems: [{ stale: false } as never], features, specs: [{ ...spec("FT-1", 1, { decision: 9 }), accepted: false } as SpecSummary] }));
  expect(byName(s, "spec")).toMatchObject({ state: "done", meta: "1 of 1 accepted" });
  expect(byName(s, "prd").state).toBe("current");
});

test("drafts waiting on Features show as a count, and a rejected feature is not counted as accepted", () => {
  const features = [feature("FT-1", "accepted"), feature("FT-2", "draft"), feature("FT-3", "draft"), feature("FT-4", "rejected")];
  const s = computeStages(data({ files: [file(5)], problems: [{ stale: false } as never], features }));
  expect(byName(s, "features")).toMatchObject({ state: "review", count: 2, meta: "1 of 4 accepted" });
});

test("the Spec counters count proposals by weight, and a reviewed line is done whatever the answer", () => {
  const line = (weight: SpecLine["weight"], status: SpecLine["status"], basis: SpecLine["basis"] = "proposed") => ({ weight, status, basis } as SpecLine);
  const c = specCounts([
    line("decision", "confirmed"), line("decision", "rejected"), line("decision", "pending"),
    line("question", "edited"), line("check", "pending"), line("default", "confirmed"), line("default", "pending"),
    line("none", "none", "evidence"), // evidence lines are not counted
  ]);
  expect(c).toEqual({ decisions: { done: 2, total: 3 }, questions: { done: 1, total: 1 }, checks: { done: 0, total: 1 }, defaults: { done: 1, total: 2 } });
});

// ---- a stage can't be done on top of a stage that is closed, or made from an input that has changed ----
// A whole project, every stage made and accepted, from the same versions. The tests below change one thing.
const prd = (over: Record<string, unknown> = {}) => ({ version: 1, accepted: true, feature_ids: ["FT-1"], citations: { findings: [] }, prd: { functional_spec: [{ feature_id: "FT-1", spec_version: 1 }] }, ...over }) as never;
const design = (over: Record<string, unknown> = {}) => ({ version: 1, prd_version: 1, accepted: true, review: { flagged: [] }, ...over }) as never;
const proto = (over: Record<string, unknown> = {}) => ({ design_version: 1, status: "ready", ...over }) as never;
const whole = (over: Partial<StageData> = {}) =>
  data({ files: [file(20)], problems: [{ stale: false } as never], features: [feature("FT-1", "accepted")], specs: [spec("FT-1", 1)], prd: prd(), design: design(), prototype: proto(), ...over });

test("everything made from the current versions is done", () => {
  expect(computeStages(whole()).stages.map((x) => x.state)).toEqual(["done", "done", "done", "done", "done", "done", "done"]);
});

test("Design is locked because the PRD was rewritten: the prototype built from the old design is review, not a tick", () => {
  // PRD v2 is written and not accepted, so Design is locked. Design v1 is still accepted, and a prototype was built from it.
  const s = computeStages(whole({ prd: prd({ version: 2, accepted: false }) }));
  expect(byName(s, "design")).toMatchObject({ state: "locked", reason: "Accept the PRD first" });
  expect(byName(s, "prototype")).toMatchObject({ state: "review", meta: "Waiting on the PRD", count: 1 });
});

test("a PRD written before the specs changed is review: 'written from older specs'", () => {
  // FT-1's spec was accepted again as version 2. The PRD copied version 1.
  const s = computeStages(whole({ specs: [spec("FT-1", 2)] }));
  expect(byName(s, "prd")).toMatchObject({ state: "review", meta: "Written from older specs", count: 1 });
  expect(byName(s, "spec").state).toBe("done");
  // The design still rests on the PRD that is accepted, so it is not touched.
  expect(byName(s, "design").state).toBe("done");
});

test("a PRD written for other features than the accepted ones is review too", () => {
  const s = computeStages(whole({ features: [feature("FT-1", "accepted"), feature("FT-2", "accepted")], specs: [spec("FT-1", 1), spec("FT-2", 1)] }));
  expect(byName(s, "prd")).toMatchObject({ state: "review", meta: "Written from older specs" });
});

test("a design made from an older PRD is review, and so is a prototype made from an older design", () => {
  const a = computeStages(whole({ prd: prd({ version: 2 }) })); // PRD v2 accepted, design still from v1
  expect(byName(a, "design")).toMatchObject({ state: "review", meta: "Built from an older PRD" });
  const b = computeStages(whole({ design: design({ version: 2 }) })); // design v2 accepted, prototype still from v1
  expect(byName(b, "prototype")).toMatchObject({ state: "review", meta: "Built from an older design" });
});

test("a prototype that is building, or needs review, keeps its own status when its design is current", () => {
  expect(byName(computeStages(whole({ prototype: proto({ status: "running" }) })), "prototype").state).toBe("current");
  expect(byName(computeStages(whole({ prototype: proto({ status: "needs_review", report: { failures: [1, 2] } }) })), "prototype")).toMatchObject({ state: "review", count: 2 });
});

// ---- the project list's "next action" line ----

test("next action: a new project says Inputs is next up", () => {
  expect(nextAction(computeStages(data({})))).toBe("Next up: Inputs");
});

test("next action: 51 specs to accept reads '51 items to review in Spec'", () => {
  const ids = Array.from({ length: 51 }, (_, i) => `FT-${i + 1}`);
  const s = computeStages(data({ files: [file(20)], problems: [{ stale: false } as never], features: ids.map((id) => feature(id, "accepted")), specs: [] }));
  expect(nextAction(s)).toBe("51 items to review in Spec");
});

test("next action: one item is singular, and a finished project says so", () => {
  // The PRD was copied from spec version 0, but spec version 1 is accepted now: one item waits on you, in the PRD.
  const older = prd({ prd: { functional_spec: [{ feature_id: "FT-1", spec_version: 0 }] } });
  expect(nextAction(computeStages(whole({ prd: older })))).toBe("1 item to review in PRD");
  expect(nextAction(computeStages(whole()))).toBe("Every stage is done");
});

test("a stage made from an older version is flagged older, and one that only sits after a closed gate is not", () => {
  // A prototype built from design v1 while design v2 is accepted: really older.
  const real = computeStages(whole({ design: design({ version: 2 }) }));
  expect(byName(real, "prototype")).toMatchObject({ state: "review", older: true });
  expect(byName(real, "design").older).toBeUndefined();
  // PRD v2 not accepted: Design is locked. The prototype is still built from the current design (v1), so the rail says what it waits on, and it is not older.
  const closed = computeStages(whole({ prd: prd({ version: 2, accepted: false }) }));
  expect(byName(closed, "prototype")).toMatchObject({ state: "review", meta: "Waiting on the PRD" });
  expect(byName(closed, "prototype").older).toBeUndefined();
  expect(computeStages(whole()).stages.some((x) => x.older)).toBe(false);
});

test("waiting on: the stage just before the first locked stage is named, whichever it is", () => {
  // Features accepted but no spec accepted yet: PRD is locked, so nothing after it can show a tick, and what it waits on is Spec.
  const features = [feature("FT-1", "accepted")];
  const s = computeStages(whole({ features, specs: [spec("FT-1", null)], design: design(), prototype: proto() }));
  expect(byName(s, "prd")).toMatchObject({ state: "locked" });
  expect(byName(s, "design")).toMatchObject({ state: "review", meta: "Waiting on the Spec", count: 1 });
  expect(byName(s, "prototype")).toMatchObject({ state: "review", meta: "Waiting on the Spec" });
  // Nothing is locked: no stage waits on anything.
  expect(computeStages(whole()).stages.some((x) => x.meta.startsWith("Waiting on"))).toBe(false);
});

test("a review made in chat reads 'Confirmed in chat', never 'confirmed by via chat'", () => {
  expect(reviewLabel({ action: "confirmed", reviewed_by: "via chat" })).toBe("Confirmed in chat");
  expect(reviewLabel({ action: "edited", reviewed_by: "via chat" })).toBe("Edited in chat");
  expect(reviewLabel({ action: "rejected", reviewed_by: "via chat" })).toBe("Rejected in chat");
  // Anyone else reads as before: a click in the web app, or a person's name.
  expect(reviewLabel({ action: "confirmed", reviewed_by: "web" })).toBe("confirmed by web");
  expect(reviewLabel({ action: "rejected", reviewed_by: "asha" })).toBe("rejected by asha");
  // Only the exact words "via chat" count, so a person who happens to be called "chat" isn't rewritten.
  expect(reviewLabel({ action: "edited", reviewed_by: "chat" })).toBe("edited by chat");
});

test("a spec accepted in chat reads 'Accepted in chat'; accepted by a person or the web app reads as before", () => {
  expect(reviewLabel({ action: "accepted", reviewed_by: "via chat" })).toBe("Accepted in chat");
  expect(reviewLabel({ action: "accepted", reviewed_by: "web" })).toBe("accepted by web");
  expect(reviewLabel({ action: "accepted", reviewed_by: "asha" })).toBe("accepted by asha");
});
