"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError, CHANGED_EVENT } from "@/lib/api";
import { computeStages, type StageData, type Stages } from "@/lib/stages";
import type { DesignRecord, Feature, FileEntry, PrdRecord, PrototypeRecord, ProblemView, SpecSummary } from "@/lib/types";

// Loads what the stage rail needs, and loads it again when something changes: after any save the app makes
// (api.ts announces it), when the page changes, and every few seconds while a file is indexing or a prototype is building.
const POLL_MS = 3000;

// A 404 only means "not made yet", which is an answer. Any other failure is thrown, so the rail keeps what it last knew.
async function get<T>(path: string): Promise<T | null> {
  try {
    return await api<T>(path);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) return null;
    throw e;
  }
}

export function useStages(projectId: string, pathname: string): Stages | null {
  const [data, setData] = useState<StageData | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const alive = useRef(true);
  const again = useRef<() => void>(() => {}); // the poll calls this, so `load` doesn't have to name itself

  const load = useCallback(async () => {
    clearTimeout(timer.current);
    const p = `/projects/${projectId}`;
    try {
      const [files, problems, features, specs, prd, design, prototype] = await Promise.all([
        get<FileEntry[]>(`${p}/files`),
        get<ProblemView[]>(`${p}/problems`),
        get<Feature[]>(`${p}/features`),
        get<SpecSummary[]>(`${p}/specs`),
        get<PrdRecord>(`${p}/prd`),
        get<DesignRecord>(`${p}/design`),
        get<PrototypeRecord>(`${p}/prototype`),
      ]);
      if (!alive.current) return;
      setData({ files, problems, features, specs, prd, design, prototype });
      const busy = (files ?? []).some((f) => f.status === "indexing") || prototype?.status === "running";
      if (busy) timer.current = setTimeout(() => again.current(), POLL_MS);
    } catch {
      /* keep the last answer */
    }
  }, [projectId]);

  useEffect(() => {
    again.current = () => void load();
  });

  // Load on arrival and on every page change.
  useEffect(() => {
    alive.current = true;
    // Every setState inside `load` runs after an await, so nothing renders twice in a row.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
    return () => {
      alive.current = false;
      clearTimeout(timer.current);
    };
  }, [load, pathname]);

  // Load again soon after any save. Several saves in a row (accepting defaults, say) make one load.
  useEffect(() => {
    let wait: ReturnType<typeof setTimeout> | undefined;
    const soon = () => {
      clearTimeout(wait);
      wait = setTimeout(() => void load(), 200);
    };
    window.addEventListener(CHANGED_EVENT, soon);
    return () => {
      window.removeEventListener(CHANGED_EVENT, soon);
      clearTimeout(wait);
    };
  }, [load]);

  return data ? computeStages(data) : null;
}
