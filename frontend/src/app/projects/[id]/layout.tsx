"use client";

import { useParams, usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { EvidenceDock, EvidenceProvider } from "@/components/evidence-panel";
import { StageRail } from "@/components/shell/stage-rail";
import { useDemo } from "@/lib/demo";
import type { ProjectInfo } from "@/lib/types";
import { StageContext } from "@/lib/stage-context";
import { useStages } from "@/lib/use-stages";
import { useApi } from "@/lib/use-api";

// Every project page: the stage rail on the left, the page in the middle, the evidence panel on the right (Problems, Features, Spec, PRD).
export default function ProjectLayout({ children }: { children: ReactNode }) {
  const { id } = useParams<{ id: string }>();
  const pathname = usePathname();
  const { data: projects } = useApi<ProjectInfo[]>("/projects");
  const project = projects?.find((p) => p.id === id);
  const note = useDemo()?.project_notes[id];
  const stages = useStages(id, pathname);
  const activeSlug = pathname.split("/").pop() ?? null;
  const active = stages?.stages.find((s) => s.slug === activeSlug);

  return (
    <EvidenceProvider projectId={id}>
      <div className="min-[900px]:flex">
        <StageRail projectId={id} name={project?.name ?? id} note={note} stages={stages} activeSlug={activeSlug} />
        <main className="min-w-0 flex-1 p-4 min-[900px]:p-8">
          <div className="mx-auto max-w-4xl">
            {/* A stage made from an older input says so at the top, in the rail's words, so a page never looks fine while the rail says it needs review. */}
            {active?.older && (
              <p role="status" data-testid="stale-note" className="mb-4 rounded-lg border border-decision-border bg-decision-card px-3 py-2 text-sm font-bold text-decision">
                {active.meta}
              </p>
            )}
            <StageContext.Provider value={stages}>{children}</StageContext.Provider>
          </div>
        </main>
        <EvidenceDock projectId={id} />
      </div>
    </EvidenceProvider>
  );
}
