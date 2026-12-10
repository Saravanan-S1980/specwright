"use client";

import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { ErrorNote, PageTitle, Panel, Pill, when } from "@/components/ui-bits";
import { TracePanel, type Tags } from "@/components/trace-panel";
import { api, errorText } from "@/lib/api";
import { useStage } from "@/lib/stage-context";
import type { BuildRound, DesignRecord, PrototypeRecord, VisionReport } from "@/lib/types";
import { useApi } from "@/lib/use-api";

// Why the Build button is off, in words. The API makes the same call (409), so this only saves a click.
function buildBlocker(design: DesignRecord | null, none: boolean): string | null {
  if (none) return "There is no design yet. Write one on the Design tab, then accept it.";
  if (!design) return null;
  const accepted = design.history.filter((h) => h.accepted).map((h) => h.version);
  if (accepted.length === 0) return `No design version is accepted. Accept version ${design.version} on the Design tab: the prototype is built from a design you signed off.`;
  return null;
}

// The tags a click inside the prototype reports. Anything that isn't exactly this shape is ignored.
function readTags(data: unknown): Tags | null {
  if (typeof data !== "object" || data === null) return null;
  const d = data as Record<string, unknown>;
  const strings = (v: unknown) => Array.isArray(v) && v.every((x) => typeof x === "string");
  if (d.from !== "specwright-prototype" || typeof d.screen !== "string" || typeof d.step !== "string" || typeof d.label !== "string") return null;
  if (!strings(d.stories) || !strings(d.criteria)) return null;
  return { screen: d.screen, step: d.step, stories: d.stories as string[], criteria: d.criteria as string[], label: d.label };
}

// One line per run of the agent: what the checks said after it, what it cost, and whether a repair was kept or undone.
function RoundsTable({ rounds }: { rounds: BuildRound[] }) {
  return (
    <div className="overflow-x-auto"><table className="w-full min-w-[640px] text-left text-sm" aria-label="Build rounds">
      <thead className="text-muted-foreground">
        <tr>
          <th className="py-1 pr-3">Round</th>
          <th className="pr-3">Failures</th>
          <th className="pr-3">Code checks</th>
          <th className="pr-3">Dead links</th>
          <th className="pr-3">Flows completed</th>
          <th className="pr-3">Turns</th>
          <th className="pr-3">Cost</th>
          <th>Outcome</th>
        </tr>
      </thead>
      <tbody>
        {rounds.map((r) => (
          <tr key={r.round} className="border-t align-top" data-testid={`round-${r.round}`}>
            <td className="py-1 pr-3">{r.round === 0 ? "First build" : `Repair ${r.round}`}</td>
            <td className="pr-3">{r.before ? `${r.before.failures} to ${r.after.failures}` : r.after.failures}</td>
            <td className="pr-3">
              {r.after.checks_passed} of {r.after.checks_total}
            </td>
            <td className="pr-3">{r.after.click_through_ran ? r.after.dead_links : "not run"}</td>
            <td className="pr-3">{r.after.click_through_ran ? `${r.after.flows_completed} of ${r.after.flows_total}` : "not run"}</td>
            <td className="pr-3">{r.turns}</td>
            <td className="pr-3">${r.cost_usd.toFixed(2)}</td>
            <td>
              {r.round === 0 ? (
                <span className="text-muted-foreground">{r.stop_reason || r.error}</span>
              ) : (
                <>
                  <Pill tone={r.kept ? "ready" : "failed"}>{r.kept ? "kept" : "undone"}</Pill>
                  <span className="ml-2 text-muted-foreground">{r.reason}</span>
                </>
              )}
            </td>
          </tr>
        ))}
      </tbody>
    </table></div>
  );
}

