# Project Execution Plan

This document is the implementation checklist for the Project Management MVP.

## Working Rules

- Scope is MVP only. Keep solutions simple and avoid extra features.
- Testing strategy is pragmatic: test what changed and what could regress.
- AI model is hardcoded to `openai/gpt-oss-120b` for MVP.
- Auth is frontend-only for MVP using dummy credentials (`user` / `password`).
- **Approval checkpoint is mandatory after every part before moving to the next part.**

## Part 1: Plan

### Checklist

- [x] Rewrite this plan into actionable checklists (this file).
- [x] Add tests and success criteria per part.
- [x] Create `frontend/AGENTS.md` documenting current frontend architecture.
- [x] Share plan changes and request explicit user approval.

### Tests

- [x] Manual doc review: all 10 parts include substeps, tests, and success criteria.
- [x] Manual doc review: approval gate appears in each part.

### Success Criteria

- [x] `docs/PLAN.md` is implementation-ready.
- [x] `frontend/AGENTS.md` exists and accurately reflects current frontend code.
- [x] User approves Part 1 output.

### Approval Checkpoint

- [x] User approves Part 1.

## Part 2: Scaffolding

### Checklist

- [x] Add Docker setup for local all-in-one run.
- [x] Scaffold `backend/` FastAPI app with health and hello endpoints.
- [x] Add static example page served by FastAPI to prove web serving.
- [x] Add scripts in `scripts/` for start/stop on Mac, Linux, and Windows.
- [x] Add environment loading for local development (without exposing secrets).

### Tests

- [x] Build Docker image successfully.
- [x] Run container and open app successfully.
- [x] Verify hello HTML page loads.
- [x] Verify API endpoint responds successfully.
- [x] Verify start/stop scripts work on target OS scripts (syntax/lint and smoke run where possible).

### Success Criteria

- [x] Project starts with one command path and serves HTML + API from backend.
- [x] Developer can stop and restart cleanly using scripts.

### Approval Checkpoint

- [x] User approves Part 2.

## Part 3: Add in Frontend

### Checklist

- [x] Build frontend statically.
- [x] Serve built frontend from FastAPI at `/`.
- [x] Keep existing Kanban behavior unchanged.
- [x] Wire container flow so backend serves frontend in local run.

### Tests

- [x] Frontend unit tests pass.
- [x] Frontend e2e smoke test passes against served app.
- [x] Manual check: `/` renders Kanban board with five columns.

### Success Criteria

- [x] Existing demo board is visible from backend-served root route.
- [x] No regressions in rename/add/delete/drag interactions.

### Approval Checkpoint

- [x] User approves Part 3.

## Part 4: Fake User Sign-In (Frontend Only)

### Checklist

- [x] Add frontend login screen at initial `/` access.
- [x] Validate dummy credentials (`user` / `password`).
- [x] Store logged-in state on frontend only (MVP).
- [x] Add logout flow returning to login screen.

### Tests

- [x] Unit tests for login success/failure behavior.
- [x] Unit or integration test for logout behavior.
- [x] E2E check for login gate before board visibility.

### Success Criteria

- [x] Unauthenticated users cannot see board UI.
- [x] Successful login shows board.
- [x] Logout returns user to login form.

### Approval Checkpoint

- [x] User approves Part 4.

## Part 5: Database Modeling

### Checklist

- [x] Propose SQLite schema for users, boards, columns, cards, and ordering.
- [x] Create JSON schema documentation file in `docs/` (documentation artifact).
- [x] Document migration/init strategy for creating DB if missing.
- [x] Document data ownership assumptions (1 board per user for MVP).

### Tests

- [x] Validate JSON schema format (well-formed JSON).
- [x] Manual review of schema against MVP requirements.

### Success Criteria

- [x] Schema documentation is clear, implementable, and approved before coding DB layer.

### Approval Checkpoint

- [x] User approves Part 5.

## Part 6: Backend API

### Checklist

- [x] Add SQLite initialization-on-start if DB file does not exist.
- [x] Add API routes to read Kanban board for signed-in user context.
- [x] Add API routes to update Kanban board data (rename/move/edit/add/delete flows as needed).
- [x] Keep API payloads simple and explicit.

### Tests

- [x] Backend unit tests for DB initialization and schema creation.
- [x] Backend unit tests for read route.
- [x] Backend unit tests for update route and validation failures.
- [x] Backend API smoke tests for happy-path flows.

### Success Criteria

- [x] Backend can persist and return board state deterministically.
- [x] API errors are understandable and stable for frontend usage.

### Approval Checkpoint

- [x] User approves Part 6.

## Part 7: Frontend + Backend Integration

### Checklist

- [x] Replace in-memory board source with backend API reads/writes.
- [x] Add loading and error UI states (minimal but clear).
- [x] Ensure board changes persist after refresh.
- [x] Keep UX responsive while awaiting saves.
- [x] Improve drag/drop UX predictability:
  - explicit highlighted drop target while dragging
  - support dropping into empty columns
  - if no drop target is highlighted on release, keep card in original column
