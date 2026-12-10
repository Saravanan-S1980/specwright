"use client";

import { usePathname } from "next/navigation";
import { createContext, useCallback, useContext, useMemo, useState, useSyncExternalStore, type ReactNode } from "react";
import { KindTag, type Kind } from "@/components/kind-tag";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { useApi } from "@/lib/use-api";
import type { EvidenceDetail } from "@/lib/types";
import { cn } from "@/lib/utils";

// The evidence panel. Pick a line or a citation chip and the panel shows what stands behind it: the line, why it is
// there (its basis), and every cited item in full, an interview answer under the question that was asked before it.
//
// On Problems, Features, Spec and PRD it sits in the page, 360px wide, on the right. Everywhere else, and on a
// narrow screen, it opens as a drawer. Both show the same body.

// What the panel needs to know about one line. The screen that owns the line builds it.
export type PanelLine = {
  ref: string;
  tag: string; // small mono label, like "FT-4 · v2"
  kind: Kind;
  text: string;
  basis: "evidence" | "feature" | "proposed" | "demoted";
  note?: string; // replaces the basis sentence where the generic one would say something untrue on this screen
  reason: string | null; // proposed: the writer's reason. demoted: the checker's reason.
  evidenceIds: string[];
  featureRefs: string[];
};

type Selection = { path: string; line: PanelLine | null; evidenceId: string | null };
// A page that is a document (the PRD) can hand the panel the list of everything it cites, numbered in reading order.
// The panel shows that list, in its margin, until you pick something.
export type CitedItem = { n: number; id: string; source: string; text: string };
type Api = {
  selection: Selection | null;
  select: (line: PanelLine | null) => void;
  open: (evidenceId: string, line?: PanelLine | null) => void;
  index: CitedItem[];
  setIndex: (items: CitedItem[]) => void;
};

const Ctx = createContext<Api>({ selection: null, select: () => {}, open: () => {}, index: [], setIndex: () => {} });
export const useEvidencePanel = () => useContext(Ctx);
// Kept for screens that only open an item by its ID.
export const useOpenEvidence = () => useContext(Ctx).open;

// A line's chips open the panel on that line. The line says so here, so a chip needs no props.
const LineCtx = createContext<PanelLine | null>(null);
export function LineProvider({ line, children }: { line: PanelLine; children: ReactNode }) {
  return <LineCtx.Provider value={line}>{children}</LineCtx.Provider>;
}

const DOCKED_ROUTE = /\/(problems|features|spec|prd)$/;
const WIDE = "(min-width: 1100px)";
function subscribeWide(onChange: () => void) {
  const m = window.matchMedia(WIDE);
  m.addEventListener("change", onChange);
  return () => m.removeEventListener("change", onChange);
}
const isWide = () => window.matchMedia(WIDE).matches;

export function EvidenceProvider({ projectId, children }: { projectId: string; children: ReactNode }) {
  const path = usePathname();
  const [raw, setRaw] = useState<Selection | null>(null);
  const [index, setIndex] = useState<CitedItem[]>([]);
  const wide = useSyncExternalStore(subscribeWide, isWide, () => false);
  // A pick belongs to the page it was made on. Going to another page shows nothing picked.
  const selection = raw && raw.path === path ? raw : null;
  const docked = DOCKED_ROUTE.test(path) && wide;

  const select = useCallback((line: PanelLine | null) => setRaw({ path, line, evidenceId: null }), [path]);
  const open = useCallback((evidenceId: string, line?: PanelLine | null) => setRaw((old) => ({ path, line: line ?? (old?.path === path ? old.line : null), evidenceId })), [path]);
  const value = useMemo(() => ({ selection, select, open, index, setIndex }), [selection, select, open, index]);

  const drawerOpen = !docked && selection !== null && (selection.line !== null || selection.evidenceId !== null);
  return (
    <Ctx.Provider value={value}>
      {children}
      <Sheet open={drawerOpen} onOpenChange={(o) => !o && setRaw(null)}>
        <SheetContent side="right" className="w-full overflow-y-auto sm:max-w-md">
          <SheetHeader>
            <SheetTitle>Evidence</SheetTitle>
            <SheetDescription>What stands behind the line or citation you picked.</SheetDescription>
          </SheetHeader>
          <div className="px-4 pb-6">
            <PanelBody projectId={projectId} selection={selection} />
          </div>
        </SheetContent>
      </Sheet>
    </Ctx.Provider>
  );
}

