"use client";

import { Moon, Sun } from "lucide-react";
import { useSyncExternalStore } from "react";
import { Button } from "@/components/ui/button";

// Light is the default. The choice is kept in this browser (localStorage), not on the server.
export const THEME_KEY = "specwright-theme";

// Runs in <head> before the page paints, so a person who chose dark never sees a white flash.
export const THEME_SCRIPT = `try{if(localStorage.getItem("${THEME_KEY}")==="dark")document.documentElement.classList.add("dark")}catch(e){}`;

// The page itself is the source of truth: the theme is whether <html> has the "dark" class.
// useSyncExternalStore lets React read that without copying it into state that could disagree with it.
function subscribe(onChange: () => void) {
  const watcher = new MutationObserver(onChange);
  watcher.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  return () => watcher.disconnect();
}
const isDark = () => document.documentElement.classList.contains("dark");

export function ThemeToggle() {
  const dark = useSyncExternalStore(subscribe, isDark, () => false);

  function toggle() {
    const next = !dark;
    document.documentElement.classList.toggle("dark", next);
    try {
      localStorage.setItem(THEME_KEY, next ? "dark" : "light");
    } catch {
      /* private mode: the theme still changes, it just isn't remembered */
    }
  }

  return (
    <Button variant="outline" size="sm" role="switch" aria-checked={dark} aria-label="Dark theme" onClick={toggle} className="w-full justify-start">
      {dark ? <Moon aria-hidden /> : <Sun aria-hidden />}
      {dark ? "Dark" : "Light"} theme
    </Button>
  );
}
