from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List, Optional
import os

#TODO: вынести имена - зафиксировать 

### текстовые эмбеддинги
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
        """return размерность вектора для данного вида"""
        return None
    

### визуальные эмбеддинги
class VisualEmbeddings(ABC):
    """
      - image -> вектор
      - mm_text (текстовые запросы в том же пространстве, что и image)
    """
    @abstractmethod
    def embed_image(self, image_paths: List[str]) -> List[List[float]]: ...

    @abstractmethod
    def embed_mm_text(self, texts: List[str]) -> List[List[float]]: ...

    def vector_size(self) -> Optional[int]:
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


class ClipVisualEmbeddings(VisualEmbeddings):
    """визуальное пространство на базе CLIP (open_clip):
      - image -> CLIP image encoder
      - mm_text -> CLIP text encoder
    """
    def __init__(
        self,
        clip_model: str = "ViT-B-32",
        clip_pretrained: str = "laion2b_s34b_b79k",
        device: Optional[str] = None,
    ):
        import torch
        import open_clip

        # выбор девайса
        if device is None:
            if torch.cuda.is_available():
                device = "cuda"
            elif torch.backends.mps.is_available():
                device = "mps"
            else:
                device = "cpu"

        self.device = device
        self._dim: Optional[int] = None

        # создаем модель и препроцессор
        self._model, _, self._preprocess = open_clip.create_model_and_transforms(
            clip_model, pretrained=clip_pretrained, device=self.device
        )
        self._tokenizer = open_clip.get_tokenizer(clip_model)
        self._model.eval()

        # сразу пытаемся сохранить размерность
        try:
            self._dim = self._model.text_projection.shape[1]
        except Exception:
            self._dim = None

    def embed_mm_text(self, texts: List[str]) -> List[List[float]]:
        import torch
        if not texts:
            return []
        toks = self._tokenizer(texts).to(self.device)
        with torch.no_grad():
            v = self._model.encode_text(toks)
            v = v / v.norm(dim=-1, keepdim=True)
        out = v.tolist()
        if self._dim is None and out:
            self._dim = len(out[0])
        return out

    def embed_image(self, image_paths: List[str]) -> List[List[float]]:
        import torch
        from PIL import Image

        if not image_paths:
            return []

        vecs: List[List[float]] = []
        with torch.no_grad():
            for p in image_paths:
                if not p:
                    # пустой путь — нулями
                    dim = self._dim or 512
                    vecs.append([0.0] * dim)
                    continue
                try:
                    img = Image.open(p).convert("RGB")
                    img_t = self._preprocess(img).unsqueeze(0).to(self.device)
                    v = self._model.encode_image(img_t)
                    v = v / v.norm(dim=-1, keepdim=True)
                    vec = v[0].tolist()
                    vecs.append(vec)
                    if self._dim is None:
                        self._dim = len(vec)
                except Exception:
                    dim = self._dim or 512
                    vecs.append([0.0] * dim)
        return vecs

    def vector_size(self) -> Optional[int]:
        return self._dim
    

class SiglipVisualEmbeddings(VisualEmbeddings):
    """визуальное пространство на базе SigLIP:
      - image -> model.get_image_features
      - mm_text -> model.get_text_features
    """
    def __init__(
        self,
        siglip_model: str = "google/siglip-so400m-patch14-384",
        device: Optional[str] = None,
    ):
        import torch
        from transformers import AutoProcessor, AutoModel

        if device is None:
            if torch.cuda.is_available():
                device = "cuda"
            elif torch.backends.mps.is_available():
                device = "mps"
            else:
                device = "cpu"

        self.device = device
        self._dim: Optional[int] = None

        self._processor = AutoProcessor.from_pretrained(siglip_model)
        self._model = AutoModel.from_pretrained(siglip_model).to(self.device)
        self._model.eval()

    def embed_mm_text(self, texts: List[str]) -> List[List[float]]:
        import torch
        if not texts:
            return []
        inputs = self._processor(
            text=texts,
            padding=True,
            truncation=True,
            return_tensors="pt",
        ).to(self.device)
        with torch.no_grad():
            v = self._model.get_text_features(**inputs)
            v = v / v.norm(dim=-1, keepdim=True)
        out = v.tolist()
        if self._dim is None and out:
            self._dim = len(out[0])
        return out

    def embed_image(self, image_paths: List[str]) -> List[List[float]]:
        import torch
        from PIL import Image

        if not image_paths:
            return []

        vecs: List[List[float]] = []
        with torch.no_grad():
            for p in image_paths:
                if not p or not os.path.exists(p):
                    dim = self._dim or 768
                    vecs.append([0.0] * dim)
                    continue
                try:
                    img = Image.open(p).convert("RGB")
                    inputs = self._processor(images=img, return_tensors="pt").to(self.device)
                    v = self._model.get_image_features(**inputs)
                    v = v / v.norm(dim=-1, keepdim=True)
                    vec = v[0].tolist()
                    vecs.append(vec)
                    if self._dim is None:
                        self._dim = len(vec)
                except Exception:
                    dim = self._dim or 768
                    vecs.append([0.0] * dim)
        return vecs

    def vector_size(self) -> Optional[int]:
        return self._dim


