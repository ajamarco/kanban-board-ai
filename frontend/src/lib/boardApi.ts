import type { BoardData } from "@/lib/kanban";

const boardUrl = (username: string) => `/api/board/${encodeURIComponent(username)}`;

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
    return (
      typeof column.id === "string" &&
      typeof column.title === "string" &&
      Array.isArray(column.cardIds) &&
      column.cardIds.every((cardId) => typeof cardId === "string")
    );
  });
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

export const fetchBoard = async (username: string): Promise<BoardData> => {
  const response = await fetch(boardUrl(username), {
    method: "GET",
    cache: "no-store",
  });

  return parseBoard(response);
};

export const persistBoard = async (
  username: string,
  board: BoardData
): Promise<BoardData> => {
  const response = await fetch(boardUrl(username), {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(board),
  });

  return parseBoard(response);
};
