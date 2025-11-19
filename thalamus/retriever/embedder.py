from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class Embeddings(ABC):
    """протокол мультивекторного эмбеддера
    методы принимает список payload-ов одного вида и возвращает список векторов той же длины
    """
    #текст (тело чанка)
    @abstractmethod
    def embed_text(self, texts: List[str]) -> List[List[float]]: ...

    # заголовки (короткие запросы/заголовки часто матчатся лучше)
    def embed_title(self, titles: List[str]) -> List[List[float]]:
        # по умолчанию — тот же эмбеддер, что и текст
        return self.embed_text(titles)

    # подписи к изображениям (caption)
    def embed_caption(self, captions: List[str]) -> List[List[float]]:
        return self.embed_text(captions)

    # OCR-текст с изображений/схем
    def embed_ocr(self, ocr_texts: List[str]) -> List[List[float]]:
        return self.embed_text(ocr_texts)

    # изображения (пути к файлам или URL); по умолчанию не реализовано
    def embed_image(self, image_paths: List[str]) -> List[List[float]]:
        raise NotImplementedError("embed_image is not implemented for this embedder")

    # унифицированный роутер (для динамических вызовов)
    def embed_kind(self, kind: str, payloads: List[str]) -> List[List[float]]:
        if kind == "text":
            return self.embed_text(payloads)
        if kind == "title":
            return self.embed_title(payloads)
        if kind == "caption":
            return self.embed_caption(payloads)
        if kind == "ocr":
            return self.embed_ocr(payloads)
        if kind == "image":
            return self.embed_image(payloads)
        raise ValueError(f"Unknown embedding kind: {kind}")


class SentenceTransformerEmbeddings(Embeddings):
    """текстовый эмбеддер на SentenceTransformer
    все текстовые виды ('text','title','caption','ocr') считаются одной моделью
    """
    def __init__(self, model: str, normalize: bool = True):
        from sentence_transformers import SentenceTransformer
        self.model_name = model
        self.model = SentenceTransformer(model)
        self.normalize = normalize

    def _encode(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        embs = self.model.encode(
            texts,
            normalize_embeddings=self.normalize,
            show_progress_bar=False
        )
        return embs.tolist()
    
    def embed_text(self, texts: List[str]) -> List[List[float]]:
        to_embed = [("passage: " + (t or "")) for t in texts]   # e5-style
        return self._encode(to_embed)
    
    def embed_title(self, titles: List[str]) -> List[List[float]]:
        to_embed = [("title: " + (t or "")) for t in titles]    # можно дать иной промпт для заголовков
        return self._encode(to_embed)
    
    def embed_caption(self, captions: List[str]) -> List[List[float]]:
        to_embed = [("caption: " + (t or "")) for t in captions]
        return self._encode(to_embed)
    
    def embed_ocr(self, ocr_texts: List[str]) -> List[List[float]]:
        to_embed = [("ocr: " + (t or "")) for t in ocr_texts]
        return self._encode(to_embed)


class TextOnlyEmbeddings(SentenceTransformerEmbeddings):
    """текстовые виды поддерживаются, image — нет"""
    pass