"use client";

import type { ReactNode } from "react";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { useDemo } from "@/lib/demo";

// Small display helpers used on several screens. They only choose a colour. They never decide anything.
const TONE: Record<string, "default" | "secondary" | "destructive" | "outline"> = {
  critical: "destructive", high: "destructive", medium: "secondary", low: "outline",
  accepted: "default", rejected: "destructive", draft: "outline",
  confirmed: "default", edited: "secondary", pending: "outline",
  ready: "default", failed: "destructive", indexing: "secondary", needs_review: "secondary",
};

export function Pill({ children, tone }: { children: ReactNode; tone?: string }) {
  return <Badge variant={TONE[tone ?? String(children)] ?? "outline"}>{children}</Badge>;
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

export function PageTitle({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
      <h2 className="text-xl font-semibold">{title}</h2>
      <div className="flex flex-wrap items-center gap-2">{children}</div>
    </div>
  );
}

// "1 file", "2 files". Only for words that add an s.
export function plural(n: number, word: string): string {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

export function when(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}
