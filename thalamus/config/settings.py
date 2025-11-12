from __future__ import annotations
from pathlib import Path
from typing import ClassVar, List
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    OCR_LANG: str = "rus+eng"
    OCR_DPI: int = 300

    MIN_WORDS_PER_CHUNK: int = 120
    MAX_WORDS_PER_CHUNK: int = 220
    CHUNK_OVERLAP_SENTENCES: int = 2

    HEADING_PATTERNS: ClassVar[List[str]] = [
        r"^\s*\d+\s+[A-ZА-ЯЁ][\w\s\-–,\.()«»]+$",
        r"^\s*[A-ZА-ЯЁ][A-ZА-ЯЁ\s\-–,\.()0-9«»]+$",
    ]

    HEADER_FOOTER_HINTS: ClassVar[List[str]] = [
        "ВНИИМС", "УТВЕРЖДЕНО", "Лист №", "Регистрационный №"
    ]

    OUT_DIR: Path = Path("out")  # используется только в writers/demo-пайплайне

settings = Settings()
