"use client";

import { createContext, useContext, type ReactNode } from "react";
import { useApi } from "@/lib/use-api";

// The public demo (Session 30, ADR 0044) is the same web app talking to a read-only API. The API says so at /demo, and
// says what to tell a visitor. A normal API has no such route (404), so `useDemo()` is null and nothing below shows.
export type Demo = { message: string; readme: string; project_notes: Record<string, string> };

const DemoContext = createContext<Demo | null>(null);

export function DemoProvider({ children }: { children: ReactNode }) {
  const { data } = useApi<Demo & { demo: boolean }>("/demo");
  return <DemoContext.Provider value={data?.demo ? data : null}>{children}</DemoContext.Provider>;
}

export function useDemo(): Demo | null {
  return useContext(DemoContext);
}

// One line above every page of the demo.
export function DemoBanner() {
  const demo = useDemo();
  if (!demo) return null;
  return (
    <div role="note" aria-label="Public demo" className="border-b bg-muted px-4 py-2 text-center text-sm">
      Public demo: saved runs, read only. {demo.message}.{" "}
      <a href={demo.readme} className="font-medium underline" target="_blank" rel="noreferrer">
        How to run it
      </a>
    </div>
  );
}
