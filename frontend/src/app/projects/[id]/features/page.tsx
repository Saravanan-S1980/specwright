"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Cites } from "@/components/evidence-panel";
import { ErrorNote, PageTitle, Pill, when } from "@/components/ui-bits";
import { api, errorText } from "@/lib/api";
import type { Criterion, Feature, FeatureResult, HistoryEntry, Story } from "@/lib/types";
import { useSelection } from "@/lib/selection";
import { useApi } from "@/lib/use-api";

const WHO = "web";

export default function FeaturesPage() {
  const { id } = useParams<{ id: string }>();
  const features = useApi<Feature[]>(`/projects/${id}/features`);
  const selected = useSelection(id).ids;
  const [defining, setDefining] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);

  async function define() {
    setDefining(true);
    setProblem(null);
    setNote(null);
    try {
      const r = await api<FeatureResult>(`/projects/${id}/features`, { method: "POST", json: { problem_ids: selected } });
      if (r.skipped.length) setNote("Skipped: " + r.skipped.map((s) => `${s.problem_id} (${s.reason})`).join("; "));
      await features.reload();
    } catch (e) {
      setProblem(errorText(e));
    }
    setDefining(false);
  }

  const list = features.data ?? [];
  return (
    <section className="space-y-4">
      <PageTitle title="Features">
        <Button onClick={define} disabled={defining || selected.length === 0}>
          {defining ? "Writing features..." : `Define features for ${selected.length} selected ${selected.length === 1 ? "problem" : "problems"}`}
        </Button>
      </PageTitle>
      {selected.length === 0 && <p className="text-sm text-muted-foreground">Select problems on the Problems screen first.</p>}
      <ErrorNote error={problem ?? features.error?.message} />
      {note && <p className="text-sm text-muted-foreground">{note}</p>}
      <div className="space-y-4">
        {list.map((f) => (
          <FeatureCard key={f.id} projectId={id} feature={f} onChanged={features.reload} />
        ))}
      </div>
    </section>
  );
}

