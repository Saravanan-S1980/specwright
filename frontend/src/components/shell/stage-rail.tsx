"use client";

import { Check, Lock } from "lucide-react";
import Link from "next/link";
import { useId } from "react";
import { ThemeToggle } from "@/lib/theme";
import type { StageInfo, Stages } from "@/lib/stages";
import { cn } from "@/lib/utils";

// The left rail on every project page (a top bar below 900px). The seven stages in order, each with its status,
// and at the bottom one line about what opens the next closed stage. The statuses come from lib/stages.ts.

const WORD: Record<StageInfo["state"], string> = { done: "Done", current: "Next up", review: "Needs review", locked: "Locked" };

export function StageRail({ projectId, name, note, stages, activeSlug }: { projectId: string; name: string; note?: string; stages: Stages | null; activeSlug: string | null }) {
  return (
    <header className="shrink-0 border-b bg-surface min-[900px]:sticky min-[900px]:top-0 min-[900px]:h-screen min-[900px]:w-[248px] min-[900px]:self-start min-[900px]:border-r min-[900px]:border-b-0">
      <div className="flex flex-col gap-3 p-4 min-[900px]:h-full min-[900px]:gap-5 min-[900px]:p-5">
        <div className="flex items-center justify-between gap-3 min-[900px]:block">
          <Link href="/" className="inline-flex items-center gap-2 font-bold">
            <span aria-hidden className="inline-flex size-7 items-center justify-center rounded-lg bg-primary text-sm text-primary-foreground">
              S
            </span>
            Specwright
          </Link>
          <div className="min-w-0 text-right min-[900px]:mt-5 min-[900px]:text-left">
            <p className="truncate font-bold">{name}</p>
            <p className="text-sm text-muted-foreground">{stages ? `${stages.evidence} evidence items` : "Loading"}</p>
            {note && <p className="mt-1 hidden text-sm text-muted-foreground min-[900px]:block">{note}</p>}
          </div>
        </div>

        <nav aria-label="Project steps" className="-mx-1 min-[900px]:mx-0">
          <ol className="flex gap-1 overflow-x-auto px-1 min-[900px]:flex-col min-[900px]:overflow-visible min-[900px]:px-0">
            {(stages?.stages ?? []).map((s) => (
              <li key={s.slug} className="shrink-0">
                <StageLink projectId={projectId} stage={s} active={s.slug === activeSlug} />
              </li>
            ))}
          </ol>
        </nav>

        <div className="mt-auto hidden space-y-3 min-[900px]:block">
          {stages && <p className="text-sm text-muted-foreground">{stages.unlock}</p>}
          <ThemeToggle />
        </div>
        <div className="min-[900px]:hidden">
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}

function StageLink({ projectId, stage: s, active }: { projectId: string; stage: StageInfo; active: boolean }) {
  const metaId = useId();
  return (
    <Link
      href={`/projects/${projectId}/${s.slug}`}
      aria-label={s.label}
      aria-describedby={metaId}
      aria-current={active ? "page" : undefined}
      data-state={s.state}
      className={cn(
        "flex min-h-11 items-center gap-3 rounded-lg px-3 py-2 hover:bg-accent",
        active && "bg-accent font-bold",
        s.state === "locked" && !active && "text-muted-foreground",
      )}
    >
      <Marker stage={s} />
      <span className="min-w-0">
        <span className="block text-base leading-tight">{s.label}</span>
        <span id={metaId} className="hidden text-sm font-normal text-muted-foreground min-[900px]:block">
          <span className="sr-only">{WORD[s.state]}. </span>
          {s.state === "locked" ? (s.reason ?? s.meta) : s.meta}
        </span>
      </span>
    </Link>
  );
}

function Marker({ stage: s }: { stage: StageInfo }) {
  const base = "inline-flex size-6 shrink-0 items-center justify-center rounded-full text-xs font-bold";
  if (s.state === "done")
    return (
      <span aria-hidden className={cn(base, "bg-evidence-bg text-evidence")}>
        <Check className="size-3.5" />
      </span>
    );
  if (s.state === "review")
    return (
      <span aria-hidden className={cn(base, "bg-decision-bg font-mono text-decision")}>
        {s.count}
      </span>
    );
  if (s.state === "locked")
    return (
      <span aria-hidden className={cn(base, "border border-dashed border-default text-default")}>
        <Lock className="size-3" />
      </span>
    );
  return <span aria-hidden className={cn(base, "border-2 border-evidence")} />;
}
