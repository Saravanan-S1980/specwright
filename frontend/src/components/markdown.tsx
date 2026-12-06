"use client";

import { Children, isValidElement, type ReactNode } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Cites } from "@/components/evidence-panel";
import { Mermaid } from "@/components/mermaid";

// The PRD file writes a citation as "[T-008, M03-T014]". When every ID inside the brackets is one the PRD
// cites, show the IDs as buttons. Anything else in brackets stays plain text.
const BRACKET = /\[([^\[\]]+)\]/g;

function citeText(text: string, known: Set<string>, key: string): ReactNode[] {
  const out: ReactNode[] = [];
  let last = 0;
  for (const m of text.matchAll(BRACKET)) {
    const ids = m[1].split(",").map((s) => s.trim());
    if (!ids.every((i) => known.has(i))) continue;
    out.push(text.slice(last, m.index));
    out.push(<Cites key={`${key}-${m.index}`} ids={ids} />);
    last = m.index! + m[0].length;
  }
  out.push(text.slice(last));
  return out;
}

function withCites(children: ReactNode, known: Set<string>): ReactNode {
  if (known.size === 0) return children;
  return Children.map(children, (child, n) => (typeof child === "string" ? citeText(child, known, String(n)) : child));
}

export function Markdown({ source, citeIds = [] }: { source: string; citeIds?: string[] }) {
  const known = new Set(citeIds);
  const wrap = (Tag: "p" | "li" | "td" | "strong" | "em") =>
    function Wrapped({ children }: { children?: ReactNode }) {
      return <Tag>{withCites(children, known)}</Tag>;
    };
  return (
    <div className="prose-doc space-y-3 text-sm leading-6">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          p: wrap("p"),
          li: wrap("li"),
          td: wrap("td"),
          strong: wrap("strong"),
          em: wrap("em"),
          h1: ({ children }) => <h1 className="mt-6 text-2xl font-semibold">{children}</h1>,
          h2: ({ children }) => <h2 className="mt-6 border-b pb-1 text-xl font-semibold">{children}</h2>,
          h3: ({ children }) => <h3 className="mt-4 text-base font-semibold">{children}</h3>,
          h4: ({ children }) => <h4 className="mt-3 font-medium">{children}</h4>,
          ul: ({ children }) => <ul className="list-disc space-y-1 pl-6">{children}</ul>,
          ol: ({ children }) => <ol className="list-decimal space-y-1 pl-6">{children}</ol>,
          table: ({ children }) => <table className="my-2 w-full border-collapse text-left text-sm">{children}</table>,
          th: ({ children }) => <th className="border px-2 py-1 font-medium">{children}</th>,
          code: ({ className, children }) => {
            if (/language-mermaid/.test(className ?? "")) return <Mermaid code={String(children).trim()} />;
            return <code className="rounded bg-muted px-1 font-mono text-xs">{children}</code>;
          },
          pre: ({ children }) => {
            // A Mermaid diagram draws its own box. Other code keeps the usual one.
            const only = Children.toArray(children)[0];
            if (isValidElement<{ className?: string }>(only) && /language-mermaid/.test(only.props.className ?? "")) return <>{children}</>;
            return <pre className="overflow-x-auto rounded border bg-muted p-3 text-xs">{children}</pre>;
          },
        }}
      >
        {source}
      </ReactMarkdown>
    </div>
  );
}