function FeatureCard({ projectId, feature: f, onChanged }: { projectId: string; feature: Feature; onChanged: () => void }) {
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(f.title);
  const [stories, setStories] = useState<Story[]>(f.user_stories);
  const [criteria, setCriteria] = useState<Criterion[]>(f.acceptance_criteria);
  const [effort, setEffort] = useState(f.rice.effort?.toString() ?? "");
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");
  const [showHistory, setShowHistory] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  async function patch(body: Record<string, unknown>) {
    setProblem(null);
    try {
      await api(`/projects/${projectId}/features/${f.id}`, { method: "PATCH", json: { ...body, changed_by: WHO } });
      await onChanged();
      return true;
    } catch (e) {
      setProblem(errorText(e));
      return false;
    }
  }

  async function save() {
    // Send only what changed. The API records each changed field in the history.
    const body: Record<string, unknown> = {};
    if (title !== f.title) body.title = title;
    if (JSON.stringify(stories) !== JSON.stringify(f.user_stories)) body.user_stories = stories;
    if (JSON.stringify(criteria) !== JSON.stringify(f.acceptance_criteria)) body.acceptance_criteria = criteria;
    if (effort !== (f.rice.effort?.toString() ?? "") && effort !== "") body.effort = Number(effort);
    if (Object.keys(body).length === 0) return setEditing(false);
    if (await patch(body)) setEditing(false);
  }

  async function reject() {
    if (await patch({ status: "rejected", reason })) {
      setRejecting(false);
      setReason("");
    }
  }

  return (
    <Card data-testid={`feature-${f.id}`}>
      <CardHeader>
        <CardTitle className="flex flex-wrap items-start gap-2">
          <span className="font-mono text-xs text-muted-foreground">{f.id}</span>
          <span className="flex-1">{f.title}</span>
          <Pill tone={f.status}>{f.status}</Pill>
          {f.stale && <Pill tone="destructive">stale</Pill>}
        </CardTitle>
        {f.reject_reason && <p className="text-sm text-muted-foreground">Rejected: {f.reject_reason}</p>}
        {f.stale && <p className="text-sm text-destructive">{f.stale_reason}</p>}
      </CardHeader>
      <CardContent className="space-y-4 text-sm">
        <dl className="grid grid-cols-5 gap-2 rounded-md bg-muted/50 p-3 text-center" aria-label="RICE">
          {[
            ["Reach", f.rice.reach],
            ["Impact", f.rice.impact],
            ["Confidence", f.rice.confidence],
            ["Effort", f.rice.effort ?? "not set"],
            ["RICE score", f.rice.score ?? "needs Effort"],
          ].map(([k, v]) => (
            <div key={String(k)}>
              <dt className="text-xs text-muted-foreground">{k}</dt>
              <dd className="font-medium">{String(v)}</dd>
            </div>
          ))}
        </dl>

        {!editing ? (
          <>
            <div>
              <h4 className="mb-1 font-medium">User stories</h4>
              <ul className="space-y-2">
                {f.user_stories.map((s, n) => (
                  <li key={n}>
                    {s.story} <Cites ids={s.evidence_ids} />
                    {s.assumption && <p className="text-xs text-muted-foreground">Assumed: {s.assumption}</p>}
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <h4 className="mb-1 font-medium">Acceptance criteria</h4>
              <ol className="list-decimal space-y-1 pl-5">
                {f.acceptance_criteria.map((c, n) => (
                  <li key={n}>
                    <b>Given</b> {c.given} <b>when</b> {c.when} <b>then</b> {c.then} {c.surface && <Pill tone="outline">{c.surface}</Pill>}
                  </li>
                ))}
              </ol>
            </div>
            {f.edge_cases.length > 0 && (
              <div>
                <h4 className="mb-1 font-medium">Edge cases</h4>
                <ul className="list-disc space-y-1 pl-5">
                  {f.edge_cases.map((e, n) => (
                    <li key={n}>{e}</li>
                  ))}
                </ul>
              </div>
            )}
            {f.warnings.length > 0 && <p className="text-xs text-muted-foreground">Warnings: {f.warnings.join(" ")}</p>}
          </>
        ) : (
          <div className="space-y-3">
            <label className="block">
              <span className="text-xs font-medium">Title</span>
              <Input value={title} onChange={(e) => setTitle(e.target.value)} />
            </label>
            {stories.map((s, n) => (
              <label key={n} className="block">
                <span className="text-xs font-medium">Story {n + 1} (its evidence stays attached)</span>
                <Textarea value={s.story} onChange={(e) => setStories(stories.map((x, i) => (i === n ? { ...x, story: e.target.value } : x)))} />
              </label>
            ))}
            {criteria.map((c, n) => (
              <fieldset key={n} className="grid grid-cols-3 gap-2">
                <legend className="text-xs font-medium">Criterion {n + 1}</legend>
                {(["given", "when", "then"] as const).map((k) => (
                  <Textarea key={k} aria-label={`Criterion ${n + 1} ${k}`} value={c[k]} onChange={(e) => setCriteria(criteria.map((x, i) => (i === n ? { ...x, [k]: e.target.value } : x)))} />
                ))}
              </fieldset>
            ))}
            <label className="block max-w-xs">
              <span className="text-xs font-medium">Effort (person-months)</span>
              <Input type="number" min="0" step="0.5" value={effort} onChange={(e) => setEffort(e.target.value)} />
            </label>
          </div>
        )}

        <ErrorNote error={problem} />

        {rejecting && (
          <div className="flex gap-2">
            <Input aria-label="Reason for rejecting" placeholder="One-line reason" value={reason} onChange={(e) => setReason(e.target.value)} />
            <Button variant="destructive" onClick={reject} disabled={!reason.trim()}>
              Confirm reject
            </Button>
            <Button variant="ghost" onClick={() => setRejecting(false)}>
              Cancel
            </Button>
          </div>
        )}

        <div className="flex flex-wrap gap-2">
          {editing ? (
            <>
              <Button onClick={save}>Save changes</Button>
              <Button variant="ghost" onClick={() => setEditing(false)}>
                Cancel
              </Button>
            </>
          ) : (
            <Button variant="outline" onClick={() => setEditing(true)}>
              Edit
            </Button>
          )}
          {f.status !== "accepted" && <Button onClick={() => patch({ status: "accepted" })}>Accept</Button>}
          {f.status !== "rejected" && !rejecting && (
            <Button variant="outline" onClick={() => setRejecting(true)}>
              Reject
            </Button>
          )}
          <Button variant="ghost" onClick={() => setShowHistory(!showHistory)}>
            {showHistory ? "Hide history" : "Edit history"}
          </Button>
        </div>
        {showHistory && <History projectId={projectId} featureId={f.id} version={`${f.status}-${f.title}-${f.rice.effort}`} />}
      </CardContent>
    </Card>
  );
}

// `version` changes whenever the feature does, so the list is fetched again after an edit. The API ignores the extra query value.
function History({ projectId, featureId, version }: { projectId: string; featureId: string; version: string }) {
  const { data, error } = useApi<HistoryEntry[]>(`/projects/${projectId}/features/${featureId}/history?after=${encodeURIComponent(version)}`);
  const show = (v: unknown) => (typeof v === "string" ? v : JSON.stringify(v));
  return (
    <div className="rounded-md border p-3" aria-label="Edit history">
      <ErrorNote error={error?.message} />
      {data?.length === 0 && <p className="text-muted-foreground">No changes yet.</p>}
      <ul className="space-y-2 text-xs">
        {data?.map((h) => (
          <li key={h.seq}>
            <span className="text-muted-foreground">{when(h.changed_at)}, {h.changed_by}:</span> <b>{h.field}</b> {h.old_value !== null && <>from <code>{show(h.old_value).slice(0, 120)}</code> </>}to <code>{show(h.new_value).slice(0, 120)}</code>
          </li>
        ))}
      </ul>
    </div>
  );
}
