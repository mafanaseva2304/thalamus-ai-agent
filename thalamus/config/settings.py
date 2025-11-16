from __future__ import annotations
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    OCR_LANG: str = "rus+eng"
    OCR_DPI: int = 300

    MIN_WORDS_PER_CHUNK: int = 120
    MAX_WORDS_PER_CHUNK: int = 220
    CHUNK_OVERLAP_SENTENCES: int = 2

    # Паттерны и хинты — обычные поля (можно переопределить через ENV как JSON, см. Pydantic)
    HEADING_PATTERNS: List[str] = Field(
        default_factory=lambda: [
            r"^\s*\d+\s+[A-ZА-ЯЁ][\w\s\-–,\.()«»]+$",
            r"^\s*[A-ZА-ЯЁ][A-ZА-ЯЁ\s\-–,\.()0-9«»]+$",
        ]
    )
    HEADER_FOOTER_HINTS: List[str] = Field(
        default_factory=lambda: ["ВНИИМС", "УТВЕРЖДЕНО", "Лист №", "Регистрационный №"]
    )

    OUT_DIR: Path = Path("out")  # используется только в writers/demo-пайплайне

    #TODO: через SettingsConfigDict сделать
    class Config:
        env_prefix = "THALAMUS_" # пр: THALAMUS_HEADING_PATTERNS='["^# ","^Глава"]'

settings = Settings()
