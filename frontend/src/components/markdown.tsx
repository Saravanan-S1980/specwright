"use client";

import { Children, isValidElement, useMemo, type ReactNode } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Cites, useEvidencePanel } from "@/components/evidence-panel";
import { Mermaid } from "@/components/mermaid";
import { cn } from "@/lib/utils";

// The PRD file writes a citation as "[T-008, M03-T014]". When every ID inside the brackets is one the PRD
// cites, show the IDs as buttons. Anything else in brackets stays plain text.
const BRACKET = /\[([^\[\]]+)\]/g;

// How a bracket of IDs is drawn. In a plain document each ID is a chip. In the PRD document view each one is a small
// raised number, and the number is the ID's place in the order the document first cites it.
type Look = { numbers: Map<string, number> | null };

function Superscripts({ ids, numbers }: { ids: string[]; numbers: Map<string, number> }) {
  const { open, selection } = useEvidencePanel();
  return (
    <sup className="ml-0.5 space-x-0.5 whitespace-nowrap">
      {ids.map((id) => (
        // The number is what you see. The ID is what a screen reader and a test hear.
        <button
          key={id}
          type="button"
          aria-label={id}
          title={id}
          data-cite={id}
          onClick={() => open(id)}
          className={cn(
            "inline-flex min-h-5 min-w-5 items-center justify-center rounded-md bg-evidence-bg px-1 font-mono text-xs font-medium text-evidence hover:underline",
            selection?.evidenceId === id && "ring-2 ring-evidence",
          )}
        >
          {numbers.get(id)}
        </button>
      ))}
    </sup>
  );
}

function citeText(text: string, known: Set<string>, key: string, look: Look): ReactNode[] {
  const out: ReactNode[] = [];
  let last = 0;
  for (const m of text.matchAll(BRACKET)) {
    const ids = m[1].split(",").map((s) => s.trim());
    if (!ids.every((i) => known.has(i))) continue;
    out.push(text.slice(last, m.index));
    out.push(look.numbers ? <Superscripts key={`${key}-${m.index}`} ids={ids} numbers={look.numbers} /> : <Cites key={`${key}-${m.index}`} ids={ids} />);
    last = m.index! + m[0].length;
  }
  out.push(text.slice(last));
  return out;
}

function withCites(children: ReactNode, known: Set<string>, look: Look): ReactNode {
  if (known.size === 0) return children;
  return Children.map(children, (child, n) => (typeof child === "string" ? citeText(child, known, String(n), look) : child));
}

// The IDs a document cites, in the order it first cites them. This is the numbering of the superscripts and the order of the margin list.
export function citationOrder(source: string, citeIds: string[]): string[] {
  const known = new Set(citeIds);
  const order: string[] = [];
  for (const m of source.matchAll(BRACKET)) {
    const ids = m[1].split(",").map((s) => s.trim());
    if (!ids.every((i) => known.has(i))) continue;
    for (const id of ids) if (!order.includes(id)) order.push(id);
  }
  return order;
}

// A note the PRD writer leaves in italics after a line, like "(PM decision.)". Two of them mean something to the reader.
function Note({ children }: { children?: ReactNode }) {
  const text = Children.toArray(children).join("");
  if (/^\(PM decision/.test(text)) return <span className="rounded-lg bg-decision-bg px-2 py-0.5 text-sm font-medium not-italic text-decision">PM decision</span>;
  if (/^\(Open question/.test(text)) return <span className="rounded-lg bg-question-bg px-2 py-0.5 text-sm font-medium not-italic text-question">Open question, kept open by the PM</span>;
  return <em className="text-sm text-muted-foreground">{children}</em>;
}

// `document` is the reading view: one 720px column at 17px/1.7, citations as numbers. Without it the text is the app's
// normal 15px and citations are chips.
export function Markdown({ source, citeIds = [], document = false }: { source: string; citeIds?: string[]; document?: boolean }) {
  const known = useMemo(() => new Set(citeIds), [citeIds]);
  const numbers = useMemo(() => (document ? new Map(citationOrder(source, citeIds).map((id, n) => [id, n + 1])) : null), [document, source, citeIds]);
  const look: Look = { numbers };
  const wrap = (Tag: "p" | "li" | "strong") =>
    function Wrapped({ children }: { children?: ReactNode }) {
      return <Tag>{withCites(children, known, look)}</Tag>;
    };
  return (
    <div className={cn("prose-doc space-y-3", document ? "mx-auto max-w-[720px] text-lg leading-[1.7]" : "text-base")}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          p: wrap("p"),
          li: wrap("li"),
          strong: wrap("strong"),
          em: ({ children }) => <Note>{children}</Note>,
          h1: ({ children }) => <h1 className="mt-6 text-title font-bold">{children}</h1>,
          h2: ({ children }) => <h2 className="mt-8 border-b pb-1 text-xl font-bold">{children}</h2>,
          h3: ({ children }) => <h3 className="mt-5 text-lg font-bold">{children}</h3>,
          h4: ({ children }) => <h4 className="mt-4 font-bold">{children}</h4>,
          ul: ({ children }) => <ul className="list-disc space-y-1 pl-6">{children}</ul>,
          ol: ({ children }) => <ol className="list-decimal space-y-1 pl-6">{children}</ol>,
          // A wide table scrolls inside its own box, so it can never push the page wider than the screen.
          table: ({ children }) => (
            <div className="my-2 overflow-x-auto">
              <table className="w-full border-collapse text-left text-sm">{children}</table>
            </div>
          ),
          th: ({ children }) => <th className="border px-2 py-1 font-medium">{children}</th>,
          td: ({ children }) => <td className="border px-2 py-1 align-top">{withCites(children, known, look)}</td>,
          code: ({ className, children }) => {
            if (/language-mermaid/.test(className ?? "")) return <Mermaid code={String(children).trim()} />;
            return <code className="rounded bg-background px-1 font-mono text-sm">{children}</code>;
          },
          pre: ({ children }) => {
            // A Mermaid diagram draws its own box. Other code keeps the usual one.
            const only = Children.toArray(children)[0];
            if (isValidElement<{ className?: string }>(only) && /language-mermaid/.test(only.props.className ?? "")) return <>{children}</>;
            return <pre className="overflow-x-auto rounded-xl border bg-background p-3 text-sm">{children}</pre>;
          },
        }}
      >
        {source}
      </ReactMarkdown>
    </div>
  );
}
