from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, AsyncGenerator

from ..retriever.retriever import Retriever
from ..schemas.retrieval import Hit
from ..llm.interfaces import ChatLLM
from ..llm.prompts import PromptBuilder, BasicPromptBuilder

def _format_sources(hits: List[Hit]) -> List[Dict[str, Any]]:
    out = []
    for h in hits:
        m = h.meta or {}
        out.append({
            "id": h.id,
            "score": float(h.score),
            "doc": m.get("doc_title") or m.get("doc_name"),
            "page_from": m.get("page_from"),
            "page_to": m.get("page_to"),
            "section": m.get("section_path_str") or (
                " / ".join(m.get("section_path", [])) if isinstance(m.get("section_path"), list) else None
            ),
            "source": m.get("source_uri") or m.get("source_uris") or m.get("source_path"),
            "doc_type": m.get("doc_type"),
            "lang": m.get("lang"),
            "doc_id": m.get("doc_id"),
            "modality": m.get("modality"),
            "saved_uri": m.get("saved_uri"),     # относительный путь к картинке/формуле
            "thid": m.get("thid") or h.id,       # детерминированный ID
            "weaviate_uuid": m.get("weaviate_uuid"),
        })
    return out

@dataclass
class RAGPipeline:
    retriever: Retriever
    llm: ChatLLM
    prompt_builder: PromptBuilder = field(default_factory=BasicPromptBuilder)
    max_context_chars: int = 10000  # лимит на диалоговую историю в промпте

    def _build_messages(self, query: str, hits: List[Hit], dialog_context: Optional[str]) -> List[Dict[str, str]]:
        context = "\n\n".join(h.text for h in hits) if hits else None
        return self.prompt_builder.build_messages(
            prompt=query,
            context=context,
            dialog_context=dialog_context,
            max_context_chars=self.max_context_chars,
        )

    def ask(self, query: str, *, top_k: int = 5, filters: Optional[Dict[str, Any]] = None,
            dialog_context: Optional[str] = None, max_tokens: int = 512) -> Dict[str, Any]:
        hits = self.retriever.search(query, top_k=top_k, where=filters)
        messages = self._build_messages(query, hits, dialog_context)
        answer = self.llm.generate(messages, max_tokens=max_tokens)
        return {
            "query": query,
            "answer": answer,
            "context_used": len(hits),
            "sources": _format_sources(hits),
        }

    async def ask_stream(self, query: str, *, top_k: int = 5, filters: Optional[Dict[str, Any]] = None,
                         dialog_context: Optional[str] = None, session_id: Optional[str] = None,
                         max_tokens: int = 512) -> AsyncGenerator[Dict[str, Any], None]:
        hits = self.retriever.search(query, top_k=top_k, where=filters)
        sources = _format_sources(hits)
        yield {"type": "sources", "data": sources}

        messages = self._build_messages(query, hits, dialog_context)
        async for chunk in self.llm.astream(messages, max_tokens=max_tokens, session_id=session_id):
            yield {"type": "chunk", "data": chunk}
        yield {"type": "end", "data": None}
