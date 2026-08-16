from __future__ import annotations

import copy
import json
import re
from typing import Any
from typing import Literal

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field
from pydantic import ValidationError


class AiBoardError(RuntimeError):
    """Raised when AI payload parsing or operation application fails."""


class AiConversationMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class AiOperation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    op: Literal["create_card", "update_card", "move_card", "delete_card"]
    cardId: str = Field(min_length=1)
    title: str | None = None
    details: str | None = None
    fromColumnId: str | None = None
    toColumnId: str | None = None
    position: int | None = Field(default=None, ge=0)


class AiBoardUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operations: list[AiOperation]


class AiStructuredResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assistantMessage: str = Field(min_length=1)
    boardUpdate: AiBoardUpdate | None


def _normalize_operation_name(value: str) -> str:
    compact = re.sub(r"[^a-z0-9]", "", value.lower())
    alias_map = {
        "createcard": "create_card",
        "addcard": "create_card",
        "newcard": "create_card",
        "insertcard": "create_card",
        "updatecard": "update_card",
        "editcard": "update_card",
        "modifycard": "update_card",
        "renamecard": "update_card",
        "movecard": "move_card",
        "movetodone": "move_card",
        "movetocolumn": "move_card",
        "deletecard": "delete_card",
        "removecard": "delete_card",
    }
    return alias_map.get(compact, value)


def _infer_to_column_from_op_alias(value: str) -> str | None:
    compact = re.sub(r"[^a-z0-9]", "", value.lower())
    if compact.startswith("moveto") and len(compact) > len("moveto"):
        return compact[len("moveto") :]
    return None


def _normalize_structured_payload(payload: Any) -> Any:
    if not isinstance(payload, dict):
        return payload

    normalized = dict(payload)

    if "assistantMessage" not in normalized:
        for key in ("assistant_message", "message"):
            candidate = normalized.get(key)
            if isinstance(candidate, str):
                normalized["assistantMessage"] = candidate
                break
    normalized.pop("assistant_message", None)

    if "boardUpdate" not in normalized and "board_update" in normalized:
        normalized["boardUpdate"] = normalized["board_update"]
    normalized.pop("board_update", None)

    board_update = normalized.get("boardUpdate")
    if not isinstance(board_update, dict):
        return normalized

    operations = board_update.get("operations")
    if not isinstance(operations, list):
        return normalized

    normalized_operations: list[Any] = []
    for operation in operations:
        if not isinstance(operation, dict):
            normalized_operations.append(operation)
            continue

        op_copy = dict(operation)
        if "op" not in op_copy and isinstance(op_copy.get("action"), str):
            op_copy["op"] = op_copy["action"]

        key_aliases = {
            "card_id": "cardId",
            "from_column_id": "fromColumnId",
            "to_column_id": "toColumnId",
            "from_column": "fromColumnId",
            "to_column": "toColumnId",
            "fromColumn": "fromColumnId",
            "toColumn": "toColumnId",
            "targetColumn": "toColumnId",
            "target_column": "toColumnId",
            "destinationColumn": "toColumnId",
            "destination_column": "toColumnId",
            "column": "toColumnId",
        }
        for old_key, new_key in key_aliases.items():
            if old_key in op_copy and new_key not in op_copy:
                op_copy[new_key] = op_copy[old_key]
            op_copy.pop(old_key, None)

        if isinstance(op_copy.get("op"), str):
            inferred_to_column = _infer_to_column_from_op_alias(op_copy["op"])
            if inferred_to_column and "toColumnId" not in op_copy:
                op_copy["toColumnId"] = inferred_to_column
            op_copy["op"] = _normalize_operation_name(op_copy["op"])

        normalized_operations.append(op_copy)

    normalized["boardUpdate"] = {
        **board_update,
        "operations": normalized_operations,
    }
    return normalized


def _extract_json_string(raw_text: str) -> str:
    stripped = raw_text.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if len(lines) >= 3 and lines[-1].strip() == "```":
            body = "\n".join(lines[1:-1]).strip()
            if body.startswith("json"):
                body = body[4:].strip()
            return body
    return stripped


def parse_structured_response(raw_text: str) -> AiStructuredResponse:
    json_text = _extract_json_string(raw_text)

    try:
        payload = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise AiBoardError("AI response was not valid JSON.") from exc

    payload = _normalize_structured_payload(payload)

    try:
        return AiStructuredResponse.model_validate(payload)
    except ValidationError as exc:
        raise AiBoardError(f"AI response failed schema validation: {exc}") from exc


