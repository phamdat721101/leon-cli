from __future__ import annotations
from typing import Protocol
import httpx
from leon import config


class LLMClient(Protocol):
    def chat(self, messages: list[dict]) -> str: ...


# ---------------------------------------------------------------------------
# Provider implementations
# ---------------------------------------------------------------------------

class _GeminiClient:
    _CHAT_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"

    def chat(self, messages: list[dict]) -> str:
        system = next((m["content"] for m in messages if m["role"] == "system"), "")
        turns = [m for m in messages if m["role"] != "system"]
        contents = [
            {"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]}
            for m in turns
        ]
        body: dict = {"contents": contents}
        if system:
            body["system_instruction"] = {"parts": [{"text": system}]}
        with httpx.Client(timeout=90) as c:
            r = c.post(f"{self._CHAT_URL}?key={config.GEMINI_API_KEY}", json=body)
            r.raise_for_status()
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]


class _AnthropicClient:
    def chat(self, messages: list[dict]) -> str:
        import anthropic
        system = next((m["content"] for m in messages if m["role"] == "system"), "")
        turns = [m for m in messages if m["role"] != "system"]
        client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        kwargs: dict = {"model": "claude-sonnet-4-6", "max_tokens": 2048, "messages": turns}
        if system:
            kwargs["system"] = system
        resp = client.messages.create(**kwargs)
        return resp.content[0].text


class _OpenAIClient:
    def chat(self, messages: list[dict]) -> str:
        from openai import OpenAI
        client = OpenAI(api_key=config.OPENAI_API_KEY)
        resp = client.chat.completions.create(model="gpt-4o-mini", messages=messages)
        return resp.choices[0].message.content or ""


class _OllamaClient:
    _URL = "http://localhost:11434/api/chat"

    def __init__(self, model: str = "llama3") -> None:
        self.model = model

    def chat(self, messages: list[dict]) -> str:
        with httpx.Client(timeout=120) as c:
            r = c.post(self._URL, json={"model": self.model, "messages": messages, "stream": False})
            r.raise_for_status()
            return r.json()["message"]["content"]


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def get_client(provider: str | None = None) -> LLMClient:
    p = (provider or config.LLM_PROVIDER).lower()
    if p == "gemini":
        return _GeminiClient()
    if p == "anthropic":
        return _AnthropicClient()
    if p == "openai":
        return _OpenAIClient()
    if p.startswith("ollama"):
        model = p.split(":", 1)[1] if ":" in p else "llama3"
        return _OllamaClient(model)
    raise ValueError(f"Unknown LLM provider: {p!r}. Choose: gemini | anthropic | openai | ollama[:model]")
