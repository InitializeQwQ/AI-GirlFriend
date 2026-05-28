from __future__ import annotations

from openai import OpenAI

from .config import ModelParams


class OpenAIChatClient:
    def __init__(self, api_key: str, model: str, base_url: str, params: ModelParams) -> None:
        self.model = model
        self.params = params
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    def chat(self, messages: list[dict[str, str]]) -> str:
        for _ in range(3):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.params.temperature,
                top_p=self.params.top_p,
                max_tokens=self.params.max_tokens,
                frequency_penalty=self.params.frequency_penalty,
                presence_penalty=self.params.presence_penalty,
            )

            content = response.choices[0].message.content
            if content is not None:
                cleaned = str(content).strip().strip('"').strip()
                return cleaned

        raise RuntimeError("模型连续3次返回空响应")
