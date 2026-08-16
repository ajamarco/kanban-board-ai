import { fetchBoard, persistBoard } from "@/lib/boardApi";
import { initialData } from "@/lib/kanban";

describe("boardApi", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("fetchBoard requests and returns board data", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response(JSON.stringify(initialData), { status: 200 }));

    const board = await fetchBoard("user");

    expect(fetchMock).toHaveBeenCalledWith("/api/board/user", {
      method: "GET",
      cache: "no-store",
    });
    expect(board.columns).toHaveLength(5);
  });

  it("persistBoard sends a put payload", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response(JSON.stringify(initialData), { status: 200 }));

    await persistBoard("user", initialData);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/board/user",
      expect.objectContaining({
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
      })
    );
  });

  it("throws on invalid payload", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ bad: "payload" }), { status: 200 })
    );

    await expect(fetchBoard("user")).rejects.toThrow(
      /invalid board payload/i
    );
  });
});
