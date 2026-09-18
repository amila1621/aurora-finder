import logging

import anthropic

from app.core.config import settings

logger = logging.getLogger(__name__)

_client: anthropic.AsyncAnthropic | None = None


def get_ai_client() -> anthropic.AsyncAnthropic | None:
    """Returns a shared Anthropic client, or None if CLAUDE_API_KEY isn't configured.

    Callers (aurora/ai_enhancer.py, ai_chat/service.py) must treat None as an
    expected, non-error condition and degrade gracefully — never raise here.
    """
    global _client
    if not settings.CLAUDE_API_KEY:
        return None
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.CLAUDE_API_KEY)
    return _client
