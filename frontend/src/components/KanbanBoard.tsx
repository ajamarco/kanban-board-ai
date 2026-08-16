"use client";

import { useCallback, useMemo, useRef, useState } from "react";
import { useEffect } from "react";
import {
  DndContext,
  DragOverlay,
  PointerSensor,
  pointerWithin,
  useSensor,
  useSensors,
  type DragEndEvent,
  type DragStartEvent,
  type DragOverEvent,
  type DragCancelEvent,
} from "@dnd-kit/core";
import { KanbanColumn } from "@/components/KanbanColumn";
import { KanbanCardPreview } from "@/components/KanbanCardPreview";
import { fetchBoard, persistBoard } from "@/lib/boardApi";
import {
  createId,
  moveCard,
  resolveDropColumnId,
  type BoardData,
} from "@/lib/kanban";

const BOARD_USER = "user";

export const KanbanBoard = () => {
  const [board, setBoard] = useState<BoardData | null>(null);
  const [activeCardId, setActiveCardId] = useState<string | null>(null);
  const [activeDropColumnId, setActiveDropColumnId] = useState<string | null>(
    null
  );
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const [saveError, setSaveError] = useState("");
  const saveRequestIdRef = useRef(0);

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 6 },
    }),
  );

  const loadBoard = useCallback(async () => {
    setIsLoading(true);
    setLoadError("");

    try {
      const nextBoard = await fetchBoard(BOARD_USER);
      setBoard(nextBoard);
    } catch {
      setLoadError("Unable to load board data. Please retry.");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadBoard();
  }, [loadBoard]);

  const syncBoard = useCallback(async (nextBoard: BoardData) => {
    const requestId = ++saveRequestIdRef.current;
    setIsSaving(true);
    setSaveError("");

    try {
      const serverBoard = await persistBoard(BOARD_USER, nextBoard);
      if (requestId === saveRequestIdRef.current) {
        setBoard(serverBoard);
      }
    } catch {
      if (requestId === saveRequestIdRef.current) {
        setSaveError("Changes are local only right now. Retry sync.");
      }
    } finally {
      if (requestId === saveRequestIdRef.current) {
        setIsSaving(false);
      }
    }
  }, []);

  const applyBoardUpdate = useCallback(
    (updater: (previous: BoardData) => BoardData) => {
      setBoard((previous) => {
        if (!previous) {
          return previous;
        }

        const nextBoard = updater(previous);
        void syncBoard(nextBoard);
        return nextBoard;
      });
    },
    [syncBoard],
  );

  const cardsById = useMemo(() => board?.cards ?? {}, [board]);

  const handleDragStart = (event: DragStartEvent) => {
    setActiveCardId(event.active.id as string);

    if (!board) {
      return;
    }

    setActiveDropColumnId(
      resolveDropColumnId(board.columns, String(event.active.id))
    );
  };

  const handleDragOver = (event: DragOverEvent) => {
    if (!board) {
      return;
    }

    if (!event.over) {
      setActiveDropColumnId(null);
      return;
    }

    setActiveDropColumnId(
      resolveDropColumnId(board.columns, String(event.over.id))
    );
  };

  const handleDragCancel = (_event: DragCancelEvent) => {
    setActiveCardId(null);
    setActiveDropColumnId(null);
  };

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    setActiveCardId(null);
    setActiveDropColumnId(null);

    if (!over || active.id === over.id) {
      return;
    }

    if (!board) {
      return;
    }

    const dropColumnId = resolveDropColumnId(board.columns, String(over.id));
    if (!dropColumnId) {
      return;
    }

    applyBoardUpdate((previous) => ({
      ...previous,
      columns: moveCard(previous.columns, active.id as string, over.id as string),
    }));
  };

  const handleRenameColumn = (columnId: string, title: string) => {
    applyBoardUpdate((previous) => ({
      ...previous,
      columns: previous.columns.map((column) => (column.id === columnId ? { ...column, title } : column)),
    }));
  };

  const handleAddCard = (columnId: string, title: string, details: string) => {
    const id = createId("card");
    applyBoardUpdate((previous) => ({
      ...previous,
      cards: {
        ...previous.cards,
        [id]: { id, title, details: details || "No details yet." },
      },
      columns: previous.columns.map((column) => (column.id === columnId ? { ...column, cardIds: [...column.cardIds, id] } : column)),
    }));
  };

  const handleDeleteCard = (columnId: string, cardId: string) => {
    applyBoardUpdate((previous) => {
      return {
        ...previous,
        cards: Object.fromEntries(Object.entries(previous.cards).filter(([id]) => id !== cardId)),
        columns: previous.columns.map((column) =>
          column.id === columnId
            ? {
                ...column,
                cardIds: column.cardIds.filter((id) => id !== cardId),
              }
            : column,
        ),
      };
    });
  };

  const handleRetrySync = () => {
    if (board) {
      void syncBoard(board);
    }
  };

  const activeCard = activeCardId ? cardsById[activeCardId] : null;

  if (isLoading) {
    return (
      <main className="mx-auto flex min-h-screen w-full max-w-[1500px] items-center justify-center px-6 py-10">
        <div className="rounded-3xl border border-[var(--stroke)] bg-white px-8 py-6 text-center shadow-[var(--shadow)]">
          <h1 className="font-display text-3xl font-semibold text-[var(--navy-dark)]">Kanban Studio</h1>
          <p className="mt-3 text-sm text-[var(--gray-text)]">Loading board...</p>
        </div>
      </main>
    );
  }

  if (loadError || !board) {
    return (
      <main className="mx-auto flex min-h-screen w-full max-w-[1500px] items-center justify-center px-6 py-10">
        <div className="rounded-3xl border border-[var(--stroke)] bg-white px-8 py-6 text-center shadow-[var(--shadow)]">
          <h1 className="font-display text-3xl font-semibold text-[var(--navy-dark)]">Kanban Studio</h1>
          <p className="mt-3 text-sm text-[var(--secondary-purple)]">{loadError || "Unable to load board."}</p>
          <button
            type="button"
            onClick={() => void loadBoard()}
            className="mt-4 rounded-full border border-[var(--stroke)] px-4 py-2 text-xs font-semibold uppercase tracking-[0.14em] text-[var(--navy-dark)] transition hover:border-[var(--primary-blue)] hover:text-[var(--primary-blue)]"
          >
            Retry
          </button>
        </div>
      </main>
    );
  }

  return (
    <div className="relative overflow-hidden">
      <div className="pointer-events-none absolute left-0 top-0 h-[420px] w-[420px] -translate-x-1/3 -translate-y-1/3 rounded-full bg-[radial-gradient(circle,_rgba(32,157,215,0.25)_0%,_rgba(32,157,215,0.05)_55%,_transparent_70%)]" />
      <div className="pointer-events-none absolute bottom-0 right-0 h-[520px] w-[520px] translate-x-1/4 translate-y-1/4 rounded-full bg-[radial-gradient(circle,_rgba(117,57,145,0.18)_0%,_rgba(117,57,145,0.05)_55%,_transparent_75%)]" />

      <main className="relative mx-auto flex min-h-screen max-w-[1500px] flex-col gap-10 px-6 pb-16 pt-12">
        <header className="flex flex-col gap-6 rounded-[32px] border border-[var(--stroke)] bg-white/80 p-8 shadow-[var(--shadow)] backdrop-blur">
          <div className="flex flex-wrap items-start justify-between gap-6">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.35em] text-[var(--gray-text)]">Single Board Kanban</p>
              <h1 className="mt-3 font-display text-4xl font-semibold text-[var(--navy-dark)]">Kanban Studio</h1>
              <p className="mt-3 max-w-xl text-sm leading-6 text-[var(--gray-text)]">
                Keep momentum visible. Rename columns, drag cards between stages, and capture quick notes without getting buried in settings.
              </p>
            </div>
            <div className="rounded-2xl border border-[var(--stroke)] bg-[var(--surface)] px-5 py-4">
              <p className="text-xs font-semibold uppercase tracking-[0.25em] text-[var(--gray-text)]">Focus</p>
              <p className="mt-2 text-lg font-semibold text-[var(--primary-blue)]">One board. Five columns. Zero clutter.</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-4">
            {board.columns.map((column) => (
              <div
                key={column.id}
                className="flex items-center gap-2 rounded-full border border-[var(--stroke)] px-4 py-2 text-xs font-semibold uppercase tracking-[0.2em] text-[var(--navy-dark)]"
              >
                <span className="h-2 w-2 rounded-full bg-[var(--accent-yellow)]" />
                {column.title}
              </div>
            ))}
          </div>
          <div className="flex items-center justify-between gap-3 rounded-2xl border border-[var(--stroke)] bg-white px-4 py-3 text-xs font-semibold uppercase tracking-[0.16em] text-[var(--gray-text)]">
            <span>{isSaving ? "Syncing changes..." : saveError ? "Sync paused" : "All changes saved"}</span>
            {saveError ? (
              <button
                type="button"
                onClick={handleRetrySync}
                className="rounded-full border border-[var(--stroke)] px-3 py-1 text-[10px] font-semibold text-[var(--navy-dark)] transition hover:border-[var(--primary-blue)] hover:text-[var(--primary-blue)]"
              >
                Retry sync
              </button>
            ) : null}
          </div>
        </header>

        <DndContext
          sensors={sensors}
          collisionDetection={pointerWithin}
          onDragStart={handleDragStart}
          onDragOver={handleDragOver}
          onDragCancel={handleDragCancel}
          onDragEnd={handleDragEnd}
        >
          <section className="grid gap-6 lg:grid-cols-5">
            {board.columns.map((column) => (
              <KanbanColumn
                key={column.id}
                column={column}
                cards={column.cardIds.map((cardId) => board.cards[cardId])}
                isDropTarget={activeDropColumnId === column.id}
                onRename={handleRenameColumn}
                onAddCard={handleAddCard}
                onDeleteCard={handleDeleteCard}
              />
            ))}
          </section>
          <DragOverlay>
            {activeCard ? (
              <div className="w-[260px]">
                <KanbanCardPreview card={activeCard} />
              </div>
            ) : null}
          </DragOverlay>
        </DndContext>
      </main>
    </div>
  );
};
