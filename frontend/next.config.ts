import type { NextConfig } from "next";

// The browser only talks to this app. Requests to /api/... are passed on to the Specwright API,
// so the API needs no CORS settings and the page never hard-codes a host.
const API_URL = process.env.SPECWRIGHT_API_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // Tailwind runs as a Turbopack loader on every CSS file (this came with the scaffold).
  turbopack: {
    rules: {
      "*.css": { loaders: ["@tailwindcss/turbopack"], as: "*.css" },
    },
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/:path*` }];
  },
  experimental: {
    // Writing a PRD takes minutes. The default proxy gives up far sooner.
    proxyTimeout: 15 * 60 * 1000,
  },
};

export default nextConfig;
