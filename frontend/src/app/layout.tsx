import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import { DemoBanner, DemoProvider } from "@/lib/demo";
import { THEME_SCRIPT } from "@/lib/theme";
import "./globals.css";

// Inter for everything, JetBrains Mono for evidence IDs and small labels. next/font downloads them when the app is built
// and serves them from our own host, so the browser never calls Google.
const inter = Inter({ subsets: ["latin"], weight: ["400", "500", "600", "700"], variable: "--font-inter", display: "swap" });
const mono = JetBrains_Mono({ subsets: ["latin"], weight: "500", variable: "--font-jetbrains-mono", display: "swap" });

export const metadata: Metadata = {
  title: "Specwright",
  description: "From messy product inputs to a PRD, a design and a prototype, with every claim traced to evidence.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    // suppressHydrationWarning: the script below may add the "dark" class before React starts, and React should leave that alone.
    <html lang="en" className={`${inter.variable} ${mono.variable} h-full antialiased`} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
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
