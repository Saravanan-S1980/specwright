"use client";

import { useParams } from "next/navigation";
import { useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Cite } from "@/components/evidence-panel";
import { ErrorNote, PageTitle, Pill } from "@/components/ui-bits";
import { api, errorText } from "@/lib/api";
import { useDemo } from "@/lib/demo";
import type { Evidence, FileEntry } from "@/lib/types";
import { useApi } from "@/lib/use-api";

const TYPES = ["ticket", "interview", "transcript", "sop", "idea", "requirement"];

type Uploaded = { filename: string; message: string; ok: boolean };

export default function InputsPage() {
  const { id } = useParams<{ id: string }>();
  // While any file is still "indexing", ask again every two seconds so the badge turns to "ready" by itself.
  const files = useApi<FileEntry[]>(`/projects/${id}/files`, { pollMs: 2000, keepGoingWhile: (f) => f.some((x) => x.status === "indexing") });
  const evidence = useApi<Evidence[]>(`/projects/${id}/evidence`);
  const demo = useDemo();
  const picker = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [results, setResults] = useState<Uploaded[]>([]);
  const [problem, setProblem] = useState<string | null>(null);
  const [showPairs, setShowPairs] = useState<FileEntry | null>(null);

  async function upload(list: FileList | null) {
    if (!list?.length) return;
    setUploading(true);
    setProblem(null);
    const done: Uploaded[] = [];
    // One file at a time: each upload is classified, and the file numbers must come out in order.
    for (const file of Array.from(list)) {
      const form = new FormData();
      form.append("file", file);
      try {
        const r = await api<{ source_type: string; added: number; classified_by: string; reason: string | null }>(`/projects/${id}/documents`, { method: "POST", body: form });
        done.push({ filename: file.name, ok: true, message: `Added ${r.added} items as ${r.source_type} (${r.classified_by === "model" ? "detected" : "chosen by you"}).` });
      } catch (e) {
        done.push({ filename: file.name, ok: false, message: errorText(e) });
      }
    }
    setResults(done);
    setUploading(false);
    if (picker.current) picker.current.value = "";
    files.reload();
    evidence.reload();
  }

  async function retype(file: FileEntry, source_type: string) {
    setProblem(null);
    try {
      const r = await api<{ stale_problems: string[]; stale_features: string[] }>(`/projects/${id}/files/${file.file_index}`, { method: "PATCH", json: { source_type } });
      const stale = [...r.stale_problems, ...r.stale_features];
      if (stale.length) setProblem(`Re-read as ${source_type}. These now cite items that no longer exist: ${stale.join(", ")}.`);
    } catch (e) {
      setProblem(errorText(e));
    }
    files.reload();
    evidence.reload();
  }

  const byId = new Map((evidence.data ?? []).map((e) => [e.id, e]));

  return (
    <section className="space-y-4">
      <PageTitle title="Inputs" lead="Tickets, interviews, notes, SOPs, requirements, ideas. The type of each file is detected on upload. If it is wrong, change it here.">
        <input ref={picker} type="file" multiple hidden aria-label="Choose files" onChange={(e) => upload(e.target.files)} />
        {/* In the public demo there is nothing to pick a file for: say so instead of opening the file dialog. */}
        <Button onClick={() => (demo ? setProblem(demo.message) : picker.current?.click())} disabled={uploading}>
          {uploading ? "Uploading..." : "Upload files"}
        </Button>
      </PageTitle>

      <ErrorNote error={problem ?? files.error?.message} />
      {results.length > 0 && (
        <ul className="space-y-1 text-sm" aria-label="Upload results">
          {results.map((r) => (
            <li key={r.filename} className={r.ok ? "" : "text-destructive"}>
              <span className="font-medium">{r.filename}</span>: {r.message}
            </li>
          ))}
        </ul>
      )}

      {files.data?.length === 0 && <p className="text-sm text-muted-foreground">No files yet.</p>}
      {!!files.data?.length && (
        <div className="rounded-xl border bg-surface p-2">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>#</TableHead>
              <TableHead>File</TableHead>
              <TableHead>Detected type</TableHead>
              <TableHead>Items</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Duplicates</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {files.data.map((f) => (
              <TableRow key={f.file_index}>
                <TableCell className="font-mono text-xs text-muted-foreground">{f.file_index}</TableCell>
                <TableCell className="font-medium">{f.filename}</TableCell>
                <TableCell>
                  {/* A plain select: choosing a type tells the API to read the stored file again as that type. */}
                  <select aria-label={`Type of ${f.filename}`} value={f.source_type} onChange={(e) => retype(f, e.target.value)} className="h-9 rounded-lg border bg-surface px-2 text-sm">
                    {TYPES.map((t) => (
                      <option key={t}>{t}</option>
                    ))}
                  </select>
                </TableCell>
                <TableCell className="font-mono text-xs">{f.evidence}</TableCell>
                <TableCell>
                  <Pill tone={f.status}>{f.status}</Pill>
                  {f.error && <span className="ml-2 text-xs text-destructive">{f.error}</span>}
                </TableCell>
                <TableCell>
                  {f.duplicate_count > 0 ? (
                    <Button variant="outline" size="sm" onClick={() => setShowPairs(f)}>
                      {f.duplicate_count} near-{f.duplicate_count === 1 ? "duplicate" : "duplicates"}
                    </Button>
                  ) : (
                    <span className="text-sm text-muted-foreground">none</span>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
        </div>
      )}

      <Dialog open={showPairs !== null} onOpenChange={(o) => !o && setShowPairs(null)}>
        <DialogContent className="max-h-[85vh] overflow-y-auto sm:max-w-3xl">
          <DialogHeader>
            <DialogTitle>Near-duplicates in {showPairs?.filename}</DialogTitle>
            <DialogDescription>Each new item is shown beside the stored item it matches. They are flagged, not removed.</DialogDescription>
          </DialogHeader>
          <div className="space-y-3">
            {showPairs?.duplicates.map((d) => (
              <div key={d.id} className="rounded-xl border p-3">
                <p className="mb-2 font-mono text-xs text-muted-foreground">Similarity {d.similarity.toFixed(2)}</p>
                <div className="grid gap-3 text-sm sm:grid-cols-2">
                  <div>
                    <p className="mb-1 text-xs font-medium text-muted-foreground">
                      New: <Cite id={d.id} />
                    </p>
                    <p>{byId.get(d.id)?.text}</p>
                  </div>
                  <div>
                    <p className="mb-1 text-xs font-medium text-muted-foreground">
                      Already stored: <Cite id={d.duplicate_of} />
                    </p>
                    <p>{byId.get(d.duplicate_of)?.text}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </DialogContent>
      </Dialog>
    </section>
  );
}
