"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "@/lib/api";

// Load a GET route when the page opens, and again whenever `reload()` is called.
// Pass null to wait (for example until a project ID is known).
//
// `pollMs` + `keepGoingWhile`: after each load, ask again after `pollMs` while `keepGoingWhile(data)` is true
// (for example, while a file is still being indexed). `reload()` starts that loop again, so a page that has
// just uploaded something picks the new "indexing" file up.
export function useApi<T>(path: string | null, opts: { pollMs?: number; keepGoingWhile?: (data: T) => boolean } = {}) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(path !== null);
  const optsRef = useRef(opts);
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const alive = useRef(true);
  const again = useRef<() => void>(() => {}); // the next poll calls this, so `load` doesn't have to name itself

  const load = useCallback(async (): Promise<T | null> => {
    if (path === null) return null;
    clearTimeout(timer.current);
    let result: T | null = null;
    try {
      result = await api<T>(path);
      setData(result);
      setError(null);
    } catch (e) {
      setError(e as ApiError);
    } finally {
      setLoading(false);
    }
    const { pollMs, keepGoingWhile } = optsRef.current;
    if (alive.current && pollMs && result && keepGoingWhile?.(result)) timer.current = setTimeout(() => again.current(), pollMs);
    return result;
  }, [path]);

  useEffect(() => {
    optsRef.current = opts;
    again.current = () => void load();
  });

  useEffect(() => {
    alive.current = true;
    // Fetch on open. Every setState inside `load` runs after an await, so nothing renders twice in a row.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load();
    return () => {
      alive.current = false;
      clearTimeout(timer.current);
    };
  }, [load]);

  return { data, error, loading, reload: load };
}
