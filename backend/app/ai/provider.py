"""
طبقة تجريد لمزوّد الذكاء الاصطناعي (LLMProvider).

النطاق الحالي: OpenRouter فقط (openrouter/free افتراضيًا)، لكن أي كود في الـ CRM
(AI Copilot، Lead Scoring explanation، RAG لاحقًا...) يتكلم مع `LLMProvider` فقط
ومش عارف تفاصيل OpenRouter، عشان نقدر نضيف مزوّد تاني لاحقًا بدون تعديل باقي الكود.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class LLMMessage:
    role: Role
    content: str


@dataclass(frozen=True)
class LLMResponse:
    content: str
    model: str
    latency_ms: int
    finish_reason: str | None = None


class AIProviderError(Exception):
    """كل أخطاء الذكاء الاصطناعي ترث من هنا — الـ CRM يقدر يمسك الاستثناء العام ده
    ويستمر في العمل بدون الميزات الذكية بدل ما يوقع الطلب بالكامل."""


class AIUnavailableError(AIProviderError):
    """لا يوجد مفتاح API، أو الموديل مش متاح، أو الذكاء الاصطناعي متعطّل بالإعدادات."""


class AIRateLimitError(AIProviderError):
    """تم تجاوز حد الطلبات (429) عند المزوّد."""


class AITimeoutError(AIProviderError):
    """انتهت مهلة الاتصال بالمزوّد."""


class AIMalformedResponseError(AIProviderError):
    """رجع رد من المزوّد لكن بشكل غير متوقع (مفيش choices/content مثلًا)."""


class LLMProvider(ABC):
    @abstractmethod
    def complete(
        self,
        messages: list[LLMMessage],
        *,
        max_tokens: int = 800,
        temperature: float = 0.3,
    ) -> LLMResponse:
        """يرجّع رد نصي واحد. يرمي أحد استثناءات AIProviderError عند أي مشكلة —
        لا يرجّع أبدًا None أو نص وهمي بدل الخطأ."""
        raise NotImplementedError
