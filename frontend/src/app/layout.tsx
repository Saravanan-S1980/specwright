import type { Metadata } from "next";
import { DemoBanner, DemoProvider } from "@/lib/demo";
import "./globals.css";

export const metadata: Metadata = {
  title: "Specwright",
  description: "From messy product inputs to a PRD, a design and a prototype, with every claim traced to evidence.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full bg-background font-sans text-foreground">
        <DemoProvider>
          <DemoBanner />
          {children}
        </DemoProvider>
      </body>
    </html>
  );
}
