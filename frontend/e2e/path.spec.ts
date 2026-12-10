import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

// The whole path, clicked through in a real browser against the real API. The models are scripted: they replay saved
// CareSlot eval runs (backend/app/demo/replay.py), so the problems, features, PRD and design on screen are real model output.
// The screenshots land in docs/screenshots/ for the README.

const DATASET = path.resolve(__dirname, "../../evals/datasets/clinic_mixed_v1.1/files");
const SHOTS = path.resolve(__dirname, "../../docs/screenshots");
const FILES = fs.readdirSync(DATASET).sort().map((f) => path.join(DATASET, f));

// The five features the saved PRD run was written from.
const ACCEPT = ["FT-1", "FT-4", "FT-5", "FT-8", "FT-13"];

// The scripted server's own address (playwright.config.ts starts it). The flag switch lives there, not in the real API.
const API = "http://127.0.0.1:8765";
const MAX_SHOT_HEIGHT = 1400;

async function shot(name: string, opts: { fullPage?: boolean } = {}) {
  // Let a sliding panel or a fade finish first, or the picture catches it half way.
  await page.evaluate(() => Promise.all(document.getAnimations().map((a) => a.finished.catch(() => null))));
  fs.mkdirSync(SHOTS, { recursive: true });
  const file = path.join(SHOTS, `${name}.jpg`);
  // JPEG, and at most the top 1400 px of a long page: eight full-length PNGs were 7 MB, too heavy to keep in the repo.
  if (opts.fullPage === false) {
    await page.screenshot({ path: file, type: "jpeg", quality: 70 });
  } else {
    const height = await page.evaluate(() => document.documentElement.scrollHeight);
    await page.screenshot({ path: file, type: "jpeg", quality: 70, fullPage: true, clip: { x: 0, y: 0, width: 1280, height: Math.min(height, MAX_SHOT_HEIGHT) } });
  }
}

test.describe.configure({ mode: "serial" });

// One browser page for the whole path, like one person using the app.
let page: Page;
let projectUrl = "";

test.beforeAll(async ({ browser }) => {
  page = await (await browser.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 })).newPage();
});
test.afterAll(async () => {
  await page.context().close();
});

test("1. projects: create one and see it listed", async () => {
  await page.goto("/");
  await expect(page.getByText("No projects yet")).toBeVisible();
  await page.getByLabel("Project name").fill("CareSlot clinic app");
  await page.getByRole("button", { name: "Create project" }).click();
  await expect(page).toHaveURL(/\/projects\/careslot-clinic-app\/inputs/);
  projectUrl = page.url().replace(/\/inputs$/, "");
  await page.goto("/");
  const row = page.getByRole("link", { name: /CareSlot clinic app/ });
  await expect(row).toContainText("0 files");
  // The seven stage dots and the next action, worked out the same way as the rail. A new project: Inputs is next, six are locked.
  await expect(row).toContainText("Next up: Inputs");
  await expect(row.locator("li[data-state]")).toHaveCount(7);
  await expect(row.locator('li[data-state="locked"]')).toHaveCount(6);
  await expect(page.getByRole("switch", { name: "Dark theme" })).toBeVisible();
  await shot("01-projects");
});

test("2. inputs: upload the files, see each type, status and the type correction", async () => {
  await page.goto(`${projectUrl}/inputs`);
  await page.getByLabel("Choose files").setInputFiles(FILES);
  await expect(page.getByLabel("Upload results").getByRole("listitem")).toHaveCount(11);
  await expect(page.getByLabel("Upload results")).not.toContainText("422");
  const rows = page.getByRole("row");
  await expect(rows).toHaveCount(12); // header + 11 files
  // Every file ends up "ready" without a reload: the page asks again while any file is "indexing".
  await expect(page.getByRole("cell", { name: "ready", exact: true })).toHaveCount(11);
  await expect(page.getByLabel("Type of 01_interview_ananya.txt")).toHaveValue("interview");
  await expect(page.getByLabel("Type of 11_tickets.csv")).toHaveValue("ticket");
  await shot("02-inputs");
});

