"use client";

import { useCallback, useRef, useState } from "react";
import { api, errorText } from "@/lib/api";
import type { Selection } from "@/lib/types";
import { useApi } from "@/lib/use-api";

// The problems ticked for features. The API keeps them (and records the choice in the decisions log),
// so they survive a reload and every screen reads the same list.
export function useSelection(project: string) {
  const saved = useApi<Selection>(`/projects/${project}/selection`);
  // While a save is in flight, show what the person just ticked, not the older saved list.
  const [pending, setPending] = useState<string[] | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const queue = useRef<Promise<void>>(Promise.resolve());
  const latest = useRef(0);
  const reload = saved.reload;

  const set = useCallback(
    (ids: string[]) => {
      setPending(ids);
      const mine = ++latest.current;
      // One save at a time, in click order, so a fast second click can't be saved before the first.
      queue.current = queue.current.then(async () => {
        try {
          await api(`/projects/${project}/selection`, { method: "PUT", json: { problem_ids: ids, changed_by: "web" } });
          setProblem(null);
        } catch (e) {
          setProblem(errorText(e));
        }
        if (mine === latest.current) {
          await reload();
          setPending(null);
        }
      });
    },
    [project, reload],
  );

  return { ids: pending ?? saved.data?.problem_ids ?? [], set, reload, problem };
}
