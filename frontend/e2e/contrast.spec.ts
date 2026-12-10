import { expect, test } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

// Every text and background pair of the design tokens must reach 4.5:1 (WCAG AA for body text), in both themes.
// The test reads src/app/globals.css, so a colour changed there is checked the next time the tests run.
// It opens no browser: it only does the arithmetic.

const CSS = fs.readFileSync(path.resolve(__dirname, "../src/app/globals.css"), "utf8");

// The tokens of one theme: ":root" for light, ".dark" for dark (which only overrides what differs).
function tokens(selector: ":root" | ".dark"): Map<string, string> {
  const start = CSS.indexOf(`${selector} {`);
  const body = CSS.slice(start, CSS.indexOf("\n}", start));
  const out = new Map<string, string>();
  for (const m of body.matchAll(/--([a-z-]+):\s*([^;]+);/g)) out.set(m[1], m[2].trim());
  return out;
}

function colour(theme: Map<string, string>, light: Map<string, string>, name: string): [number, number, number] {
  const value = theme.get(name) ?? light.get(name);
  const alias = value?.match(/^var\(--([a-z-]+)\)$/); // "--decision-card: var(--surface)"
  if (alias) return colour(theme, light, alias[1]);
  const hex = value?.match(/^#([0-9A-Fa-f]{6})$/);
  if (!hex) throw new Error(`--${name} is not a plain hex colour in globals.css: ${value}`);
  const n = parseInt(hex[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

// WCAG relative luminance and contrast ratio.
function luminance([r, g, b]: [number, number, number]): number {
  const f = (c: number) => ((c /= 255) <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
}
function ratio(a: [number, number, number], b: [number, number, number]): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

// [text token, background token]. Each is a place the design really puts one on the other.
const PAIRS: [string, string][] = [
  ["text", "bg"], ["text", "surface"], ["muted", "bg"], ["muted", "surface"],
  ["evidence", "evidence-bg"], ["evidence", "surface"], ["evidence", "bg"], // chips, links
  ["on-evidence", "evidence"], // the primary button
  ["decision", "decision-bg"], ["decision", "decision-card"],
  ["question", "question-bg"], ["question", "surface"],
  ["check", "check-bg"], ["check", "check-card"],
  ["default", "surface"], ["default", "bg"],
];

const light = tokens(":root");
const dark = tokens(".dark");

for (const [theme, set] of [["light", light], ["dark", dark]] as const) {
  test.describe(`contrast, ${theme} theme`, () => {
    for (const [fg, bg] of PAIRS) {
      test(`--${fg} on --${bg} is at least 4.5:1`, () => {
        const r = ratio(colour(set, light, fg), colour(set, light, bg));
        expect(r, `--${fg} on --${bg} in the ${theme} theme is ${r.toFixed(2)}:1`).toBeGreaterThanOrEqual(4.5);
      });
    }
  });
}

test("the checker itself works: black on white is 21:1 and grey on grey fails", () => {
  expect(ratio([0, 0, 0], [255, 255, 255])).toBeCloseTo(21, 0);
  expect(ratio([119, 119, 119], [136, 136, 136])).toBeLessThan(4.5);
});
