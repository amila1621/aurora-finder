"""POST /api/ai/chat — server-side Claude proxy for the dashboard chat panel."""

import logging

from fastapi import APIRouter

from app.core.cache import cache
from app.modules.ai_chat.schemas import ChatRequest, ChatResponse
from app.modules.ai_chat.service import get_chat_reply

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/api/ai/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    snapshot = await cache.get()
    reply = await get_chat_reply(request.message, snapshot)
    return ChatResponse(reply=reply)
