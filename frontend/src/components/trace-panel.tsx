"use client";

import { EvidenceCard, useOpenEvidence } from "@/components/evidence-panel";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { useApi } from "@/lib/use-api";
import type { EvidenceDetail, Trace } from "@/lib/types";

// What an element of the prototype carries: the tags it was clicked with. They come from the page inside the iframe.
export type Tags = { screen: string; step: string; stories: string[]; criteria: string[]; label: string };

// The traceability chain: a button in the prototype, the story it serves, the criterion it satisfies, and the interview
// line (or ticket, or note) that justified it. The API looks all of it up. This panel only shows what comes back.
export function TracePanel({ projectId, tags, onClose }: { projectId: string; tags: Tags | null; onClose: () => void }) {
  const query = tags ? [...tags.stories.map((s) => `story=${encodeURIComponent(s)}`), ...tags.criteria.map((c) => `ac=${encodeURIComponent(c)}`)].join("&") : "";
  const { data, error } = useApi<Trace>(tags ? `/projects/${projectId}/prototype/trace?${query}` : null);
  return (
    <Sheet open={tags !== null} onOpenChange={(o) => !o && onClose()}>
      <SheetContent side="right" className="w-full overflow-y-auto sm:max-w-lg" aria-label="Traceability">
        {tags && (
          <>
            <SheetHeader>
              <SheetTitle>{tags.label || "Tagged element"}</SheetTitle>
              <SheetDescription>
                {tags.screen}
                {tags.step ? `, step ${tags.step}` : ""}
              </SheetDescription>
            </SheetHeader>
            <div className="space-y-5 px-4 pb-6">
              {error && <p className="text-sm text-destructive">{error.message}</p>}
              {!data && !error && <p className="text-sm text-muted-foreground">Loading</p>}
              {data && <Chain projectId={projectId} trace={data} />}
            </div>
          </>
        )}
      </SheetContent>
    </Sheet>
  );
}

function Chain({ projectId, trace }: { projectId: string; trace: Trace }) {
  const open = useOpenEvidence();
  const nothing = trace.stories.length === 0 && trace.criteria.length === 0;
  return (
    <>
      {nothing && <p className="text-sm text-muted-foreground">This element has no story or criterion tag, so there is nothing behind it to show.</p>}
      {trace.stories.length > 0 && (
        <section aria-label="Stories" className="space-y-2">
          <h3 className="text-sm font-semibold">Story</h3>
          {trace.stories.map((s) => (
            <div key={s.id} className="rounded-md border p-3 text-sm">
              <p className="mb-1 text-xs font-medium text-muted-foreground">
                {s.id}, {s.feature_title}
              </p>
              <p>{s.text}</p>
              {s.assumption && <p className="mt-1 text-xs text-muted-foreground">Assumes: {s.assumption}</p>}
            </div>
          ))}
        </section>
      )}
      {trace.criteria.length > 0 && (
        <section aria-label="Acceptance criteria" className="space-y-2">
          <h3 className="text-sm font-semibold">Acceptance criterion</h3>
          {trace.criteria.map((c) => (
            <div key={c.id} className="rounded-md border p-3 text-sm">
              <p className="mb-1 text-xs font-medium text-muted-foreground">
                {c.id}, {c.surface}
              </p>
              <p>
                <b>Given</b> {c.given}
              </p>
              <p>
                <b>When</b> {c.when}
              </p>
              <p>
                <b>Then</b> {c.then}
              </p>
            </div>
          ))}
        </section>
      )}
      {trace.unknown.length > 0 && <p className="text-xs text-destructive">Not in this design: {trace.unknown.join(", ")}. The prototype may be older than the design.</p>}
      {trace.evidence_ids.length > 0 && (
        <section aria-label="Evidence behind it" className="space-y-3">
          <h3 className="text-sm font-semibold">Evidence behind it</h3>
          {trace.evidence_note && <p className="text-xs text-muted-foreground">{trace.evidence_note}</p>}
          {trace.evidence_ids.map((id) => (
            <EvidenceById key={id} projectId={projectId} id={id} onOpen={open} />
          ))}
        </section>
      )}
    </>
  );
}

function EvidenceById({ projectId, id, onOpen }: { projectId: string; id: string; onOpen: (id: string) => void }) {
  const { data, error } = useApi<EvidenceDetail>(`/projects/${projectId}/evidence/${encodeURIComponent(id)}`);
  return (
    <div className="space-y-2" data-testid={`trace-evidence-${id}`}>
      <p className="font-mono text-xs">{id}{data ? `, ${data.where}` : ""}</p>
      <EvidenceCard data={data} error={error?.message} onOpen={onOpen} />
    </div>
  );
}
