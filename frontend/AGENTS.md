# Frontend Agent Guide

This document explains the current frontend implementation so future tasks can be done quickly and safely.

## Scope

- Tech stack: Next.js (App Router), React, TypeScript, Tailwind CSS v4.
- Current app includes frontend-only login and a backend-persisted Kanban board.
- Backend integration is through same-origin API routes at `/api/board/{username}` and `/api/ai/board/{username}`.

## Entry Points

- `src/app/page.tsx`
  - Handles frontend-only sign-in/sign-out with dummy credentials (`user` / `password`).
  - Stores login state in `sessionStorage`.
  - Renders the `KanbanBoard` component only when authenticated.
- `src/app/layout.tsx`
  - Defines app metadata and loads `Space Grotesk` (display) + `Manrope` (body) fonts.
- `src/app/globals.css`
  - Defines palette/theme variables and base styles.

## Core Board Architecture

- `src/components/KanbanBoard.tsx`
  - Top-level interactive board.
  - Loads board state from backend API on mount.
  - Persists board changes to backend API after user actions.
  - Shows loading, load-error, saving, and save-error status UI.
  - Includes AI sidebar chat UI for board-aware prompts.
  - Shows chat history and AI loading/error states.
  - Sends user prompt + conversation history to backend AI board endpoint.
  - Applies AI-returned board state immediately after response.
  - Configures drag and drop using `@dnd-kit/core`.
  - Handles:
    - column rename
    - card add
    - card delete
    - drag start/drag end reordering and cross-column movement
  - Renders 5 columns from board data.
  - Uses `DragOverlay` + `KanbanCardPreview` for dragged card ghost.

- `src/lib/boardApi.ts`
  - API client for board reads/writes.
  - Validates board response shape before returning data to UI.
  - Sends AI chat requests for structured board operations.
  - Validates AI response shape before returning data to UI.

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
  - `initialData` remains test/fixture seed data; runtime source is backend API.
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
    - loads and renders 5 columns
    - renames a column
    - adds and removes a card
    - persists mutation after remount
    - renders AI chat messages
    - applies AI-driven board updates
    - shows AI error state when request fails
  - `src/app/page.test.tsx`
    - blocks board before login
    - invalid credentials path
    - login and logout flow
- Unit logic tests:
  - `src/lib/kanban.test.ts`
    - reorder in same column
    - move across columns
    - drop to end of a column
  - `src/lib/boardApi.test.ts`
    - read request behavior
    - write request behavior
    - invalid payload handling
    - AI board request behavior
    - AI payload validation failure handling
- E2E tests:
  - `tests/kanban.spec.ts`
    - login gate check
    - board load after sign-in
    - add card flow
    - drag card between columns
    - mutate + refresh persistence flow
    - AI chat prompt updates board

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
- Auth remains frontend-only for MVP (no backend session/token checks yet).
- Board persistence depends on `/api/board/user`; avoid breaking payload compatibility.
- Preserve drag/edit UX behavior while integrating future features.
