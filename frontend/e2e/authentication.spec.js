import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";

const axeSource = readFileSync(
  new URL("../node_modules/axe-core/axe.min.js", import.meta.url),
  "utf8",
);

async function mockWorkspace(page) {
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        name: "Workspace User",
        email: "person@example.com",
        active_tenant_id: "tenant-1",
      }),
    }),
  );
  await page.route("**/api/v1/tenants", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: "[]" }),
  );
  await page.route("**/api/v1/projects", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify([
        { id: "p1", name: "Demo Project", description: "Sample project" },
      ]),
    }),
  );
  await page.route("**/api/v1/workflows", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: "[]" }),
  );
  await page.route("**/api/v1/agents", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: "[]" }),
  );
}

test("unauthenticated user can open the registration form", async ({
  page,
}) => {
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({
      status: 401,
      contentType: "application/json",
      body: '{"detail":"Unauthorized"}',
    }),
  );
  await page.route("**/api/v1/auth/refresh", (route) =>
    route.fulfill({
      status: 401,
      contentType: "application/json",
      body: '{"detail":"Unauthorized"}',
    }),
  );

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "JKAIVerse" })).toBeVisible();
  await page.getByRole("button", { name: "Need an account? Register" }).click();

  await expect(page.getByLabel("Name")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Create account" }),
  ).toBeVisible();
});

test("mobile workspace supports route search and passes an axe audit", async ({
  page,
}) => {
  await mockWorkspace(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Welcome back," }),
  ).toBeVisible();

  const noHorizontalOverflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth <=
      document.documentElement.clientWidth,
  );
  expect(noHorizontalOverflow).toBe(true);

  await page.addScriptTag({ content: axeSource });
  const violations = await page.evaluate(async () => {
    const result = await window.axe.run(document, {
      runOnly: {
        type: "tag",
        values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "best-practice"],
      },
    });
    return result.violations.map(({ id, impact, nodes }) => ({
      id,
      impact,
      targets: nodes.map((node) => node.target),
    }));
  });
  expect(violations).toEqual([]);

  await page.getByRole("button", { name: "Open navigation" }).click();
  await page
    .getByRole("navigation", { name: "Primary navigation" })
    .getByRole("button", { name: "Workflows", exact: true })
    .click();
  await expect(page.getByRole("heading", { name: "Workflows" })).toBeVisible();

  await page.keyboard.press("Control+k");
  await page
    .getByRole("combobox", { name: "Search pages and projects" })
    .fill("agents");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Agents" })).toBeVisible();
});