// The docked panel. The project layout puts it beside the page. It draws nothing where the panel is a drawer.
export function EvidenceDock({ projectId }: { projectId: string }) {
  const path = usePathname();
  const { selection } = useEvidencePanel();
  if (!DOCKED_ROUTE.test(path)) return null;
  return (
    <aside aria-label="Evidence" className="sticky top-0 hidden h-screen w-[360px] shrink-0 self-start overflow-y-auto border-l bg-surface p-4 min-[1100px]:block">
      <h2 className="mb-3 text-lg font-bold">Evidence</h2>
      <PanelBody projectId={projectId} selection={selection} />
    </aside>
  );
}

const SHORTCUTS: [string, string][] = [
  ["J", "next line"],
  ["K", "previous line"],
  ["C", "confirm"],
  ["E", "edit"],
  ["R", "reject"],
];

function PanelBody({ projectId, selection }: { projectId: string; selection: Selection | null }) {
  const path = usePathname();
  const { index, open, select } = useEvidencePanel();
  const line = selection?.line ?? null;
  const focus = selection?.evidenceId ?? null;
  // The picked chip first, then the rest of the line's items.
  const ids = [...new Set([...(focus ? [focus] : []), ...(line?.evidenceIds ?? [])])];
  return (
    <div className="space-y-4">
      {!line && !focus && index.length === 0 && <p className="text-sm text-muted-foreground">Pick a line or a citation chip to see what stands behind it.</p>}
      {!line && !focus && index.length > 0 && <CitedList items={index} onPick={open} />}
      {line && <LineCard line={line} />}
      {!line && focus && index.length > 0 && (
        <button type="button" onClick={() => select(null)} className="text-sm text-evidence underline">
          Back to the list of cited items
        </button>
      )}
      {ids.map((id) => (
        <CitedItem key={id} projectId={projectId} id={id} focused={id === focus} />
      ))}
      {path.endsWith("/spec") && (
        <section aria-label="Keyboard shortcuts" className="rounded-xl border p-3">
          <h3 className="mb-2 text-sm font-bold">Keyboard</h3>
          <dl className="grid grid-cols-[auto_1fr] items-center gap-x-3 gap-y-1 text-sm">
            {SHORTCUTS.map(([k, what]) => (
              <div key={k} className="contents">
                <dt>
                  <kbd className="inline-flex size-6 items-center justify-center rounded-lg border bg-muted font-mono text-xs">{k}</kbd>
                </dt>
                <dd className="text-muted-foreground">{what}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-2 text-xs text-muted-foreground">Shortcuts never fire while you type in a field.</p>
        </section>
      )}
    </div>
  );
}

// The margin of a document: every item it cites, in the order the reader meets them. The number matches the one in the text.
function CitedList({ items, onPick }: { items: CitedItem[]; onPick: (id: string) => void }) {
  return (
    <section aria-label="Cited items" className="space-y-2">
      <p className="text-sm text-muted-foreground">
        {items.length} items are cited, in reading order. Pick a number in the text, or an item here, to read it in full.
      </p>
      <ol className="space-y-2">
        {items.map((c) => (
          <li key={c.id}>
            <button type="button" onClick={() => onPick(c.id)} className="block min-h-9 w-full rounded-xl border p-2 text-left hover:bg-accent">
              <span className="flex items-center gap-2">
                <span className="inline-flex min-w-6 items-center justify-center rounded-md bg-evidence-bg px-1 font-mono text-xs text-evidence">{c.n}</span>
                <span className="font-mono text-xs text-muted-foreground">{c.id}</span>
              </span>
              <span className="mt-1 line-clamp-2 block text-sm">{c.text}</span>
            </button>
          </li>
        ))}
      </ol>
    </section>
  );
}

const BASIS: Record<PanelLine["basis"], string> = {
  evidence: "Evidence. The items below back this line, and the citation checker read it clause by clause.",
  feature: "Restates the accepted feature. You approved it there, so it needs no review here.",
  proposed: "Proposed. The writer made this choice, and no evidence says it.",
  demoted: "Demoted by the checker. It cited evidence, and the checker could not support it.",
};

function LineCard({ line }: { line: PanelLine }) {
  return (
    <section aria-label="Selected line" className="rounded-xl border p-3">
      <p className="mb-2 flex flex-wrap items-center gap-2">
        <span className="font-mono text-xs text-muted-foreground">{line.tag}</span>
        <KindTag kind={line.kind} />
      </p>
      <p className="text-base">{line.text}</p>
      <p className="mt-2 text-sm font-medium">{line.note ?? BASIS[line.basis]}</p>
      {line.reason && (
        <p className="mt-1 text-sm text-muted-foreground">
          {line.basis === "demoted" ? "Checker" : "Reason"}: {line.reason}
        </p>
      )}
      {line.featureRefs.length > 0 && <p className="mt-1 text-sm text-muted-foreground">From the feature: {line.featureRefs.join(", ")}</p>}
    </section>
  );
}

function CitedItem({ projectId, id, focused }: { projectId: string; id: string; focused: boolean }) {
  const { data, error } = useApi<EvidenceDetail>(`/projects/${projectId}/evidence/${encodeURIComponent(id)}`);
  return (
    <section aria-label={`Evidence ${id}`} className={cn("space-y-2 rounded-xl border p-3", focused && "border-evidence")}>
      <p>
        <span className="font-mono text-xs text-evidence">{id}</span>
        <span className="block text-xs text-muted-foreground">{data ? data.where : error ? "Not found" : "Loading"}</span>
      </p>
      <EvidenceCard data={data} error={error?.message} />
    </section>
  );
}

// The evidence item itself: the question before it (for an answer), the text, and where it came from.
// The panel shows one of these for each cited item. The Prototype tab's trace panel shows several, one under each story.
export function EvidenceCard({ data, error, onOpen }: { data: EvidenceDetail | null; error?: string; onOpen?: (id: string) => void }) {
  return (
    <>
      {error && <p className="text-sm text-destructive">{error}</p>}
      {data?.question && (
        <div className="rounded-lg border bg-muted p-3">
          <p className="mb-1 text-xs font-medium text-muted-foreground">
            Question asked just before this answer (<span className="font-mono">{data.question.id}</span>
            {data.question.metadata.speaker ? `, ${data.question.metadata.speaker}` : ""})
          </p>
          <p className="text-sm">{data.question.text}</p>
        </div>
      )}
      {data && (
        <div className="rounded-lg border p-3">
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
        <button className="text-sm text-evidence underline" onClick={() => onOpen(data.question!.id)}>
          Open the question as its own item
        </button>
      )}
    </>
  );
}

// A citation: a small chip that opens the panel. Inside a line it opens the panel on that line too.
export function Cite({ id }: { id: string }) {
  const { open } = useEvidencePanel();
  const line = useContext(LineCtx);
  return (
    <button
      type="button"
      onClick={(e) => {
        e.stopPropagation(); // the chip picks the item. The line around it must not pick itself over it.
        open(id, line);
      }}
      className="mx-0.5 inline-flex min-h-6 items-center rounded-lg bg-evidence-bg px-2 py-0.5 font-mono text-xs text-evidence hover:underline"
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
