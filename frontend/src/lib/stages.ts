import type { DesignRecord, Feature, FileEntry, PrdRecord, PrototypeRecord, ProblemView, SpecSummary } from "@/lib/types";

// The stage rail's statuses. Every one is worked out from data the API already returns (files, problems, features, specs,
// the PRD, the design, the prototype). No new route, and nothing here decides whether a stage may run: the API still
// refuses with a 409 when a gate is closed. This only says what is open, what waits for you, and why a stage is shut.

export const STAGES = [
  ["inputs", "Inputs"],
  ["problems", "Problems"],
  ["features", "Features"],
  ["spec", "Spec"],
  ["prd", "PRD"],
  ["design", "Design"],
  ["prototype", "Prototype"],
] as const;
export type StageSlug = (typeof STAGES)[number][0];

export type StageData = {
  files: FileEntry[] | null;
  problems: ProblemView[] | null;
  features: Feature[] | null;
  specs: SpecSummary[] | null;
  prd: PrdRecord | null;
  design: DesignRecord | null;
  prototype: PrototypeRecord | null;
};

// done: a tick. current: the stage to work on next. review: something waits for you (with a count). locked: with the reason.
export type StageState = "done" | "current" | "review" | "locked";
// older: the stage really was made from a version that is not the current one (a PRD from older specs, a design from an older PRD,
// a prototype from an older design), and `meta` says which. A stage that only sits after a closed gate is NOT older: see the end of computeStages.
export type StageInfo = { slug: StageSlug; label: string; state: StageState; meta: string; count?: number; reason?: string; older?: boolean };
export type Stages = { evidence: number; stages: StageInfo[]; unlock: string };

// What a stage says when it was made from a version that is not the current one. Never a tick: the work is there, but a person has to look.
// Only these three can happen for real: each is checked against the version it was made from, above.
const OLDER = {
  prd: "Written from older specs",
  design: "Built from an older PRD",
  prototype: "Built from an older design",
};

// A PRD is out of date when the features or the accepted spec versions it was copied from are not the ones accepted now.
function prdOutOfDate(prd: PrdRecord, accepted: Feature[], specOf: Map<string, SpecSummary>): boolean {
  const same = [...prd.feature_ids].sort().join() === accepted.map((f) => f.id).sort().join();
  const specsSame = (prd.prd.functional_spec ?? []).every((fs) => specOf.get(fs.feature_id)?.accepted_version === fs.spec_version);
  return !same || !specsSame;
}

const n = (count: number, word: string) => `${count} ${word}${count === 1 ? "" : "s"}`;

// The one thing to do next, for the project list: the first stage, in order, that is not done and not locked.
// Something waiting for you reads "51 items to review in Spec". An open stage reads "Next up: Problems".
export function nextAction(stages: Stages): string {
  const next = stages.stages.find((s) => s.state === "review" || s.state === "current");
  if (!next) return "Every stage is done";
  if (next.state === "review") return `${n(next.count ?? 1, "item")} to review in ${next.label}`;
  return `Next up: ${next.label}`;
}

