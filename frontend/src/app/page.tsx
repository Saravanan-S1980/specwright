"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { StageDots } from "@/components/shell/stage-dots";
import { ErrorNote, when } from "@/components/ui-bits";
import { api, errorText } from "@/lib/api";
import { nextAction } from "@/lib/stages";
import { ThemeToggle } from "@/lib/theme";
import type { ProjectInfo } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { useStages } from "@/lib/use-stages";

export default function ProjectsPage() {
  const router = useRouter();
  const { data: projects, error, loading } = useApi<ProjectInfo[]>("/projects");
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  async function create(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setProblem(null);
    try {
      const made = await api<ProjectInfo>("/projects", { method: "POST", json: { name } });
      router.push(`/projects/${made.id}/inputs`);
    } catch (err) {
      setProblem(errorText(err));
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto max-w-3xl space-y-6 p-6">
      <header className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-title font-bold">Specwright</h1>
          <p className="text-sm text-muted-foreground">Messy inputs in, a traced PRD and design out.</p>
        </div>
        <div className="w-40 shrink-0">
          <ThemeToggle />
        </div>
      </header>

      <Card>
        <CardHeader>
          <CardTitle>New project</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={create} className="flex gap-2">
            <Input aria-label="Project name" placeholder="Project name" value={name} onChange={(e) => setName(e.target.value)} maxLength={80} />
            <Button type="submit" disabled={busy || !name.trim()}>
              Create project
            </Button>
          </form>
          <div className="mt-2">
            <ErrorNote error={problem} />
          </div>
        </CardContent>
      </Card>

      <section aria-label="Projects" className="space-y-2">
        <h2 className="text-lg font-bold">Projects</h2>
        <ErrorNote error={error?.message} />
        {loading && <p className="text-sm text-muted-foreground">Loading</p>}
        {projects?.length === 0 && <p className="text-sm text-muted-foreground">No projects yet. Make one above.</p>}
        <ul className="space-y-2">
          {projects?.map((p) => (
            <li key={p.id}>
              <ProjectRow project={p} />
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}

// One project on the list. It asks for the same seven answers the stage rail does (useStages), so the dots and the
// next action can never disagree with the rail. That is seven requests per project, which is fine for a short list.
function ProjectRow({ project: p }: { project: ProjectInfo }) {
  const stages = useStages(p.id, "/");
  return (
    <Link href={`/projects/${p.id}/inputs`} className="block space-y-2 rounded-xl border bg-surface p-4 hover:bg-accent">
      <div className="flex items-baseline justify-between gap-3">
        <span className="font-bold">{p.name}</span>
        <span className="text-xs text-muted-foreground">Updated {when(p.updated_at)}</span>
      </div>
      <div className="text-sm text-muted-foreground">
        {p.files} {p.files === 1 ? "file" : "files"} <span className="font-mono text-xs">({p.id})</span>
      </div>
      {stages ? (
        <div className="flex items-center justify-between gap-3">
          <StageDots stages={stages} />
          <span className="text-sm font-bold">{nextAction(stages)}</span>
        </div>
      ) : (
        <p className="text-sm text-muted-foreground">Loading stages</p>
      )}
    </Link>
  );
}
