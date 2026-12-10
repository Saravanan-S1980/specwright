"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Cites, LineProvider, useEvidencePanel, type PanelLine } from "@/components/evidence-panel";
import { ErrorNote, PageTitle, Pill, plural } from "@/components/ui-bits";
import { api, errorText } from "@/lib/api";
import type { ProblemView } from "@/lib/types";
import { useSelection } from "@/lib/selection";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

// What the evidence panel shows for a problem: its words, and the items it rests on.
function panelLine(p: ProblemView): PanelLine {
  return {
    ref: p.id,
    tag: p.id,
    kind: "evidence",
    text: `${p.problem.title}. ${p.problem.description}`,
    basis: "evidence",
    note: "Evidence. The synthesis step found this problem in the items below.",
    reason: null,
    evidenceIds: p.problem.evidence_ids,
    featureRefs: [],
  };
}

export default function ProblemsPage() {
  const { id } = useParams<{ id: string }>();
  const problems = useApi<ProblemView[]>(`/projects/${id}/problems`);
  const [running, setRunning] = useState<"synthesize" | "critic" | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const selection = useSelection(id);
  const selected = selection.ids;
  const panel = useEvidencePanel();

  function toggle(pid: string, on: boolean) {
    selection.set(on ? [...selected, pid] : selected.filter((x) => x !== pid));
  }

  async function run(kind: "synthesize" | "critic") {
    setRunning(kind);
    setProblem(null);
    try {
      await api(kind === "synthesize" ? `/projects/${id}/synthesize` : `/projects/${id}/problems/critique`, { method: "POST" });
      await problems.reload();
      // A new list restarts at PR-1, so the API empties the selection. Read it again.
      if (kind === "synthesize") await selection.reload();
    } catch (e) {
      setProblem(errorText(e));
    }
    setRunning(null);
  }

  const list = problems.data ?? [];
  const reviewed = list.filter((p) => p.critique).length;

  return (
    <section className="space-y-4">
      <PageTitle title="Problems" lead="What the evidence says is wrong, ranked. Pick a problem to see the items behind it, then tick the ones to turn into features.">
        <Button variant="outline" onClick={() => run("synthesize")} disabled={running !== null}>
          {running === "synthesize" ? "Finding problems..." : list.length ? "Run synthesis again" : "Run synthesis"}
        </Button>
        <Button variant="outline" onClick={() => run("critic")} disabled={running !== null || list.length === 0}>
          {running === "critic" ? "Critic is reading..." : "Run critic"}
        </Button>
      </PageTitle>
      <ErrorNote error={problem ?? selection.problem ?? problems.error?.message} />
      {list.length === 0 && !problems.loading && <p className="text-sm text-muted-foreground">No problems yet. Upload inputs, then run synthesis.</p>}
      {list.length > 0 && (
        <p className="text-sm text-muted-foreground">
          {plural(list.length, "problem")}, {reviewed} reviewed by the critic.
        </p>
      )}

      <ul className="space-y-3">
        {list.map((p) => (
          <li
            key={p.id}
            data-testid={`problem-${p.id}`}
            data-selected={panel.selection?.line?.ref === p.id}
            onClick={() => panel.select(panelLine(p))}
            className={cn("space-y-3 rounded-xl border bg-surface p-4", panel.selection?.line?.ref === p.id && "ring-2 ring-evidence")}
          >
            <LineProvider line={panelLine(p)}>
              <div className="flex flex-wrap items-start gap-3">
                {/* The tick is its own action: it must not also pick the card. */}
                <span onClick={(e) => e.stopPropagation()} className="flex size-9 shrink-0 items-center justify-center">
                  <Checkbox checked={selected.includes(p.id)} onCheckedChange={(v) => toggle(p.id, v === true)} aria-label={`Select ${p.id}`} />
                </span>
                <h3 className="min-w-0 flex-1 basis-48 pt-1 text-lg font-bold">
                  <span className="mr-2 font-mono text-xs font-medium text-muted-foreground">{p.id}</span>
                  {p.problem.title}
                </h3>
                <span className="flex flex-wrap gap-1 pt-1">
                  {p.problem.kind && <Pill tone="outline">{p.problem.kind}</Pill>}
                  <Pill tone={p.problem.severity}>{p.problem.severity}</Pill>
                  {p.stale && <Pill tone="destructive">stale</Pill>}
                </span>
              </div>
              <div className="space-y-3 text-base">
                <p>{p.problem.description}</p>
                <p className="text-sm text-muted-foreground">Who: {p.problem.persona}</p>
                <div>
                  <span className="mr-1 text-sm font-medium text-muted-foreground">Evidence ({p.problem.evidence_ids.length})</span>
                  <Cites ids={p.problem.evidence_ids.slice(0, 8)} />
                  {p.problem.evidence_ids.length > 8 && <span className="text-sm text-muted-foreground"> and {p.problem.evidence_ids.length - 8} more</span>}
                </div>
                {p.problem.variants.length > 0 && (
                  <div>
                    <p className="mb-1 text-sm font-medium text-muted-foreground">Variants</p>
                    <ul className="list-disc space-y-1 pl-5">
                      {p.problem.variants.map((v) => (
                        <li key={v.title}>
                          {v.title} <span className="text-sm text-muted-foreground">({plural(v.evidence_ids.length, "item")})</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
                <div className="rounded-xl bg-background p-3 text-sm">
                  <p className="mb-1 font-medium text-muted-foreground">Critic</p>
                  {!p.critique && <p className="text-muted-foreground">Not reviewed yet.</p>}
                  {p.critique && (
                    <>
                      <p>
                        <Pill tone="outline">{p.critique.decision ?? p.critique.outcome}</Pill>
                        {p.critique.new_severity && <span className="ml-2">new severity {p.critique.new_severity}</span>}
                        {p.critique.merge_target && <span className="ml-2">merge with problem {p.critique.merge_target}</span>}
                      </p>
                      {p.critique.reason && <p className="mt-1">{p.critique.reason}</p>}
                      {p.critique.evidence_removed.length > 0 && (
                        <p className="mt-1 text-muted-foreground">
                          Did not vouch for: <Cites ids={p.critique.evidence_removed} />
                        </p>
                      )}
                      {p.critique.error && <p className="mt-1 text-check">{p.critique.error}</p>}
                    </>
                  )}
                </div>
              </div>
            </LineProvider>
          </li>
        ))}
      </ul>

      {selected.length > 0 && (
        <div className="sticky bottom-4 flex items-center justify-between gap-3 rounded-xl border bg-surface p-3 shadow">
          <span className="text-sm">{selected.length} selected</span>
          <Link href={`/projects/${id}/features`} className="inline-flex h-11 items-center rounded-lg bg-primary px-4 text-sm font-medium text-primary-foreground">
            Define features for these
          </Link>
        </div>
      )}
    </section>
  );
}
