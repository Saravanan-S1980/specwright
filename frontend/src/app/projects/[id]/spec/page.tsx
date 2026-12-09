"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import { Cites } from "@/components/evidence-panel";
import { Mermaid } from "@/components/mermaid";
import { ErrorNote, PageTitle, Pill, when } from "@/components/ui-bits";
import { api, errorText } from "@/lib/api";
import type { Feature, SpecLine, SpecRecord, SpecSummary } from "@/lib/types";
import { useApi } from "@/lib/use-api";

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
const WEIGHT_NOTE: Record<string, string> = {
  decision: "Decision: a business trade-off, yours to make",
  question: "Open question",
  check: "To verify: the citation checker could not support it",
  default: "Default: what nearly any team would choose",
};

export default function SpecPage() {
  const { id } = useParams<{ id: string }>();
  const features = useApi<Feature[]>(`/projects/${id}/features`);
  const summaries = useApi<SpecSummary[]>(`/projects/${id}/specs`);
  const [picked, setPicked] = useState<string | null>(null);

  const accepted = (features.data ?? []).filter((f) => f.status === "accepted");
  const current = picked ?? accepted[0]?.id ?? null;
  const by = new Map((summaries.data ?? []).map((s) => [s.feature_id, s]));

  return (
    <section className="space-y-4">
      <PageTitle title="Spec" />
      <p className="text-sm text-muted-foreground">
        A spec says how an accepted feature behaves. Lines that cite evidence or restate the feature need no review. Lines the writer proposed
        are marked, and you confirm, edit or reject each one. The PRD can be written once every accepted feature has an accepted spec.
      </p>
      <ErrorNote error={features.error?.message ?? summaries.error?.message} />
      {features.data && accepted.length === 0 && <p className="text-sm text-muted-foreground">No accepted features yet. Accept a feature first, then write its spec.</p>}
      <nav aria-label="Features with a spec" className="flex flex-wrap gap-2">
        {accepted.map((f) => {
          const s = by.get(f.id);
          return (
            <Button key={f.id} variant={f.id === current ? "default" : "outline"} size="sm" aria-pressed={f.id === current} onClick={() => setPicked(f.id)}>
              {f.id} <span className="ml-1 font-normal">{!s ? "no spec" : s.accepted_version !== null ? "accepted" : `${s.proposals - s.reviewed} to review`}</span>
            </Button>
          );
        })}
      </nav>
      {current && <FeatureSpec key={current} projectId={id} featureId={current} title={accepted.find((f) => f.id === current)?.title ?? ""} onChanged={summaries.reload} />}
    </section>
  );
}

function FeatureSpec({ projectId, featureId, title, onChanged }: { projectId: string; featureId: string; title: string; onChanged: () => void }) {
  const spec = useApi<SpecRecord>(`/projects/${projectId}/features/${featureId}/spec`);
  const [busy, setBusy] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const none = spec.error?.status === 404; // a 404 only means "no spec yet"
  const r = spec.data;
  const base = r ? `/projects/${projectId}/features/${featureId}/spec/${r.version}` : "";

  // Every button here is one call to the API, then the screen reads the spec again.
  async function call(label: string, path: string, json?: unknown) {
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
  }

  const sections: string[] = [];
  for (const l of r?.lines ?? []) if (!sections.includes(l.section)) sections.push(l.section);
  const waiting = r ? Object.entries(r.pending).filter(([, n]) => n > 0) : [];
  const flagged = r?.citations.findings.filter((f) => !f.supported) ?? [];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-medium">
          <span className="font-mono text-xs text-muted-foreground">{featureId}</span> {title}
        </h3>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" onClick={() => call("write", `/projects/${projectId}/features/${featureId}/spec`)} disabled={busy !== null}>
            {busy === "write" ? "Writing and checking, this takes a minute or two..." : r ? "Write a new version" : "Write spec"}
          </Button>
          {r && !r.accepted && (
            <Button onClick={() => call("accept", `${base}/accept`, { accepted_by: WHO })} disabled={busy !== null || waiting.length > 0 || !r.code_checks_passed}>
              Accept version {r.version}
            </Button>
          )}
        </div>
      </div>
      <ErrorNote error={problem ?? (none ? null : spec.error?.message)} />
      {none && <p className="text-sm text-muted-foreground">No spec for this feature yet.</p>}

      {r && (
        <>
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <b>Version {r.version}</b>
            {r.accepted ? <Pill tone="accepted">accepted by {r.accepted_by}, {when(r.accepted_at!)}</Pill> : <Pill tone="draft">not accepted</Pill>}
            {waiting.length > 0 ? (
              <span data-testid="waiting">Waiting for you: {waiting.map(([w, n]) => `${n} ${w}${n === 1 ? "" : "s"}`).join(", ")}</span>
            ) : (
              <span className="text-muted-foreground">Every proposal is reviewed.</span>
            )}
            <span className="text-muted-foreground">Checker cost ${r.cost_usd.toFixed(2)}</span>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>
                  Code checks {r.code_checks.filter((c) => c.passed).length} of {r.code_checks.length} passed
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="space-y-1 text-sm" aria-label="Spec code checks">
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
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Citation checker: {flagged.length === 0 ? "no flagged lines" : `${flagged.length} flagged`}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm">
                {flagged.map((f) => (
                  <div key={f.ref} className="rounded-md border border-destructive/40 p-2">
                    <p>{f.text}</p>
                    <p className="text-xs text-muted-foreground">Checker: {f.reason}</p>
                    <p className="text-xs text-muted-foreground">It was not dropped. It is now a line to verify.</p>
                  </div>
                ))}
                {r.citations.unchecked.length > 0 && <p className="text-xs text-destructive">Not read by the checker: {r.citations.unchecked.join(", ")}</p>}
              </CardContent>
            </Card>
          </div>

          {sections.map((s) => (
            <Section key={s} projectId={projectId} section={s} lines={r.lines.filter((l) => l.section === s)} locked={r.accepted} busy={busy !== null} call={call} base={base} />
          ))}
        </>
      )}
    </div>
  );
}

