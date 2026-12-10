import { expect, test } from "@playwright/test";
import { specCounts } from "../src/lib/spec-counts";
import { computeStages, type StageData } from "../src/lib/stages";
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
