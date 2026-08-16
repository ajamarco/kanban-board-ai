import { fetchBoard, persistBoard, requestAiBoardUpdate } from "@/lib/boardApi";
import { initialData } from "@/lib/kanban";

describe("boardApi", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("fetchBoard requests and returns board data", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify(initialData), { status: 200 }));

    const board = await fetchBoard("user");

    expect(fetchMock).toHaveBeenCalledWith("/api/board/user", {
      method: "GET",
      cache: "no-store",
    });
    expect(board.columns).toHaveLength(5);
  });

  it("persistBoard sends a put payload", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify(initialData), { status: 200 }));

    await persistBoard("user", initialData);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/board/user",
      expect.objectContaining({
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
      }),
    );
  });

  it("throws on invalid payload", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({ bad: "payload" }), { status: 200 }));

    await expect(fetchBoard("user")).rejects.toThrow(/invalid board payload/i);
  });

  it("requestAiBoardUpdate posts message and history", async () => {
    const aiResponse = {
      assistantMessage: "Added a card.",
      boardUpdate: {
        operations: [{ op: "create_card", cardId: "card-99" }],
      },
      board: initialData,
      metadata: {
        provider: "openrouter",
        model: "openai/gpt-oss-120b",
      },
    };

    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify(aiResponse), { status: 200 }));

    const result = await requestAiBoardUpdate("user", "Create a card", [
      { role: "user", content: "hello" },
      { role: "assistant", content: "hi" },
    ]);

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/ai/board/user",
      expect.objectContaining({
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
      }),
    );
    expect(result.assistantMessage).toMatch(/added a card/i);
  });

  it("requestAiBoardUpdate throws on invalid AI payload", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({ bad: true }), { status: 200 }));

    await expect(requestAiBoardUpdate("user", "Create", [])).rejects.toThrow(/invalid ai board payload/i);
  });
});
