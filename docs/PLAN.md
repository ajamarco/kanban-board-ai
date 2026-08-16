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

- [ ] Project starts with one command path and serves HTML + API from backend.
- [ ] Developer can stop and restart cleanly using scripts.

### Approval Checkpoint

- [ ] User approves Part 2.

## Part 3: Add in Frontend

### Checklist

- [ ] Build frontend statically.
- [ ] Serve built frontend from FastAPI at `/`.
- [ ] Keep existing Kanban behavior unchanged.
- [ ] Wire container flow so backend serves frontend in local run.

### Tests

- [ ] Frontend unit tests pass.
- [ ] Frontend e2e smoke test passes against served app.
- [ ] Manual check: `/` renders Kanban board with five columns.

### Success Criteria

- [ ] Existing demo board is visible from backend-served root route.
- [ ] No regressions in rename/add/delete/drag interactions.

### Approval Checkpoint

- [ ] User approves Part 3.

## Part 4: Fake User Sign-In (Frontend Only)

### Checklist

- [ ] Add frontend login screen at initial `/` access.
- [ ] Validate dummy credentials (`user` / `password`).
- [ ] Store logged-in state on frontend only (MVP).
- [ ] Add logout flow returning to login screen.

### Tests

- [ ] Unit tests for login success/failure behavior.
- [ ] Unit or integration test for logout behavior.
- [ ] E2E check for login gate before board visibility.

### Success Criteria

- [ ] Unauthenticated users cannot see board UI.
- [ ] Successful login shows board.
- [ ] Logout returns user to login form.

### Approval Checkpoint

- [ ] User approves Part 4.

## Part 5: Database Modeling

### Checklist

- [ ] Propose SQLite schema for users, boards, columns, cards, and ordering.
- [ ] Create JSON schema documentation file in `docs/` (documentation artifact).
- [ ] Document migration/init strategy for creating DB if missing.
- [ ] Document data ownership assumptions (1 board per user for MVP).

### Tests

- [ ] Validate JSON schema format (well-formed JSON).
- [ ] Manual review of schema against MVP requirements.

### Success Criteria

- [ ] Schema documentation is clear, implementable, and approved before coding DB layer.

### Approval Checkpoint

- [ ] User approves Part 5.

## Part 6: Backend API

### Checklist

- [ ] Add SQLite initialization-on-start if DB file does not exist.
- [ ] Add API routes to read Kanban board for signed-in user context.
- [ ] Add API routes to update Kanban board data (rename/move/edit/add/delete flows as needed).
- [ ] Keep API payloads simple and explicit.

### Tests

- [ ] Backend unit tests for DB initialization and schema creation.
- [ ] Backend unit tests for read route.
- [ ] Backend unit tests for update route and validation failures.
- [ ] Backend API smoke tests for happy-path flows.

### Success Criteria

- [ ] Backend can persist and return board state deterministically.
- [ ] API errors are understandable and stable for frontend usage.

### Approval Checkpoint

- [ ] User approves Part 6.

## Part 7: Frontend + Backend Integration

### Checklist

- [ ] Replace in-memory board source with backend API reads/writes.
- [ ] Add loading and error UI states (minimal but clear).
- [ ] Ensure board changes persist after refresh.
- [ ] Keep UX responsive while awaiting saves.

### Tests

- [ ] Unit tests for API client helpers.
- [ ] Integration test for initial board load.
- [ ] Integration test for at least one mutating action persisting through reload.
- [ ] E2E flow: login, mutate board, refresh, verify persisted state.

### Success Criteria

- [ ] App behaves like a real persistent Kanban board.
- [ ] No regression to core drag/edit flows.

### Approval Checkpoint

- [ ] User approves Part 7.

## Part 8: AI Connectivity

### Checklist

- [ ] Add backend OpenRouter client integration.
- [ ] Load `OPENROUTER_API_KEY` from environment.
- [ ] Hardcode model to `openai/gpt-oss-120b`.
- [ ] Add a backend AI connectivity route/service with minimal request path.

### Tests

- [ ] Unit test for missing API key handling.
- [ ] Mocked unit test for provider call formatting.
- [ ] Live connectivity smoke test using prompt `2+2`.

### Success Criteria

- [ ] Backend can successfully call OpenRouter using configured key.
- [ ] Failure states are handled clearly when key/network/provider fails.

### Approval Checkpoint

- [ ] User approves Part 8.

## Part 9: Structured AI Board Operations

### Checklist

- [ ] Define structured output schema and validate responses against it.
- [ ] Always send current board JSON + user message + conversation history.
- [ ] Parse AI response into:
  - user-facing assistant message
  - optional board update payload
- [ ] Apply AI board update safely only when schema-valid.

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

- [ ] Unit tests for schema validation pass/fail cases.
- [ ] Unit tests for operation application logic.
- [ ] Integration test: AI response with no board update.
- [ ] Integration test: AI response with valid board update.
- [ ] Integration test: invalid AI output is rejected safely.

### Success Criteria

- [ ] AI responses are deterministic to parse.
- [ ] Board mutations only happen from validated structured outputs.

### Approval Checkpoint

- [ ] User approves Part 9 schema and behavior.

## Part 10: Sidebar AI Chat UI

### Checklist

- [ ] Add sidebar chat UI integrated with existing board layout.
- [ ] Show conversation history and loading/error states.
- [ ] Trigger backend AI call with board context.
- [ ] Apply AI-provided board updates and refresh board immediately.
- [ ] Refresh visual design while respecting project color palette.

### Tests

- [ ] Component tests for chat interactions.
- [ ] Integration test for chat request/response rendering.
- [ ] Integration test for AI-triggered board mutation and UI refresh.
- [ ] E2E happy path: ask AI to change board, verify change appears.

### Success Criteria

- [ ] Sidebar chat is usable and visually polished.
- [ ] AI updates are reflected in the board without manual reload.
- [ ] Existing board interactions continue to work.

### Approval Checkpoint

- [ ] User approves Part 10 and MVP completion.

## Part-by-Part Delivery Protocol

For every part, follow this exact sequence:

1. Implement only the current part scope.
2. Run pragmatic tests relevant to changed behavior.
3. Share change summary + test evidence.
4. Stop and request explicit approval.
5. Move to next part only after approval.
