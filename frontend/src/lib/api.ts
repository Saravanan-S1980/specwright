// Every call to the Specwright API goes through here. The browser asks this app at /api/...,
// and next.config.ts passes the request on to the API (so there is no CORS to set up).

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function api<T>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const { json, ...rest } = init;
  const headers: Record<string, string> = {};
  let body = rest.body;
  if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  }
  const res = await fetch(`/api${path}`, { ...rest, body, headers: { ...headers, ...(rest.headers as object) } });
  if (!res.ok) {
    // The API explains its errors in `detail`. Show that text as it is.
    let detail = `${res.status} ${res.statusText}`;
    try {
      const data = await res.json();
      detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    } catch {
      /* not JSON: keep the status line */
    }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export function errorText(e: unknown): string {
  return e instanceof Error ? e.message : String(e);
}
