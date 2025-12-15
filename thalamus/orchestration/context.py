from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class QueryContextBase:
    """базовый структурированный контекст запроса
      - сырой текст вопроса
      - предпочтительный режим ретривера (если есть)
      - произвольные метаданные (для домен-специфики)
    """
    raw_question: str

    # желательный режим ретривера 'text' | 'hybrid' | 'images' | 'mm' | 'none'
    preferred_mode: Optional[str] = None

    # произвольные метаданные (user_id, source, channel..)
    metadata: Dict[str, Any] = field(default_factory=dict)
