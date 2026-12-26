import logging
from typing import Any

import httpx
from pydantic import ValidationError

from app.core.config import settings
from app.modules.ai_reports.prompts import SYSTEM_PROMPT, build_user_prompt
from app.modules.ai_reports.schemas import ReportContent

logger = logging.getLogger(__name__)


class AIConfigurationError(Exception):
    pass


class AIProviderError(Exception):
    pass


class AITimeoutError(AIProviderError):
    pass


class AIResponseError(Exception):
    pass


def is_ai_configured() -> bool:
    return bool(settings.ai_api_key and settings.ai_api_key.strip() and settings.ai_model.strip())


def generate_report(payload: dict[str, Any]) -> ReportContent:
    """Call an OpenAI-compatible chat-completions endpoint and validate its JSON."""
    if not is_ai_configured():
        raise AIConfigurationError("AI API не настроен")

    url = f"{settings.ai_api_base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.ai_api_key.strip()}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    body = {
        "model": settings.ai_model.strip(),
        "temperature": 0.2,
        "max_tokens": 1800,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(payload)},
        ],
    }

    try:
        response = httpx.post(
            url,
            headers=headers,
            json=body,
            timeout=settings.ai_timeout_seconds,
        )
        response.raise_for_status()
    except httpx.TimeoutException as exc:
        logger.warning("AI provider request timed out")
        raise AITimeoutError("AI API не ответил за отведённое время") from exc
    except httpx.HTTPStatusError as exc:
        logger.warning("AI provider returned HTTP %s", exc.response.status_code)
        raise AIProviderError("AI API отклонил запрос или временно недоступен") from exc
    except httpx.HTTPError as exc:
        logger.warning("AI provider connection failed: %s", type(exc).__name__)
        raise AIProviderError("Не удалось связаться с AI API") from exc

    try:
        provider_data = response.json()
        message_content = provider_data["choices"][0]["message"]["content"]
        if isinstance(message_content, list):
            # Some OpenAI-compatible gateways wrap text in content blocks.
            message_content = "".join(
                part.get("text", "") for part in message_content if isinstance(part, dict)
            )
        if not isinstance(message_content, str):
            raise ValueError("AI response content is not text")
        import json

        decoded = json.loads(message_content)
        return ReportContent.model_validate(decoded)
    except (KeyError, IndexError, TypeError, ValueError, ValidationError) as exc:
        logger.warning("AI provider response did not match the report schema")
        raise AIResponseError("AI API вернул ответ в неподдерживаемом формате") from exc
