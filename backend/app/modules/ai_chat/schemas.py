from pydantic import BaseModel, Field

from app.core.config import settings


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=settings.AI_CHAT_MAX_MESSAGE_CHARS)


class ChatResponse(BaseModel):
    reply: str
    # Free-tier messages left in the rolling 24h window; None for pass holders (unlimited).
    remaining: int | None = None
