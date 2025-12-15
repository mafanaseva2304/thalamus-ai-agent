from __future__ import annotations
from pathlib import Path
from typing import List, Optional, Literal
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    # OCR
    OCR_LANG: str = "rus+eng"
    OCR_DPI: int = 300

    # TODO: добавить флаги мультимодальной обработки,
    #   EXTRACT_IMAGES: bool = True
    #   EXTRACT_FORMULAS: bool = True
    #   IMAGE_OUTPUT_DIR: Path = Path("out/images")
    #   FORMULA_OUTPUT_DIR: Path = Path("out/formulas")

    # заголовки/колонтитулы
    USE_HEADINGS: bool = True
    CLEAN_HEADERS_FOOTERS: bool = False

    # поиск заголовков
    HEADING_PATTERNS: List[str] = Field(default_factory=list)
    # хинты для колонтитулов
    HEADER_FOOTER_HINTS: List[str] = Field(default_factory=list)

    ### система стратегий
    CHUNK_STRATEGY: Literal["fixed","recursive","semantic"] = "recursive"

    ### параметры стратегий
    # fixed
    FIXED_CHUNK_SIZE_CHARS: int = 1200
    FIXED_CHUNK_OVERLAP_CHARS: int = 120

    # recursive
    RECURSIVE_LIMIT_CHARS: int = 1200
    RECURSIVE_OVERLAP_CHARS: int = 120
    RECURSIVE_SPLITS: List[str] = Field(default_factory=lambda: ["\n\n", "\n", " "])

    # semantic (TODO: реализовать позже)
    SEM_SENT_EMB_MODEL: Optional[str] = None
    SEM_SIM_THRESHOLD: Optional[float] = None
    SEM_SIM_QUANTILE: Optional[float] = 0.85
    SEM_MAX_CHARS: int = 1200
    SEM_OVERLAP_SENTS: int = 1

    OUT_DIR: Path = Path("out")

    class Config:
        env_prefix = "THALAMUS_"
        # примеры:
        # THALAMUS_USE_HEADINGS=false
        # THALAMUS_HEADING_PATTERNS='["^#\\s","^Глава\\b"]'
        # THALAMUS_CHUNK_STRATEGY="fixed"
        # THALAMUS_FIXED_CHUNK_SIZE_CHARS=1400

settings = Settings()
