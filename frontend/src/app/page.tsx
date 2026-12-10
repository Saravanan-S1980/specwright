"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ErrorNote, when } from "@/components/ui-bits";
import { api, errorText } from "@/lib/api";
import type { ProjectInfo } from "@/lib/types";
import { useApi } from "@/lib/use-api";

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
      <header>
        <h1 className="text-title font-bold">Specwright</h1>
        <p className="text-sm text-muted-foreground">Messy inputs in, a traced PRD and design out.</p>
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
              <Link href={`/projects/${p.id}/inputs`} className="block rounded-xl border bg-surface p-4 hover:bg-accent">
                <div className="flex items-baseline justify-between gap-3">
                  <span className="font-bold">{p.name}</span>
                  <span className="text-xs text-muted-foreground">Updated {when(p.updated_at)}</span>
                </div>
                <div className="text-sm text-muted-foreground">
                  {p.files} {p.files === 1 ? "file" : "files"} <span className="font-mono text-xs">({p.id})</span>
                </div>
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