test("2b. inputs: a wrong type is corrected, and duplicates open side by side", async () => {
  await page.goto("/");
  await page.getByLabel("Project name").fill("Inputs demo");
  await page.getByRole("button", { name: "Create project" }).click();
  await expect(page).toHaveURL(/inputs-demo\/inputs/);

  // The scripted classifier calls a file it doesn't know an idea. This one is an interview.
  const notes = Buffer.from("Interviewer: Do you book for your family?\nAnanya: Yes, for my mother and the kids.\n");
  await page.getByLabel("Choose files").setInputFiles({ name: "notes.txt", mimeType: "text/plain", buffer: notes });
  await expect(page.getByLabel("Type of notes.txt")).toHaveValue("idea");
  await page.getByLabel("Type of notes.txt").selectOption("interview");
  await expect(page.getByLabel("Type of notes.txt")).toHaveValue("interview");

  // The same two tickets with new IDs: flagged as near-duplicates, never removed.
  const tickets = "ticket_id,subject,body\nT-1,Late,The SMS reminder arrived after my appointment\nT-2,Twice,I was charged twice for one visit\n";
  const copy = "ticket_id,subject,body\nX-100,Charged twice,I was charged twice for one visit\nX-101,Other,Tiny font on the booking page makes it hard to read\n";
  await page.getByLabel("Choose files").setInputFiles({ name: "tickets_a.csv", mimeType: "text/csv", buffer: Buffer.from(tickets) });
  await expect(page.getByRole("cell", { name: "tickets_a.csv" })).toBeVisible();
  await page.getByLabel("Choose files").setInputFiles({ name: "tickets_b.csv", mimeType: "text/csv", buffer: Buffer.from(copy) });
  const flag = page.getByRole("button", { name: "1 near-duplicate" });
  await expect(flag).toBeVisible();
  await page.reload(); // the flag is saved by the API, not held in the page
  await page.getByRole("button", { name: "1 near-duplicate" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText("I was charged twice for one visit");
  await expect(dialog).toContainText("Already stored");
  await shot("03-inputs-duplicates", { fullPage: false });
});

test("3. problems: run synthesis and the critic, then select", async () => {
  await page.goto(`${projectUrl}/problems`);
  await expect(page.getByText("No problems yet")).toBeVisible();
  await page.getByRole("button", { name: "Run synthesis" }).click();
  await expect(page.getByTestId("problem-PR-13")).toBeVisible();
  await expect(page.getByText("13 problems, 0 reviewed by the critic")).toBeVisible();
  await page.getByRole("button", { name: "Run critic" }).click();
  await expect(page.getByText("13 problems, 13 reviewed by the critic")).toBeVisible();
  await expect(page.getByTestId("problem-PR-1")).toContainText("keep");
  // The verdicts are saved by the API: a reload still shows them.
  await page.reload();
  await expect(page.getByText("13 problems, 13 reviewed by the critic")).toBeVisible();
  for (const id of ACCEPT) await page.getByLabel(`Select ${id.replace("FT", "PR")}`, { exact: true }).click();
  await expect(page.getByText("5 selected")).toBeVisible();
  // The selection is saved by the API, not held in the browser: a reload keeps it, and the decisions log records it.
  await page.reload();
  await expect(page.getByText("5 selected")).toBeVisible();
  await expect(page.getByLabel("Select PR-4", { exact: true })).toBeChecked();
  const log = await (await page.request.get(`${API}/projects/${projectUrl.split("/").pop()}/decisions`)).json();
  const picked = log.filter((d: { kind: string }) => d.kind === "problems_selected");
  expect(picked).toHaveLength(1); // five clicks, one decision: a run of changes is shown once
  expect(picked[0].problem_ids).toEqual(ACCEPT.map((f) => f.replace("FT", "PR")));
  await shot("04-problems");
});

test("4. features: define, edit Effort, reject with a reason, accept, read the history", async () => {
  await page.goto(`${projectUrl}/features`);
  await page.getByRole("button", { name: "Define features for 5 selected problems" }).click();
  for (const id of ACCEPT) await expect(page.getByTestId(`feature-${id}`)).toBeVisible();
  const ft1 = page.getByTestId("feature-FT-1");
  await expect(ft1.getByLabel("RICE")).toContainText("needs Effort");

  // Effort: the RICE score is worked out by the API and shown here.
  await ft1.getByRole("button", { name: "Edit", exact: true }).click();
  await ft1.getByLabel("Effort (person-months)").fill("2");
  await ft1.getByRole("button", { name: "Save changes" }).click();
  await expect(ft1.getByLabel("RICE")).not.toContainText("needs Effort");
  await expect(ft1.getByLabel("RICE")).toContainText("Effort2");

  // Reject needs a reason, then accept it again.
  const ft13 = page.getByTestId("feature-FT-13");
  await ft13.getByRole("button", { name: "Reject", exact: true }).click();
  await expect(ft13.getByRole("button", { name: "Confirm reject" })).toBeDisabled();
  await ft13.getByLabel("Reason for rejecting").fill("Insurance details need legal review first");
  await ft13.getByRole("button", { name: "Confirm reject" }).click();
  await expect(ft13).toContainText("Rejected: Insurance details need legal review first");
  await ft13.getByRole("button", { name: "Accept", exact: true }).click();
  await expect(ft13.getByText("accepted", { exact: true })).toBeVisible();

  for (const id of ACCEPT.filter((x) => x !== "FT-13")) {
    const card = page.getByTestId(`feature-${id}`);
    await card.getByRole("button", { name: "Accept", exact: true }).click();
    await expect(card.getByText("accepted", { exact: true })).toBeVisible();
  }

  await ft1.getByRole("button", { name: "Edit history" }).click();
  await expect(ft1.getByLabel("Edit history")).toContainText("effort");
  await shot("05-features");
});

test("4a. rail: the PRD is locked, with its reason, until every accepted feature has an accepted spec", async () => {
  await page.goto(`${projectUrl}/spec`);
  const rail = page.getByRole("navigation", { name: "Project steps" });
  // The rail counts accepted specs, not written ones, so Spec waits on you until all five are accepted.
  await expect(rail.getByRole("link", { name: "Spec", exact: true })).toHaveAttribute("data-state", "review");
  await expect(rail.getByRole("link", { name: "Spec", exact: true })).toHaveAccessibleDescription(/0 of 5 accepted/);
  await expect(rail.getByRole("link", { name: "PRD", exact: true })).toHaveAttribute("data-state", "locked");
  await expect(rail.getByRole("link", { name: "PRD", exact: true })).toHaveAccessibleDescription(/Accept 5 specs first/);
  await expect(page.getByRole("banner")).toContainText("PRD unlocks when all 5 specs are accepted. 5 to go.");
});

test("4b. spec: write, review one by one, accept defaults a section at a time, accept; the PRD waits for all five", async () => {
  await page.goto(`${projectUrl}/prd`);
  await page.getByRole("button", { name: "Generate PRD" }).click();
  // The second gate: no accepted feature has an accepted spec yet, and the page says which.
  await expect(page.locator("[data-slot='alert']")).toContainText("FT-1");
  await page.goto(`${projectUrl}/spec`);
  await expect(page.getByRole("navigation", { name: "Features with a spec" }).getByRole("button")).toHaveCount(5);

  for (const id of ACCEPT) {
    await page.getByRole("navigation", { name: "Features with a spec" }).getByRole("button", { name: new RegExp(`^${id} `) }).click();
    await page.getByRole("button", { name: "Write spec" }).click();
    await expect(page.getByText("Version 1", { exact: true })).toBeVisible();
    await expect(page.getByRole("button", { name: /^Quality checks: 5 of 5 passed/ })).toBeVisible();

    const pending = page.locator("[data-testid^='line-'][data-status='pending']");
    // A proposed line is marked, shows why it was proposed, and offers all three choices.
    const first = page.locator("[data-weight='decision'][data-status='pending']").first();
    await expect(first).toContainText("proposed");
    for (const name of ["Confirm", "Edit", "Reject"]) await expect(first.getByRole("button", { name, exact: true })).toBeVisible();
    // An evidence line has citation chips and no review buttons.
    const evidence = page.locator("[data-testid^='line-'][data-status='none']").filter({ has: page.locator("button.font-mono") }).first();
    await expect(evidence.getByRole("button", { name: "Confirm" })).toHaveCount(0);
    // The page can't accept while something still waits.
    await expect(page.getByRole("button", { name: "Accept version 1" })).toBeDisabled();

    if (id === "FT-1") {
      await shot("07a-spec-review", { fullPage: false });
      // The Session 34 pictures: nothing accepted yet, so the rail says "0 of 5 accepted" and the PRD is locked. One line is picked, so the panel has something in it.
      await page.keyboard.press("j");
      await page.evaluate(() => window.scrollTo(0, 0));
      await shot("34-spec-light", { fullPage: false });
      await page.getByRole("switch", { name: "Dark theme" }).click();
      await shot("34-spec-dark", { fullPage: false });
      await page.getByRole("switch", { name: "Dark theme" }).click();
      // Edit the first decision in your own words, reject the second with a reason, then confirm the rest one by one.
      const decisions = page.locator("[data-weight='decision'][data-status='pending']");
      const one = decisions.first();
      const ref = (await one.getAttribute("data-testid"))!.replace("line-", "");
      await one.getByRole("button", { name: "Edit", exact: true }).click();
      await page.getByLabel(`Your words for ${ref}`).fill("Cancelling inside two hours keeps the slot for the clinic.");
      await page.getByRole("button", { name: "Save my version" }).click();
      await expect(page.getByTestId(`line-${ref}`)).toHaveAttribute("data-status", "edited");
      await expect(page.getByTestId(`line-${ref}`)).toContainText("Cancelling inside two hours keeps the slot for the clinic.");
      const two = decisions.first();
      const ref2 = (await two.getAttribute("data-testid"))!.replace("line-", "");
      await two.getByRole("button", { name: "Reject", exact: true }).click();
      await page.getByLabel(`Reason for rejecting ${ref2}`).fill("Not for the first release");
      await page.getByRole("button", { name: "Confirm reject" }).click();
      await expect(page.getByTestId(`line-${ref2}`)).toHaveAttribute("data-status", "rejected");
    }

    // Decisions, questions and checks: one at a time. Never a button for all of them.
    const one_by_one = page.locator("[data-status='pending']:not([data-weight='default'])");
    while ((await one_by_one.count()) > 0) {
      const before = await one_by_one.count();
      await one_by_one.first().getByRole("button", { name: "Confirm", exact: true }).click();
      await expect(one_by_one).toHaveCount(before - 1);
    }
    // Defaults: a section at a time. Each button says how many it takes.
    await expect(page.getByRole("button", { name: /Accept all|every section/i })).toHaveCount(0);
    const defaults = page.getByRole("button", { name: /^Accept section defaults/ });
    while ((await defaults.count()) > 0) {
      const before = await defaults.count();
      await defaults.first().click();
      await expect(defaults).toHaveCount(before - 1);
    }
    await expect(pending).toHaveCount(0);
    await expect(page.getByRole("button", { name: /items? open/ })).toHaveCount(0); // nothing left to review
    await page.getByRole("button", { name: "Accept version 1" }).click();
    await expect(page.getByText(/accepted by web/)).toBeVisible();
    if (id === "FT-1") await shot("07a-spec-accepted");
  }
});

test("4c. spec: keyboard review (J and K move, C confirms, E edits, R rejects) and never fires while typing", async () => {
  // The rail has caught up: every spec is accepted, so the PRD is the next thing to do.
  await page.goto(`${projectUrl}/spec`);
  const rail = page.getByRole("navigation", { name: "Project steps" });
  await expect(rail.getByRole("link", { name: "Spec", exact: true })).toHaveAttribute("data-state", "done");
  await expect(rail.getByRole("link", { name: "Spec", exact: true })).toHaveAccessibleDescription(/5 of 5 accepted/);
  await expect(rail.getByRole("link", { name: "PRD", exact: true })).toHaveAttribute("data-state", "current");

  // A second version of FT-1 is a fresh spec with everything waiting. (The accepted first version still stands for the PRD.)
  await page.getByRole("navigation", { name: "Features with a spec" }).getByRole("button", { name: /^FT-1 / }).click();
  await page.getByRole("button", { name: "Write a new version" }).click();
  await expect(page.getByText("Version 2", { exact: true })).toBeVisible();
  const accept = page.getByRole("button", { name: /^Accept version 2/ });
  await expect(accept).toBeDisabled();
  const open = async () => Number((await accept.textContent())!.match(/\((\d+) items? open\)/)![1]);
  const before = await open(); // "Accept version 2 (24 items open)": the button says how many are left

  // Each feature's pill shows its spec's state. FT-1's newest spec has everything waiting, the other four are accepted.
  const pills = page.getByRole("navigation", { name: "Features with a spec" });
  await expect(pills.getByRole("button", { name: /^FT-1 · \d+ open$/ })).toBeVisible();
  await expect(pills.getByRole("button", { name: "FT-4 · accepted" })).toBeVisible();
  // The main view has no "waiting" line and no cost. One row sums up the checks, and opens to the detail.
  await expect(page.getByText(/Waiting for you|Checker cost/)).toHaveCount(0);
  const quality = page.getByRole("button", { name: /^Quality checks: 5 of 5 passed, \d+ lines? demoted$/ });
  await expect(quality).toHaveAttribute("aria-expanded", "false");
  await expect(page.getByLabel("Spec code checks")).toHaveCount(0);
  await quality.click();
  await expect(page.getByLabel("Spec code checks")).toContainText("pass");
  await expect(page.getByText(/Checker cost \$/)).toBeVisible(); // the cost lives inside the detail
  await quality.click();
  await expect(page.getByLabel("Spec code checks")).toHaveCount(0);
  // At 1280 by 900 the first spec lines are on screen without scrolling.
  await page.evaluate(() => window.scrollTo(0, 0));
  const firstLines = page.locator("[data-testid^='line-']");
  await expect(firstLines.nth(0)).toBeInViewport({ ratio: 1 });
  await expect(firstLines.nth(1)).toBeInViewport({ ratio: 1 });

  // The four counters are on the page, one for each kind of line.
  for (const kind of ["decision", "question", "check", "default"]) await expect(page.getByTestId(`counter-${kind}`)).toBeVisible();
  // The shortcuts are listed in the evidence panel.
  const panel = page.getByRole("complementary", { name: "Evidence" });
  await expect(panel.getByLabel("Keyboard shortcuts")).toContainText("confirm");

  const lines = page.locator("[data-testid^='line-'][data-status='pending']:not([data-weight='default'])");
  const selected = page.locator("[data-testid^='line-'][data-selected='true']");
  await expect(selected).toHaveCount(0);

  // J picks the first line you can act on, and the panel shows it and what it rests on.
  await page.keyboard.press("j");
  await expect(selected).toHaveCount(1);
  const first = await selected.getAttribute("data-testid");
  expect(first).toBe(await lines.first().getAttribute("data-testid"));
  await expect(panel.getByLabel("Selected line")).toBeVisible();
  await expect(panel.getByLabel("Selected line")).toContainText(/Proposed|Demoted/);
  // J again moves down, K moves back up, and K at the top stays at the top.
  await page.keyboard.press("j");
  expect(await selected.getAttribute("data-testid")).not.toBe(first);
  await page.keyboard.press("k");
  expect(await selected.getAttribute("data-testid")).toBe(first);
  await page.keyboard.press("k");
  expect(await selected.getAttribute("data-testid")).toBe(first);

  // C confirms the picked line.
  await page.keyboard.press("c");
  await expect(page.getByTestId(first!)).toHaveAttribute("data-status", "confirmed");
  await expect.poll(open).toBe(before - 1);

  // E opens the line for editing. Typing j, c, e, r into the field is typing: no shortcut fires, and nothing is saved.
  await page.keyboard.press("j");
  const second = (await selected.getAttribute("data-testid"))!;
  expect(second).not.toBe(first);
  await page.keyboard.press("e");
  const field = page.getByLabel(`Your words for ${second.replace("line-", "")}`);
  await expect(field).toBeFocused();
  await field.fill("");
  await page.keyboard.type("jcker kept as typed");
  await expect(field).toHaveValue("jcker kept as typed");
  await expect(page.getByTestId(second)).toHaveAttribute("data-status", "pending");
  expect(await selected.getAttribute("data-testid")).toBe(second);
  await page.keyboard.press("Escape"); // leaves the field without saving
  await expect(field).toHaveCount(0);
  await expect(page.getByTestId(second)).toHaveAttribute("data-status", "pending");

  // R opens the reason field. Escape closes it.
  await page.keyboard.press("r");
  const reason = page.getByLabel(`Reason for rejecting ${second.replace("line-", "")}`);
  await expect(reason).toBeFocused();
  await page.keyboard.type("rrr");
  await expect(reason).toHaveValue("rrr");
  await page.keyboard.press("Escape");
  await expect(reason).toHaveCount(0);
  await expect(page.getByTestId(second)).toHaveAttribute("data-status", "pending");

  // A shortcut with Ctrl held is the browser's, not ours.
  await page.keyboard.press("Control+c");
  await expect(page.getByTestId(second)).toHaveAttribute("data-status", "pending");

  // R with the line picked rejects it with a reason, from the keyboard alone.
  await page.keyboard.press("r");
  await page.keyboard.type("Not for the first release");
  await page.getByRole("button", { name: "Confirm reject" }).click();
  await expect(page.getByTestId(second)).toHaveAttribute("data-status", "rejected");
  await expect.poll(open).toBe(before - 2);

  // Pick a line to leave the panel showing something, then take the light picture.
  await page.keyboard.press("j");
});

test("4d. theme: light by default, the toggle switches to dark, and the choice is kept in this browser", async () => {
  await page.goto(`${projectUrl}/spec`);
  const html = page.locator("html");
  const toggle = page.getByRole("switch", { name: "Dark theme" });
  const background = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor);

  await expect(html).not.toHaveClass(/dark/);
  await expect(toggle).toHaveAttribute("aria-checked", "false");
  expect(await background()).toBe("rgb(246, 246, 243)"); // --bg, light

  await page.getByRole("navigation", { name: "Features with a spec" }).getByRole("button", { name: /^FT-1 / }).click();
  await page.keyboard.press("j");
  await toggle.click();
  await expect(html).toHaveClass(/dark/);
  await expect(toggle).toHaveAttribute("aria-checked", "true");
  expect(await background()).toBe("rgb(14, 17, 22)"); // --bg, dark
  expect(await page.evaluate(() => localStorage.getItem("specwright-theme"))).toBe("dark");

  // The choice stays across a reload, and on another page, with no white flash first (the script in <head> sets it).
  await page.reload();
  await expect(html).toHaveClass(/dark/);
  await page.goto(`${projectUrl}/prd`);
  await expect(html).toHaveClass(/dark/);

  // And back to light.
  await page.getByRole("switch", { name: "Dark theme" }).click();
  await expect(html).not.toHaveClass(/dark/);
  await page.reload();
  await expect(html).not.toHaveClass(/dark/);
  expect(await background()).toBe("rgb(246, 246, 243)");
});

test("4e. narrow screen: the rail becomes a top bar and the evidence panel a drawer", async () => {
  await page.setViewportSize({ width: 390, height: 844 });
  try {
    await page.goto(`${projectUrl}/spec`);
    const bar = page.getByRole("banner");
    const box = (await bar.boundingBox())!;
    expect(box.y).toBe(0); // on top of the page, not at its left
    expect(box.width).toBeGreaterThan(380);
    await expect(page.getByRole("navigation", { name: "Project steps" }).getByRole("link", { name: "PRD", exact: true })).toBeVisible();
    await expect(page.getByRole("complementary", { name: "Evidence" })).toBeHidden(); // no docked panel
    // No sideways scrolling: the page fits the screen.
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);

    // A citation chip opens the same panel as a drawer.
    await page.getByRole("navigation", { name: "Features with a spec" }).getByRole("button", { name: /^FT-1 / }).click();
    const chip = page.locator("[data-testid^='line-'] button.font-mono").first();
    const id = (await chip.textContent())!;
    await chip.click();
    const drawer = page.getByRole("dialog");
    await expect(drawer).toContainText("Evidence");
    await expect(drawer.getByLabel(`Evidence ${id}`)).toBeVisible(); // the chip's own item, in full
    await shot("34-spec-narrow", { fullPage: false });
    await page.keyboard.press("Escape");
    await expect(drawer).toBeHidden();
  } finally {
    await page.setViewportSize({ width: 1280, height: 900 });
  }
});

