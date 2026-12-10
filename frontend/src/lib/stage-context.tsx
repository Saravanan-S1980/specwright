"use client";

import { createContext, useContext } from "react";
import type { StageInfo, StageSlug, Stages } from "@/lib/stages";

// The project layout works the stage statuses out once (use-stages.ts) and hands them to the page inside it,
// so a page can say the same thing as the rail without working the rule out a second time.
export const StageContext = createContext<Stages | null>(null);

export function useStage(slug: StageSlug): StageInfo | undefined {
  return useContext(StageContext)?.stages.find((s) => s.slug === slug);
}