function Section({ section, lines, locked, busy, call, base }: { projectId: string; section: string; lines: SpecLine[]; locked: boolean; busy: boolean; base: string; call: (label: string, path: string, json?: unknown) => Promise<boolean> }) {
  const defaultsLeft = lines.filter((l) => l.weight === "default" && l.status === "pending").length;
  return (
    <Card aria-label={SECTION_TITLE[section] ?? section} data-testid={`section-${section}`}>
      <CardHeader className="flex-row items-center justify-between gap-2">
        <CardTitle>{SECTION_TITLE[section] ?? section}</CardTitle>
        {!locked && defaultsLeft > 0 && (
          // One section at a time, never the whole spec: defaults still get read.
          <Button variant="outline" size="sm" disabled={busy} onClick={() => call("defaults", `${base}/accept-defaults`, { section, reviewed_by: WHO })}>
            Accept {defaultsLeft} {defaultsLeft === 1 ? "default" : "defaults"} in this section
          </Button>
        )}
      </CardHeader>
      <CardContent>
        <ul className="space-y-3 text-sm">
          {lines.map((l) => (
            <Line key={l.ref} line={l} locked={locked} busy={busy} onReview={(body) => call("review", `${base}/review`, { ...body, ref: l.ref, reviewed_by: WHO })} />
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}

function Line({ line: l, locked, busy, onReview }: { line: SpecLine; locked: boolean; busy: boolean; onReview: (body: { action: string; text?: string; reason?: string }) => Promise<boolean> }) {
  const [mode, setMode] = useState<"edit" | "reject" | null>(null);
  const [text, setText] = useState(l.review?.text ?? l.text);
  const [reason, setReason] = useState("");
  const proposed = l.basis === "proposed";
  const shown = l.review?.action === "edited" && l.review.text ? l.review.text : l.text;

  async function send(body: { action: string; text?: string; reason?: string }) {
    if (await onReview(body)) setMode(null);
  }

  return (
    <li data-testid={`line-${l.ref}`} data-status={l.status} data-weight={l.weight} className={proposed ? "rounded-md border border-dashed p-3" : ""}>
      <div className="flex flex-wrap items-center gap-1">
        <span className="font-mono text-xs text-muted-foreground">{l.part.replaceAll("_", " ")}</span>
        {proposed ? <Pill tone="outline">proposed</Pill> : <Pill tone="outline">{l.basis}</Pill>}
        {proposed && <Pill tone={l.weight === "decision" || l.weight === "check" ? "high" : "outline"}>{l.weight}</Pill>}
        {proposed && l.status !== "pending" && <Pill tone={l.status === "rejected" ? "rejected" : "accepted"}>{l.status}</Pill>}
      </div>
      {l.label && <p className="font-medium">{l.label}</p>}
      <p className={l.status === "rejected" ? "text-muted-foreground line-through" : ""}>{shown}</p>
      {l.status === "edited" && <p className="text-xs text-muted-foreground">Writer&apos;s version: {l.text}</p>}
      {l.flowchart && <Mermaid code={l.flowchart} />}
      {l.evidence_ids.length > 0 && (
        <p>
          <Cites ids={l.evidence_ids} />
        </p>
      )}
      {l.feature_refs.length > 0 && <p className="text-xs text-muted-foreground">From the feature: {l.feature_refs.join(", ")}</p>}
      {proposed && (
        <>
          <p className="text-xs text-muted-foreground">
            {WEIGHT_NOTE[l.weight] ?? l.weight}. Why: {l.rationale}
          </p>
          {l.status === "rejected" && l.review?.reason && <p className="text-xs text-muted-foreground">Rejected: {l.review.reason}</p>}
          {l.review && (
            <p className="text-xs text-muted-foreground">
              {l.review.action} by {l.review.reviewed_by}, {when(l.review.reviewed_at)}
              {l.review.bulk ? " (with the other defaults of its section)" : ""}
            </p>
          )}
          {!locked && mode === null && (
            <div className="mt-2 flex flex-wrap gap-2">
              <Button size="sm" disabled={busy || l.status === "confirmed"} onClick={() => send({ action: "confirm" })}>
                Confirm
              </Button>
              <Button size="sm" variant="outline" disabled={busy} onClick={() => setMode("edit")}>
                Edit
              </Button>
              <Button size="sm" variant="outline" disabled={busy || l.status === "rejected"} onClick={() => setMode("reject")}>
                Reject
              </Button>
            </div>
          )}
          {mode === "edit" && (
            <div className="mt-2 space-y-2">
              <Textarea aria-label={`Your words for ${l.ref}`} value={text} onChange={(e) => setText(e.target.value)} />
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
          {mode === "reject" && (
            <div className="mt-2 flex gap-2">
              <Input aria-label={`Reason for rejecting ${l.ref}`} placeholder="One-line reason (optional)" value={reason} onChange={(e) => setReason(e.target.value)} />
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
    </li>
  );
}
