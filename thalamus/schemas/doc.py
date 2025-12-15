from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple

# (x0, y0, x1, y1) в PDF-единицах / пикселях источника
# опциональны: можно не задавать, если reader их не знает
BBox = Tuple[float, float, float, float]

class ChunkType(str, Enum):
    """
    тип содержимого чанка
    - семантика чанка, а не исходного блока; чанк может быть "caption" фигуры,
    формально мы помечаем его FIGURE, чтобы downstream понимал модальность контекста
    """
    TEXT = "TEXT"
    TABLE = "TABLE"
    FIGURE = "FIGURE"
    FORMULA = "FORMULA"
    PARAM = "PARAM"
    HEADING = "HEADING"


@dataclass(slots=True)
class EmbeddingMeta:
    model: Optional[str] = None   # имя/путь модели, например "intfloat/multilingual-e5-large"
    dim: Optional[int] = None     # размерность вектора
    ts: Optional[float] = None    # unix-время, когда вектор считали
    # TODO: можно хранить checksum исходного текста/изображения
    # для инвалидации индекса при изменении данных


@dataclass(slots=True)
class BaseBlock:
    """
    базовый класс для всех блоков (текст, таблица, изображение, формула)
    единообразные поля: стабильные id, привязка к документу и странице, bbox, связи и метаданные
    """
    block_id: Optional[str] = None   # стабильный id блока (назначается readerом)
    doc_id: Optional[str] = None     # id документа-источника (Document.doc_id)
    page: int = 1
    section_path: List[str] = field(default_factory=list)  # ["Глава 1", "1.2 Состав"]
    bbox: Optional[BBox] = None
    meta: Dict = field(default_factory=dict)

    # универсальные связи (графовые ребра на уровне блока):
    #   captionOf: этот блок является подписью другого блока (обычно Figure/Table)
    #   refersTo: этот блок ссылается на другой блок (например, "см. Рис. 3")
    #   partOf:   этот блок входит в состав другого (например, часть таблицы/секции)
    links: Dict[str, List[str]] = field(default_factory=dict)

    # векторизация по модальностям (без хранения самих векторов):
    text_emb: Optional[EmbeddingMeta] = None
    image_emb: Optional[EmbeddingMeta] = None
    formula_emb: Optional[EmbeddingMeta] = None


@dataclass(slots=True)
class TextBlock(BaseBlock):
    text: str = ""
    is_heading: bool = False

@dataclass(slots=True)
class TableBlock(BaseBlock):
    caption: Optional[str] = None
    data: List[List[str]] = field(default_factory=list)  # нормализованный 2D-массив строк

@dataclass(slots=True)
class ImageBlock(BaseBlock):
    uri: Optional[str] = None         # путь/URL до сохраненного изображения (png/jpg/webp)
    caption: Optional[str] = None     # подпись к рисунку
    ocr_text: Optional[str] = None    # OCR по изображению/региону
    width: Optional[int] = None
    height: Optional[int] = None
    md5: Optional[str] = None         # checksum бинарника (для дедупа/кеша)
    # TODO: при необходимости расширить labels/detections и т.п.

@dataclass(slots=True)
class FormulaBlock(BaseBlock):
    latex: Optional[str] = None
    mathml: Optional[str] = None
    as_text: Optional[str] = None     # только текстовая форма, если парсера latex/mathml не было
    img_uri: Optional[str] = None     # рендер формулы в png/webp (опционально)
    md5: Optional[str] = None


@dataclass(slots=True)
class Document:
    """верхнеуровневый контейнер 
    удобно чистить/переиндексировать и связывать все блоки
    """
    doc_id: str
    source_uri: Optional[str] = None   # путь/URL/UID исходного файла
    mime: Optional[str] = None         # "application/pdf", "text/markdown", ...
    page_count: Optional[int] = None
    md5: Optional[str] = None
    meta: Dict = field(default_factory=dict)

@dataclass(slots=True)
class Chunk:
    """промежуточный чанк"""
    chunk_id: str
    text: str
    meta: Dict = field(default_factory=dict)

    chunk_type: ChunkType = ChunkType.TEXT
    source_block_ids: List[str] = field(default_factory=list)  # откуда собран чанк (ID блоков)
    doc_id: Optional[str] = None
    page_from: Optional[int] = None
    page_to: Optional[int] = None
    section_path: List[str] = field(default_factory=list)
    modality: Optional[str] = None  # "text" | "image_caption" | "formula" |

@dataclass(slots=True)
class ParseResult:
    """модель документа на выходе из reader-а
    Reader может вернуть не все сразу — пустые списки допустимы
    """
    doc_id: Optional[str] = None
    text_blocks: List[TextBlock] = field(default_factory=list)
    tables: List[TableBlock] = field(default_factory=list)
    images: List[ImageBlock] = field(default_factory=list)
    formulas: List[FormulaBlock] = field(default_factory=list)

    def empty(self) -> bool:
        return not (self.text_blocks or self.tables or self.images or self.formulas)
