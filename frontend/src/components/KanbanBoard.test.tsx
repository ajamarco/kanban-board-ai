import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { KanbanBoard } from "@/components/KanbanBoard";
import { initialData, type BoardData } from "@/lib/kanban";

const cloneBoard = (board: BoardData): BoardData => JSON.parse(JSON.stringify(board)) as BoardData;

const createFetchMock = () => {
  let boardState = cloneBoard(initialData);

  return vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = String(input);
    const method = init?.method ?? "GET";

    if (url.includes("/api/ai/board/user") && method === "POST" && init?.body) {
      const payload = JSON.parse(String(init.body)) as {
        message: string;
        history: Array<{ role: string; content: string }>;
      };

      if (payload.message.toLowerCase().includes("fail")) {
        return new Response("Provider error", { status: 502 });
      }

      if (payload.message.toLowerCase().includes("release checklist")) {
        const newCardId = "card-ai-release";
        boardState = {
          ...boardState,
          cards: {
            ...boardState.cards,
            [newCardId]: {
              id: newCardId,
              title: "Release checklist",
              details: "Created by AI assistant",
            },
          },
          columns: boardState.columns.map((column) => (column.id === "col-backlog" ? { ...column, cardIds: [...column.cardIds, newCardId] } : column)),
        };

        return new Response(
          JSON.stringify({
            assistantMessage: "Added Release checklist in Backlog.",
            boardUpdate: {
              operations: [{ op: "create_card", cardId: newCardId }],
            },
            board: boardState,
            metadata: {
              provider: "openrouter",
              model: "openai/gpt-oss-120b",
              requestId: "test-request-1",
            },
          }),
          { status: 200 },
        );
      }

      return new Response(
        JSON.stringify({
          assistantMessage: "No changes needed.",
          boardUpdate: null,
          board: boardState,
          metadata: {
            provider: "openrouter",
            model: "openai/gpt-oss-120b",
            requestId: "test-request-2",
          },
        }),
        { status: 200 },
      );
    }

    if (!url.includes("/api/board/user")) {
      return new Response("Not Found", { status: 404 });
    }

    if (method === "GET") {
      return new Response(JSON.stringify(boardState), { status: 200 });
    }

    if (method === "PUT" && init?.body) {
      boardState = JSON.parse(String(init.body)) as BoardData;
      return new Response(JSON.stringify(boardState), { status: 200 });
    }

    return new Response("Bad Request", { status: 400 });
  });
};

const getFirstColumn = async () => (await screen.findAllByTestId(/column-/i))[0];

describe("KanbanBoard", () => {
  beforeEach(() => {
    createFetchMock();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders five columns after initial load", async () => {
    render(<KanbanBoard />);
    expect(await screen.findAllByTestId(/column-/i)).toHaveLength(5);
  });

  it("renames a column", async () => {
    render(<KanbanBoard />);
    const column = await getFirstColumn();
    const input = within(column).getByLabelText("Column title");
    await userEvent.clear(input);
    await userEvent.type(input, "New Name");
    expect(input).toHaveValue("New Name");
  });

  it("adds and removes a card", async () => {
    render(<KanbanBoard />);
    const column = await getFirstColumn();
    const addButton = within(column).getByRole("button", {
      name: /add a card/i,
    });
    await userEvent.click(addButton);

    const titleInput = within(column).getByPlaceholderText(/card title/i);
    await userEvent.type(titleInput, "New card");
    const detailsInput = within(column).getByPlaceholderText(/details/i);
    await userEvent.type(detailsInput, "Notes");

    await userEvent.click(within(column).getByRole("button", { name: /add card/i }));

    expect(within(column).getByText("New card")).toBeInTheDocument();

    const deleteButton = within(column).getByRole("button", {
      name: /delete new card/i,
    });
    await userEvent.click(deleteButton);

    expect(within(column).queryByText("New card")).not.toBeInTheDocument();
  });

  it("persists changes after remount", async () => {
    const { unmount } = render(<KanbanBoard />);
    const column = await getFirstColumn();

    const input = within(column).getByLabelText("Column title");
    await userEvent.clear(input);
    await userEvent.type(input, "Persisted Name");

    unmount();
    render(<KanbanBoard />);

    const nextColumn = await getFirstColumn();
    expect(within(nextColumn).getByLabelText("Column title")).toHaveValue("Persisted Name");
  });

  it("renders chat messages after sending a prompt", async () => {
    render(<KanbanBoard />);
    await screen.findAllByTestId(/column-/i);

    await userEvent.type(screen.getByPlaceholderText(/example: create a card/i), "Summarize this board");
    await userEvent.click(screen.getByRole("button", { name: /send to ai/i }));

    expect(await screen.findByText("Summarize this board")).toBeInTheDocument();
    expect(await screen.findByText("No changes needed.")).toBeInTheDocument();
  });

  it("applies AI board updates to the UI", async () => {
    render(<KanbanBoard />);
    await screen.findAllByTestId(/column-/i);

    await userEvent.type(screen.getByPlaceholderText(/example: create a card/i), "Create a release checklist card");
    await userEvent.click(screen.getByRole("button", { name: /send to ai/i }));

    expect(await screen.findByText("Release checklist")).toBeInTheDocument();
    expect(await screen.findByText(/model openai\/gpt-oss-120b/i)).toBeInTheDocument();
  });

  it("shows chat error when AI request fails", async () => {
    render(<KanbanBoard />);
    await screen.findAllByTestId(/column-/i);

    await userEvent.type(screen.getByPlaceholderText(/example: create a card/i), "fail this request");
    await userEvent.click(screen.getByRole("button", { name: /send to ai/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/ai chat is unavailable right now/i);
  });

  it("submits chat when pressing Enter", async () => {
    render(<KanbanBoard />);
    await screen.findAllByTestId(/column-/i);

    const input = screen.getByPlaceholderText(/example: create a card/i);
    await userEvent.type(input, "Summarize with enter{enter}");

    expect(await screen.findByText("Summarize with enter")).toBeInTheDocument();
    expect(await screen.findByText("No changes needed.")).toBeInTheDocument();
  });

  it("adds newline with Shift+Enter and does not submit immediately", async () => {
    render(<KanbanBoard />);
    await screen.findAllByTestId(/column-/i);

    const input = screen.getByPlaceholderText(/example: create a card/i);
    await userEvent.type(input, "Line one{shift>}{enter}{/shift}Line two");

    expect(input).toHaveValue("Line one\nLine two");
    expect(screen.queryByText("No changes needed.")).not.toBeInTheDocument();
  });
});
