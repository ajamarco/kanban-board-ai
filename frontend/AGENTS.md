# Frontend Agent Guide

This document explains the current frontend implementation so future tasks can be done quickly and safely.

## Scope

- Tech stack: Next.js (App Router), React, TypeScript, Tailwind CSS v4.
- Current app is a frontend-only Kanban demo with in-memory state.
- No backend integration or auth is implemented yet.

## Entry Points

- `src/app/page.tsx`
  - Renders the `KanbanBoard` component.
- `src/app/layout.tsx`
  - Defines app metadata and loads `Space Grotesk` (display) + `Manrope` (body) fonts.
- `src/app/globals.css`
  - Defines palette/theme variables and base styles.

## Core Board Architecture

- `src/components/KanbanBoard.tsx`
  - Top-level interactive board.
  - Holds full board state in React state (`BoardData`).
  - Configures drag and drop using `@dnd-kit/core`.
  - Handles:
    - column rename
    - card add
    - card delete
    - drag start/drag end reordering and cross-column movement
  - Renders 5 columns from board data.
  - Uses `DragOverlay` + `KanbanCardPreview` for dragged card ghost.

- `src/components/KanbanColumn.tsx`
  - Column container with droppable support.
  - Editable column title input.
  - Sortable card list via `SortableContext`.
  - Empty-state drop target UI.
  - Hosts `NewCardForm`.

- `src/components/KanbanCard.tsx`
  - Sortable draggable card with title/details and remove button.

- `src/components/KanbanCardPreview.tsx`
  - Visual-only preview used in drag overlay.

- `src/components/NewCardForm.tsx`
  - Expand/collapse add-card form.
  - Validates non-empty trimmed title.
  - Resets form on submit/cancel.

## State and Domain Model

- `src/lib/kanban.ts`
  - Types:
    - `Card`
    - `Column`
    - `BoardData`
  - `initialData` includes 5 fixed columns and starter cards.
  - `moveCard(columns, activeId, overId)` performs:
    - same-column reorder
    - same-column drop-to-end
    - cross-column move
  - `createId(prefix)` generates client-side IDs using random + timestamp parts.

## Drag and Drop Notes

- `DndContext` uses:
  - `PointerSensor` with activation distance 6px.
  - `closestCorners` collision detection.
- Drop behaviors:
  - Card over card in same column: reorder.
  - Card over column in same column: move card to end.
  - Card over card in different column: insert before target card.
  - Card over different column container: append to end.

## Styling and Visual System

- Color variables in `globals.css` match project palette:
  - accent yellow `#ecad0a`
  - primary blue `#209dd7`
  - secondary purple `#753991`
  - navy dark `#032147`
  - gray text `#888888`
- Board UI uses soft surfaces, rounded cards/columns, and radial accent backgrounds.

## Test Coverage (Current)

- Unit/component tests:
  - `src/components/KanbanBoard.test.tsx`
    - renders 5 columns
    - renames a column
    - adds and removes a card
- Unit logic tests:
  - `src/lib/kanban.test.ts`
    - reorder in same column
    - move across columns
    - drop to end of a column
- E2E tests:
  - `tests/kanban.spec.ts`
    - board load smoke test
    - add card flow
    - drag card between columns

## Commands

From `frontend/`:

```bash
npm install
npm run dev
npm run test:unit
npm run test:e2e
npm run test:all
```

## Important Constraints for Upcoming Work

- Keep MVP simple; avoid adding features outside requested scope.
- Frontend currently assumes one board in memory.
- When integrating backend later, preserve existing drag/edit UX behavior.
- Any auth introduced in MVP should remain frontend-only unless scope changes.
