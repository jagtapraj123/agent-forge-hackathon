"""TokenRouter client — all LLM calls must go through this module."""

from __future__ import annotations

import json
import re
from typing import Any, Literal, TypeVar

import httpx
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ModelId = Literal["glm-5.1", "qwen3-coder"]
T = TypeVar("T", bound=BaseModel)


class TokenRouterSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", populate_by_name=True
    )

    tokenrouter_api_key: str = Field(default="", validation_alias="TOKENROUTER_API_KEY")
    tokenrouter_base_url: str = Field(
        default="https://api.tokenrouter.io/v1",
        validation_alias="TOKENROUTER_API_URL",
    )
    tokenrouter_embedding_model: str = Field(
        default="openai/text-embedding-3-small",
        validation_alias="TOKENROUTER_EMBEDDING_MODEL",
    )


class TokenRouterClient:
    """Thin wrapper around TokenRouter (OpenAI-compatible chat + embeddings)."""

    def __init__(self, settings: TokenRouterSettings | None = None) -> None:
        self._settings = settings or TokenRouterSettings()

    @property
    def configured(self) -> bool:
        return bool(self._settings.tokenrouter_api_key)

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._settings.tokenrouter_api_key}"}

    async def complete(
        self,
        *,
        model: ModelId,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
        **kwargs: Any,
    ) -> str:
        if not self.configured:
            raise RuntimeError("TOKENROUTER_API_KEY is not configured")

        async with httpx.AsyncClient(
            base_url=self._settings.tokenrouter_base_url.rstrip("/"),
            headers=self._headers(),
            timeout=120.0,
        ) as client:
            response = await client.post(
                "/chat/completions",
                json={
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                    **kwargs,
                },
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def complete_json(
        self,
        *,
        model: ModelId,
        messages: list[dict[str, str]],
        response_model: type[T],
        temperature: float = 0.1,
    ) -> T:
        raw = await self.complete(
            model=model,
            messages=messages,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        return response_model.model_validate(_parse_json(raw))

    async def embed(self, text: str) -> list[float]:
        if not self.configured:
            raise RuntimeError("TOKENROUTER_API_KEY is not configured")

        async with httpx.AsyncClient(
            base_url=self._settings.tokenrouter_base_url.rstrip("/"),
            headers=self._headers(),
            timeout=60.0,
        ) as client:
            response = await client.post(
                "/embeddings",
                json={
                    "model": self._settings.tokenrouter_embedding_model,
                    "input": text,
                },
            )
            response.raise_for_status()
            data = response.json()
            return list(data["data"][0]["embedding"])


def _parse_json(raw: str) -> Any:
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
    return json.loads(text)
