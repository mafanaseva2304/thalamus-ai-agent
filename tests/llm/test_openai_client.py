# tests/llm/test_openai_client.py
import json
import pytest

from thalamus.llm.openai_client import OpenAIChatClient


class _ReqResp:
    def __init__(self, payload):
        self._payload = payload
    def raise_for_status(self): 
        pass
    def json(self): 
        return self._payload

def test_generate_uses_requests_monkeypatch(monkeypatch):
    captured = {}

    def fake_post(url, json=None, headers=None, timeout=None):
        captured["url"] = url
        captured["json"] = json
        captured["headers"] = headers
        return _ReqResp({"choices": [{"message": {"content": "hello"}}]})

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")
    monkeypatch.setenv("LLM_URL", "http://fake.local/v1")
    monkeypatch.setenv("LLM_MODEL", "qwen2.5:7b")

    import requests
    monkeypatch.setattr(requests, "post", fake_post)

    client = OpenAIChatClient()  # URL/модель из env
    out = client.generate([{"role": "user", "content": "ping"}], max_tokens=128)

    assert out == "hello"
    assert captured["url"].endswith("/chat/completions")
    assert captured["json"]["model"] == "qwen2.5:7b"
    assert captured["json"]["messages"][0]["content"] == "ping"
    assert "Authorization" in captured["headers"]


class _FakeAiohttpResponse:
    """
    Имитация aiohttp.ClientResponse:
      - поддерживает async with
      - имеет .content (async-итерируемый источник байтов)
      - raise_for_status()
    """
    def __init__(self, lines, status=200):
        self._lines = [l.encode("utf-8") for l in lines]
        self.status = status

    # async context manager API
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    # поток SSE как async-итератор
    @property
    def content(self):
        async def agen():
            for b in self._lines:
                yield b
        return agen()

    def raise_for_status(self):
        if self.status >= 400:
            raise RuntimeError(f"HTTP {self.status}")


class _FakeAiohttpSession:
    """
    Имитация aiohttp.ClientSession:
      - поддерживает async with
      - .post(...) возвращает объект-async  (_FakeAiohttpResponse)
      - .closed и .close()
    """
    def __init__(self, headers=None, lines=None):
        self.headers = headers or {}
        self._closed = False
        self._lines = lines or []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        await self.close()
        return False

    def post(self, url, json=None, timeout=None):
        return _FakeAiohttpResponse(self._lines)

    async def close(self):
        self._closed = True

    @property
    def closed(self):
        return self._closed


@pytest.mark.asyncio
async def test_astream_yields_chunks_and_ends(monkeypatch):
    sse_lines = [
        "data: " + json.dumps({"choices":[{"delta":{"content":"He"}}]}),
        "data: " + json.dumps({"choices":[{"delta":{"content":"llo"}}]}),
        "data: [DONE]",
    ]

    import aiohttp
    def fake_client_session(*args, **kwargs):
        return _FakeAiohttpSession(headers=kwargs.get("headers"), lines=sse_lines)
    monkeypatch.setattr(aiohttp, "ClientSession", fake_client_session)

    client = OpenAIChatClient(base_url="http://fake.local/v1", model="gpt-x")

    messages = [{"role": "user", "content": "hi"}]
    chunks = []
    async for ch in client.astream(messages, max_tokens=16):
        chunks.append(ch)

    assert "".join(chunks) == "Hello"


@pytest.mark.asyncio
async def test_astream_persistent_session_close_on_error(monkeypatch):
    first_line = "data: not a json"

    class _BoomResponse(_FakeAiohttpResponse):
        def __init__(self, bad_line):
            super().__init__([bad_line])
            async def broken_iter():
                yield bad_line.encode("utf-8")
                raise RuntimeError("network drop")
            self._custom_content_iter = broken_iter()

        @property
        def content(self):
            return self._custom_content_iter

    class _BoomSession(_FakeAiohttpSession):
        def post(self, url, json=None, timeout=None):
            return _BoomResponse(first_line)

    import aiohttp
    created = {}
    def fake_client_session(*args, **kwargs):
        s = _BoomSession()
        created["sess"] = s
        return s
    monkeypatch.setattr(aiohttp, "ClientSession", fake_client_session)

    client = OpenAIChatClient(base_url="http://fake.local/v1", model="gpt-x")
    sid = "persist-1"

    with pytest.raises(RuntimeError):
        messages = [{"role": "user", "content": "hi"}]
        async for _ in client.astream(messages, session_id=sid):
            pass

    assert created["sess"].closed is True
