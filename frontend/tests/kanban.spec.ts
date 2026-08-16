import { expect, test, type Page } from "@playwright/test";

const useExternalServer = process.env.PLAYWRIGHT_EXTERNAL_SERVER === "1";

type Board = {
  columns: Array<{ id: string; title: string; cardIds: string[] }>;
  cards: Record<string, { id: string; title: string; details: string }>;
};

const createSeedBoard = (): Board => ({
  columns: [
    { id: "col-backlog", title: "Backlog", cardIds: ["card-1", "card-2"] },
    { id: "col-discovery", title: "Discovery", cardIds: ["card-3"] },
    { id: "col-progress", title: "In Progress", cardIds: ["card-4", "card-5"] },
    { id: "col-review", title: "Review", cardIds: ["card-6"] },
    { id: "col-done", title: "Done", cardIds: ["card-7", "card-8"] },
  ],
  cards: {
    "card-1": {
      id: "card-1",
      title: "Align roadmap themes",
      details: "Draft quarterly themes with impact statements and metrics.",
    },
    "card-2": {
      id: "card-2",
      title: "Gather customer signals",
      details: "Review support tags, sales notes, and churn feedback.",
    },
    "card-3": {
      id: "card-3",
      title: "Prototype analytics view",
      details: "Sketch initial dashboard layout and key drill-downs.",
    },
    "card-4": {
      id: "card-4",
      title: "Refine status language",
      details: "Standardize column labels and tone across the board.",
    },
    "card-5": {
      id: "card-5",
      title: "Design card layout",
      details: "Add hierarchy and spacing for scanning dense lists.",
    },
    "card-6": {
      id: "card-6",
      title: "QA micro-interactions",
      details: "Verify hover, focus, and loading states.",
    },
    "card-7": {
      id: "card-7",
      title: "Ship marketing page",
      details: "Final copy approved and asset pack delivered.",
    },
    "card-8": {
      id: "card-8",
      title: "Close onboarding sprint",
      details: "Document release notes and share internally.",
    },
  },
});

test.beforeEach(async ({ page, request }) => {
  let boardState: Board = createSeedBoard();

  await page.route("**/api/ai/board/user", async (route) => {
    const method = route.request().method();
    if (method !== "POST") {
      await route.fulfill({ status: 405 });
      return;
    }

    const body = route.request().postData();
    const payload = body ? (JSON.parse(body) as { message?: string }) : {};
    const message = (payload.message ?? "").toLowerCase();

    if (message.includes("release checklist")) {
      const cardId = "card-ai-release";
      boardState = {
        ...boardState,
        cards: {
          ...boardState.cards,
          [cardId]: {
            id: cardId,
            title: "Release checklist",
            details: "Added from AI chat",
          },
        },
        columns: boardState.columns.map((column) => (column.id === "col-backlog" ? { ...column, cardIds: [...column.cardIds, cardId] } : column)),
      };

      await route.fulfill({
        status: 200,
        body: JSON.stringify({
          assistantMessage: "Added Release checklist in Backlog.",
          boardUpdate: {
            operations: [{ op: "create_card", cardId }],
          },
          board: boardState,
          metadata: {
            provider: "openrouter",
            model: "openai/gpt-oss-120b",
            requestId: "e2e-ai-request",
          },
        }),
        contentType: "application/json",
      });
      return;
    }

    await route.fulfill({
      status: 200,
      body: JSON.stringify({
        assistantMessage: "No board changes needed.",
        boardUpdate: null,
        board: boardState,
        metadata: {
          provider: "openrouter",
          model: "openai/gpt-oss-120b",
          requestId: "e2e-ai-request-noop",
        },
      }),
      contentType: "application/json",
    });
  });

  if (useExternalServer) {
    const response = await request.put("/api/board/user", {
      data: boardState,
    });

    expect(response.ok()).toBeTruthy();
    return;
  }

  await page.route("**/api/board/user", async (route) => {
    const method = route.request().method();
    if (method === "GET") {
      await route.fulfill({
        status: 200,
        body: JSON.stringify(boardState),
        contentType: "application/json",
      });
      return;
    }

    if (method === "PUT") {
      const body = route.request().postData();
      if (body) {
        boardState = JSON.parse(body) as Board;
      }

      await route.fulfill({
        status: 200,
        body: JSON.stringify(boardState),
        contentType: "application/json",
      });
      return;
    }

    await route.fulfill({ status: 405 });
  });
});

const login = async (page: Page) => {
  await page.getByPlaceholder("user").fill("user");
  await page.getByPlaceholder("password").fill("password");
  await page.getByRole("button", { name: /sign in/i }).click();
};

test("requires login before showing the board", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /sign in to your board/i })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Kanban Studio" })).not.toBeVisible();
});

test("loads the kanban board after sign-in", async ({ page }) => {
  await page.goto("/");
  await login(page);
  await expect(page.getByRole("heading", { name: "Kanban Studio" })).toBeVisible();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(5);
});

test("adds a card to a column", async ({ page }) => {
  await page.goto("/");
  await login(page);
  const firstColumn = page.locator('[data-testid^="column-"]').first();
  await firstColumn.getByRole("button", { name: /add a card/i }).click();
  await firstColumn.getByPlaceholder("Card title").fill("Playwright card");
  await firstColumn.getByPlaceholder("Details").fill("Added via e2e.");
  await firstColumn.getByRole("button", { name: /add card/i }).click();
  await expect(firstColumn.getByText("Playwright card")).toBeVisible();
});

