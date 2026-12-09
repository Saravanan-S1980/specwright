"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Cites } from "@/components/evidence-panel";
import { Markdown } from "@/components/markdown";
import { ErrorNote, PageTitle, Pill, when } from "@/components/ui-bits";
import { api, errorText } from "@/lib/api";
import type { PrdRecord } from "@/lib/types";
import { useApi } from "@/lib/use-api";

export default function PrdPage() {
  const { id } = useParams<{ id: string }>();
  const prd = useApi<PrdRecord>(`/projects/${id}/prd`);
  const [busy, setBusy] = useState<"write" | "accept" | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  async function run(kind: "write" | "accept") {
    setBusy(kind);
    setProblem(null);
    try {
      await api(kind === "write" ? `/projects/${id}/prd` : `/projects/${id}/prd/${prd.data!.version}/accept`, { method: "POST", json: kind === "accept" ? { accepted_by: "web" } : undefined });
      await prd.reload();
    } catch (e) {
      setProblem(errorText(e));
    }
    setBusy(null);
  }

  const r = prd.data;
  const latest = r?.history.find((h) => h.version === r.version);
  // A 404 here only means "no PRD yet".
  const none = prd.error?.status === 404;

  return (
    <section className="space-y-4">
      <PageTitle title="PRD">
        <Button variant="outline" onClick={() => run("write")} disabled={busy !== null}>
          {busy === "write" ? "Writing and checking, this takes a few minutes..." : r ? "Write a new version" : "Generate PRD"}
        </Button>
        {r && !r.accepted && (
          <Button onClick={() => run("accept")} disabled={busy !== null}>
            Accept version {r.version}
          </Button>
        )}
      </PageTitle>
      <ErrorNote error={problem ?? (none ? null : prd.error?.message)} />
      {none && <p className="text-sm text-muted-foreground">No PRD yet. Accept at least one feature and accept its spec on the Spec tab, then generate.</p>}

      {r && (
        <>
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <b>Version {r.version}</b>
            {r.accepted ? <Pill tone="accepted">accepted by {r.accepted_by}, {when(r.accepted_at!)}</Pill> : <Pill tone="draft">not accepted</Pill>}
            <span className="text-muted-foreground">Written from {r.feature_ids.join(", ")}</span>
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
                <ul className="space-y-1 text-sm" aria-label="Code checks">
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
                <CardTitle>
                  Citation checker
                  {latest && ` ${latest.sentences_checked - latest.sentences_unsupported} of ${latest.sentences_checked} sentences supported`}
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm">
                {latest && latest.supported_by_round.length > 1 && <p className="text-muted-foreground">Supported by round: {latest.supported_by_round.join(", then ")}.</p>}
                {r.citations.findings.filter((f) => !f.supported).length === 0 && <p>No flagged sentences.</p>}
                {r.citations.findings
                  .filter((f) => !f.supported)
                  .map((f) => (
                    <div key={f.ref} className="rounded-md border border-destructive/40 p-2">
                      <p className="text-xs font-medium">{f.ref}</p>
                      <p>{f.text}</p>
                      <p className="text-xs text-muted-foreground">Checker: {f.reason}</p>
                      <Cites ids={f.evidence_ids} />
                    </div>
                  ))}
                {r.citations.unchecked.length > 0 && <p className="text-xs text-muted-foreground">Not read by the checker: {r.citations.unchecked.join(", ")}</p>}
              </CardContent>
            </Card>
          </div>

          <article aria-label="Rendered PRD" className="rounded-lg border p-6">
            <Markdown source={r.markdown} citeIds={r.prd.evidence_appendix.map((e) => e.id)} />
          </article>
        </>
      )}
    </section>
  );
}