test("4f. spec: 'Show only items for me' hides the evidence and feature lines and nothing else", async () => {
  await page.goto(`${projectUrl}/spec`);
  await page.getByRole("navigation", { name: "Features with a spec" }).getByRole("button", { name: /^FT-1 / }).click();
  const evidence = page.locator("[data-testid^='line-'][data-status='none']");
  await expect(evidence.first()).toBeVisible(); // this spec has evidence lines
  const proposals = page.locator("[data-testid^='line-'][data-weight='decision'], [data-testid^='line-'][data-weight='question'], [data-testid^='line-'][data-weight='check']");
  const before = await proposals.count();
  const counter = await page.getByTestId("counter-decision").textContent();

  const toggle = page.getByRole("checkbox", { name: /Show only items for me/ });
  await expect(toggle).not.toBeChecked();
  await toggle.click();
  await expect(toggle).toBeChecked();
  await expect(evidence).toHaveCount(0);
  await expect(page.getByText(/lines? hidden/)).toBeVisible();
  // What a person acts on is all still there, and so are the counters.
  await expect(proposals).toHaveCount(before);
  await expect(page.getByTestId("counter-decision")).toHaveText(counter!);
  await expect(proposals.first()).toBeVisible();
  // It stays on when you move to another feature.
  await page.getByRole("navigation", { name: "Features with a spec" }).getByRole("button", { name: /^FT-4 / }).click();
  await expect(toggle).toBeChecked();
  await expect(evidence).toHaveCount(0);

  await toggle.click();
  await expect(evidence.first()).toBeVisible();
});

