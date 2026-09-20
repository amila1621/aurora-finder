from pydantic import BaseModel, Field, model_validator

from app.core.config import settings


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=settings.AI_CHAT_MAX_MESSAGE_CHARS)
    # The location the viewer is looking at, so the answer is about their conditions and not the
    # default location's: a curated place id, or browser coordinates. Omit for the default.
    place: str | None = Field(default=None, max_length=64)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def _one_location_form(self) -> "ChatRequest":
        if (self.lat is None) != (self.lon is None):
            raise ValueError("lat and lon go together")
        if self.place is not None and self.lat is not None:
            raise ValueError("pass either place or lat/lon, not both")
        return self


class ChatResponse(BaseModel):
    reply: str
    # Free-tier messages left in the rolling 24h window; None for pass holders (unlimited).
    remaining: int | None = None
