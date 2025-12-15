from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, AsyncGenerator

from ..retriever.retriever import Retriever
from ..schemas.retrieval import Hit
from ..llm.interfaces import ChatLLM
from ..llm.prompts import PromptBuilder, BasicPromptBuilder

#TODO: image -> image сделать 
#TODO: image + text -> text сделать 
#TODO: (мультимодальность покрывается на этапе работы с rag, 
# подразумевается исполльзование немультимодальной llm
# под мультимодальную llm необходимо расширить передачу изображений и тд в модель)

def _format_sources(hits: List[Hit]) -> List[Dict[str, Any]]:
    out = []
    for h in hits:
        m = h.meta or {}

        wv_uuid = m.get("weaviate_uuid")
        if wv_uuid is not None:
            wv_uuid = str(wv_uuid)

        out.append({
            "id": h.id,
            "score": float(h.score),
            "text": h.text or "",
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
            "weaviate_uuid": wv_uuid,
        })
    return out

# теги по модальности
_MOD_TAG = {
    "image_caption":   "[IMG-CAP]",
    "image_context":   "[IMG-CTX]",
    "formula":         "[FORMULA]",
    "formula_context": "[FORM-CTX]",
    "table":           "[TABLE]",
    "text":            "[TEXT]",
}

def _format_hit_for_context(h: Hit, *, include_asset_uris: bool) -> str:
    m = h.meta or {}
    modality = (m.get("modality") or "text").lower()
    tag = _MOD_TAG.get(modality, "[TEXT]")
    body = (h.text or "").strip()   # основное содержимое (caption/контекст/текст)

    # по флагу добавить ссылку на ассет, если изображение/формула
    uri_note = ""
    if include_asset_uris and modality.startswith("image"):
        su = m.get("saved_uri")
        if su:
            uri_note = f" (asset: {su})"

    return f"{tag} {body}{uri_note}"


@dataclass
class RAGPipeline:
    retriever: Retriever
    llm: ChatLLM
    prompt_builder: PromptBuilder = field(default_factory=BasicPromptBuilder)

    max_context_chars: int = 10000  # лимит на диалоговую историю в промпте
    include_asset_uris_in_prompt: bool = False
    default_retrieval_mode: str = "hybrid" # ["mm"|"text"|"hybrid"|"images"|"none"]
    hybrid_alpha: float = 0.5

    refusal_threshold: Optional[float] = None
    min_confident_hits: int = 1
    refusal_phrases: List[str] = field(default_factory=lambda: [
        "Извините, я не нашел надежной информации по вашему вопросу.",
        "Не могу ответить уверенно — в базе знаний недостаточно контекста.",
        "По доступным документам я не могу дать точный ответ.",
    ])

    def _check_confidence(self, hits: List[Hit]) -> Optional[str]:
        """return текст отказа или None, если уверенность достаточна"""
        if self.refusal_threshold is None:
            return None
        if not hits:
            # совсем ничего не нашли
            import random
            return random.choice(self.refusal_phrases)
        confident = [h for h in hits if float(h.score) >= self.refusal_threshold]
        if len(confident) < self.min_confident_hits:
            import random
            return random.choice(self.refusal_phrases)
        return None

    def _retrieve(
        self,
        query: str,
        top_k: int,
        filters: Optional[Dict[str, Any]],
        retrieval_mode: Optional[str],
    ) -> List[Hit]:
        mode = (retrieval_mode or self.default_retrieval_mode or "text").lower()

        if mode == "none":
            return []
        if mode == "text":
            return self.retriever.search_text(query, top_k=top_k, where=filters)
        if mode == "hybrid":
            return self.retriever.search_text_hybrid(query, top_k=top_k,
                        alpha=self.hybrid_alpha, where=filters)
        if mode == "images":
            return self.retriever.search_visual(query, top_k=top_k, where=filters)
        if mode == "mm":
            return self.retriever.search_mm(query, top_k=top_k,
                        where=filters, alpha=self.hybrid_alpha)
        # fallback
        raise ValueError(f"Unknown retrieval_mode: {mode}")

    def _build_messages(self, query: str, hits: List[Hit], 
                        dialog_context: Optional[str],
                        retrieval_mode: Optional[str],
                        ) -> List[Dict[str, str]]:
        if hits:
            context = "\n\n".join(
                _format_hit_for_context(h, include_asset_uris=self.include_asset_uris_in_prompt)
                for h in hits
            )
        else:
            context = None

        # признак, есть ли в контексте что-то, кроме чистого текста
        has_images = any((h.meta or {}).get("modality", "").lower().startswith("image")
                         for h in hits)
        
        extra = {
            "retrieval_mode": retrieval_mode or self.default_retrieval_mode,
            "has_images": has_images,
        }

        return self.prompt_builder.build_messages(
            prompt=query,
            context=context,
            dialog_context=dialog_context,
            max_context_chars=self.max_context_chars,
            extra=extra,
        )

    def ask(self, query: str, *, top_k: int = 5, filters: Optional[Dict[str, Any]] = None,
            dialog_context: Optional[str] = None, max_tokens: int = 512,
            retrieval_mode: Optional[str] = None) -> Dict[str, Any]:
        hits = self._retrieve(query, top_k=top_k, filters=filters, retrieval_mode=retrieval_mode)
        refusal = self._check_confidence(hits)
        if refusal is not None:
            # отказ без вызова LLM
            return {
                "query": query,
                "answer": refusal,
                "context_used": len(hits),
                "sources": _format_sources(hits),
            }
        
        messages = self._build_messages(query, hits, dialog_context, retrieval_mode)
        answer = self.llm.generate(messages, max_tokens=max_tokens)
        return {
            "query": query,
            "answer": answer,
            "context_used": len(hits),
            "sources": _format_sources(hits),
        }

    async def ask_stream(self, query: str, *, top_k: int = 5, filters: Optional[Dict[str, Any]] = None,
                         dialog_context: Optional[str] = None, session_id: Optional[str] = None,
                         max_tokens: int = 512, retrieval_mode: Optional[str] = None) -> AsyncGenerator[Dict[str, Any], None]:
        hits = self._retrieve(query, top_k=top_k, filters=filters, retrieval_mode=retrieval_mode)
        sources = _format_sources(hits)
        yield {"type": "sources", "data": sources}

        # проверка уверенности перед вызовом LLM
        refusal = self._check_confidence(hits)
        if refusal is not None:
            # Отказ без вызова LLM
            yield {"type": "chunk", "data": refusal}
            yield {"type": "end", "data": None}
            return
        
        messages = self._build_messages(query, hits, dialog_context, retrieval_mode)
        async for chunk in self.llm.astream(messages, max_tokens=max_tokens, session_id=session_id):
            yield {"type": "chunk", "data": chunk}
        yield {"type": "end", "data": None}
