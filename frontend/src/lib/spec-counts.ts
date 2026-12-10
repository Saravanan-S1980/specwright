import type { SpecLine } from "@/lib/types";

// The four counters at the top of the Spec screen. They only count lines the API already labels (weight and status).
// Which lines need a review, and which weight a line has, is decided by the API, never here.
export type Count = { done: number; total: number };
export type SpecCounts = { decisions: Count; questions: Count; checks: Count; defaults: Count };

export function specCounts(lines: SpecLine[]): SpecCounts {
  const count = (weight: string): Count => {
    const mine = lines.filter((l) => l.basis === "proposed" && l.weight === weight);
    // A line is done once someone reviewed it: confirmed, edited or rejected.
    return { done: mine.filter((l) => l.status !== "pending").length, total: mine.length };
  };
  return { decisions: count("decision"), questions: count("question"), checks: count("check"), defaults: count("default") };
}

// "12 items open" for the Accept button. The API's own `pending` totals are the source, so this just adds them up.
export function openItems(pending: Record<string, number>): number {
  return Object.values(pending).reduce((a, b) => a + b, 0);
}
