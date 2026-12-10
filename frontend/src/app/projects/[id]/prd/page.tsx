"use client";

import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { Cites, useEvidencePanel } from "@/components/evidence-panel";
import { citationOrder, Markdown } from "@/components/markdown";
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

  // Hand the margin (the evidence panel) the list of everything the PRD cites, numbered as the text numbers it.
  const { setIndex } = useEvidencePanel();
  const citeIds = useMemo(() => (r ? r.prd.evidence_appendix.map((e) => e.id) : []), [r]);
  const cited = useMemo(() => {
    if (!r) return [];
    const byId = new Map(r.prd.evidence_appendix.map((e) => [e.id, e]));
    return citationOrder(r.markdown, citeIds).map((id, n) => ({ n: n + 1, id, source: byId.get(id)?.source ?? "", text: byId.get(id)?.text ?? "" }));
  }, [r, citeIds]);
  useEffect(() => {
    setIndex(cited);
    return () => setIndex([]);
  }, [cited, setIndex]);

  const latest = r?.history.find((h) => h.version === r.version);
  const flagged = r?.citations.findings.filter((f) => !f.supported) ?? [];
  // A 404 here only means "no PRD yet".
  const none = prd.error?.status === 404;

  return (
    <section className="space-y-4">
      <PageTitle title="PRD" lead="Read as a document. Every number in the text is an item of evidence, listed in order in the margin.">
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
          </div>

          {/* Closed when all is well. Open when a check failed or a sentence was flagged, so a problem is never hidden. */}
          <details className="rounded-xl border bg-surface" open={flagged.length > 0 || !r.code_checks_passed}>
            <summary className="flex min-h-11 cursor-pointer items-center justify-between gap-2 px-4 text-sm font-medium">
              <span>
                Checks: {r.code_checks.filter((c) => c.passed).length} of {r.code_checks.length} code checks passed
                {latest && `, ${latest.sentences_checked - latest.sentences_unsupported} of ${latest.sentences_checked} sentences supported`}
              </span>
              {flagged.length > 0 && <Pill tone="failed">{flagged.length} flagged</Pill>}
            </summary>
            <div className="grid gap-4 border-t p-4 md:grid-cols-2">
              <section aria-label="Code checks">
                <h3 className="mb-2 text-lg font-bold">Code checks</h3>
                <ul className="space-y-1 text-sm" aria-label="Code checks list">
                  {r.code_checks.map((c) => (
                    <li key={c.name}>
                      <Pill tone={c.passed ? "ready" : "failed"}>{c.passed ? "pass" : "fail"}</Pill> <span className="ml-1">{c.name}</span>
                      {c.problems.map((p) => (
                        <p key={p} className="mt-1 text-sm text-check">
                          {p}
                        </p>
                      ))}
                    </li>
                  ))}
                </ul>
              </section>
              <section aria-label="Citation checker" className="space-y-2 text-sm">
                <h3 className="text-lg font-bold">Citation checker</h3>
                {latest && latest.supported_by_round.length > 1 && <p className="text-muted-foreground">Supported by round: {latest.supported_by_round.join(", then ")}.</p>}
                {flagged.length === 0 && <p>No flagged sentences.</p>}
                {flagged.map((f) => (
                  <div key={f.ref} className="rounded-xl border border-check-border bg-check-card p-3">
                    <p className="font-mono text-xs text-muted-foreground">{f.ref}</p>
                    <p>{f.text}</p>
                    <p className="text-muted-foreground">Checker: {f.reason}</p>
                    <Cites ids={f.evidence_ids} />
                  </div>
                ))}
                {r.citations.unchecked.length > 0 && <p className="text-muted-foreground">Not read by the checker: {r.citations.unchecked.join(", ")}</p>}
                <p className="text-muted-foreground">Checker cost ${r.cost_usd.toFixed(2)}</p>
              </section>
            </div>
          </details>

          {/* The document: a single reading column. The citations are numbers in the text, and their items are in the margin. */}
          <article aria-label="Rendered PRD" className="rounded-xl border bg-surface px-4 py-6 min-[900px]:px-8">
            <Markdown document source={r.markdown} citeIds={citeIds} />
          </article>
        </>
      )}
    </section>
  );
}