def build_structured_prompt(
    board: dict[str, Any],
    message: str,
    history: list[AiConversationMessage],
) -> str:
    schema_description = {
        "type": "object",
        "additionalProperties": False,
        "required": ["assistantMessage", "boardUpdate"],
        "properties": {
            "assistantMessage": {"type": "string", "minLength": 1},
            "boardUpdate": {
                "anyOf": [
                    {"type": "null"},
                    {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["operations"],
                        "properties": {
                            "operations": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "additionalProperties": False,
                                    "required": ["op", "cardId"],
                                },
                            }
                        },
                    },
                ]
            },
        },
    }

    context_payload = {
        "board": board,
        "userMessage": message,
        "conversationHistory": [entry.model_dump() for entry in history],
    }

    return (
        "You are an assistant for a Kanban board. "
        "Return only a JSON object that matches the schema exactly and do not include markdown or extra text.\n"
        "Use op values exactly from this set: create_card, update_card, move_card, delete_card.\n"
        "Use existing card ids from board.cards keys for cardId, and existing column ids for fromColumnId/toColumnId whenever possible.\n"
        f"Schema: {json.dumps(schema_description, separators=(',', ':'))}\n"
        f"InputContext: {json.dumps(context_payload, separators=(',', ':'))}"
    )


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _compact_text(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def _resolve_card_id(cards: dict[str, dict[str, str]], card_identifier: str) -> str:
    if card_identifier in cards:
        return card_identifier

    normalized_identifier = _normalize_text(card_identifier)
    for card_id in cards.keys():
        if _normalize_text(card_id) == normalized_identifier:
            return card_id

    title_matches = [
        card_id
        for card_id, card in cards.items()
        if _normalize_text(str(card.get("title", ""))) == normalized_identifier
    ]
    if len(title_matches) == 1:
        return title_matches[0]
    if len(title_matches) > 1:
        raise AiBoardError(f"Card title is ambiguous: {card_identifier}")

    raise AiBoardError(f"Cannot resolve card id or title: {card_identifier}")


def _resolve_column_id(
    columns: list[dict[str, Any]],
    column_identifier: str,
    field_name: str,
) -> str:
    normalized_identifier = _normalize_text(column_identifier)
    compact_identifier = _compact_text(column_identifier)

    for column in columns:
        if str(column.get("id")) == column_identifier:
            return str(column["id"])
    for column in columns:
        if _normalize_text(str(column.get("id", ""))) == normalized_identifier:
            return str(column["id"])
    for column in columns:
        if _normalize_text(str(column.get("title", ""))) == normalized_identifier:
            return str(column["id"])
    for column in columns:
        if _compact_text(str(column.get("id", ""))) == compact_identifier:
            return str(column["id"])
    for column in columns:
        if _compact_text(str(column.get("title", ""))) == compact_identifier:
            return str(column["id"])

    raise AiBoardError(f"Unknown column id for {field_name}: {column_identifier}")


def _infer_column_id_from_message(
    columns: list[dict[str, Any]],
    user_message: str,
) -> str | None:
    normalized_message = _normalize_text(user_message)
    compact_message = _compact_text(user_message)

    matched_ids: list[str] = []
    for column in columns:
        column_id = str(column.get("id", ""))
        column_title = str(column.get("title", ""))

        normalized_id = _normalize_text(column_id)
        normalized_title = _normalize_text(column_title)
        compact_id = _compact_text(column_id)
        compact_title = _compact_text(column_title)

        if normalized_id and normalized_id in normalized_message:
            matched_ids.append(column_id)
            continue
        if normalized_title and normalized_title in normalized_message:
            matched_ids.append(column_id)
            continue
        if compact_id and compact_id in compact_message:
            matched_ids.append(column_id)
            continue
        if compact_title and compact_title in compact_message:
            matched_ids.append(column_id)
            continue

    if not matched_ids:
        return None

    return matched_ids[-1]


def _infer_card_title_from_message(user_message: str) -> str | None:
    quoted = re.search(r'"([^"]{2,120})"', user_message)
    if quoted:
        return quoted.group(1).strip()

    named_match = re.search(
        r"(?:called|named|titled)\s+([a-z0-9][a-z0-9\s\-_]{1,120})",
        user_message,
        flags=re.IGNORECASE,
    )
    if named_match:
        return named_match.group(1).strip(" .,!?")

    return None


def enrich_operations_from_message(
    update: AiBoardUpdate,
    board: dict[str, Any],
    user_message: str,
) -> AiBoardUpdate:
    columns = board.get("columns")
    if not isinstance(columns, list):
        return update

    inferred_column_id = _infer_column_id_from_message(columns, user_message)
    if inferred_column_id is None:
        return update

    next_operations: list[AiOperation] = []
    changed = False

    for operation in update.operations:
        update_values: dict[str, Any] = {}

        if operation.op in {"move_card", "create_card"} and not operation.toColumnId:
            update_values["toColumnId"] = inferred_column_id

        if operation.op == "create_card" and not operation.title:
            inferred_title = _infer_card_title_from_message(user_message)
            if inferred_title:
                update_values["title"] = inferred_title

        if update_values:
            next_operations.append(operation.model_copy(update=update_values))
            changed = True
            continue

        next_operations.append(operation)

    if not changed:
        return update

    return AiBoardUpdate(operations=next_operations)


def _generate_card_id(requested_id: str, title: str, cards: dict[str, dict[str, str]]) -> str:
    base_text = title.strip() or requested_id.strip() or "new-card"
    slug = re.sub(r"[^a-z0-9]+", "-", base_text.lower()).strip("-")
    if not slug:
        slug = "new-card"

    candidate = slug if slug.startswith("card-") else f"card-{slug}"
    suffix = 2
    while candidate in cards:
        candidate = f"card-{slug}-{suffix}"
        suffix += 1

    return candidate


def _find_column_index(columns: list[dict[str, Any]], column_id: str) -> int:
    for index, column in enumerate(columns):
        if column["id"] == column_id:
            return index
    raise AiBoardError(f"Unknown column id: {column_id}")


def _find_card_column_index(columns: list[dict[str, Any]], card_id: str) -> int:
    for index, column in enumerate(columns):
        if card_id in column["cardIds"]:
            return index
    raise AiBoardError(f"Card id not found in any column: {card_id}")


def _insert_card(card_ids: list[str], card_id: str, position: int | None) -> list[str]:
    next_ids = [existing for existing in card_ids if existing != card_id]
    insert_at = len(next_ids) if position is None else min(position, len(next_ids))
    next_ids.insert(insert_at, card_id)
    return next_ids


def _validate_board_integrity(board: dict[str, Any]) -> None:
    columns = board.get("columns")
    cards = board.get("cards")

    if not isinstance(columns, list) or not isinstance(cards, dict):
        raise AiBoardError("Board payload shape is invalid.")

    card_ids_in_columns: list[str] = []
    for column in columns:
        if not isinstance(column, dict):
            raise AiBoardError("Board columns are invalid.")
        card_ids = column.get("cardIds")
        if not isinstance(card_ids, list):
            raise AiBoardError("Board column cardIds are invalid.")
        card_ids_in_columns.extend(card_ids)

    if len(card_ids_in_columns) != len(set(card_ids_in_columns)):
        raise AiBoardError("Board update produced duplicate card references.")

    if set(card_ids_in_columns) != set(cards.keys()):
        raise AiBoardError("Board update card references do not match card entities.")


def apply_board_operations(board: dict[str, Any], update: AiBoardUpdate) -> dict[str, Any]:
    next_board = copy.deepcopy(board)
    columns = next_board["columns"]
    cards = next_board["cards"]

    for operation in update.operations:
        if operation.op == "create_card":
            if not operation.toColumnId:
                raise AiBoardError("create_card requires toColumnId.")

            card_title = (operation.title or "").strip()
            if not card_title:
                card_title = operation.cardId.strip()
            if not card_title:
                raise AiBoardError("create_card requires title.")

            new_card_id = operation.cardId
            if new_card_id in cards:
                raise AiBoardError(f"Cannot create existing card id: {new_card_id}")
            if not re.fullmatch(r"[A-Za-z0-9_-]+", new_card_id):
                new_card_id = _generate_card_id(new_card_id, card_title, cards)

            target_column_id = _resolve_column_id(columns, operation.toColumnId, "toColumnId")
            target_column_index = _find_column_index(columns, target_column_id)
            columns[target_column_index]["cardIds"] = _insert_card(
                columns[target_column_index]["cardIds"],
                new_card_id,
                operation.position,
            )
            cards[new_card_id] = {
                "id": new_card_id,
                "title": card_title,
                "details": operation.details or "No details yet.",
            }
            continue

        if operation.op == "update_card":
            resolved_card_id = _resolve_card_id(cards, operation.cardId)
            if operation.title is None and operation.details is None:
                raise AiBoardError("update_card requires title or details.")

            if operation.title is not None:
                cards[resolved_card_id]["title"] = operation.title
            if operation.details is not None:
                cards[resolved_card_id]["details"] = operation.details
            continue

        if operation.op == "move_card":
            resolved_card_id = _resolve_card_id(cards, operation.cardId)
            if not operation.toColumnId:
                raise AiBoardError("move_card requires toColumnId.")

            source_column_index = _find_card_column_index(columns, resolved_card_id)
            source_column = columns[source_column_index]

            if operation.fromColumnId:
                resolved_from_column_id = _resolve_column_id(
                    columns,
                    operation.fromColumnId,
                    "fromColumnId",
                )
            else:
                resolved_from_column_id = source_column["id"]

            if source_column["id"] != resolved_from_column_id:
                raise AiBoardError(
                    f"move_card fromColumnId mismatch for card id: {resolved_card_id}"
                )

            source_column["cardIds"] = [
                card_id for card_id in source_column["cardIds"] if card_id != resolved_card_id
            ]

            target_column_id = _resolve_column_id(columns, operation.toColumnId, "toColumnId")
            target_column_index = _find_column_index(columns, target_column_id)
            columns[target_column_index]["cardIds"] = _insert_card(
                columns[target_column_index]["cardIds"],
                resolved_card_id,
                operation.position,
            )
            continue

        if operation.op == "delete_card":
            resolved_card_id = _resolve_card_id(cards, operation.cardId)

            del cards[resolved_card_id]
            for column in columns:
                column["cardIds"] = [
                    card_id for card_id in column["cardIds"] if card_id != resolved_card_id
                ]

    _validate_board_integrity(next_board)
    return next_board