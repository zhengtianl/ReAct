from __future__ import annotations

import os
from typing import Protocol

from openai import OpenAI


class LLMClient(Protocol):
    def complete(self, system: str, messages: list[dict[str, str]]) -> str: ...


class OpenAIChatLLM:
    def __init__(
        self,
        model: str | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
    ) -> None:
        self.model = model or os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        key = api_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise RuntimeError(
                "未设置 OPENAI_API_KEY。请在环境变量或 .env 中配置，或在代码里传入 api_key。"
            )
        kwargs: dict = {"api_key": key}
        if base_url or os.environ.get("OPENAI_BASE_URL"):
            kwargs["base_url"] = base_url or os.environ.get("OPENAI_BASE_URL")
        self._client = OpenAI(**kwargs)

    def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        resp = self._client.chat.completions.create(
            model=self.model,
            temperature=0,
            messages=[{"role": "system", "content": system}, *messages],
        )
        choice = resp.choices[0].message.content
        return (choice or "").strip()
