import { test, expect } from "@playwright/test";

// The public demo (Session 30, ADR 0044), clicked through in a real browser. The API is backend/app/demo/server.py: the real API,
// answering from saved runs, read only, with no keys on the machine. No model is called. Run with `npm run e2e:demo`.
const MSG = "Run Specwright locally to try this with your own inputs";

test("the public demo: a visitor can click through every tab of CareSlot and nothing writes", async ({ page }) => {
  const errors: string[] = [];
  page.on("console", (m) => { if (m.type() === "error" && !/403|404/.test(m.text())) errors.push(m.text()); });
  page.on("pageerror", (e) => errors.push(String(e)));
  const writes: string[] = [];
  page.on("response", (r) => { if (r.request().method() !== "GET" && r.status() !== 403) writes.push(`${r.request().method()} ${r.url()} ${r.status()}`); });

  await page.goto("/");
  await expect(page.getByRole("note", { name: "Public demo" })).toContainText(MSG);
  await page.getByRole("link", { name: /CareSlot/ }).click();

  // Inputs: 11 files, upload button explains itself and opens no file dialog
  await expect(page.getByRole("cell", { name: "ready", exact: true })).toHaveCount(11);
  await page.getByRole("button", { name: "Upload files" }).click();
  await expect(page.locator('[data-slot="alert"]')).toContainText(MSG);
  await expect(page.locator('[data-slot="alert"]').getByRole("link", { name: "Open the README" })).toHaveAttribute("href", /#run-it-yourself/);

  // Problems: 13, selection write is refused, synthesis button says why
  await page.getByRole("link", { name: "Problems" }).click();
  await expect(page.getByTestId("problem-PR-13")).toBeVisible();
  await page.getByRole("button", { name: "Run synthesis again" }).click();
  await expect(page.locator('[data-slot="alert"]')).toContainText(MSG);
  await page.getByRole("button", { name: "Run critic" }).click();
  await expect(page.locator('[data-slot="alert"]')).toContainText(MSG);

  // Features
  await page.getByRole("link", { name: "Features" }).click();
  await expect(page.getByTestId("feature-FT-1")).toBeVisible();

  // Spec: reviewed and accepted in the saved demo, proposed lines marked, and writing a new one is refused
  await page.getByRole("link", { name: "Spec", exact: true }).click();
  await expect(page.getByRole("navigation", { name: "Features with a spec" }).getByRole("button")).toHaveCount(5);
  await expect(page.getByText(/accepted by demo/)).toBeVisible();
  await expect(page.locator("[data-testid^='line-'][data-weight='decision']").first()).toContainText("proposed");
  await page.getByRole("button", { name: "Write a new version" }).click();
  await expect(page.locator('[data-slot="alert"]')).toContainText(MSG);

  // PRD: open a citation
  await page.getByRole("link", { name: "PRD" }).click();
  await expect(page.getByText("Accepted").first()).toBeVisible();
  await page.getByRole("button", { name: "M08-T034", exact: true }).first().click();
  await expect(page.getByRole("dialog")).toContainText(/\S{20}/);
  await page.keyboard.press("Escape");

  // Design
  await page.getByRole("link", { name: "Design" }).click();
  await expect(page.getByText("SC-1").first()).toBeVisible();

  // Prototype: the iframe loads, a tagged click opens the trace panel
  await page.getByRole("link", { name: "Prototype" }).click();
  const frame = page.frameLocator("iframe[title='Prototype']");
  await expect(frame.locator('[data-step="FT-1.S1:1"]').first()).toBeVisible();
  await frame.locator('[data-step="FT-1.S1:1"]').first().click();
  const panel = page.getByRole("dialog");
  await expect(panel.locator("[data-testid^='trace-evidence-']").first()).toContainText(/\S{20}/);
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: /Build prototype|Build again|Rebuild/ }).first()).toBeVisible();
  await page.getByRole("button", { name: /Build prototype|Build again|Rebuild/ }).first().click();
  await expect(page.locator('[data-slot="alert"]')).toContainText(MSG);

  expect(writes).toEqual([]);
  expect(errors).toEqual([]);
});

test("Ledgerly shows inputs and problems, and says why the rest is empty", async ({ page }) => {
  await page.goto(`/projects/ledgerly/problems`);
  await expect(page.getByText("Ledgerly stops at Problems in this demo")).toBeVisible();
  await expect(page.getByTestId("problem-PR-10")).toBeVisible();
  for (const tab of ["features", "spec", "prd", "design", "prototype"]) {
    await page.goto(`/projects/ledgerly/${tab}`);
    await expect(page.getByRole("note", { name: "Public demo" })).toBeVisible();
    await expect(page.locator("main, section").first()).toBeVisible();
  }
});
