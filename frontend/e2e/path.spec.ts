import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

// The whole path, clicked through in a real browser against the real API. The models are scripted: they replay saved
// CareSlot eval runs (backend/tests/replay.py), so the problems, features, PRD and design on screen are real model output.
// The screenshots land in docs/screenshots/ for the README.

const DATASET = path.resolve(__dirname, "../../evals/datasets/clinic_mixed_v1.1/files");
const SHOTS = path.resolve(__dirname, "../../docs/screenshots");
const FILES = fs.readdirSync(DATASET).sort().map((f) => path.join(DATASET, f));

// The five features the saved PRD run was written from.
const ACCEPT = ["FT-1", "FT-4", "FT-5", "FT-8", "FT-13"];

async function shot(name: string, opts: { fullPage?: boolean } = {}) {
  // Let a sliding panel or a fade finish first, or the picture catches it half way.
  await page.evaluate(() => Promise.all(document.getAnimations().map((a) => a.finished.catch(() => null))));
  fs.mkdirSync(SHOTS, { recursive: true });
  await page.screenshot({ path: path.join(SHOTS, `${name}.png`), fullPage: opts.fullPage ?? true });
}

test.describe.configure({ mode: "serial" });

// One browser page for the whole path, like one person using the app. The problems you tick on one screen are kept in
// this browser's local storage, and the Features screen reads them from there.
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
  await expect(page.getByRole("link", { name: /CareSlot clinic app/ })).toContainText("0 files");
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

test("5. PRD: generate, open a citation, read the checks, accept", async () => {
  await page.goto(`${projectUrl}/prd`);
  await expect(page.getByText("No PRD yet")).toBeVisible();
  await page.getByRole("button", { name: "Generate PRD" }).click();
  const doc = page.getByLabel("Rendered PRD");
  await expect(doc).toContainText("Problem statement");
  await expect(page.getByText("Code checks 7 of 7 passed")).toBeVisible();
  await expect(page.getByText("No flagged sentences")).toBeVisible();

  // A citation opens the evidence behind it. An answer comes with the question asked just before it.
  await doc.getByRole("button", { name: "M08-T034", exact: true }).first().click();
  const panel = page.getByRole("dialog");
  await expect(panel).toContainText("M08-T034");
  await expect(panel).toContainText("Question asked just before this answer");
  await shot("06-prd-citation", { fullPage: false });
  await page.keyboard.press("Escape");
  await expect(panel).toBeHidden();

  await page.getByRole("button", { name: "Accept version 1" }).click();
  await expect(page.getByText(/accepted by web/)).toBeVisible();
  await shot("07-prd");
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
  await shot("08-design");
});
