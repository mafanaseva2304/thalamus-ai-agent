from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List, Optional

#TODO: вынести имена - зафиксировать 

class Embeddings(ABC):
    """протокол мультивекторного эмбеддера
    методы принимает список payload-ов одного вида и возвращает список векторов той же длины
    """
    #текст
    @abstractmethod
    def embed_text(self, texts: List[str]) -> List[List[float]]: ...
    def embed_title(self, titles: List[str]) -> List[List[float]]: return self.embed_text(titles)
    def embed_caption(self, captions: List[str]) -> List[List[float]]: return self.embed_text(captions)
    def embed_ocr(self, ocr_texts: List[str]) -> List[List[float]]: return self.embed_text(ocr_texts)

    # запросы
    def embed_query_text(self, texts: List[str]) -> List[List[float]]:
        return self.embed_text(texts)

    # изображения
    def embed_image(self, image_paths: List[str]) -> List[List[float]]:
        raise NotImplementedError

    # унифицированный роутер (для динамических вызовов)
    def embed_kind(self, kind: str, payloads: List[str]) -> List[List[float]]:
        if kind == "text":   return self.embed_text(payloads)
        if kind == "title":  return self.embed_title(payloads)
        if kind == "caption":return self.embed_caption(payloads)
        if kind == "ocr":    return self.embed_ocr(payloads)
        if kind == "image":  return self.embed_image(payloads)
        raise ValueError(f"Unknown kind: {kind}")
    
    def vector_size(self, kind: str) -> Optional[int]:
        return None


class SentenceTransformerEmbeddings(Embeddings):
    """текстовый эмбеддер на SentenceTransformer
    все текстовые виды ('text','title','caption','ocr') считаются одной моделью
    """
    def __init__(self, model: str = "intfloat/multilingual-e5-base", normalize: bool = True):
        from sentence_transformers import SentenceTransformer
        self.model_name = model
        self.model = SentenceTransformer(model)
        self.normalize = normalize
        self._text_dim: Optional[int] = None

    def _encode(self, texts: List[str]) -> List[List[float]]:
        if not texts: return []
        embs = self.model.encode(texts, normalize_embeddings=self.normalize, show_progress_bar=False)
        if self._text_dim is None and len(embs) > 0:
            self._text_dim = len(embs[0])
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
    
    def embed_query_text(self, texts: List[str]) -> List[List[float]]:
        return self._encode([f"query: {t or ''}" for t in texts])
    
    def vector_size(self, kind: str) -> Optional[int]:
        return self._text_dim or 768
    

class TextOnlyEmbeddings(SentenceTransformerEmbeddings):
    """текстовые виды поддерживаются, image — нет"""
    pass


class MultiModalEmbeddings(Embeddings):
    """
    - текст -> e5; 
    - изображения -> CLIP (open_clip, ViT-B/32);
    - текст в мультимодальном пространстве (mm_text)
    """
    def __init__(self,
                 text_model: str = "intfloat/multilingual-e5-base",
                 clip_model: str = "ViT-B-32",
                 clip_pretrained: str = "laion2b_s34b_b79k",
                 device: Optional[str] = None,
                 normalize: bool = True):
        from sentence_transformers import SentenceTransformer
        import open_clip
        import torch
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        # текст
        self.t_model = SentenceTransformer(text_model)
        self.t_norm = normalize
        self._text_dim: Optional[int] = None
        # clip
        self.clip_model, _, self.clip_preprocess = open_clip.create_model_and_transforms(
            clip_model, pretrained=clip_pretrained, device=self.device
        )
        self.clip_tokenizer = open_clip.get_tokenizer(clip_model)
        self.clip_model.eval()
        self._mm_dim = self.clip_model.text_projection.shape[1]  # 512 для ViT-B/32

    def _encode_text(self, texts: List[str]) -> List[List[float]]:
        if not texts: return []
        embs = self.t_model.encode(texts, normalize_embeddings=self.t_norm, show_progress_bar=False)
        if self._text_dim is None and len(embs) > 0:
            self._text_dim = len(embs[0])
        return embs.tolist()
    
    def _encode_mm_text(self, texts: List[str]) -> List[List[float]]:
        """текст в мультимодальном пространстве (mm_text),
        тот же энкодер, который используется для текстового запроса к картинкам"""
        import torch
        if not texts:
            return []
        toks = self.clip_tokenizer(texts).to(self.device)
        with torch.no_grad():
            v = self.clip_model.encode_text(toks)
            v = v / v.norm(dim=-1, keepdim=True)
        return v.tolist()
    
    def embed_text(self, texts: List[str]) -> List[List[float]]:
        return self._encode_text([f"passage: {t or ''}" for t in texts])

    def embed_title(self, titles: List[str]) -> List[List[float]]:
        return self._encode_text([f"title: {t or ''}" for t in titles])

    def embed_caption(self, captions: List[str]) -> List[List[float]]:
        return self._encode_text([f"caption: {t or ''}" for t in captions])

    def embed_ocr(self, ocr_texts: List[str]) -> List[List[float]]:
        return self._encode_text([f"ocr: {t or ''}" for t in ocr_texts])

    def embed_query_text(self, texts: List[str]) -> List[List[float]]:
        return self._encode_text([f"query: {t or ''}" for t in texts])
    
    def embed_mm_text(self, texts: List[str]) -> List[List[float]]:
        return self._encode_mm_text(texts)

    def embed_image(self, image_paths: List[str]) -> List[List[float]]:
        import torch
        from PIL import Image
        if not image_paths: return []
        vecs: List[List[float]] = []
        with torch.no_grad():
            for p in image_paths:
                if not p:
                    vecs.append([0.0]*self._mm_dim); continue
                try:
                    img = Image.open(p).convert("RGB")
                    img_t = self.clip_preprocess(img).unsqueeze(0).to(self.device)
                    v = self.clip_model.encode_image(img_t)
                    v = v / v.norm(dim=-1, keepdim=True)
                    vecs.append(v[0].tolist())
                except Exception:
                    vecs.append([0.0]*self._mm_dim)
        return vecs
    
    def embed_query_text_for_images(self, texts: List[str]) -> List[List[float]]:
        """query(text) --CLIP text--> mm_space ~ image(image)"""
        return self._encode_mm_text(texts)
    
    def embed_kind(self, kind: str, payloads: List[str]) -> List[List[float]]:
        """
          - текстовые    -> text/title/caption/ocr -> E5
          - image        -> CLIP image
          - mm_text      -> CLIP text
        """
        if kind in ("text", "title", "caption", "ocr"):
            return super().embed_kind(kind, payloads)
        if kind == "image":
            return self.embed_image(payloads)
        if kind == "mm_text":
            return self.embed_mm_text(payloads)
        raise ValueError(f"Unknown kind for MultiModalEmbeddings.embed_kind(): {kind}")

    def vector_size(self, kind: str) -> Optional[int]:
        if kind in ("text", "title", "caption", "ocr"):
            return self._text_dim or 768
        if kind in ("image", "mm_text"):
            return self._mm_dim
        return None
