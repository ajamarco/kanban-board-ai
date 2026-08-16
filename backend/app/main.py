from __future__ import annotations

import os
from pathlib import Path
from typing import Self

from dotenv import load_dotenv
from fastapi import Body
from fastapi import FastAPI
from fastapi import HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pydantic import Field
from pydantic import model_validator

from app.ai_board import AiBoardError
from app.ai_board import AiBoardUpdate
from app.ai_board import AiConversationMessage
from app.ai_board import AiStructuredResponse
from app.ai_board import apply_board_operations
from app.ai_board import build_structured_prompt
from app.ai_board import enrich_operations_from_message
from app.ai_board import parse_structured_response
from app.ai_client import MODEL_NAME
from app.ai_client import OpenRouterError
from app.ai_client import request_completion
from app.kanban_db import get_board
from app.kanban_db import initialize_database
from app.kanban_db import replace_board

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")

STATIC_DIR = ROOT_DIR / "backend" / "static"
SITE_DIR = STATIC_DIR / "site"
SMOKE_INDEX_FILE = STATIC_DIR / "index.html"

app = FastAPI(title="PM MVP Backend")


class CardPayload(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    details: str = ""


class ColumnPayload(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    cardIds: list[str]


class BoardPayload(BaseModel):
    columns: list[ColumnPayload]
    cards: dict[str, CardPayload]

    @model_validator(mode="after")
    def validate_board(self) -> Self:
        column_ids = [column.id for column in self.columns]
        if len(column_ids) != len(set(column_ids)):
            raise ValueError("Column ids must be unique.")

        card_ids_in_columns: list[str] = []
        for column in self.columns:
            card_ids_in_columns.extend(column.cardIds)

        if len(card_ids_in_columns) != len(set(card_ids_in_columns)):
            raise ValueError("Each card id must appear only once in columns.")

        if set(card_ids_in_columns) != set(self.cards.keys()):
            raise ValueError("Columns cardIds must match cards keys exactly.")

        for card_id, card in self.cards.items():
            if card.id != card_id:
                raise ValueError("Card key and card.id must be identical.")

        return self


class AiConnectRequest(BaseModel):
    message: str = Field(min_length=1)


class AiConnectMetadata(BaseModel):
    provider: str
    model: str
    providerModel: str | None = None
    requestId: str | None = None
    usage: dict[str, object] | None = None


class AiConnectResponse(BaseModel):
    reply: str
    metadata: AiConnectMetadata


class AiBoardRequest(BaseModel):
    message: str = Field(min_length=1)
    history: list[AiConversationMessage] = Field(default_factory=list)


class AiBoardResponse(BaseModel):
    assistantMessage: str
    boardUpdate: AiBoardUpdate | None
    board: BoardPayload
    metadata: AiConnectMetadata


@app.on_event("startup")
def startup() -> None:
    initialize_database()
    get_board("user")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/hello")
def hello() -> dict[str, object]:
    return {
        "message": "Hello from FastAPI",
        "model": MODEL_NAME,
        "openrouterKeyConfigured": bool(os.getenv("OPENROUTER_API_KEY")),
    }


@app.get("/api/board/{username}")
def read_board(username: str) -> BoardPayload:
    return BoardPayload.model_validate(get_board(username))


@app.put("/api/board/{username}")
def write_board(username: str, payload: BoardPayload = Body(...)) -> BoardPayload:
    return BoardPayload.model_validate(replace_board(username, payload.model_dump()))


@app.post("/api/ai/connect")
def ai_connect(payload: AiConnectRequest) -> AiConnectResponse:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="OPENROUTER_API_KEY is not configured.")

    try:
        provider_payload = request_completion(payload.message, api_key)
    except OpenRouterError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return AiConnectResponse(
        reply=str(provider_payload["reply"]),
        metadata=AiConnectMetadata(
            provider="openrouter",
            model=MODEL_NAME,
            providerModel=(
                str(provider_payload["providerModel"])
                if provider_payload.get("providerModel") is not None
                else None
            ),
            requestId=(
                str(provider_payload["id"])
                if provider_payload.get("id") is not None
                else None
            ),
            usage=(
                provider_payload["usage"]
                if isinstance(provider_payload.get("usage"), dict)
                else None
            ),
        ),
    )


@app.post("/api/ai/board/{username}")
def ai_board(username: str, payload: AiBoardRequest) -> AiBoardResponse:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="OPENROUTER_API_KEY is not configured.")

    current_board = get_board(username)
    prompt = build_structured_prompt(
        board=current_board,
        message=payload.message,
        history=payload.history,
    )

    try:
        provider_payload = request_completion(prompt, api_key)
    except OpenRouterError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    try:
        structured = parse_structured_response(str(provider_payload["reply"]))
    except AiBoardError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    next_board = current_board
    if structured.boardUpdate is not None:
        effective_update = enrich_operations_from_message(
            structured.boardUpdate,
            current_board,
            payload.message,
        )
        try:
            applied_board = apply_board_operations(current_board, effective_update)
        except AiBoardError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        next_board = replace_board(username, applied_board)

    return AiBoardResponse(
        assistantMessage=structured.assistantMessage,
        boardUpdate=effective_update if structured.boardUpdate is not None else None,
        board=BoardPayload.model_validate(next_board),
        metadata=AiConnectMetadata(
            provider="openrouter",
            model=MODEL_NAME,
            providerModel=(
                str(provider_payload["providerModel"])
                if provider_payload.get("providerModel") is not None
                else None
            ),
            requestId=(
                str(provider_payload["id"])
                if provider_payload.get("id") is not None
                else None
            ),
            usage=(
                provider_payload["usage"]
                if isinstance(provider_payload.get("usage"), dict)
                else None
            ),
        ),
    )


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    if SITE_DIR.exists():
        return (SITE_DIR / "index.html").read_text(encoding="utf-8")
    return SMOKE_INDEX_FILE.read_text(encoding="utf-8")


if SITE_DIR.exists():
    app.mount("/", StaticFiles(directory=SITE_DIR, html=True), name="site")
