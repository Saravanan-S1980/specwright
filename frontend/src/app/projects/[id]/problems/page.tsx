"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Cites } from "@/components/evidence-panel";
import { ErrorNote, PageTitle, Pill, plural } from "@/components/ui-bits";
import { api, errorText } from "@/lib/api";
import type { ProblemView } from "@/lib/types";
import { useSelection } from "@/lib/selection";
import { useApi } from "@/lib/use-api";

export default function ProblemsPage() {
  const { id } = useParams<{ id: string }>();
  const problems = useApi<ProblemView[]>(`/projects/${id}/problems`);
  const [running, setRunning] = useState<"synthesize" | "critic" | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const selection = useSelection(id);
  const selected = selection.ids;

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
      <PageTitle title="Problems">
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
          {plural(list.length, "problem")}, {reviewed} reviewed by the critic. Tick the ones to turn into features.
        </p>
      )}

      <div className="space-y-3">
        {list.map((p) => (
          <Card key={p.id} data-testid={`problem-${p.id}`}>
            <CardHeader>
              <CardTitle className="flex items-start gap-3">
                <Checkbox checked={selected.includes(p.id)} onCheckedChange={(v) => toggle(p.id, v === true)} aria-label={`Select ${p.id}`} className="mt-1" />
                <span className="flex-1">
                  <span className="mr-2 font-mono text-xs text-muted-foreground">{p.id}</span>
                  {p.problem.title}
                </span>
                <span className="flex gap-1">
                  {p.problem.kind && <Pill tone="outline">{p.problem.kind}</Pill>}
                  <Pill tone={p.problem.severity}>{p.problem.severity}</Pill>
                  {p.stale && <Pill tone="destructive">stale</Pill>}
                </span>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              <p>{p.problem.description}</p>
              <p className="text-muted-foreground">Who: {p.problem.persona}</p>
              <div>
                <span className="mr-1 text-xs font-medium text-muted-foreground">Evidence ({p.problem.evidence_ids.length})</span>
                <Cites ids={p.problem.evidence_ids.slice(0, 8)} />
                {p.problem.evidence_ids.length > 8 && <span className="text-xs text-muted-foreground"> and {p.problem.evidence_ids.length - 8} more</span>}
              </div>
              {p.problem.variants.length > 0 && (
                <div>
                  <p className="mb-1 text-xs font-medium text-muted-foreground">Variants</p>
                  <ul className="list-disc space-y-1 pl-5">
                    {p.problem.variants.map((v) => (
                      <li key={v.title}>
                        {v.title} <span className="text-xs text-muted-foreground">({plural(v.evidence_ids.length, "item")})</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <div className="rounded-md bg-muted/50 p-3">
                <p className="mb-1 text-xs font-medium text-muted-foreground">Critic</p>
                {!p.critique && <p className="text-muted-foreground">Not reviewed yet.</p>}
                {p.critique && (
                  <>
                    <p>
                      <Pill tone="outline">{p.critique.decision ?? p.critique.outcome}</Pill>
                      {p.critique.new_severity && <span className="ml-2 text-xs">new severity {p.critique.new_severity}</span>}
                      {p.critique.merge_target && <span className="ml-2 text-xs">merge with problem {p.critique.merge_target}</span>}
                    </p>
                    {p.critique.reason && <p className="mt-1">{p.critique.reason}</p>}
                    {p.critique.evidence_removed.length > 0 && (
                      <p className="mt-1 text-xs text-muted-foreground">
                        Did not vouch for: <Cites ids={p.critique.evidence_removed} />
                      </p>
                    )}
                    {p.critique.error && <p className="mt-1 text-destructive">{p.critique.error}</p>}
                  </>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {selected.length > 0 && (
        <div className="sticky bottom-4 flex items-center justify-between rounded-lg border bg-background p-3 shadow">
          <span className="text-sm">{selected.length} selected</span>
          <Link href={`/projects/${id}/features`} className="rounded-lg bg-primary px-3 py-1.5 text-sm text-primary-foreground">
            Define features for these
          </Link>
        </div>
      )}
    </section>
  );
}
