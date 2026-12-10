import { cn } from "@/lib/utils";

// The kind of a spec line, in the design's colours. A default is the only one drawn with a dashed border.
export type Kind = "decision" | "question" | "check" | "default" | "evidence" | "feature";

const LOOK: Record<Kind, { label: string; cls: string }> = {
  decision: { label: "Decision", cls: "bg-decision-bg text-decision" },
  question: { label: "Question", cls: "bg-question-bg text-question" },
  check: { label: "Check", cls: "bg-check-bg text-check" },
  default: { label: "Default", cls: "border border-dashed border-default text-default" },
  evidence: { label: "Evidence", cls: "bg-evidence-bg text-evidence" },
  feature: { label: "From the feature", cls: "border text-muted-foreground" },
};

export const kindLabel = (k: Kind) => LOOK[k].label;

export function KindTag({ kind, className }: { kind: Kind; className?: string }) {
  return <span className={cn("inline-flex h-6 items-center rounded-lg px-2 font-mono text-xs", LOOK[kind].cls, className)}>{LOOK[kind].label}</span>;
}
