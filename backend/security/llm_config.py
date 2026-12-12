"""Validation of user-supplied LLM settings (X-LLM-* headers)."""

import os
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from .url_guard import UnsafeURLError, validate_public_url

DEFAULT_MODEL = "gpt-4o"
_MODEL_RE = re.compile(r"^[A-Za-z0-9._:/-]{1,64}$")
_KEY_RE = re.compile(r"^[\x21-\x7e]{8,256}$")


def _allowlist() -> set[str]:
    raw = os.getenv(
        "LLM_BASE_URL_ALLOWLIST",
        "api.openai.com,api.deepseek.com,api.moonshot.cn,dashscope.aliyuncs.com",
    )
    return {h.strip().lower() for h in raw.split(",") if h.strip()}


class InvalidLLMConfigError(ValueError):
    pass


@dataclass(frozen=True)
class LLMConfig:
    api_key: str
    base_url: str
    model: str


def parse_llm_config(api_key: str, base_url: str | None, model: str | None) -> LLMConfig:
    api_key = api_key.strip()
    if not _KEY_RE.match(api_key):
        raise InvalidLLMConfigError("Invalid LLM API key format")

    model = (model or "").strip() or DEFAULT_MODEL
    if not _MODEL_RE.match(model):
        raise InvalidLLMConfigError("Invalid LLM model name")

    base_url = (base_url or "").strip()
    if base_url:
        parts = urlsplit(base_url)
        if parts.scheme.lower() != "https":
            raise InvalidLLMConfigError("LLM base URL must use https")
        if (parts.hostname or "").lower() not in _allowlist():
            raise InvalidLLMConfigError("LLM base URL host is not allowed")
        try:
            validate_public_url(base_url, schemes={"https"})
        except UnsafeURLError as e:
            raise InvalidLLMConfigError(f"Invalid LLM base URL: {e}") from e
    return LLMConfig(api_key=api_key, base_url=base_url, model=model)
