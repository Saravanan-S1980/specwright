# 0048: Design tokens, the stage rail, the evidence panel and keyboard review

Date: 2026-12-10

## Context
Session 34. The pipeline works, but every tab is shadcn's unstyled default. The owner picked a direction from three mockups (docs/sessions/week-11.md): a light workbench with a stage rail, an evidence panel beside the line under review, and keyboard review of the spec. This session builds the tokens, the shell and the Spec screen. Session 35 applies them to the other tabs.

## Decision
**One file holds every colour.** `globals.css` has the brief's tokens as CSS variables for light (`:root`) and dark (`.dark`). Components use Tailwind names (`bg-surface`, `text-evidence`, `border-decision-border`) and never a hex. The shadcn variables (`--primary`, `--card`, `--accent` and the rest) are pointed at our tokens, so every shadcn component follows the design without being rewritten.
- The brief's `--muted` is a text colour. shadcn's `muted` is a fill. I kept the brief's meaning: `text-muted-foreground` is `--muted`, and `bg-muted` is the page colour `--bg`.
- The brief gives no text colour for the primary button, so I added `--on-evidence` (white in light, the dark page colour in dark).
- The brief gives card colours for decision and check in light only. In dark the cards use `--surface`, and the borders are mixed from the token with `color-mix`, so no new hex values. The check border in light is mixed the same way.
- Type sizes are set once in the Tailwind theme (`text-sm` is 13px, `text-base` 15px, `text-lg` 17px, `text-title` 28px), so plain Tailwind classes already give the scale.
- Fonts come from `next/font/google`. The build downloads Inter and JetBrains Mono and the app serves them itself. No new dependency, and the browser never calls Google. The build needs network access to fonts.googleapis.com.

**Light is the default, and the theme is a class on `<html>`.** The toggle writes `localStorage` and the class. A one-line script in `<head>` sets the class before the first paint, so a person who chose dark sees no white flash. The toggle reads the class (not a copy in state), so the two cannot disagree.

**A contrast test reads the CSS.** `e2e/contrast.spec.ts` parses `globals.css` and checks 16 text and background pairs in each theme at 4.5:1. All of the brief's pairs pass as written (lowest: `--evidence` on `--evidence-bg` in light, 4.78). I broke `--muted` on purpose to see the test fail, and it did. It opens no browser. It does not check borders, which are not text.

**The rail's statuses are worked out from answers the API already gives.** No new endpoint. `lib/stages.ts` takes the files, problems, features, specs, PRD, design and prototype and returns each stage's state, meta line and reason. A test feeds it made-up answers.
- My reading of "current": the stage to work on next (not done, not locked, nothing waiting on you). The page you are on is marked separately (`aria-current`).
- "Needs review with a count" is where you have items to decide: draft features, unreviewed spec proposals, flagged PRD sentences or design criteria, a prototype that needs review, stale problems.
- The rail copies one rule: a spec counts as accepted when the API says `accepted_version` is set. That is what the PRD gate counts too. The gate has a second condition the rail cannot see: the acceptance criteria changed after the spec was accepted. The API still answers 409 and says so, and the Spec screen is where you fix it. The rail would say the PRD is open when it is not.
- The rail looks again after every save. `api()` announces each successful non-GET call, and the rail loads again 200ms later (several saves make one load). It also reloads when the page changes, and every 3 seconds while a file is indexing or a prototype is building.

**One evidence panel, two places.** On Problems, Features, Spec and PRD at 1100px or wider it sits in the page, 360px wide. Elsewhere, and on narrower screens, the same body opens in a drawer. A line picked on one page is forgotten when you leave it. A chip inside a line opens the panel on that item and keeps the line in view, so the panel can show both. A demoted line shows the checker's reason and the citations it had before it was demoted (from `spec.demoted`). Problems, Features and PRD only use the item part of the panel in this session. Session 35 adds their lines.

**Keyboard review.** J and K move between the lines you can act on (decisions, questions, checks, and defaults while "Read all" is open), in page order. C confirms, E opens the edit field, R opens the reject field. Nothing fires while you type in a field, with Ctrl, Cmd or Alt held, or while a dialog is open. The buttons carry `aria-keyshortcuts`, and the shortcuts are listed in the panel. The key hints are not in the button text, so a screen reader still hears "Confirm".

**Defaults sit in one group per section.** The group says how many defaults there are and how many are accepted, with "Read all" and "Accept section defaults (n)". When it is open, each default has Edit and Reject, and no Confirm, since "Accept section defaults" is the confirmation. I kept Edit and Reject so a PM who disagrees with one default can still say so. Before, every proposal had all three buttons.

**The Accept button says why it is off.** "Accept version 2 (49 items open)", or "(a code check failed)". The open count is the sum of the API's `pending`.

## Alternatives considered
- **A new `/projects/{id}/stages` endpoint.** It would hold the gate rules in one place and fix the criteria-changed gap. It is more backend for a status line, and the brief said to add an endpoint only if a status can't be computed. All of them can, apart from the one gap above.
- **Tailwind colours as raw hex in `tailwind.config`, or hex in components.** Breaks "no hex values in components", and dark mode would need a `dark:` class on every element.
- **`prefers-color-scheme` for the default.** The brief says light is the default, and a person's choice is kept per browser.
- **A fonts package (`@fontsource`).** Works offline. Two more dependencies for something `next/font` does with none.
- **J and K through every line, evidence lines too.** More to press through, and nothing to do on most of them. A click still picks an evidence line and shows its items in the panel.
- **A unit-test runner for the two small pieces of logic.** The repo has Playwright only. Its test runner can run plain TypeScript with no browser, so the contrast test and the logic tests use it and add no dependency.

## Consequences
The look is one file and one test away from any change. The rail adds seven small requests on each page change and after each save. Fine for a project of this size, and worth batching if it grows.

Buttons are taller everywhere (44px primary, 36px row), so the five tabs not yet restyled look a little roomier and unfinished until Session 35. The page title is 28px on all of them.

The default group hides default lines until "Read all". A reviewer who never opens it can accept them blind, as before. The button names how many it takes, and it covers one section at a time.

To revisit: the "Accept section defaults" count and the rail's PRD line both read what the API sent last. If the criteria-changed gap bites, add the endpoint then.
