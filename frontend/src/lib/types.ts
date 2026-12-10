// The shapes the API returns, written down once. They mirror backend/app/schemas.py and the stages.
// Nothing here computes anything: every number and status on screen is read from these.

export type ProjectInfo = { id: string; name: string; files: number; created_at: string; updated_at: string };

export type DuplicatePair = { id: string; duplicate_of: string; similarity: number };
export type FileEntry = {
  file_index: number;
  filename: string;
  source_type: string;
  evidence: number;
  status: "indexing" | "ready" | "failed";
  error: string | null;
  duplicate_count: number;
  duplicates: DuplicatePair[];
};

export type Evidence = {
  id: string;
  source_type: string;
  text: string;
  title: string | null;
  metadata: Record<string, string>;
};
export type EvidenceDetail = { evidence: Evidence; where: string; file_index: number | null; filename: string | null; question: Evidence | null };

export type Critique = {
  outcome: string;
  decision: string | null;
  reason: string | null;
  evidence_removed: string[];
  evidence_added: string[];
  merge_target: number | null;
  new_severity: string | null;
  steps_used: number;
  cost_usd: number;
  error: string | null;
};
export type Problem = {
  title: string;
  description: string;
  persona: string;
  severity: "low" | "medium" | "high" | "critical";
  evidence_ids: string[];
  kind: "voiced" | "latent" | null;
  variants: { title: string; evidence_ids: string[] }[];
};
export type ProblemView = { id: string; problem: Problem; stale: boolean; stale_reason: string | null; critique: Critique | null };

export type Story = { story: string; evidence_ids: string[]; assumption: string | null };
export type Criterion = { given: string; when: string; then: string; surface: "screen" | "message" | "system" | null };
export type Rice = { reach: number; impact: number; confidence: number; effort: number | null; score: number | null; notes: string[] };
export type Feature = {
  id: string;
  title: string;
  problem_ids: string[];
  user_stories: Story[];
  acceptance_criteria: Criterion[];
  edge_cases: string[];
  out_of_scope: string[];
  rice: Rice;
  warnings: string[];
  status: "draft" | "accepted" | "rejected";
  reject_reason: string | null;
  stale: boolean;
  stale_reason: string | null;
};
export type FeatureResult = { features: Feature[]; skipped: { problem_id: string; reason: string }[]; cost_usd: number };
export type HistoryEntry = { seq: number; feature_id: string; changed_at: string; changed_by: string; field: string; old_value: unknown; new_value: unknown };

export type Selection = { problem_ids: string[]; list_version: number; changed_by: string | null; changed_at: string | null };

export type CheckResult = { name: string; passed: boolean; problems: string[] };
export type CheckedSentence = { ref: string; section: string; text: string; kind: string; evidence_ids: string[]; supported: boolean; reason: string };
export type PrdSummary = {
  version: number;
  created_at: string;
  feature_ids: string[];
  checks_passed: number;
  checks_total: number;
  sentences_checked: number;
  sentences_unsupported: number;
  sentences_unchecked: number;
  supported_by_round: number[];
  fix_rounds: number;
  accepted: boolean;
};
export type PrdRecord = {
  project_id: string;
  version: number;
  created_at: string;
  markdown: string;
  prd: {
    evidence_appendix: { id: string; source_type: string; source: string | null; speaker: string | null; text: string }[];
    // The accepted spec version each feature's part of the PRD was copied from. A PRD saved before Session 33 has none.
    functional_spec?: { feature_id: string; spec_version: number }[];
  };
  code_checks: CheckResult[];
  code_checks_passed: boolean;
  citations: { findings: CheckedSentence[]; unchecked: string[]; supported_share: number | null; cost_usd: number };
  feature_ids: string[];
  accepted: boolean;
  accepted_at: string | null;
  accepted_by: string | null;
  cost_usd: number;
  history: PrdSummary[];
};

export type DesignRecord = {
  project_id: string;
  version: number;
  prd_version: number;
  created_at: string;
  markdown: string;
  code_checks: CheckResult[];
  code_checks_passed: boolean;
  spec: { screens: { id: string; name: string; purpose: string; persona: string; states: unknown[] }[]; flows: unknown[]; messages: unknown[] };
  review: { flagged: { criterion: string; text?: string; reason: string }[]; criteria_reviewed?: number; cost_usd: number };
  cost_usd: number;
  // Session 26 (ADR 0039): a PM accepts a design version. The prototype builder needs an accepted one.
  accepted: boolean;
  accepted_at: string | null;
  accepted_by: string | null;
  history: { version: number; prd_version: number; screens: number; checks_passed: number; criteria_flagged: number; accepted: boolean }[];
};

