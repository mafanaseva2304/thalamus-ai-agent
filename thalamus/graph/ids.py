from __future__ import annotations
from typing import Callable

# канонизации ID: по умолчанию — верхний регистр + только A-Z0-9
def _canon_upper_az09(s: str) -> str:
    s_up = (s or "").upper()
    return "".join(ch for ch in s_up if ("A" <= ch <= "Z") or ("0" <= ch <= "9"))

# если нужно переопределить стратегию
_canon_strategy: Callable[[str], str] = _canon_upper_az09

def set_canon_strategy(fn: Callable[[str], str]) -> None:
    global _canon_strategy
    _canon_strategy = fn or _canon_upper_az09

def canonize_id(s: str | None) -> str:
    return _canon_strategy("" if s is None else str(s))
