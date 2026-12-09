"use client";

import Link from "next/link";
import { useParams, usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { EvidenceProvider } from "@/components/evidence-panel";
import { useDemo } from "@/lib/demo";
import type { ProjectInfo } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

const TABS = [
  ["inputs", "Inputs"],
  ["problems", "Problems"],
  ["features", "Features"],
  ["spec", "Spec"],
  ["prd", "PRD"],
  ["design", "Design"],
  ["prototype", "Prototype"],
] as const;

export default function ProjectLayout({ children }: { children: ReactNode }) {
  const { id } = useParams<{ id: string }>();
  const pathname = usePathname();
  const { data: projects } = useApi<ProjectInfo[]>("/projects");
  const project = projects?.find((p) => p.id === id);
  const note = useDemo()?.project_notes[id];

  return (
    <EvidenceProvider projectId={id}>
      <div className="mx-auto max-w-5xl p-6">
        <header className="mb-4">
          <Link href="/" className="text-sm text-muted-foreground hover:underline">
            All projects
          </Link>
          <h1 className="text-2xl font-semibold">{project?.name ?? id}</h1>
          {note && <p className="mt-1 text-sm text-muted-foreground">{note}</p>}
        </header>
        <nav aria-label="Project steps" className="mb-6 flex gap-1 border-b">
          {TABS.map(([slug, label]) => {
            const active = pathname.endsWith(`/${slug}`);
            return (
              <Link
                key={slug}
                href={`/projects/${id}/${slug}`}
                aria-current={active ? "page" : undefined}
                className={cn("-mb-px border-b-2 px-3 py-2 text-sm", active ? "border-foreground font-medium" : "border-transparent text-muted-foreground hover:text-foreground")}
              >
                {label}
              </Link>
            );
          })}
        </nav>
        {children}
      </div>
    </EvidenceProvider>
  );
}
