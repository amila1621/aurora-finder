"""POST /api/ai/chat — server-side Claude proxy for the dashboard chat panel.

NOTE: this router is NOT yet wired into `app/main.py` (out of scope for this
module per the task boundaries — `app/main.py` is backend-owned). Whoever owns
`main.py` needs to add:

    from app.modules.ai_chat.router import router as ai_chat_router
    app.include_router(ai_chat_router)
"""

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
