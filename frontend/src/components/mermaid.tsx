"use client";

import { useEffect, useId, useState } from "react";

// Draws one Mermaid diagram. The library is loaded only when a diagram is on screen.
export function Mermaid({ code }: { code: string }) {
  const id = "mmd-" + useId().replace(/[^a-zA-Z0-9]/g, "");
  const [svg, setSvg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    (async () => {
      try {
        const mermaid = (await import("mermaid")).default;
        mermaid.initialize({ startOnLoad: false, securityLevel: "strict" });
        const out = await mermaid.render(id, code);
        if (live) setSvg(out.svg);
      } catch (e) {
        if (live) setError(e instanceof Error ? e.message : String(e));
      }
    })();
    return () => {
      live = false;
    };
  }, [code, id]);

  if (error) return <pre className="overflow-x-auto rounded-xl border p-3 text-xs">{code}</pre>;
  if (!svg) return <p className="text-sm text-muted-foreground">Drawing the flow...</p>;
  return <div className="my-3 overflow-x-auto rounded-xl border bg-white p-3" data-testid="mermaid" dangerouslySetInnerHTML={{ __html: svg }} />;
}
