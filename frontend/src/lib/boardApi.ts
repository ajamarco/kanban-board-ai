import type { BoardData } from "@/lib/kanban";

const boardUrl = (username: string) => `/api/board/${encodeURIComponent(username)}`;
const aiBoardUrl = (username: string) => `/api/ai/board/${encodeURIComponent(username)}`;

export type AiChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export type AiBoardOperation = {
  op: "create_card" | "update_card" | "move_card" | "delete_card";
  cardId: string;
  title?: string;
  details?: string;
  fromColumnId?: string;
  toColumnId?: string;
  position?: number;
};

export type AiBoardUpdate = {
  operations: AiBoardOperation[];
};

export type AiBoardMetadata = {
  provider: string;
  model: string;
  providerModel?: string | null;
  requestId?: string | null;
  usage?: Record<string, unknown> | null;
};

export type AiBoardResponse = {
  assistantMessage: string;
  boardUpdate: AiBoardUpdate | null;
  board: BoardData;
  metadata: AiBoardMetadata;
};

const isBoardData = (value: unknown): value is BoardData => {
  if (!value || typeof value !== "object") {
    return false;
  }

  const candidate = value as BoardData;
  if (!Array.isArray(candidate.columns)) {
    return false;
  }

  if (!candidate.cards || typeof candidate.cards !== "object") {
    return false;
  }

  return candidate.columns.every((column) => {
    return typeof column.id === "string" && typeof column.title === "string" && Array.isArray(column.cardIds) && column.cardIds.every((cardId) => typeof cardId === "string");
  });
};

const isAiBoardUpdate = (value: unknown): value is AiBoardUpdate => {
  if (!value || typeof value !== "object") {
    return false;
  }

  const candidate = value as AiBoardUpdate;
  if (!Array.isArray(candidate.operations)) {
    return false;
  }

  return candidate.operations.every((operation) => {
    return operation && typeof operation === "object" && typeof operation.op === "string" && typeof operation.cardId === "string";
  });
};

const isAiBoardMetadata = (value: unknown): value is AiBoardMetadata => {
  if (!value || typeof value !== "object") {
    return false;
  }

  const candidate = value as AiBoardMetadata;
  return typeof candidate.provider === "string" && typeof candidate.model === "string";
};

const isAiBoardResponse = (value: unknown): value is AiBoardResponse => {
  if (!value || typeof value !== "object") {
    return false;
  }

  const candidate = value as AiBoardResponse;
  if (typeof candidate.assistantMessage !== "string" || candidate.assistantMessage.trim().length === 0) {
    return false;
  }

  if (!isBoardData(candidate.board) || !isAiBoardMetadata(candidate.metadata)) {
    return false;
  }

  return candidate.boardUpdate === null || isAiBoardUpdate(candidate.boardUpdate);
};

const parseBoard = async (response: Response): Promise<BoardData> => {
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }

  const payload: unknown = await response.json();
  if (!isBoardData(payload)) {
    throw new Error("Invalid board payload received from API.");
  }

  return payload;
};

const parseAiBoardResponse = async (response: Response): Promise<AiBoardResponse> => {
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }

  const payload: unknown = await response.json();
  if (!isAiBoardResponse(payload)) {
    throw new Error("Invalid AI board payload received from API.");
  }

  return payload;
};

export const fetchBoard = async (username: string): Promise<BoardData> => {
  const response = await fetch(boardUrl(username), {
    method: "GET",
    cache: "no-store",
  });

  return parseBoard(response);
};

export const persistBoard = async (username: string, board: BoardData): Promise<BoardData> => {
  const response = await fetch(boardUrl(username), {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(board),
  });

  return parseBoard(response);
};

export const requestAiBoardUpdate = async (username: string, message: string, history: AiChatMessage[]): Promise<AiBoardResponse> => {
  const response = await fetch(aiBoardUrl(username), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      message,
      history,
    }),
  });

  return parseAiBoardResponse(response);
};
