import type { Metadata } from "next";
import localFont from "next/font/local";
import { DemoBanner, DemoProvider } from "@/lib/demo";
import { THEME_SCRIPT } from "@/lib/theme";
import "./globals.css";

// Inter for everything, JetBrains Mono for evidence IDs and small labels. Both files live in src/fonts (SIL Open Font
// License, copies next to them), so a build never calls Google. Latin letters only, which is all the app's text uses.
// Inter is one variable file that covers every weight from 100 to 900, so 400, 500, 600 and 700 need no more files.
const inter = localFont({ src: "../fonts/inter-latin-wght-normal.woff2", weight: "100 900", variable: "--font-inter", display: "swap" });
const mono = localFont({ src: "../fonts/jetbrains-mono-latin-500-normal.woff2", weight: "500", variable: "--font-jetbrains-mono", display: "swap" });

export const metadata: Metadata = {
  title: "Specwright",
  description: "From messy product inputs to a PRD, a design and a prototype, with every claim traced to evidence.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    // suppressHydrationWarning: the script below may add the "dark" class before React starts, and React should leave that alone.
    // The same flag is on the script itself: antivirus tools (Kaspersky, for one) inject their own scripts into <head>
    // on localhost, so the HTML React gets is no longer the HTML the server sent, and React would call that a hydration error.
    <html lang="en" className={`${inter.variable} ${mono.variable} h-full antialiased`} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} suppressHydrationWarning />
      </head>
      <body className="min-h-full bg-background font-sans text-foreground">
        <DemoProvider>
          <DemoBanner />
          {children}
        </DemoProvider>
      </body>
    </html>
  );
}
