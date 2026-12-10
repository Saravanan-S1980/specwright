import type { Stages, StageState } from "@/lib/stages";
import { cn } from "@/lib/utils";

// Seven small dots, one per stage, for the project list. They use the same colours as the rail's markers (stage-rail.tsx):
// done is teal, needs review is amber, the stage to work on is a teal ring, locked is a dashed grey ring.
// Colour alone can't carry the meaning, so each dot has a text name for screen readers and a hover title.

const WORD: Record<StageState, string> = { done: "Done", current: "Next up", review: "Needs review", locked: "Locked" };

const LOOK: Record<StageState, string> = {
  done: "bg-evidence",
  review: "bg-decision",
  current: "border-2 border-evidence",
  locked: "border border-dashed border-default",
};

export function StageDots({ stages }: { stages: Stages }) {
  return (
    <ol aria-label="Stages" className="flex items-center gap-1.5">
      {stages.stages.map((s) => (
        <li key={s.slug} title={`${s.label}: ${WORD[s.state]}`} data-state={s.state} className={cn("inline-block size-3 rounded-full", LOOK[s.state])}>
          <span className="sr-only">
            {s.label}: {WORD[s.state]}
          </span>
        </li>
      ))}
    </ol>
  );
}
