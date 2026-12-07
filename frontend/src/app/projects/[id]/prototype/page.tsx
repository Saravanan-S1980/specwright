"use client";

import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ErrorNote, PageTitle, Pill, when } from "@/components/ui-bits";
import { TracePanel, type Tags } from "@/components/trace-panel";
import { api, errorText } from "@/lib/api";
import type { DesignRecord, PrototypeRecord } from "@/lib/types";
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
      <PageTitle title="Prototype">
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
            <Pill tone={p.status === "built" ? "ready" : p.status === "failed" ? "failed" : "indexing"}>{p.status}</Pill>
            <span>Built from design version {p.design_version}</span>
            {p.finished_at && <span className="text-muted-foreground">{when(p.finished_at)}</span>}
          </div>
          {p.error && <ErrorNote error={p.error} />}
          {p.report && (
            <Card>
              <CardHeader>
                <CardTitle>
                  Code checks {p.report.checks.filter((c) => c.passed).length} of {p.report.checks.length} passed
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <p aria-label="Build numbers" className="text-muted-foreground">
                  {p.report.turns} turns, ${p.report.cost_usd.toFixed(2)}, {(p.report.duration_s / 60).toFixed(1)} minutes
                </p>
                <ul className="space-y-1" aria-label="Prototype code checks">
                  {p.report.checks.map((c) => (
                    <li key={c.name}>
                      <Pill tone={c.passed ? "ready" : "failed"}>{c.passed ? "pass" : "fail"}</Pill> <span className="ml-1">{c.name}</span>
                      {c.problems.slice(0, 3).map((x) => (
                        <p key={x} className="ml-12 text-xs text-muted-foreground">
                          {x}
                        </p>
                      ))}
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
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
            className="h-[640px] w-full rounded-lg border bg-white"
          />
        </div>
      )}
      <TracePanel projectId={id} tags={tags} onClose={() => setTags(null)} />
    </section>
  );
}
