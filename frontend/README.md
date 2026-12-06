# Specwright web app

Next.js (App Router), TypeScript, Tailwind, shadcn/ui. It calls the Specwright API and holds no business logic: every number and status comes from the API.

```bash
npm install
npm run dev      # http://localhost:3000, API at http://127.0.0.1:8000
npm run e2e      # browser tests against the scripted API, rewrites ../docs/screenshots
npm run lint && npm run typecheck   # the CI frontend job also runs these
```

- `src/app/` the six screens: projects (`/`), then `/projects/[id]/inputs | problems | features | prd | design`.
- `src/lib/api.ts` the one place that calls the API. `next.config.ts` rewrites `/api/*` to it (`SPECWRIGHT_API_URL`).
- `src/components/ui/` shadcn components, added with `npx shadcn add`. Don't edit by hand.
- `e2e/path.spec.ts` the click-through. See ADR 0034.

`AGENTS.md` is written by Next.js: this version differs from what most guides describe, and its docs are in `node_modules/next/dist/docs/`.