// The vision check's flags. They are advice from a model that looked at pictures, so they sit apart from the gate and say so.
function VisionCard({ vision }: { vision: VisionReport }) {
  const shown = vision.flags.slice(0, 30);
  return (
    <Panel title={`Vision check: ${vision.flags.length} flag${vision.flags.length === 1 ? "" : "s"}`} className="space-y-2 text-sm">
        <p className="text-sm text-muted-foreground" aria-label="Vision check note">
          Advice only. A model looked at a picture of each screen in each state and could not see these items. It is not part of the status above. You decide which flags are right.
          {vision.summary.items_checked ? ` ${vision.summary.items_checked} items checked, ${vision.summary.flags_unexplained ?? 0} flags the screen's state does not explain.` : ""}
        </p>
        <ul className="space-y-1" aria-label="Vision flags">
          {shown.map((f, i) => (
            <li key={`${f.screen}-${f.state}-${f.name}-${i}`} data-testid="vision-flag">
              <Pill tone={f.explained_by_state ? "indexing" : "failed"}>{f.explained_by_state ? "explained by state" : "unexplained"}</Pill>
              <span className="ml-2 font-mono text-xs">
                {f.screen} {f.state}
              </span>
              <span className="ml-2">
                {f.kind} {f.name}
              </span>
              <p className="text-sm text-muted-foreground sm:ml-12">{f.reason}</p>
            </li>
          ))}
        </ul>
        {vision.flags.length > shown.length && <p className="text-sm text-muted-foreground">and {vision.flags.length - shown.length} more</p>}
    </Panel>
  );
}