test("5. PRD: generate, open a citation, read the checks, accept", async () => {
  await page.goto(`${projectUrl}/prd`);
  await expect(page.getByText("No PRD yet")).toBeVisible();
  await page.getByRole("button", { name: "Generate PRD" }).click();
  const doc = page.getByLabel("Rendered PRD");
  await expect(doc).toContainText("Problem statement");
  // Built by code from the five accepted specs: the PM's decisions as plain statements, the rejected ones dropped.
  await expect(doc).toContainText("Functional specification");
  await expect(doc).toContainText("Cancelling inside two hours keeps the slot for the clinic.");
  await expect(doc).not.toContainText("Not for the first release");
  await expect(page.getByText(/8 of 8 code checks passed/)).toBeVisible();
  await page.getByText(/^Checks:/).click(); // the checks sit in one row that is closed while all is well
  await expect(page.getByText("No flagged sentences")).toBeVisible();

  // The document view (Session 35): a citation is a number, numbered in reading order, and the margin lists the items in that order.
  const panel = page.getByRole("complementary", { name: "Evidence" });
  const list = panel.getByLabel("Cited items").getByRole("listitem");
  const firstCite = doc.locator("[data-cite]").first();
  await expect(firstCite).toHaveText("1");
  await expect(list.first()).toContainText((await firstCite.getAttribute("data-cite"))!);
  const distinct = await doc.locator("[data-cite]").evaluateAll((els) => new Set(els.map((e) => e.getAttribute("data-cite"))).size);
  await expect(list).toHaveCount(distinct);
  expect((await doc.evaluate((el) => el.querySelector(".prose-doc")!.getBoundingClientRect().width))).toBeLessThanOrEqual(720); // a reading column
  await expect(doc.getByText("PM decision", { exact: true }).first()).toBeVisible(); // lines the PM confirmed are marked

  // A citation opens the evidence behind it. An answer comes with the question asked just before it.
  await doc.getByRole("button", { name: "M08-T034", exact: true }).first().click();
  // On the PRD tab the panel sits beside the page (a drawer only on a narrow screen).
  await expect(panel).toContainText("M08-T034");
  await expect(panel).toContainText("Question asked just before this answer");
  await shot("06-prd-citation", { fullPage: false });
  await panel.getByRole("button", { name: "Back to the list of cited items" }).click();
  await expect(list.first()).toBeVisible();

  await page.getByRole("button", { name: "Accept version 1" }).click();
  await expect(page.getByText(/accepted by web/)).toBeVisible();
  await shot("07-prd");
});

