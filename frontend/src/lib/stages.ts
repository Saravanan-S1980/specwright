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
export type StageInfo = { slug: StageSlug; label: string; state: StageState; meta: string; count?: number; reason?: string };
export type Stages = { evidence: number; stages: StageInfo[]; unlock: string };

const n = (count: number, word: string) => `${count} ${word}${count === 1 ? "" : "s"}`;

export function computeStages(d: StageData): Stages {
  const files = d.files ?? [];
  const evidence = files.reduce((sum, f) => sum + f.evidence, 0);
  const problems = d.problems ?? [];
  const features = d.features ?? [];
  const accepted = features.filter((f) => f.status === "accepted");
  const drafts = features.filter((f) => f.status === "draft").length;
  const specOf = new Map((d.specs ?? []).map((s) => [s.feature_id, s]));
  const specsDone = accepted.filter((f) => specOf.get(f.id)?.accepted_version != null).length;
  const specsToGo = accepted.length - specsDone;
  // Proposals still waiting, on the newest spec of each accepted feature that isn't accepted yet.
  const proposalsOpen = accepted.reduce((sum, f) => {
    const s = specOf.get(f.id);
    return s && s.accepted_version == null ? sum + Object.values(s.pending).reduce((a, b) => a + b, 0) : sum;
  }, 0);

  const staleProblems = problems.filter((p) => p.stale).length;
  const prd = d.prd;
  const prdFlagged = prd ? prd.citations.findings.filter((f) => !f.supported).length : 0;
  const design = d.design;
  const designFlagged = design ? design.review.flagged.length : 0;
  const proto = d.prototype;

  const out: StageInfo[] = [];
  const add = (slug: StageSlug, state: StageState, meta: string, extra: { count?: number; reason?: string } = {}) =>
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
  else if (specsToGo === 0) add("spec", "done", `${specsDone} of ${accepted.length}`);
  else if (proposalsOpen > 0) add("spec", "review", `${specsDone} of ${accepted.length}`, { count: proposalsOpen });
  else add("spec", "current", `${specsDone} of ${accepted.length}`);

  // PRD
  const specsReady = accepted.length > 0 && specsToGo === 0;
  if (!specsReady) add("prd", "locked", "Waiting for specs", { reason: accepted.length === 0 ? "Accept a feature first" : `${n(specsToGo, "spec")} to accept` });
  else if (!prd) add("prd", "current", "Not written yet");
  else if (prd.accepted) add("prd", "done", `v${prd.version} accepted`);
  else if (prdFlagged > 0) add("prd", "review", `v${prd.version}, not accepted`, { count: prdFlagged });
  else add("prd", "current", `v${prd.version}, not accepted`);

  // Design
  if (!prd?.accepted) add("design", "locked", "Waiting for the PRD", { reason: "Accept the PRD first" });
  else if (!design) add("design", "current", "Not written yet");
  else if (design.accepted) add("design", "done", `v${design.version} accepted`);
  else if (designFlagged > 0) add("design", "review", `v${design.version}, not accepted`, { count: designFlagged });
  else add("design", "current", `v${design.version}, not accepted`);

  // Prototype
  if (!design?.accepted) add("prototype", "locked", "Waiting for the design", { reason: "Accept the design first" });
  else if (!proto) add("prototype", "current", "Not built yet");
  else if (proto.status === "ready") add("prototype", "done", "Ready");
  else if (proto.status === "needs_review") add("prototype", "review", "Built, needs review", { count: proto.report?.failures?.length ?? 1 });
  else if (proto.status === "running") add("prototype", "current", "Building");
  else add("prototype", "current", "Build failed");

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
