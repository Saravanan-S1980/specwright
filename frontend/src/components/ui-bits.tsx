"use client";

import type { ReactNode } from "react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { useDemo } from "@/lib/demo";
import { cn } from "@/lib/utils";

// Small display helpers used on several screens. They only choose a colour. They never decide anything.
// A pill is one of the design's tokens: evidence (good, accepted), decision (waiting, medium), check (failed, severe),
// question (in progress), or the dashed "default" look for anything neutral.
const TONE_CLASS = {
  evidence: "bg-evidence-bg text-evidence",
  decision: "bg-decision-bg text-decision",
  check: "bg-check-bg text-check",
  question: "bg-question-bg text-question",
  neutral: "border border-dashed border-default text-default",
} as const;
const TONE: Record<string, keyof typeof TONE_CLASS> = {
  critical: "check", high: "check", medium: "decision", low: "neutral",
  accepted: "evidence", rejected: "check", draft: "neutral", destructive: "check", outline: "neutral",
  confirmed: "evidence", edited: "decision", pending: "neutral",
  ready: "evidence", failed: "check", indexing: "question", needs_review: "decision",
};

export function Pill({ children, tone }: { children: ReactNode; tone?: string }) {
  const look = TONE_CLASS[TONE[tone ?? String(children)] ?? "neutral"];
  return <span className={cn("inline-flex h-6 w-fit shrink-0 items-center rounded-lg px-2 text-xs font-medium whitespace-nowrap", look)}>{children}</span>;
}

export function ErrorNote({ error }: { error: string | null | undefined }) {
  const demo = useDemo();
  if (!error) return null;
  // In the public demo the API refuses every write with its own message. Show it with the way to run the app yourself.
  const refused = demo !== null && error === demo.message;
  return (
    <Alert variant="destructive" role="alert">
      <AlertDescription>
        {error}
        {refused && (
          <>
            {" "}
            <a href={demo.readme} className="font-medium underline" target="_blank" rel="noreferrer">
              Open the README
            </a>
          </>
        )}
      </AlertDescription>
    </Alert>
  );
}

// Every page starts the same way: the 28px title, buttons on the right, and one line saying what the page is for.
export function PageTitle({ title, lead, children }: { title: string; lead?: string; children?: ReactNode }) {
  return (
    <header className="mb-4 space-y-1">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-title font-bold">{title}</h2>
        <div className="flex flex-wrap items-center gap-2">{children}</div>
      </div>
      {lead && <p className="text-sm text-muted-foreground">{lead}</p>}
    </header>
  );
}

// A section on a page: a surface card with a 17px title. The look every tab shares.
export function Panel({ title, aside, children, className, label }: { title?: ReactNode; aside?: ReactNode; children: ReactNode; className?: string; label?: string }) {
  return (
    <section aria-label={label} className={cn("rounded-xl border bg-surface p-4", className)}>
      {(title || aside) && (
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          {title && <h3 className="text-lg font-bold">{title}</h3>}
          {aside}
        </div>
      )}
      {children}
    </section>
  );
}

// "1 file", "2 files". Only for words that add an s.
export function plural(n: number, word: string): string {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

export function when(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}