export default function PrototypePage() {
  const { id } = useParams<{ id: string }>();
  const design = useApi<DesignRecord>(`/projects/${id}/design`);
  // A build takes minutes, so ask again every few seconds while it is running.
  const proto = useApi<PrototypeRecord>(`/projects/${id}/prototype`, { pollMs: 3000, keepGoingWhile: (p) => p.status === "running" });
  const [starting, setStarting] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [tags, setTags] = useState<Tags | null>(null);
  const frame = useRef<HTMLIFrameElement>(null);

  // The prototype runs in a sandboxed iframe (no same-origin access), so the only thing it can do is send us a message.
  // Only messages from THAT iframe's window count: any other window could post the same words.
  useEffect(() => {
    function onMessage(event: MessageEvent) {
      if (event.source !== frame.current?.contentWindow) return;
      const next = readTags(event.data);
      if (next) setTags(next);
    }
    window.addEventListener("message", onMessage);
    return () => window.removeEventListener("message", onMessage);
  }, []);

  const none = design.error?.status === 404;
  const blocker = buildBlocker(design.data, none);
  const p = proto.data;
  const noBuild = proto.error?.status === 404;
  const running = p?.status === "running";
  // Built from an older design: the rail says so, so this page says the same and not "ready".
  const stage = useStage("prototype");
  // Only a build that claims "ready" can be overridden. A build that is running, failed or needs review keeps its own status, even if the
  // rail (which loads on its own schedule) has not caught up with it yet.
  const older = p?.status === "ready" && stage?.older ? stage.meta : null;

  async function build() {
    setStarting(true);
    setProblem(null);
    try {
      await api(`/projects/${id}/prototype`, { method: "POST" });
      await proto.reload();
    } catch (e) {
      setProblem(errorText(e));
    }
    setStarting(false);
  }

  return (
    <section className="space-y-4">
      <PageTitle title="Prototype" lead="A clickable build of the accepted design. Click anything in it to see the story, criterion and evidence behind it.">
        <Button onClick={build} disabled={blocker !== null || starting || running} aria-describedby={blocker ? "build-blocker" : undefined}>
          {starting || running ? "Building, this takes a few minutes..." : p ? "Build again" : "Build prototype"}
        </Button>
      </PageTitle>
      {blocker && (
        <p id="build-blocker" className="text-sm text-muted-foreground">
          {blocker}
        </p>
      )}
      <ErrorNote error={problem ?? (noBuild ? null : proto.error?.message)} />
      {noBuild && !blocker && <p className="text-sm text-muted-foreground">No prototype yet. Build one from the latest accepted design.</p>}

      {p && (
        <>
          <div className="flex flex-wrap items-center gap-3 text-sm">
            {older ? <Pill tone="needs_review">{older}</Pill> : <Pill tone={p.status === "running" ? "indexing" : p.status}>{p.status === "needs_review" ? "needs review" : p.status}</Pill>}
            <span>Built from design version {p.design_version}</span>
            {p.finished_at && <span className="text-muted-foreground">{when(p.finished_at)}</span>}
          </div>
          {p.error && <ErrorNote error={p.error} />}
          {p.report && (
            <Panel title={`Code checks ${p.report.checks.filter((c) => c.passed).length} of ${p.report.checks.length} passed`} className="space-y-3 text-sm">
                <p aria-label="Build numbers" className="text-muted-foreground">
                  {p.report.turns} turns, ${p.report.cost_usd.toFixed(2)}, {(p.report.duration_s / 60).toFixed(1)} minutes
                </p>
                <ul className="space-y-1" aria-label="Prototype code checks">
                  {p.report.checks.map((c) => (
                    <li key={c.name}>
                      <Pill tone={c.passed ? "ready" : "failed"}>{c.passed ? "pass" : "fail"}</Pill> <span className="ml-1">{c.name}</span>
                      {c.problems.slice(0, 3).map((x) => (
                        <p key={x} className="text-sm text-muted-foreground sm:ml-12">
                          {x}
                        </p>
                      ))}
                    </li>
                  ))}
                </ul>
                {p.report.click_through && (
                  <p aria-label="Click-through" className={p.report.click_through.dead_links ? "font-medium" : "text-muted-foreground"}>
                    {p.report.click_through.ran
                      ? `Click-through: ${p.report.click_through.flows_completed} of ${p.report.click_through.flows_total} flows completed, ${p.report.click_through.dead_links} dead links, ${p.report.click_through.missing_steps} missing steps`
                      : `Click-through did not run: ${p.report.click_through.error ?? "no reason given"}`}
                  </p>
                )}
            </Panel>
          )}
          {p.report?.rounds && p.report.rounds.length > 0 && (
            <Panel title={p.report.rounds.length > 1 ? `Repair loop: ${p.report.rounds.length - 1} round${p.report.rounds.length > 2 ? "s" : ""}` : "Repair loop: no repair was needed"} className="space-y-2 text-sm">
              <RoundsTable rounds={p.report.rounds} />
              {p.report.repair_skipped && <p className="text-sm text-muted-foreground">No further repair: {p.report.repair_skipped}</p>}
            </Panel>
          )}
          {p.vision && <VisionCard vision={p.vision} />}
          {p.status === "needs_review" && p.report?.failures && p.report.failures.length > 0 && (
            <Panel title={`Still wrong (${p.report.failures.length})`}>
                <ul className="space-y-1 text-sm" aria-label="Remaining failures">
                  {p.report.failures.slice(0, 20).map((f) => (
                    <li key={f.key}>
                      <Pill tone="failed">{f.kind.replace(/_/g, " ")}</Pill> <span className="ml-1 font-mono text-xs">{f.id}</span>
                      {f.detail && <p className="text-sm text-muted-foreground sm:ml-12">{f.detail}</p>}
                    </li>
                  ))}
                </ul>
                {p.report.failures.length > 20 && <p className="mt-2 text-sm text-muted-foreground">and {p.report.failures.length - 20} more</p>}
            </Panel>
          )}
        </>
      )}

      {p?.url && (
        <div className="space-y-2">
          <p className="text-sm text-muted-foreground">Click any button, field or message in the prototype to see the story, the criterion and the evidence behind it.</p>
          {/* sandbox="allow-scripts" and nothing else: the page can run, but it is a stranger to this app (no cookies, no storage, no
              reading this page). It can only post a message, and the page above checks who sent it. */}
          <iframe
            ref={frame}
            title="Prototype"
            src={`/api${p.url}`}
            sandbox="allow-scripts"
            className="h-[640px] w-full rounded-xl border bg-white"
          />
        </div>
      )}
      <TracePanel projectId={id} tags={tags} onClose={() => setTags(null)} />
    </section>
  );
}
