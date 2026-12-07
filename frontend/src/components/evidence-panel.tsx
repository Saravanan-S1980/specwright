"use client";

import { createContext, useContext, useState, type ReactNode } from "react";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { useApi } from "@/lib/use-api";
import type { EvidenceDetail } from "@/lib/types";

// Any citation on any screen can open the evidence item behind it in a side panel.
const Ctx = createContext<(id: string) => void>(() => {});
export const useOpenEvidence = () => useContext(Ctx);

export function EvidenceProvider({ projectId, children }: { projectId: string; children: ReactNode }) {
  const [openId, setOpenId] = useState<string | null>(null);
  return (
    <Ctx.Provider value={setOpenId}>
      {children}
      <Sheet open={openId !== null} onOpenChange={(o) => !o && setOpenId(null)}>
        <SheetContent side="right" className="w-full overflow-y-auto sm:max-w-lg">
          {openId && <Body projectId={projectId} id={openId} onOpen={setOpenId} />}
        </SheetContent>
      </Sheet>
    </Ctx.Provider>
  );
}

function Body({ projectId, id, onOpen }: { projectId: string; id: string; onOpen: (id: string) => void }) {
  const { data, error } = useApi<EvidenceDetail>(`/projects/${projectId}/evidence/${encodeURIComponent(id)}`);
  return (
    <>
      <SheetHeader>
        <SheetTitle>{id}</SheetTitle>
        <SheetDescription>{data ? data.where : error ? "Not found" : "Loading"}</SheetDescription>
      </SheetHeader>
      <div className="space-y-4 px-4 pb-6">
        <EvidenceCard data={data} error={error?.message} onOpen={onOpen} />
      </div>
    </>
  );
}

// The evidence item itself: the question before it (for an answer), the text, and where it came from.
// The side panel shows one of these. The Prototype tab's trace panel shows several, one under each story.
export function EvidenceCard({ data, error, onOpen }: { data: EvidenceDetail | null; error?: string; onOpen?: (id: string) => void }) {
  return (
    <>
      {error && <p className="text-sm text-destructive">{error}</p>}
      {data?.question && (
        <div className="rounded-md border bg-muted/50 p-3">
          <p className="mb-1 text-xs font-medium text-muted-foreground">
            Question asked just before this answer ({data.question.id}
            {data.question.metadata.speaker ? `, ${data.question.metadata.speaker}` : ""})
          </p>
          <p className="text-sm">{data.question.text}</p>
        </div>
      )}
      {data && (
        <div className="rounded-md border p-3">
          <p className="mb-1 text-xs font-medium text-muted-foreground">
            {data.evidence.source_type}
            {data.evidence.metadata.speaker ? `, ${data.evidence.metadata.speaker}` : ""}
          </p>
          {data.evidence.title && <p className="mb-1 text-sm font-medium">{data.evidence.title}</p>}
          <p className="whitespace-pre-wrap text-sm">{data.evidence.text}</p>
        </div>
      )}
      {data && Object.keys(data.evidence.metadata).length > 0 && (
        <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs text-muted-foreground">
          {Object.entries(data.evidence.metadata).map(([k, v]) => (
            <div key={k} className="contents">
              <dt className="font-medium">{k}</dt>
              <dd className="break-words">{v}</dd>
            </div>
          ))}
        </dl>
      )}
      {data?.question && onOpen && (
        <button className="text-sm underline" onClick={() => onOpen(data.question!.id)}>
          Open the question as its own item
        </button>
      )}
    </>
  );
}

// A citation: a small button that opens the panel.
export function Cite({ id }: { id: string }) {
  const open = useOpenEvidence();
  return (
    <button
      type="button"
      onClick={() => open(id)}
      className="mx-0.5 inline-flex rounded border bg-muted px-1.5 py-0.5 font-mono text-xs hover:bg-accent"
    >
      {id}
    </button>
  );
}

export function Cites({ ids }: { ids: string[] }) {
  return (
    <span className="inline-flex flex-wrap items-center">
      {ids.map((i) => (
        <Cite key={i} id={i} />
      ))}
    </span>
  );
}