class MultiModalEmbeddings(Embeddings):
    """
    - текст -> любые Embeddings без image; 
    - изображения -> VisualEmbeddings: image + mm_text;

    наружу через единый интерфейс
        - embed_text / title / caption / ocr / query_text
        - embed_image
        - embed_mm_text
        - embed_kind("mm_text", ...)
    """
    def __init__(
        self,
        text_encoder: Embeddings,
        visual_encoder: VisualEmbeddings,
    ):
        self.text_encoder = text_encoder
        self.visual_encoder = visual_encoder

    @classmethod
    def from_clip(
        cls,
        text_model: str = "intfloat/multilingual-e5-base",
        clip_model: str = "ViT-B-32",
        clip_pretrained: str = "laion2b_s34b_b79k",
        device: Optional[str] = None,
        normalize: bool = True,
    ) -> MultiModalEmbeddings:
        text_enc = SentenceTransformerEmbeddings(model=text_model, normalize=normalize)
        vis_enc = ClipVisualEmbeddings(
            clip_model=clip_model,
            clip_pretrained=clip_pretrained,
            device=device,
        )
        return cls(text_encoder=text_enc, visual_encoder=vis_enc)
    
    @classmethod
    def from_siglip(
        cls,
        text_model: str = "intfloat/multilingual-e5-base",
        siglip_model: str = "google/siglip-so400m-patch14-384",
        device: Optional[str] = None,
        normalize: bool = True,
    ) -> MultiModalEmbeddings:
        text_enc = SentenceTransformerEmbeddings(model=text_model, normalize=normalize)
        vis_enc = SiglipVisualEmbeddings(
            siglip_model=siglip_model,
            device=device,
        )
        return cls(text_encoder=text_enc, visual_encoder=vis_enc)
    
    # Embeddings
    def embed_text(self, texts: List[str]) -> List[List[float]]:
        return self.text_encoder.embed_text(texts)

    def embed_title(self, titles: List[str]) -> List[List[float]]:
        return self.text_encoder.embed_title(titles)

    def embed_caption(self, captions: List[str]) -> List[List[float]]:
        return self.text_encoder.embed_caption(captions)

    def embed_ocr(self, ocr_texts: List[str]) -> List[List[float]]:
        return self.text_encoder.embed_ocr(ocr_texts)

    def embed_query_text(self, texts: List[str]) -> List[List[float]]:
        return self.text_encoder.embed_query_text(texts)

    # VisualEmbeddings
    def embed_image(self, image_paths: List[str]) -> List[List[float]]:
        return self.visual_encoder.embed_image(image_paths)
    
    def embed_mm_text(self, texts: List[str]) -> List[List[float]]:
        return self.visual_encoder.embed_mm_text(texts)
    
    def embed_kind(self, kind: str, payloads: List[str]) -> List[List[float]]:
        # текстовые виды — в текстовый энкодер
        if kind in ("text", "title", "caption", "ocr"):
            return self.text_encoder.embed_kind(kind, payloads)
        # визуальные виды
        if kind == "image":
            return self.embed_image(payloads)
        if kind == "mm_text":
            return self.embed_mm_text(payloads)
        raise ValueError(f"Unknown kind for MultiModalEmbeddings.embed_kind(): {kind}")

    def vector_size(self, kind: str) -> Optional[int]:
        if kind in ("text", "title", "caption", "ocr"):
            return self.text_encoder.vector_size(kind)
        if kind in ("image", "mm_text"):
            return self.visual_encoder.vector_size()
        return None
