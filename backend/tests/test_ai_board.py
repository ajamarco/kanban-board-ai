from __future__ import annotations

from app.ai_board import AiBoardError
from app.ai_board import AiBoardUpdate
from app.ai_board import AiOperation
from app.ai_board import apply_board_operations
from app.ai_board import enrich_operations_from_message
from app.ai_board import parse_structured_response


def _seed_board() -> dict[str, object]:
    return {
        "columns": [
            {"id": "col-backlog", "title": "Backlog", "cardIds": ["card-1"]},
            {"id": "col-done", "title": "Done", "cardIds": []},
        ],
        "cards": {
            "card-1": {
                "id": "card-1",
                "title": "Initial",
                "details": "Initial details",
            }
        },
    }


def test_parse_structured_response_accepts_valid_payload() -> None:
    structured = parse_structured_response(
        '{"assistantMessage":"Applied changes.","boardUpdate":{"operations":[{"op":"delete_card","cardId":"card-1"}]}}'
    )

    assert structured.assistantMessage == "Applied changes."
    assert structured.boardUpdate is not None
    assert structured.boardUpdate.operations[0].op == "delete_card"


def test_parse_structured_response_rejects_invalid_payload() -> None:
    try:
        parse_structured_response('{"assistantMessage":"","boardUpdate":null}')
    except AiBoardError as exc:
        assert "schema validation" in str(exc)
    else:
        raise AssertionError("Expected schema validation failure.")


def test_parse_structured_response_normalizes_aliases() -> None:
    structured = parse_structured_response(
        '{"assistant_message":"Moved card.","board_update":{"operations":[{"op":"moveToDone","card_id":"Initial"}]}}'
    )

    assert structured.assistantMessage == "Moved card."
    assert structured.boardUpdate is not None
    operation = structured.boardUpdate.operations[0]
    assert operation.op == "move_card"
    assert operation.cardId == "Initial"
    assert operation.toColumnId == "done"


def test_apply_board_operations_happy_path() -> None:
    board = _seed_board()
    update = AiBoardUpdate(
        operations=[
            AiOperation(op="create_card", cardId="card-2", title="Second", toColumnId="col-backlog"),
            AiOperation(op="update_card", cardId="card-1", title="Renamed"),
            AiOperation(op="move_card", cardId="card-1", toColumnId="col-done", position=0),
            AiOperation(op="delete_card", cardId="card-2"),
        ]
    )

    next_board = apply_board_operations(board, update)

    done_column = next(column for column in next_board["columns"] if column["id"] == "col-done")
    assert done_column["cardIds"] == ["card-1"]
    assert "card-2" not in next_board["cards"]
    assert next_board["cards"]["card-1"]["title"] == "Renamed"


def test_apply_board_operations_rejects_unknown_target_column() -> None:
    board = _seed_board()
    update = AiBoardUpdate(
        operations=[AiOperation(op="move_card", cardId="card-1", toColumnId="col-missing")]
    )

    try:
        apply_board_operations(board, update)
    except AiBoardError as exc:
        assert "Unknown column id" in str(exc)
    else:
        raise AssertionError("Expected operation failure for unknown column.")


def test_apply_board_operations_resolves_card_title_and_column_title() -> None:
    board = _seed_board()
    update = AiBoardUpdate(
        operations=[AiOperation(op="move_card", cardId="Initial", toColumnId="Done")]
    )

    next_board = apply_board_operations(board, update)

    backlog_column = next(column for column in next_board["columns"] if column["id"] == "col-backlog")
    done_column = next(column for column in next_board["columns"] if column["id"] == "col-done")
    assert backlog_column["cardIds"] == []
    assert done_column["cardIds"] == ["card-1"]


def test_enrich_operations_from_message_fills_missing_to_column() -> None:
    board = _seed_board()
    update = AiBoardUpdate(
        operations=[AiOperation(op="move_card", cardId="Initial")]
    )

    enriched = enrich_operations_from_message(
        update,
        board,
        "Can you move Initial to the Done column?",
    )

    assert enriched.operations[0].toColumnId == "col-done"


def test_enrich_operations_from_message_fills_missing_create_title() -> None:
    board = _seed_board()
    update = AiBoardUpdate(
        operations=[AiOperation(op="create_card", cardId="prepare launch brief")]
    )

    enriched = enrich_operations_from_message(
        update,
        board,
        "Create a card in Backlog called Prepare launch brief.",
    )

    assert enriched.operations[0].title == "Prepare launch brief"