test("moves a card between columns", async ({ page }) => {
  await page.goto("/");
  await login(page);
  const card = page.getByTestId("card-card-1");
  const targetColumn = page.getByTestId("column-col-review");
  const cardBox = await card.boundingBox();
  const columnBox = await targetColumn.boundingBox();
  if (!cardBox || !columnBox) {
    throw new Error("Unable to resolve drag coordinates.");
  }

  await page.mouse.move(cardBox.x + cardBox.width / 2, cardBox.y + cardBox.height / 2);
  await page.mouse.down();
  await page.mouse.move(columnBox.x + columnBox.width / 2, columnBox.y + 120, { steps: 12 });

  await expect(targetColumn).toHaveAttribute("data-drop-target-active", "true");

  await page.mouse.up();
  await expect(targetColumn.getByTestId("card-card-1")).toBeVisible();
});

test("can drop card into an empty column", async ({ page }) => {
  await page.goto("/");
  await login(page);

  const reviewColumn = page.getByTestId("column-col-review");
  const doneColumn = page.getByTestId("column-col-done");

  const reviewCard = page.getByTestId("card-card-6");
  const reviewCardBox = await reviewCard.boundingBox();
  const doneColumnBox = await doneColumn.boundingBox();
  if (!reviewCardBox || !doneColumnBox) {
    throw new Error("Unable to resolve coordinates while emptying review column.");
  }

  await page.mouse.move(reviewCardBox.x + reviewCardBox.width / 2, reviewCardBox.y + reviewCardBox.height / 2);
  await page.mouse.down();
  await page.mouse.move(doneColumnBox.x + doneColumnBox.width / 2, doneColumnBox.y + 120, {
    steps: 12,
  });
  await page.mouse.up();

  await expect(reviewColumn.getByTestId("card-card-6")).toHaveCount(0);

  const backlogCard = page.getByTestId("card-card-1");
  const backlogCardBox = await backlogCard.boundingBox();
  const reviewColumnBox = await reviewColumn.boundingBox();
  if (!backlogCardBox || !reviewColumnBox) {
    throw new Error("Unable to resolve coordinates while dropping into empty column.");
  }

  await page.mouse.move(backlogCardBox.x + backlogCardBox.width / 2, backlogCardBox.y + backlogCardBox.height / 2);
  await page.mouse.down();
  await page.mouse.move(reviewColumnBox.x + reviewColumnBox.width / 2, reviewColumnBox.y + 120, {
    steps: 12,
  });
  await page.mouse.up();

  await expect(reviewColumn.getByTestId("card-card-1")).toBeVisible();
});

test("drops outside highlighted column keeps original position", async ({ page }) => {
  await page.goto("/");
  await login(page);

  const sourceColumn = page.getByTestId("column-col-backlog");
  const card = page.getByTestId("card-card-1");
  const cardBox = await card.boundingBox();
  if (!cardBox) {
    throw new Error("Unable to resolve source card coordinates.");
  }

  await page.mouse.move(cardBox.x + cardBox.width / 2, cardBox.y + cardBox.height / 2);
  await page.mouse.down();
  await page.mouse.move(5, 5, { steps: 10 });
  await page.mouse.up();

  await expect(sourceColumn.getByTestId("card-card-1")).toBeVisible();
});

test("persists card changes after refresh", async ({ page }) => {
  const cardTitle = `persist-${Date.now()}`;

  await page.goto("/");
  await login(page);

  const firstColumn = page.locator('[data-testid^="column-"]').first();
  await firstColumn.getByRole("button", { name: /add a card/i }).click();
  await firstColumn.getByPlaceholder("Card title").fill(cardTitle);
  await firstColumn.getByPlaceholder("Details").fill("Persistent card check.");
  await firstColumn.getByRole("button", { name: /add card/i }).click();
  await expect(firstColumn.getByText(cardTitle)).toBeVisible();

  await page.reload();
  await expect(page.getByText(cardTitle)).toBeVisible();
});

test("ai chat can update the board", async ({ page }) => {
  await page.goto("/");
  await login(page);

  await page.getByPlaceholder(/example: create a card in backlog/i).fill("Create a release checklist card");
  await page.getByRole("button", { name: /send to ai/i }).click();

  await expect(page.getByText("Added Release checklist in Backlog.")).toBeVisible();
  await expect(page.getByTestId("card-card-ai-release")).toBeVisible();
});

test("keeps remove button inside card across viewport sizes", async ({ page }) => {
  await page.setViewportSize({ width: 1863, height: 603 });
  await page.goto("/");
  await login(page);

  const viewports = [
    { width: 1863, height: 603 },
    { width: 1024, height: 768 },
    { width: 390, height: 844 },
  ];

  for (const viewport of viewports) {
    await page.setViewportSize(viewport);

    const card = page.getByTestId("card-card-1");
    const removeButton = card.getByRole("button", { name: /delete align roadmap themes/i });

    await expect(card).toBeVisible();
    await expect(removeButton).toBeVisible();

    const cardBox = await card.boundingBox();
    const removeBox = await removeButton.boundingBox();

    if (!cardBox || !removeBox) {
      throw new Error("Unable to resolve card/remove button coordinates.");
    }

    expect(removeBox.x).toBeGreaterThanOrEqual(cardBox.x - 0.5);
    expect(removeBox.x + removeBox.width).toBeLessThanOrEqual(cardBox.x + cardBox.width + 0.5);
  }
});
