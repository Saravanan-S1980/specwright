"use client";

import { useCallback, useMemo, useSyncExternalStore } from "react";

// The problems a person ticked, kept in this browser so the Features screen can read them.
// It is a choice, not a fact, so the API doesn't store it.
const key = (project: string) => `specwright:selected:${project}`;
const CHANGED = "specwright:selection";

function subscribe(onChange: () => void) {
  window.addEventListener(CHANGED, onChange);
  window.addEventListener("storage", onChange);
  return () => {
    window.removeEventListener(CHANGED, onChange);
    window.removeEventListener("storage", onChange);
  };
}

export function useSelection(project: string): [string[], (ids: string[]) => void] {
  // The snapshot is the stored text, so React sees the same value until it really changes.
  const raw = useSyncExternalStore(subscribe, () => localStorage.getItem(key(project)) ?? "[]", () => "[]");
  const ids = useMemo<string[]>(() => JSON.parse(raw), [raw]);
  const set = useCallback(
    (next: string[]) => {
      localStorage.setItem(key(project), JSON.stringify(next));
      window.dispatchEvent(new Event(CHANGED));
    },
    [project],
  );
  return [ids, set];
}
