"""
تنفيذ OpenRouter لـ LLMProvider. الموديل الافتراضي openrouter/free (قابل للتهيئة
عبر OPENROUTER_MODEL). أي فشل (rate limit / timeout / رد غير متوقع) بيتحوّل لاستثناء
واضح من app.ai.provider — الاستدعاء اللي بينادي على complete() هو المسؤول عن قرار
الـ fallback (مثلاً: عرض رسالة "الذكاء الاصطناعي غير متاح حاليًا" والاستمرار بباقي الـ CRM).
"""

from __future__ import annotations

import time

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.ai.provider import (
    AIMalformedResponseError,
    AIRateLimitError,
    AITimeoutError,
    AIUnavailableError,
    LLMMessage,
    LLMProvider,
    LLMResponse,
)
from app.core.config import Settings

_RETRYABLE = (httpx.TimeoutException, httpx.ConnectError)


class OpenRouterProvider(LLMProvider):
    def __init__(self, settings: Settings):
        self._settings = settings

    def complete(
        self,
        messages: list[LLMMessage],
        *,
        max_tokens: int = 800,
        temperature: float = 0.3,
    ) -> LLMResponse:
        if not self._settings.OPENROUTER_API_KEY:
            raise AIUnavailableError("OPENROUTER_API_KEY is not configured")

        payload = {
            "model": self._settings.OPENROUTER_MODEL,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        headers = {
            "Authorization": f"Bearer {self._settings.OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "X-Title": self._settings.APP_NAME,
        }

        started = time.monotonic()
        try:
            data = self._post_with_retry(payload, headers)
        except httpx.TimeoutException as exc:
            raise AITimeoutError(f"OpenRouter request timed out: {exc}") from exc
        except httpx.HTTPStatusError as exc:
            self._raise_for_status(exc)
            raise  # unreachable, keeps type checkers happy
        latency_ms = int((time.monotonic() - started) * 1000)

        try:
            choice = data["choices"][0]
            content = choice["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise AIMalformedResponseError(f"Unexpected OpenRouter response shape: {exc}") from exc

        return LLMResponse(
            content=content,
            model=data.get("model", self._settings.OPENROUTER_MODEL),
            latency_ms=latency_ms,
            finish_reason=choice.get("finish_reason"),
        )

    def _post_with_retry(self, payload: dict, headers: dict) -> dict:
        @retry(
            retry=retry_if_exception_type(_RETRYABLE),
            stop=stop_after_attempt(self._settings.OPENROUTER_MAX_RETRIES + 1),
            wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
            reraise=True,
        )
        def _request() -> dict:
            with httpx.Client(
                base_url=self._settings.OPENROUTER_BASE_URL,
                timeout=self._settings.OPENROUTER_TIMEOUT_SECONDS,
            ) as client:
                response = client.post("/chat/completions", json=payload, headers=headers)
                response.raise_for_status()
                return response.json()

        return _request()

    @staticmethod
    def _raise_for_status(exc: httpx.HTTPStatusError) -> None:
        status = exc.response.status_code
        if status == 429:
            raise AIRateLimitError("OpenRouter rate limit exceeded (429)") from exc
        if status in (401, 403):
            raise AIUnavailableError(f"OpenRouter rejected the API key ({status})") from exc
        if status >= 500:
            raise AIUnavailableError(f"OpenRouter server error ({status})") from exc
        detail = exc.response.text[:200]
        raise AIUnavailableError(f"OpenRouter request failed ({status}): {detail}") from exc
