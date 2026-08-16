import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { KanbanBoard } from "@/components/KanbanBoard";
import { initialData, type BoardData } from "@/lib/kanban";

const cloneBoard = (board: BoardData): BoardData =>
  JSON.parse(JSON.stringify(board)) as BoardData;

const createFetchMock = () => {
  let boardState = cloneBoard(initialData);

  return vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = String(input);
    if (!url.includes("/api/board/user")) {
      return new Response("Not Found", { status: 404 });
    }

    const method = init?.method ?? "GET";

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
    expect(within(nextColumn).getByLabelText("Column title")).toHaveValue(
      "Persisted Name"
    );
  });
});