- [x] Use explicit droppable ids for columns and normalize drop target resolution in move logic.
- [x] Use pointer-based collision detection to avoid nearest-column snapping when pointer is outside valid drop targets.
- [x] Stabilize backend-mode e2e tests by reseeding board state before each test.

### Tests

- [x] Unit tests for API client helpers.
- [x] Integration test for initial board load.
- [x] Integration test for at least one mutating action persisting through reload.
- [x] E2E flow: login, mutate board, refresh, verify persisted state.
- [x] Unit tests for drag/move edge cases:
  - explicit column drop-target id handling
  - move into empty column
  - unknown target is no-op
- [x] E2E checks for drag/drop UX:
  - target column highlight during drag
  - dropping into empty column
  - dropping outside highlighted target keeps original placement
- [x] Run e2e in both local mocked mode and external backend mode.

### Success Criteria

- [x] App behaves like a real persistent Kanban board.
- [x] No regression to core drag/edit flows.
- [x] Drag/drop behavior is deterministic and visually clear for users.
- [x] Test suite is deterministic across mocked and backend-backed execution modes.

### Approval Checkpoint

- [x] User approves Part 7.

## Part 8: AI Connectivity

### Checklist

- [x] Add backend OpenRouter client integration.
- [x] Load `OPENROUTER_API_KEY` from environment.
- [x] Hardcode model to `openai/gpt-oss-120b`.
- [x] Add a backend AI connectivity route/service with minimal request path.

### Tests

- [x] Unit test for missing API key handling.
- [x] Mocked unit test for provider call formatting.
- [x] Live connectivity smoke test using prompt `2+2`.

### Success Criteria

- [x] Backend can successfully call OpenRouter using configured key.
- [x] Failure states are handled clearly when key/network/provider fails.

### Approval Checkpoint

- [ ] User approves Part 8.

## Part 9: Structured AI Board Operations

### Checklist

- [x] Define structured output schema and validate responses against it.
- [x] Always send current board JSON + user message + conversation history.
- [x] Parse AI response into:
  - user-facing assistant message
  - optional board update payload
- [x] Apply AI board update safely only when schema-valid.

### Proposed Structured Output Schema (Initial)

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": ["assistantMessage", "boardUpdate"],
  "properties": {
    "assistantMessage": {
      "type": "string",
      "minLength": 1
    },
    "boardUpdate": {
      "anyOf": [
        { "type": "null" },
        {
          "type": "object",
          "additionalProperties": false,
          "required": ["operations"],
          "properties": {
            "operations": {
              "type": "array",
              "items": {
                "type": "object",
                "additionalProperties": false,
                "required": ["op", "cardId"],
                "properties": {
                  "op": {
                    "type": "string",
                    "enum": ["create_card", "update_card", "move_card", "delete_card"]
                  },
                  "cardId": { "type": "string" },
                  "title": { "type": "string" },
                  "details": { "type": "string" },
                  "fromColumnId": { "type": "string" },
                  "toColumnId": { "type": "string" },
                  "position": { "type": "integer", "minimum": 0 }
                }
              }
            }
          }
        }
      ]
    }
  }
}
```

### Tests

- [x] Unit tests for schema validation pass/fail cases.
- [x] Unit tests for operation application logic.
- [x] Integration test: AI response with no board update.
- [x] Integration test: AI response with valid board update.
- [x] Integration test: invalid AI output is rejected safely.

### Success Criteria

- [x] AI responses are deterministic to parse.
- [x] Board mutations only happen from validated structured outputs.

### Approval Checkpoint

- [x] User approves Part 9 schema and behavior.

## Part 10: Sidebar AI Chat UI

### Checklist

- [x] Add sidebar chat UI integrated with existing board layout.
- [x] Show conversation history and loading/error states.
- [x] Trigger backend AI call with board context.
- [x] Apply AI-provided board updates and refresh board immediately.
- [x] Refresh visual design while respecting project color palette.

### Tests

- [x] Component tests for chat interactions.
- [x] Integration test for chat request/response rendering.
- [x] Integration test for AI-triggered board mutation and UI refresh.
- [x] E2E happy path: ask AI to change board, verify change appears.

### Success Criteria

- [x] Sidebar chat is usable and visually polished.
- [x] AI updates are reflected in the board without manual reload.
- [x] Existing board interactions continue to work.

### Approval Checkpoint

- [ ] User approves Part 10 and MVP completion.

## Part-by-Part Delivery Protocol

For every part, follow this exact sequence:

1. Implement only the current part scope.
2. Run pragmatic tests relevant to changed behavior.
3. Share change summary + test evidence.
4. Stop and request explicit approval.
5. Move to next part only after approval.
