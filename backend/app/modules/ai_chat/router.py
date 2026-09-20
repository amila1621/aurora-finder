"""POST /api/ai/chat — server-side Claude proxy for the dashboard chat panel.

Pass holders (premium tier) are unlimited; everyone else is capped by `quota.ChatQuota`.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request

from app.core.cache import cache
from app.core.config import settings
from app.modules.ai_chat.quota import chat_quota
from app.modules.ai_chat.schemas import ChatRequest, ChatResponse
from app.modules.ai_chat.service import get_chat_reply
from app.modules.auth.dependencies import get_current_account, get_current_tier
from app.modules.auth.models import Account

logger = logging.getLogger(__name__)

router = APIRouter()


def _quota_key(account: Account | None, request: Request) -> str:
    if account is not None:
        return f"acct:{account.id}"
    return f"ip:{request.client.host if request.client else 'unknown'}"


@router.post("/api/ai/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    request: Request,
    tier: str = Depends(get_current_tier),
    account: Account | None = Depends(get_current_account),
) -> ChatResponse:
    remaining: int | None = None
    if tier != "premium":
        result = chat_quota.try_consume(
            _quota_key(account, request),
            per_client_limit=settings.AI_CHAT_FREE_DAILY_LIMIT,
            global_limit=settings.AI_CHAT_FREE_GLOBAL_DAILY_LIMIT,
        )
        if not result.allowed:
            raise HTTPException(
                status_code=429,
                detail="You've used your free AI chat messages for today. Get a pass for unlimited chat.",
            )
        remaining = result.remaining

    snapshot = await cache.get()
    reply = await get_chat_reply(body.message, snapshot)
    return ChatResponse(reply=reply, remaining=remaining)
