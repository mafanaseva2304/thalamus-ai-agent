from __future__ import annotations
from typing import AsyncGenerator, Optional, Dict, Any, List
import os, json, asyncio, aiohttp, requests
from aiohttp import ClientTimeout
from collections import defaultdict

_DEFAULT_URL = "http://127.0.0.1:11434/v1"  # ollama openai-compatible

def _default_headers() -> Dict[str, str]:
    hdr = {}
    if (key := os.getenv("OPENAI_API_KEY")):
        hdr["Authorization"] = f"Bearer {key}"
    return hdr

class OpenAIChatClient:
    """ OpenAI-совместимый клиент
      - POST /chat/completions
      - sync generate(); async astream()
      - optional persistent aiohttp-сессии по session_id
    """
    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None,
                 headers: Optional[Dict[str, str]] = None):
        self.base_url = base_url or os.getenv("LLM_URL", _DEFAULT_URL)
        self.model = model or os.getenv("LLM_MODEL", "gpt-3.5-turbo")
        self.headers = headers or _default_headers()
        self._sessions: Dict[str, aiohttp.ClientSession] = {}
        self._locks: Dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    def generate(self, messages: List[Dict[str, str]], *, max_tokens: int | None = None,
                 extra: Optional[Dict[str, Any]] = None) -> str:
        payload: Dict[str, Any] = {"model": self.model, "messages": messages, "stream": False}
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if extra:
            payload.update(extra)
        r = requests.post(f"{self.base_url}/chat/completions", json=payload,
                          headers=self.headers, timeout=(30, 300))
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"].strip()

    async def _get_or_create_session(self, sid: str) -> aiohttp.ClientSession:
        async with self._locks[sid]:
            sess = self._sessions.get(sid)
            if not sess or sess.closed:
                sess = aiohttp.ClientSession(headers=self.headers)
                self._sessions[sid] = sess
            return sess

    async def _close_session(self, sid: str):
        async with self._locks[sid]:
            sess = self._sessions.pop(sid, None)
            if sess:
                await sess.close()

    async def astream(self, messages: List[Dict[str, str]], *, max_tokens: int | None = None,
                      session_id: str | None = None, extra: Optional[Dict[str, Any]] = None
                     ) -> AsyncGenerator[str, None]:
        timeout = ClientTimeout(total=None, sock_connect=30, sock_read=300)
        payload: Dict[str, Any] = {"model": self.model, "messages": messages, "stream": True}
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if extra:
            payload.update(extra)

        async def _stream(sess: aiohttp.ClientSession):
            async with sess.post(f"{self.base_url}/chat/completions", json=payload, timeout=timeout) as resp:
                resp.raise_for_status()
                async for line_bytes in resp.content:
                    line = line_bytes.decode("utf-8", errors="ignore")
                    if not line.startswith("data: "):
                        continue
                    data_str = line[6:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        delta = (data.get("choices") or [{}])[0].get("delta") or {}
                        chunk = delta.get("content") or ""
                        if chunk:
                            yield chunk
                    except json.JSONDecodeError:
                        continue

        if session_id:
            sess = await self._get_or_create_session(session_id)
            try:
                async for ch in _stream(sess):
                    yield ch
            except Exception:
                await self._close_session(session_id)
                raise
        else:
            async with aiohttp.ClientSession(headers=self.headers) as sess:
                async for ch in _stream(sess):
                    yield ch