// Session 26, 27 and 28: the prototype build, its repair rounds, and the trace behind a tagged element of it (ADR 0038, 0040, 0041).
// What the checks said at one moment, as numbers.
export type BuildStanding = {
  checks_passed: number;
  checks_total: number;
  click_through_ran: boolean;
  dead_links: number;
  missing_steps: number;
  flows_completed: number;
  flows_total: number;
  failures: number;
};

// One run of the agent. Round 0 is the first build, 1 and 2 are repairs. A repair that did not help was undone (kept: false).
export type BuildRound = {
  round: number;
  before: BuildStanding | null;
  after: BuildStanding;
  kept: boolean;
  reason: string;
  failures_sent: number;
  turns: number;
  tool_calls: number;
  cost_usd: number;
  duration_s: number;
  stop_reason: string;
  error: string | null;
};

export type BuildFailure = { key: string; kind: string; id: string; detail: string };

// The vision check's flags for a build (Session 28, ADR 0042). Advice: the backend's `status` never reads it.
export type VisionFlag = {
  screen: string;
  screen_name: string;
  state: string;
  kind: string;
  name: string;
  reason: string;
  explained_by_state: boolean;
};

export type VisionReport = {
  prompt: string;
  model: string;
  timestamp: string;
  summary: { pictures?: number; items_checked?: number; flags?: number; flags_explained_by_state?: number; flags_unexplained?: number };
  flags: VisionFlag[];
};

export type PrototypeRecord = {
  project_id: string;
  design_version: number;
  // ready and needs_review are the gate, decided by the backend. failed means the job crashed.
  status: "running" | "ready" | "needs_review" | "failed";
  started_at: string;
  finished_at: string | null;
  error: string | null;
  url: string | null;
  vision?: VisionReport | null;
  report: {
    outcome: string;
    turns: number;
    cost_usd: number;
    duration_s: number;
    max_turns: number;
    max_cost_usd: number;
    checks: CheckResult[];
    denied: { tool: string; reason: string; detail: string }[];
    // Builds from before Session 28 have none of these.
    click_through?: { ran: boolean; error: string | null; flows_total: number; flows_completed: number; steps_total: number; steps_ok: number; dead_links: number; missing_steps: number } | null;
    rounds?: BuildRound[];
    failures?: BuildFailure[];
    repair_skipped?: string;
  } | null;
};

export type Trace = {
  design_version: number;
  stories: { id: string; feature_id: string; feature_title: string; text: string; evidence_ids: string[]; assumption: string | null }[];
  criteria: { id: string; feature_id: string; feature_title: string; given: string; when: string; then: string; surface: string }[];
  evidence_ids: string[];
  evidence_note: string;
  unknown: string[];
};

// Session 33 (ADR 0047): a feature's spec. The API sends every line with its basis, weight and review; the page copies no rules.
export type SpecWeight = "decision" | "question" | "check" | "default" | "none";
export type LineReview = { action: "confirmed" | "edited" | "rejected"; text: string | null; reason: string | null; reviewed_by: string; reviewed_at: string; bulk: boolean };
export type SpecLine = {
  ref: string;
  section: string;
  part: string;
  label: string;
  basis: "evidence" | "feature" | "proposed";
  weight: SpecWeight;
  text: string;
  rationale: string;
  evidence_ids: string[];
  feature_refs: string[];
  flowchart: string | null;
  status: "pending" | "confirmed" | "edited" | "rejected" | "none";
  review: LineReview | null;
};
export type SpecRecord = {
  project_id: string;
  feature_id: string;
  version: number;
  created_at: string;
  // `demoted` lists the evidence lines the citation checker would not support (ADR 0045): their old citations and the checker's reason.
  spec: { title: string; demoted?: { ref: string; text: string; evidence_ids: string[]; reason: string }[] };
  lines: SpecLine[];
  pending: Record<string, number>;
  code_checks: CheckResult[];
  code_checks_passed: boolean;
  citations: { findings: CheckedSentence[]; unchecked: string[]; supported_share: number | null; cost_usd: number };
  accepted: boolean;
  accepted_at: string | null;
  accepted_by: string | null;
  cost_usd: number;
  markdown: string;
  versions: { version: number; created_at: string; accepted: boolean }[];
};
export type SpecSummary = {
  feature_id: string;
  title: string;
  version: number;
  accepted: boolean;
  accepted_version: number | null;
  proposals: number;
  reviewed: number;
  pending: Record<string, number>;
  checks_passed: number;
  checks_total: number;
  unread: number;
};
