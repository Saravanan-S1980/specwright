"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Markdown } from "@/components/markdown";
import { ErrorNote, PageTitle, Panel, Pill, when } from "@/components/ui-bits";
import { api, errorText } from "@/lib/api";
import type { DesignRecord } from "@/lib/types";
import { useApi } from "@/lib/use-api";

export default function DesignPage() {
  const { id } = useParams<{ id: string }>();
  const design = useApi<DesignRecord>(`/projects/${id}/design`);
  const [busy, setBusy] = useState<"write" | "accept" | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  async function run(kind: "write" | "accept") {
    setBusy(kind);
    setProblem(null);
    try {
      // Accepting is the PM's sign-off. The server refuses, and says why, if a check failed or the critic flagged a criterion.
      await api(kind === "write" ? `/projects/${id}/design` : `/projects/${id}/design/${design.data!.version}/accept`, {
        method: "POST",
        json: kind === "accept" ? { accepted_by: "web" } : undefined,
      });
      await design.reload();
    } catch (e) {
      setProblem(errorText(e));
    }
    setBusy(null);
  }

  const d = design.data;
  const none = design.error?.status === 404;
  return (
    <section className="space-y-4">
      <PageTitle title="Design" lead="Screens, states and one flow per user story, written from the accepted PRD.">
        <Button variant="outline" onClick={() => run("write")} disabled={busy !== null}>
          {busy === "write" ? "Designing and reviewing, this takes a few minutes..." : d ? "Write a new version" : "Generate design"}
        </Button>
        {d && !d.accepted && (
          <Button onClick={() => run("accept")} disabled={busy !== null}>
            Accept version {d.version}
          </Button>
        )}
      </PageTitle>
      <ErrorNote error={problem ?? (none ? null : design.error?.message)} />
      {none && <p className="text-sm text-muted-foreground">No design yet. It is written from the latest accepted PRD.</p>}

      {d && (
        <>
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <b>Version {d.version}</b>
            {d.accepted ? <Pill tone="accepted">accepted by {d.accepted_by}, {when(d.accepted_at!)}</Pill> : <Pill tone="draft">not accepted</Pill>}
            <span className="text-muted-foreground">From PRD version {d.prd_version}</span>
            <span className="text-muted-foreground">
              {d.spec.screens.length} screens, {d.spec.flows.length} flows
            </span>
            <span className="text-muted-foreground">Cost ${d.cost_usd.toFixed(2)}</span>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            <Panel title={`Code checks ${d.code_checks.filter((c) => c.passed).length} of ${d.code_checks.length} passed`}>
              <ul className="space-y-1 text-sm" aria-label="Design code checks">
                {d.code_checks.map((c) => (
                  <li key={c.name}>
                    <Pill tone={c.passed ? "ready" : "failed"}>{c.passed ? "pass" : "fail"}</Pill> <span className="ml-1">{c.name}</span>
                  </li>
                ))}
              </ul>
            </Panel>
            <Panel title={`Design critic: ${d.review.flagged.length} flagged`} className="space-y-2 text-sm">
              {d.review.flagged.length === 0 && <p>Every reviewed criterion can be satisfied by its flow.</p>}
              {d.review.flagged.map((f) => (
                <div key={f.criterion} className="rounded-xl border border-check-border bg-check-card p-3">
                  <p className="font-mono text-xs text-muted-foreground">{f.criterion}</p>
                  {f.text && <p>{f.text}</p>}
                  <p className="text-muted-foreground">Critic: {f.reason}</p>
                </div>
              ))}
            </Panel>
          </div>
          <article aria-label="Rendered design" className="rounded-xl border bg-surface p-4 min-[900px]:p-6">
            <Markdown source={d.markdown} />
          </article>
        </>
      )}
    </section>
  );
}
