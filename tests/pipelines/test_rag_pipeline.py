import pytest
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, AsyncGenerator

from thalamus.pipelines.rag import RAGPipeline
from thalamus.schemas.retrieval import Hit


class FakeRetriever:
    def __init__(self, hits: List[Hit]):
        self.hits = hits
        self.last_query = None
        self.last_top_k = None
        self.last_where = None

    def search(self, query: str, top_k: int = 5, where: Optional[Dict[str, Any]] = None) -> List[Hit]:
        self.last_query = query
        self.last_top_k = top_k
        self.last_where = where
        return self.hits[:top_k]


class FakeLLM:
    def __init__(self):
        self.last_messages = None
        self.last_max_tokens = None
        self.astream_calls = []

    def generate(self, messages: List[Dict[str, str]], *, max_tokens: int | None = None, extra: Optional[Dict[str, Any]] = None) -> str:
        self.last_messages = messages
        self.last_max_tokens = max_tokens
        return "ANSWER"

    async def astream(self, messages: List[Dict[str, str]], *, max_tokens: int | None = None,
                      session_id: str | None = None, extra: Optional[Dict[str, Any]] = None) -> AsyncGenerator[str, None]:
        self.astream_calls.append({"messages": messages, "max_tokens": max_tokens, "session_id": session_id})
        # имитируем два чанка
        yield "A"
        yield "B"


class SpyPromptBuilder:
    def __init__(self):
        self.calls = []

    def build_messages(self, *, prompt: str, context: Optional[str], dialog_context: Optional[str],
                       max_context_chars: int | None = None, extra: Optional[Dict[str, Any]] = None) -> List[Dict[str, str]]:
        self.calls.append({
            "prompt": prompt,
            "context": context,
            "dialog_context": dialog_context,
            "max_context_chars": max_context_chars,
            "extra": extra,
        })
        # вернуть минимально валидные messages
        return [
            {"role": "system", "content": "S"},
            {"role": "user", "content": f"Q:{prompt};CTX:{bool(context)};HIST:{bool(dialog_context)}"}
        ]


def _mk_hits(n: int) -> List[Hit]:
    out = []
    for i in range(n):
        out.append(
            Hit(
                id=f"h{i}",
                text=f"chunk-{i}",
                meta={"doc_title": f"D{i}", "page_from": 1, "page_to": 2, "doc_id": f"doc/{i}"},
                score=0.9 - i * 0.1,
            )
        )
    return out


def test_rag_pipeline_ask_happy_path_and_sources_and_context_used():
    retriever = FakeRetriever(_mk_hits(3))
    llm = FakeLLM()
    pb = SpyPromptBuilder()
    pipe = RAGPipeline(retriever=retriever, llm=llm, prompt_builder=pb, max_context_chars=777)

    out = pipe.ask("What is it?", top_k=2, filters={"k": "v"}, dialog_context="prev...", max_tokens=128)

    # retriever
    assert retriever.last_query == "What is it?"
    assert retriever.last_top_k == 2
    assert retriever.last_where == {"k": "v"}

    # prompt builder получил контекст из 2 чанков и dialog_context, и лимит
    assert len(pb.calls) == 1
    call = pb.calls[0]
    assert call["prompt"] == "What is it?"
    assert call["context"] == "chunk-0\n\nchunk-1"
    assert call["dialog_context"] == "prev..."
    assert call["max_context_chars"] == 777

    # llm.generate был вызван с этими messages и max_tokens
    assert llm.last_messages and llm.last_max_tokens == 128

    # структура ответа
    assert out["query"] == "What is it?"
    assert out["answer"] == "ANSWER"
    assert out["context_used"] == 2
    assert isinstance(out["sources"], list) and len(out["sources"]) == 2
    # проверить, что в sources есть doc_id и doc (doc_title)
    assert out["sources"][0]["doc"] == "D0"
    assert out["sources"][0]["doc_id"] == "doc/0"


@pytest.mark.asyncio
async def test_rag_pipeline_ask_stream_order_and_session_id_propagation():
    retriever = FakeRetriever(_mk_hits(1))
    llm = FakeLLM()
    pb = SpyPromptBuilder()
    pipe = RAGPipeline(retriever=retriever, llm=llm, prompt_builder=pb)

    events = []
    async for ev in pipe.ask_stream("Q", top_k=1, dialog_context=None, session_id="sess-42", max_tokens=64):
        events.append(ev)

    # sources, chunk, chunk, end
    assert [e["type"] for e in events] == ["sources", "chunk", "chunk", "end"]
    assert events[0]["data"][0]["doc_id"] == "doc/0"
    # проверить в astream передали session_id и max_tokens
    assert llm.astream_calls and llm.astream_calls[0]["session_id"] == "sess-42"
    assert llm.astream_calls[0]["max_tokens"] == 64


def test_rag_pipeline_empty_hits_context_used_zero_and_prompt_context_none():
    retriever = FakeRetriever(_mk_hits(0))
    llm = FakeLLM()
    pb = SpyPromptBuilder()
    pipe = RAGPipeline(retriever=retriever, llm=llm, prompt_builder=pb)

    out = pipe.ask("Q", top_k=0, dialog_context="history")
    assert out["context_used"] == 0
    # prompt_builder вызван с context=None
    assert pb.calls[0]["context"] is None
    assert pb.calls[0]["dialog_context"] == "history"
