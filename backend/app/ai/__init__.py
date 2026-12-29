"""
نقطة الدخول الوحيدة لباقي التطبيق للحصول على مزوّد الذكاء الاصطناعي.

الاستخدام:

    from app.ai import get_llm_provider

    provider = get_llm_provider()
    if provider is None:
        # الذكاء الاصطناعي متعطّل (لا يوجد OPENROUTER_API_KEY) — استمر بدون ميزات AI
        ...
    else:
        response = provider.complete([...])
"""

from app.ai.openrouter_provider import OpenRouterProvider
from app.ai.provider import (
    AIMalformedResponseError,
    AIProviderError,
    AIRateLimitError,
    AITimeoutError,
    AIUnavailableError,
    LLMMessage,
    LLMProvider,
    LLMResponse,
)
from app.core.config import get_settings

__all__ = [
    "AIMalformedResponseError",
    "AIProviderError",
    "AIRateLimitError",
    "AITimeoutError",
    "AIUnavailableError",
    "LLMMessage",
    "LLMProvider",
    "LLMResponse",
    "get_llm_provider",
]


def get_llm_provider() -> LLMProvider | None:
    settings = get_settings()
    if not settings.ai_enabled:
        return None
    return OpenRouterProvider(settings)