test("5b. PRD: a flagged sentence shows in the checker panel and blocks accepting", async () => {
  // Switch the scripted models to the PRD as first written, with the one sentence the real checker flagged.
  await page.request.post(`${API}/__replay/flag-prd`, { data: { on: true } });
  try {
    await page.goto(`${projectUrl}/prd`);
    await page.getByRole("button", { name: "Write a new version" }).click();
    await expect(page.getByText("Version 2", { exact: true })).toBeVisible();
    // A flagged sentence opens the checks row by itself, so it can't be missed.
    const panel = page.getByRole("region", { name: "Citation checker" });
    await expect(panel).toContainText("one in five reminders going out more than an hour after");
    await expect(panel).toContainText("SMS provider logs, not a support log");
    await expect(panel).toContainText("summary.3");
    await expect(page.getByText(/8 of 8 code checks passed/)).toBeVisible();

    // The API refuses to accept a version that still has an unresolved flag, and the page says why.
    await page.getByRole("button", { name: "Accept version 2" }).click();
    await expect(page.getByText(/Unresolved checker flag on summary\.3/)).toBeVisible();
    await expect(page.getByRole("button", { name: "Accept version 2" })).toBeVisible();
    await shot("07b-prd-flagged");
  } finally {
    await page.request.post(`${API}/__replay/flag-prd`, { data: { on: false } });
  }
});

