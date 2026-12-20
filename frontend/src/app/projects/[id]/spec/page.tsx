"use client";

import { ChevronDown } from "lucide-react";
import { useParams } from "next/navigation";
import { useEffect, useEffectEvent, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import { Cites, LineProvider, useEvidencePanel, type PanelLine } from "@/components/evidence-panel";
import { KindTag, type Kind } from "@/components/kind-tag";
import { Mermaid } from "@/components/mermaid";
import { ErrorNote, PageTitle, Pill, plural, when } from "@/components/ui-bits";
import { api, errorText } from "@/lib/api";
import { openItems, specCounts, type Count } from "@/lib/spec-counts";
import { reviewLabel } from "@/lib/review-label";
import type { Feature, SpecLine, SpecRecord, SpecSummary } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

const WHO = "web";

// Only names for the screen. Which lines need which review is decided by the API (`weight`, `status`), never here.
const SECTION_TITLE: Record<string, string> = {
  problem_statement: "Problem statement",
  scope: "Scope boundary",
  solution_overview: "Solution overview",
  solution_details: "Solution details",
  evals: "Evals",
  open_items: "Open items and dependencies",
};

type Call = (label: string, path: string, json?: unknown) => Promise<boolean>;
type Mode = { ref: string; kind: "edit" | "reject" } | null;

// The kind a line is tagged with: a proposal by its weight, anything else by what it rests on.
function kindOf(l: SpecLine): Kind {
  return l.basis === "proposed" ? (l.weight as Kind) : l.basis;
}
const isProposal = (l: SpecLine) => l.basis === "proposed";
const isDefault = (l: SpecLine) => isProposal(l) && l.weight === "default";

// What the evidence panel shows for a line. A line the checker demoted keeps its old citations in `spec.demoted`.
function panelLine(l: SpecLine, r: SpecRecord): PanelLine {
  const demotion = r.spec.demoted?.find((d) => d.ref === l.ref);
  const demoted = isProposal(l) && l.weight === "check";
  return {
    ref: l.ref,
    tag: `${r.feature_id} · v${r.version}`,
    kind: kindOf(l),
    text: l.review?.action === "edited" && l.review.text ? l.review.text : l.text,
    basis: demoted ? "demoted" : l.basis,
    reason: demoted ? (demotion?.reason ?? l.rationale) : isProposal(l) ? l.rationale : null,
    evidenceIds: demoted ? (demotion?.evidence_ids ?? l.evidence_ids) : l.evidence_ids,
    featureRefs: l.feature_refs,
  };
}

// What a feature's pill says: the state of its newest spec (the one on screen), not of the feature.
// "49 open" is the proposals still waiting. An older accepted version does not make a newer, unreviewed one accepted.
function specState(s: SpecSummary | undefined): string {
  if (!s) return "no spec";
  if (s.accepted) return "accepted";
  const waiting = openItems(s.pending);
  return waiting > 0 ? `${waiting} open` : "ready to accept";
}

export default function SpecPage() {
  const { id } = useParams<{ id: string }>();
  const features = useApi<Feature[]>(`/projects/${id}/features`);
  const summaries = useApi<SpecSummary[]>(`/projects/${id}/specs`);
  const [picked, setPicked] = useState<string | null>(null);
  // "Show only items for me": the lines that wait for a person (decisions, questions, checks, defaults). It stays on while you move between features.
  const [onlyMine, setOnlyMine] = useState(false);

  const accepted = (features.data ?? []).filter((f) => f.status === "accepted");
  const current = picked ?? accepted[0]?.id ?? null;
  const by = new Map((summaries.data ?? []).map((s) => [s.feature_id, s]));

  return (
    <section className="space-y-3">
      <PageTitle title="Spec" />
      <p className="text-sm text-muted-foreground">
        How each accepted feature behaves. Confirm, edit or reject the lines the writer proposed. The PRD waits for an accepted spec on every accepted feature.
      </p>
      <ErrorNote error={features.error?.message ?? summaries.error?.message} />
      {features.data && accepted.length === 0 && <p className="text-sm text-muted-foreground">No accepted features yet. Accept a feature first, then write its spec.</p>}
      <nav aria-label="Features with a spec" className="flex flex-wrap gap-1.5">
        {accepted.map((f) => {
          const s = by.get(f.id);
          return (
            <Button key={f.id} variant={f.id === current ? "default" : "outline"} size="sm" aria-pressed={f.id === current} onClick={() => setPicked(f.id)}>
              <span className="font-mono text-xs">{f.id}</span>
              <span className="font-normal"> · {specState(s)}</span>
            </Button>
          );
        })}
      </nav>
      {current && <FeatureSpec key={current} projectId={id} featureId={current} title={accepted.find((f) => f.id === current)?.title ?? ""} onChanged={summaries.reload} onlyMine={onlyMine} setOnlyMine={setOnlyMine} />}
    </section>
  );
}

type FeatureSpecProps = { projectId: string; featureId: string; title: string; onChanged: () => void; onlyMine: boolean; setOnlyMine: (on: boolean) => void };

function FeatureSpec({ projectId, featureId, title, onChanged, onlyMine, setOnlyMine }: FeatureSpecProps) {
  const spec = useApi<SpecRecord>(`/projects/${projectId}/features/${featureId}/spec`);
  const panel = useEvidencePanel();
  const [busy, setBusy] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [mode, setMode] = useState<Mode>(null);
  const [readAll, setReadAll] = useState<Set<string>>(new Set()); // sections whose defaults are showing
  const none = spec.error?.status === 404; // a 404 only means "no spec yet"
  const r = spec.data;
  const base = r ? `/projects/${projectId}/features/${featureId}/spec/${r.version}` : "";

  // Every button here is one call to the API, then the screen reads the spec again.
  const call: Call = async (label, path, json) => {
    setBusy(label);
    setProblem(null);
    try {
      await api(path, { method: "POST", json });
      await spec.reload();
      onChanged();
      return true;
    } catch (e) {
      setProblem(errorText(e));
      return false;
    } finally {
      setBusy(null);
    }
  };

  // With the toggle on, the lines that restate evidence or the accepted feature are hidden. A person has nothing to do on them.
  const shown = (r?.lines ?? []).filter((l) => !onlyMine || isProposal(l));
  const hidden = (r?.lines.length ?? 0) - shown.length;
  const sections: string[] = [];
  for (const l of shown) if (!sections.includes(l.section)) sections.push(l.section);
  const open = r ? openItems(r.pending) : 0;
  const flagged = r?.citations.findings.filter((f) => !f.supported) ?? [];
  const counts = r ? specCounts(r.lines) : null;
  const locked = r?.accepted ?? false;

  // The lines J and K walk through: the ones you can act on, in the order they sit on the page.
  // A section's defaults count once "Read all" has opened them.
  const reviewable: SpecLine[] = sections.flatMap((s) => (r?.lines ?? []).filter((l) => l.section === s && isProposal(l) && (!isDefault(l) || readAll.has(s))));

  function pick(l: SpecLine) {
    if (!r) return;
    setSelected(l.ref);
    panel.select(panelLine(l, r));
  }
  function review(l: SpecLine, body: { action: string; text?: string; reason?: string }) {
    return call("review", `${base}/review`, { ...body, ref: l.ref, reviewed_by: WHO });
  }

  // Keyboard review. J and K move, C confirms, E edits, R rejects. It never fires while you type in a field,
  // with a modifier held (so Ctrl+R still reloads the page), or while a dialog is open.
  const onKey = useEffectEvent((e: KeyboardEvent) => {
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || !r) return;
    const t = e.target as HTMLElement | null;
    if (t?.closest("input, textarea, select, [contenteditable=''], [contenteditable='true'], [role='dialog']")) return;
    const key = e.key.toLowerCase();
    if (!["j", "k", "c", "e", "r"].includes(key)) return;
    if (key === "j" || key === "k") {
      if (reviewable.length === 0) return;
      const at = reviewable.findIndex((l) => l.ref === selected);
      const next = at === -1 ? (key === "j" ? 0 : reviewable.length - 1) : Math.min(reviewable.length - 1, Math.max(0, at + (key === "j" ? 1 : -1)));
      e.preventDefault();
      pick(reviewable[next]);
      document.querySelector(`[data-testid="line-${reviewable[next].ref}"]`)?.scrollIntoView({ block: "nearest" });
      return;
    }
    const line = reviewable.find((l) => l.ref === selected);
    if (!line || locked || busy !== null) return;
    e.preventDefault();
    if (key === "c" && !isDefault(line) && line.status !== "confirmed") void review(line, { action: "confirm" });
    if (key === "e") setMode({ ref: line.ref, kind: "edit" });
    if (key === "r" && line.status !== "rejected") setMode({ ref: line.ref, kind: "reject" });
  });
  useEffect(() => {
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const acceptLabel = `Accept version ${r?.version}${open > 0 ? ` (${plural(open, "item")} open)` : !r?.code_checks_passed ? " (a code check failed)" : ""}`;

  return (
    <div className="space-y-3">
      <h3 className="text-lg font-bold">
        <span className="font-mono text-sm font-medium text-muted-foreground">{featureId}</span> {title}
      </h3>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2 text-sm">
          {r && <b>Version {r.version}</b>}
          {r && (r.accepted ? <Pill tone="accepted">{reviewLabel({ action: "accepted", reviewed_by: r.accepted_by! })}, {when(r.accepted_at!)}</Pill> : <Pill tone="draft">not accepted</Pill>)}
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" onClick={() => call("write", `/projects/${projectId}/features/${featureId}/spec`)} disabled={busy !== null}>
            {busy === "write" ? "Writing and checking, this takes a minute or two..." : r ? "Write a new version" : "Write spec"}
          </Button>
          {r && !r.accepted && (
            <Button onClick={() => call("accept", `${base}/accept`, { accepted_by: WHO })} disabled={busy !== null || open > 0 || !r.code_checks_passed}>
              {acceptLabel}
            </Button>
          )}
        </div>
      </div>
      <ErrorNote error={problem ?? (none ? null : spec.error?.message)} />
      {none && <p className="text-sm text-muted-foreground">No spec for this feature yet.</p>}

      {r && counts && (
        <>
          <div className="@container"><div role="group" aria-label="Review progress" className="grid grid-cols-2 gap-2 @lg:grid-cols-4">
            <Counter kind="decision" title="Decisions done" count={counts.decisions} />
            <Counter kind="question" title="Questions answered" count={counts.questions} />
            <Counter kind="check" title="Checks verified" count={counts.checks} />
            <Counter kind="default" title="Defaults accepted" count={counts.defaults} />
          </div></div>

          <QualityChecks r={r} flagged={flagged} />

          <label className="flex min-h-9 w-fit items-center gap-2 text-sm font-medium">
            <Checkbox checked={onlyMine} onCheckedChange={(v) => setOnlyMine(v === true)} />
            Show only items for me
            {onlyMine && hidden > 0 && <span className="font-normal text-muted-foreground">({plural(hidden, "line")} hidden)</span>}
          </label>

          {sections.map((s) => (
            <Section
              key={s}
              section={s}
              lines={shown.filter((l) => l.section === s)}
              record={r}
              locked={locked}
              busy={busy !== null}
              call={call}
              base={base}
              selected={selected}
              mode={mode}
              setMode={setMode}
              pick={pick}
              review={review}
              readAll={readAll.has(s)}
              toggleReadAll={() => setReadAll((old) => (old.has(s) ? new Set([...old].filter((x) => x !== s)) : new Set(old).add(s)))}
            />
          ))}
        </>
      )}
    </div>
  );
}

// One row for both kinds of check. Closed it says the result in a line. Open it lists the code checks and the lines the
// citation checker would not support (they were not dropped: each is now a "check" line to verify).
function QualityChecks({ r, flagged }: { r: SpecRecord; flagged: SpecRecord["citations"]["findings"] }) {
  const [shown, setShown] = useState(false);
  const passed = r.code_checks.filter((c) => c.passed).length;
  const unread = r.citations.unchecked.length;
  const ok = passed === r.code_checks.length && unread === 0;
  const summary = `Quality checks: ${passed} of ${r.code_checks.length} passed${flagged.length > 0 ? `, ${plural(flagged.length, "line")} demoted` : ""}${unread > 0 ? `, ${unread} not read` : ""}`;
  return (
    <div className="rounded-xl border bg-surface">
      <button type="button" aria-expanded={shown} onClick={() => setShown(!shown)} className={cn("flex min-h-10 w-full items-center justify-between gap-2 rounded-xl px-3 text-left text-sm font-medium", !ok && "text-check")}>
        {summary}
        <ChevronDown aria-hidden className={cn("size-4 shrink-0 transition-transform", shown && "rotate-180")} />
      </button>
      {shown && (
        <div className="space-y-3 border-t p-3 text-sm">
          <ul className="space-y-1" aria-label="Spec code checks">
            {r.code_checks.map((c) => (
              <li key={c.name}>
                <Pill tone={c.passed ? "ready" : "failed"}>{c.passed ? "pass" : "fail"}</Pill> <span className="ml-1">{c.name}</span>
                {c.problems.map((p) => (
                  <p key={p} className="ml-12 text-xs text-destructive">
                    {p}
                  </p>
                ))}
              </li>
            ))}
          </ul>
          <div className="space-y-2">
            <p className="font-medium">Citation checker: {flagged.length === 0 ? "no flagged lines" : `${flagged.length} flagged`}</p>
            {flagged.map((f) => (
              <div key={f.ref} className="rounded-lg border border-check-border bg-check-card p-2">
                <p>{f.text}</p>
                <p className="text-xs text-muted-foreground">Checker: {f.reason}</p>
                <p className="text-xs text-muted-foreground">It was not dropped. It is now a line to verify.</p>
              </div>
            ))}
            {unread > 0 && <p className="text-xs text-destructive">Not read by the checker: {r.citations.unchecked.join(", ")}</p>}
          </div>
          <p className="text-xs text-muted-foreground">Checker cost ${r.cost_usd.toFixed(2)}</p>
        </div>
      )}
    </div>
  );
}

// One counter: "3 of 12", in the colour of the kind of line it counts.
const COUNTER_LOOK: Record<string, string> = {
  decision: "border-decision-border bg-decision-card text-decision",
  question: "border-transparent bg-question-bg text-question",
  check: "border-check-border bg-check-card text-check",
  default: "border-dashed border-default bg-surface text-default",
};
function Counter({ kind, title, count }: { kind: string; title: string; count: Count }) {
  return (
    <div data-testid={`counter-${kind}`} className={cn("rounded-xl border px-3 py-2", COUNTER_LOOK[kind])}>
      <p className="text-2xl leading-tight font-bold">
        {count.done} <span className="text-base font-medium">of {count.total}</span>
      </p>
      <p className="text-sm font-medium">{title}</p>
    </div>
  );
}

type SectionProps = {
  section: string;
  lines: SpecLine[];
  record: SpecRecord;
  locked: boolean;
  busy: boolean;
  base: string;
  call: Call;
  selected: string | null;
  mode: Mode;
  setMode: (m: Mode) => void;
  pick: (l: SpecLine) => void;
  review: (l: SpecLine, body: { action: string; text?: string; reason?: string }) => Promise<boolean>;
  readAll: boolean;
  toggleReadAll: () => void;
};

function Section(p: SectionProps) {
  const { section, lines, locked, busy, call, base, readAll } = p;
  const defaults = lines.filter(isDefault);
  const defaultsLeft = defaults.filter((l) => l.status === "pending").length;
  const rest = lines.filter((l) => !isDefault(l));
  const row = (l: SpecLine) => <Line key={l.ref} line={l} {...p} />;
  return (
    <Card aria-label={SECTION_TITLE[section] ?? section} data-testid={`section-${section}`}>
      <CardHeader>
        <CardTitle>{SECTION_TITLE[section] ?? section}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <ul className="space-y-3 text-base">{rest.map(row)}</ul>
        {defaults.length > 0 && (
          // The defaults of a section sit in one group. You can read them all, or accept the pending ones. Only ever one section at a time.
          <div className="rounded-xl border border-dashed border-default/60 p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm">
                <KindTag kind="default" /> <span className="ml-1">{plural(defaults.length, "default")}, {defaults.length - defaultsLeft} accepted</span>
              </p>
              <div className="flex flex-wrap gap-2">
                <Button variant="outline" size="sm" aria-expanded={readAll} onClick={p.toggleReadAll}>
                  {readAll ? "Hide" : "Read all"}
                </Button>
                {!locked && defaultsLeft > 0 && (
                  <Button size="sm" disabled={busy} onClick={() => call("defaults", `${base}/accept-defaults`, { section, reviewed_by: WHO })}>
                    Accept section defaults ({defaultsLeft})
                  </Button>
                )}
              </div>
            </div>
            {readAll && <ul className="mt-3 space-y-3 text-base">{defaults.map(row)}</ul>}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

// How a line looks, by kind. A decision and a check sit on tinted cards, a default has a dashed border.
const CARD: Record<Kind, string> = {
  decision: "border-decision-border bg-decision-card",
  question: "border-question/30 bg-surface",
  check: "border-check-border bg-check-card",
  default: "border-dashed border-default/60 bg-surface",
  evidence: "bg-surface",
  feature: "bg-surface",
};

function Line({ line: l, record, locked, busy, selected, mode, setMode, pick, review }: SectionProps & { line: SpecLine }) {
  const [text, setText] = useState(l.review?.text ?? l.text);
  const [reason, setReason] = useState("");
  const proposed = isProposal(l);
  const kind = kindOf(l);
  const shown = l.review?.action === "edited" && l.review.text ? l.review.text : l.text;
  const mine = mode?.ref === l.ref ? mode.kind : null;
  const panel = panelLine(l, record);

  async function send(body: { action: string; text?: string; reason?: string }) {
    if (await review(l, body)) setMode(null);
  }
  // Escape leaves a field without saving.
  const escape = (e: React.KeyboardEvent) => {
    if (e.key === "Escape") setMode(null);
  };

  return (
    <li
      data-testid={`line-${l.ref}`}
      data-status={l.status}
      data-weight={l.weight}
      data-selected={selected === l.ref}
      onClick={() => pick(l)}
      className={cn("rounded-xl border p-3", CARD[kind], selected === l.ref && "ring-2 ring-evidence")}
    >
      <LineProvider line={panel}>
        <div className="flex flex-wrap items-center gap-2">
          <KindTag kind={kind} />
          <span className="font-mono text-xs text-muted-foreground">
            {l.part.replaceAll("_", " ")}
            {proposed ? " · proposed" : ""}
          </span>
          {proposed && l.status !== "pending" && <Pill tone={l.status === "rejected" ? "rejected" : "accepted"}>{l.status}</Pill>}
        </div>
        {l.label && <p className="mt-1 font-medium">{l.label}</p>}
        <p className={cn("mt-1", l.status === "rejected" && "text-muted-foreground line-through")}>{shown}</p>
        {l.status === "edited" && <p className="text-sm text-muted-foreground">Writer&apos;s version: {l.text}</p>}
        {l.flowchart && <Mermaid code={l.flowchart} />}
        {l.evidence_ids.length > 0 && (
          <p className="mt-1">
            <Cites ids={l.evidence_ids} />
          </p>
        )}
        {l.feature_refs.length > 0 && <p className="text-sm text-muted-foreground">From the feature: {l.feature_refs.join(", ")}</p>}
        {proposed && (
          <>
            <p className="mt-1 text-sm text-muted-foreground">Why: {l.rationale}</p>
            {l.status === "rejected" && l.review?.reason && <p className="text-sm text-muted-foreground">Rejected: {l.review.reason}</p>}
            {l.review && (
              <p className="text-sm text-muted-foreground">
                {reviewLabel(l.review)}, {when(l.review.reviewed_at)}
                {l.review.bulk ? " (with the other defaults of its section)" : ""}
              </p>
            )}
            {!locked && mine === null && (
              <div className="mt-2 flex flex-wrap gap-2">
                {/* A default is accepted with its section, so it has no Confirm of its own. Edit and Reject stay, for the one you disagree with. */}
                {l.weight !== "default" && (
                  <Button size="sm" aria-keyshortcuts="C" disabled={busy || l.status === "confirmed"} onClick={() => send({ action: "confirm" })}>
                    Confirm
                  </Button>
                )}
                <Button size="sm" variant="outline" aria-keyshortcuts="E" disabled={busy} onClick={() => setMode({ ref: l.ref, kind: "edit" })}>
                  Edit
                </Button>
                <Button size="sm" variant="outline" aria-keyshortcuts="R" disabled={busy || l.status === "rejected"} onClick={() => setMode({ ref: l.ref, kind: "reject" })}>
                  Reject
                </Button>
              </div>
            )}
            {mine === "edit" && (
              <div className="mt-2 space-y-2">
                <Textarea aria-label={`Your words for ${l.ref}`} autoFocus value={text} onChange={(e) => setText(e.target.value)} onKeyDown={escape} />
                <div className="flex gap-2">
                  <Button size="sm" disabled={busy || !text.trim()} onClick={() => send({ action: "edit", text })}>
                    Save my version
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => setMode(null)}>
                    Cancel
                  </Button>
                </div>
              </div>
            )}
            {mine === "reject" && (
              <div className="mt-2 flex flex-wrap gap-2">
                <Input aria-label={`Reason for rejecting ${l.ref}`} autoFocus placeholder="One-line reason (optional)" value={reason} onChange={(e) => setReason(e.target.value)} onKeyDown={escape} className="min-w-48 flex-1" />
                <Button size="sm" variant="destructive" disabled={busy} onClick={() => send({ action: "reject", reason: reason.trim() || undefined })}>
                  Confirm reject
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setMode(null)}>
                  Cancel
                </Button>
              </div>
            )}
          </>
        )}
      </LineProvider>
    </li>
  );
}