export function computeStages(d: StageData): Stages {
  const files = d.files ?? [];
  const evidence = files.reduce((sum, f) => sum + f.evidence, 0);
  const problems = d.problems ?? [];
  const features = d.features ?? [];
  const accepted = features.filter((f) => f.status === "accepted");
  const drafts = features.filter((f) => f.status === "draft").length;
  const specOf = new Map<string, SpecSummary>((d.specs ?? []).map((s) => [s.feature_id, s]));
  const specsDone = accepted.filter((f) => specOf.get(f.id)?.accepted_version != null).length;
  const specsToGo = accepted.length - specsDone;
  const staleProblems = problems.filter((p) => p.stale).length;
  const prd = d.prd;
  const prdFlagged = prd ? prd.citations.findings.filter((f) => !f.supported).length : 0;
  const design = d.design;
  const designFlagged = design ? design.review.flagged.length : 0;
  const proto = d.prototype;

  const out: StageInfo[] = [];
  const add = (slug: StageSlug, state: StageState, meta: string, extra: { count?: number; reason?: string; older?: boolean } = {}) =>
    out.push({ slug, label: STAGES.find((s) => s[0] === slug)![1], state, meta, ...extra });

  // Inputs
  add("inputs", evidence > 0 ? "done" : "current", files.length ? n(files.length, "file") : "No files yet");

  // Problems
  if (evidence === 0) add("problems", "locked", "Waiting for inputs", { reason: "Add a file first" });
  else if (problems.length === 0) add("problems", "current", "Not run yet");
  else if (staleProblems > 0) add("problems", "review", `${n(problems.length, "problem")}`, { count: staleProblems });
  else add("problems", "done", n(problems.length, "problem"));

  // Features
  if (problems.length === 0) add("features", "locked", "Waiting for problems", { reason: "Find problems first" });
  else if (features.length === 0) add("features", "current", "Not defined yet");
  else if (drafts > 0) add("features", "review", `${accepted.length} of ${features.length} accepted`, { count: drafts });
  else if (accepted.length > 0) add("features", "done", `${accepted.length} of ${features.length} accepted`);
  else add("features", "current", `0 of ${features.length} accepted`);

  // Spec
  if (accepted.length === 0) add("spec", "locked", "Waiting for features", { reason: "Accept a feature first" });
  // Accepted, not written: a spec counts once the PM accepts it, which is also what the PRD gate counts.
  // Until every one is accepted the stage waits on you, and the count is the specs still to accept.
  else if (specsToGo === 0) add("spec", "done", `${specsDone} of ${accepted.length} accepted`);
  else add("spec", "review", `${specsDone} of ${accepted.length} accepted`, { count: specsToGo });

  // PRD
  const specsReady = accepted.length > 0 && specsToGo === 0;
  if (!specsReady) add("prd", "locked", "Waiting for specs", { reason: accepted.length === 0 ? "Accept a feature first" : `Accept ${n(specsToGo, "spec")} first` });
  else if (!prd) add("prd", "current", "Not written yet");
  else if (prd.accepted && prdOutOfDate(prd, accepted, specOf)) add("prd", "review", OLDER.prd, { count: 1, older: true });
  else if (prd.accepted) add("prd", "done", `v${prd.version} accepted`);
  else if (prdFlagged > 0) add("prd", "review", `v${prd.version}, not accepted`, { count: prdFlagged });
  else add("prd", "current", `v${prd.version}, not accepted`);

  // Design
  if (!prd?.accepted) add("design", "locked", "Waiting for the PRD", { reason: "Accept the PRD first" });
  else if (!design) add("design", "current", "Not written yet");
  else if (design.accepted && design.prd_version !== prd.version) add("design", "review", OLDER.design, { count: 1, older: true });
  else if (design.accepted) add("design", "done", `v${design.version} accepted`);
  else if (designFlagged > 0) add("design", "review", `v${design.version}, not accepted`, { count: designFlagged });
  else add("design", "current", `v${design.version}, not accepted`);

  // Prototype
  if (!design?.accepted) add("prototype", "locked", "Waiting for the design", { reason: "Accept the design first" });
  else if (!proto) add("prototype", "current", "Not built yet");
  else if (proto.status === "ready" && proto.design_version !== design.version) add("prototype", "review", OLDER.prototype, { count: 1, older: true });
  else if (proto.status === "ready") add("prototype", "done", "Ready");
  else if (proto.status === "needs_review") add("prototype", "review", "Built, needs review", { count: proto.report?.failures?.length ?? 1 });
  else if (proto.status === "running") add("prototype", "current", "Building");
  else add("prototype", "current", "Build failed");

  // A stage after a locked stage can't show a tick. If Design is locked because the PRD was rewritten, a prototype built from
  // the old design is still there, but it is not known to be good. It waits for you, and says what it is waiting on: the stage
  // just before the locked one, which is what the locked stage itself is waiting for. It is not "older": it may well be made from
  // the current version, and a page must not say it isn't. Only a real version mismatch (above) says "older".
  let waitingOn: string | null = null;
  out.forEach((stage, i) => {
    if (waitingOn && stage.state === "done") Object.assign(stage, { state: "review", meta: `Waiting on the ${waitingOn}`, count: 1 });
    if (!waitingOn && stage.state === "locked") waitingOn = out[i - 1].label;
  });

  // One line about the first closed gate, in the words of what opens it.
  const first = out.find((s) => s.state === "locked");
  let unlock = "Every stage is open.";
  if (first) {
    if (first.slug === "problems") unlock = "Problems unlock when you add a file.";
    else if (first.slug === "features") unlock = "Features unlock when problems are found.";
    else if (first.slug === "spec") unlock = "Spec unlocks when a feature is accepted.";
    else if (first.slug === "prd") unlock = accepted.length === 0 ? "PRD unlocks when a feature is accepted and its spec is." : `PRD unlocks when all ${accepted.length} specs are accepted. ${specsToGo} to go.`;
    else if (first.slug === "design") unlock = "Design unlocks when the PRD is accepted.";
    else unlock = "Prototype unlocks when the design is accepted.";
  }
  return { evidence, stages: out, unlock };
}