test("6. design: generate and read the screens and Mermaid flows", async () => {
  await page.goto(`${projectUrl}/design`);
  await expect(page.getByText("No design yet")).toBeVisible();
  await page.getByRole("button", { name: "Generate design" }).click();
  await expect(page.getByLabel("Rendered design")).toContainText("Design spec, version 1");
  await expect(page.getByText("Code checks 8 of 8 passed")).toBeVisible();
  await expect(page.getByTestId("mermaid").first()).toBeVisible();
  await expect(page.getByText("11 screens, 20 flows")).toBeVisible();
  await expect(page.getByTestId("mermaid")).toHaveCount(20); // one diagram per flow, each drawn when it scrolls into the page
  // Accepting is the PM's sign-off (ADR 0039). The replayed design has no failed check and no critic flag, so it goes through,
  // and the button goes away. The prototype builder starts only from an accepted design.
  await expect(page.getByText("not accepted", { exact: true })).toBeVisible(); // exact: the stage rail says "v1, not accepted" too
  await page.getByRole("button", { name: "Accept version 1" }).click();
  await expect(page.getByText(/accepted by web/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Accept version 1" })).toHaveCount(0);
  await shot("08-design");
});

test("6b. prototype: the Build button is off, with the reason, until a design is accepted", async () => {
  // "Inputs demo" (test 2b) has files but no design.
  await page.goto("/projects/inputs-demo/prototype");
  await expect(page.getByRole("button", { name: "Build prototype" })).toBeDisabled();
  await expect(page.getByText("There is no design yet. Write one on the Design tab, then accept it.")).toBeVisible();
  await expect(page.locator("iframe")).toHaveCount(0);
});

test("7. prototype: build, read the report, click a tagged button and follow it back to the evidence", async () => {
  await page.goto(`${projectUrl}/prototype`);
  await expect(page.getByText("No prototype yet")).toBeVisible();
  await page.getByRole("button", { name: "Build prototype" }).click();

  // The report sits above the iframe: the build's numbers, the five code checks, the click-through and the repair rounds. (The scripted
  // server copies a saved real build: run 1 of the v2 prototype eval, built with the repair loop on. Its first build had 1 dead link and one repair round fixed it.)
  await expect(page.getByText("ready", { exact: true })).toBeVisible();
  await expect(page.getByText("Code checks 5 of 5 passed")).toBeVisible();
  await expect(page.getByLabel("Build numbers")).toContainText("20 turns");
  await expect(page.getByLabel("Build numbers")).toContainText("$0.78");
  const checks = page.getByLabel("Prototype code checks");
  await expect(checks).toContainText("no_external_calls");
  await expect(checks.getByRole("listitem").filter({ hasText: "traceability" })).toContainText("pass");
  await expect(page.getByLabel("Click-through")).toContainText("20 of 20 flows completed, 0 dead links");
  await expect(page.getByText("Repair loop: 1 round")).toBeVisible();
  await expect(page.getByTestId("round-0")).toContainText("First build");
  await expect(page.getByTestId("round-1")).toContainText("kept");
  // The vision check's flags are advice: listed on the tab with their reasons, and the status above stays `ready`.
  await expect(page.getByText("Vision check: 18 flags")).toBeVisible();
  await expect(page.getByLabel("Vision check note")).toContainText("Advice only");
  await expect(page.getByTestId("vision-flag")).toHaveCount(18);

  // The prototype is in a sandboxed iframe: scripts may run, and nothing else is allowed.
  const frame = page.locator("iframe[title='Prototype']");
  await expect(frame).toHaveAttribute("sandbox", "allow-scripts");
  const proto = page.frameLocator("iframe[title='Prototype']");
  await expect(proto.getByText("Messages", { exact: true }).first()).toBeVisible(); // the built app drew itself
  await shot("09-prototype", { fullPage: false });

  // A click on a tagged button opens the traceability panel: the story, the criterion and the evidence behind it.
  await proto.locator('[data-step="FT-1.S1:1"]').first().click();
  const panel = page.getByRole("dialog");
  await expect(panel.getByLabel("Stories")).toContainText("FT-1.S1");
  await expect(panel.getByLabel("Acceptance criteria")).toContainText("Given");
  const evidence = panel.getByLabel("Evidence behind it");
  await expect(evidence).toBeVisible();
  await expect(evidence.locator("[data-testid^='trace-evidence-']").first()).toContainText(/\S{20}/); // a real line from an upload
  await shot("10-prototype-trace", { fullPage: false });
  await page.keyboard.press("Escape");
  await expect(panel).toBeHidden();

  // The prototype still works as a prototype: the click also moved it on to the next screen.
  await expect(proto.locator("[data-screen]").first()).toBeVisible();
});

test("7b. prototype: a build that needs review shows its repair rounds, an undone round and what is still wrong", async () => {
  // This record is MADE UP for the test (the saved real build is `ready`). It checks only how the tab shows a build the gate did not pass.
  const standing = (failures: number, dead: number, flows: number) => ({ checks_passed: 5, checks_total: 5, click_through_ran: true, dead_links: dead, missing_steps: 0, flows_completed: flows, flows_total: 20, failures });
  await page.route("**/api/projects/inputs-demo/prototype", (route) =>
    route.fulfill({
      json: {
        project_id: "inputs-demo", design_version: 1, status: "needs_review", started_at: "2026-12-08T10:00:00Z", finished_at: "2026-12-08T10:05:00Z", error: null, url: null,
        report: {
          outcome: "finished", turns: 24, cost_usd: 1.41, duration_s: 330, max_turns: 40, max_cost_usd: 3, denied: [],
          checks: [{ name: "build", passed: true, problems: [] }],
          click_through: { ran: true, error: null, flows_total: 20, flows_completed: 18, steps_total: 95, steps_ok: 93, dead_links: 2, missing_steps: 0 },
          rounds: [
            { round: 0, before: null, after: standing(5, 3, 17), kept: true, reason: "", failures_sent: 0, turns: 14, tool_calls: 13, cost_usd: 0.7, duration_s: 150, stop_reason: "success", error: null },
            { round: 1, before: standing(5, 3, 17), after: standing(2, 2, 18), kept: true, reason: "Failures dropped from 5 to 2 and nothing new broke.", failures_sent: 5, turns: 6, tool_calls: 6, cost_usd: 0.4, duration_s: 90, stop_reason: "success", error: null },
            { round: 2, before: standing(2, 2, 18), after: standing(3, 2, 18), kept: false, reason: "1 thing(s) that were fine now fail (criterion:FT-1.AC2). Restored the build from before the round.", failures_sent: 2, turns: 4, tool_calls: 4, cost_usd: 0.31, duration_s: 60, stop_reason: "success", error: null },
          ],
          failures: [{ key: "step:FT-1.S1:3", kind: "dead_link", id: "FT-1.S1:3", detail: "on SC-4, should go to SC-5. something covers it: a modal intercepts pointer events" }],
          repair_skipped: "",
        },
      },
    }),
  );
  await page.goto("/projects/inputs-demo/prototype");
  await expect(page.getByText("needs review", { exact: true })).toBeVisible();
  await expect(page.getByLabel("Click-through")).toContainText("18 of 20 flows completed, 2 dead links");
  await expect(page.getByText("Repair loop: 2 rounds")).toBeVisible();
  const rounds = page.getByLabel("Build rounds");
  await expect(rounds.getByTestId("round-1")).toContainText("5 to 2");
  await expect(rounds.getByTestId("round-1")).toContainText("kept");
  await expect(rounds.getByTestId("round-2")).toContainText("undone");
  await expect(rounds.getByTestId("round-2")).toContainText("Restored the build from before the round");
  await expect(page.getByLabel("Remaining failures")).toContainText("FT-1.S1:3");
  await expect(page.getByLabel("Remaining failures")).toContainText("something covers it");
  await page.unroute("**/api/projects/inputs-demo/prototype");
});


test("7c. prototype: built from an older design says so at the top and in its status, instead of ready", async () => {
  // MADE UP records: the PRD is accepted, design v2 is accepted, and the prototype was built from design v1. Nothing in the
  // scripted path reaches this state, so it is served by hand for "inputs-demo", like 7b.
  const summary = (version: number) => ({ version, prd_version: 1, screens: 1, checks_passed: 8, criteria_flagged: 0, accepted: true });
  const routes = {
    prd: { project_id: "inputs-demo", version: 1, accepted: true, feature_ids: [], citations: { findings: [] }, prd: {}, history: [] },
    design: { project_id: "inputs-demo", version: 2, prd_version: 1, accepted: true, review: { flagged: [] }, history: [summary(1), summary(2)] },
    prototype: { project_id: "inputs-demo", design_version: 1, status: "ready", started_at: "2026-12-10T00:00:00Z", finished_at: "2026-12-10T00:05:00Z", url: null, error: null, report: null, vision: null },
  };
  for (const [name, json] of Object.entries(routes)) await page.route(`**/api/projects/inputs-demo/${name}`, (route) => route.fulfill({ json }));
  try {
    await page.goto("/projects/inputs-demo/prototype");
    await expect(page.getByTestId("stale-note")).toHaveText("Built from an older design");
    await expect(page.getByText("Built from an older design", { exact: true })).toHaveCount(2); // the note, and the status that was "ready"
    await expect(page.getByText("ready", { exact: true })).toHaveCount(0);
    await expect(page.getByText("Built from design version 1")).toBeVisible();
  } finally {
    for (const name of Object.keys(routes)) await page.unroute(`**/api/projects/inputs-demo/${name}`);
  }
});


// Session 35: every tab, in both themes, at desktop width and at 390px. The pages must fit the screen, and the pictures go in the PR.
const TABS = ["inputs", "problems", "features", "spec", "prd", "design", "prototype"];

test("8. every tab fits a 390px screen, light and dark", async () => {
  await page.setViewportSize({ width: 390, height: 844 });
  try {
    for (const theme of ["light", "dark"]) {
      await page.evaluate((t) => localStorage.setItem("specwright-theme", t), theme);
      for (const url of ["/", ...TABS.map((t) => `${projectUrl}/${t}`)]) {
        await page.goto(url);
        await page.waitForLoadState("networkidle");
        const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
        expect(over, `${url} (${theme}) is wider than the screen by ${over}px`).toBeLessThanOrEqual(0);
      }
    }
  } finally {
    await page.evaluate(() => localStorage.setItem("specwright-theme", "light"));
    await page.setViewportSize({ width: 1280, height: 900 });
  }
});

test("9. screenshots: every tab in both themes", async () => {
  for (const theme of ["light", "dark"]) {
    await page.evaluate((t) => localStorage.setItem("specwright-theme", t), theme);
    for (const tab of TABS) {
      await page.goto(`${projectUrl}/${tab}`);
      await expect(page.getByRole("heading", { level: 2 }).first()).toBeVisible();
      await page.waitForLoadState("networkidle");
      // Pick one line where there is one, so the evidence panel has something in it.
      if (tab === "problems") await page.getByTestId("problem-PR-1").getByRole("heading").click();
      if (tab === "features") await page.locator("[data-testid^='story-']").first().click();
      if (tab === "spec") await page.keyboard.press("j");
      if (tab === "prd") {
        // By now PRD v2 is written and not accepted, so Design is locked. The prototype built from the old design must not show a tick.
        const rail = page.getByRole("navigation", { name: "Project steps" });
        await expect(rail.getByRole("link", { name: "Design", exact: true })).toHaveAttribute("data-state", "locked");
        await expect(rail.getByRole("link", { name: "Prototype", exact: true })).toHaveAttribute("data-state", "review");
        await expect(rail.getByRole("link", { name: "Prototype", exact: true })).toHaveAccessibleDescription(/Built from an older design/);
      }
      // Design is locked here only because the PRD was rewritten. Every stage was still made from the current version of its input,
      // so no page says "older", and the Prototype page keeps its own status (the rail's own wording was asserted above).
      await expect(page.getByTestId("stale-note")).toHaveCount(0);
      if (tab === "prototype") await expect(page.getByText("ready", { exact: true })).toBeVisible();
      await shot(`35-${tab}-${theme}`, { fullPage: false });
    }
  }
  await page.evaluate(() => localStorage.setItem("specwright-theme", "light"));
});
