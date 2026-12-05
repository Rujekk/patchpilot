"""Real LLM client (Gemini) — the only LLM path PatchPilot uses.

Key comes from the environment (LLM_API_KEY) at deploy time, never from
the repo or chat. No canned/fake responses anywhere in this module: if the
API call fails, the caller gets an exception, not invented text.
"""
from __future__ import annotations

import json
import os

import httpx

MODEL = os.environ.get("LLM_MODEL", "gemini-3.5-flash-lite")
API_URL = ("https://generativelanguage.googleapis.com/v1beta/models/"
           f"{MODEL}:generateContent")


class LLMError(RuntimeError):
    pass


class GeminiClient:
    def __init__(self, api_key: str | None = None,
                 transport: httpx.BaseTransport | None = None):
        self.api_key = api_key or os.environ.get("LLM_API_KEY", "")
        self._transport = transport

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def generate(self, prompt: str, timeout: int = 60) -> tuple[str, int]:
        """Return (text, tokens_used). Raises LLMError on any failure."""
        if not self.api_key:
            raise LLMError("LLM_API_KEY is not configured")
        payload = {"contents": [{"parts": [{"text": prompt}]}],
                   "generationConfig": {"temperature": 0.2}}
        try:
            with httpx.Client(transport=self._transport,
                              timeout=timeout) as client:
                resp = client.post(
                    API_URL, params={"key": self.api_key}, json=payload)
        except httpx.HTTPError as exc:
            raise LLMError(f"Gemini request failed: {exc}") from exc
        if resp.status_code != 200:
            raise LLMError(f"Gemini HTTP {resp.status_code}: "
                           f"{resp.text[:300]}")
        data = resp.json()
        try:
            text = data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as exc:
            raise LLMError(f"unexpected Gemini response: "
                           f"{json.dumps(data)[:300]}") from exc
        tokens = int(data.get("usageMetadata", {}).get("totalTokenCount", 0))
        return text, tokens
