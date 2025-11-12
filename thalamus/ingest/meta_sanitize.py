from __future__ import annotations
from typing import Dict, Any, Iterable
import json

def _join_list(vals: Iterable[Any], sep: str = " / ") -> str:
    try:
        return sep.join(str(x) for x in vals)
    except Exception:
        return json.dumps(list(vals), ensure_ascii=False)

def sanitize_meta(meta: Dict[str, Any], *, list_sep: str = " / ") -> Dict[str, Any]:
    """
    примитивизация мета:
      - None -> пропуск
      - str/int/float/bool -> как есть
      - list -> строка через list_sep, при ошибке — JSON
      - dict -> JSON
      - иное -> str(v)
    дополнительно: если section_path — list, добавляем section_path_str (удобство фильтрации)
    """
    clean: Dict[str, Any] = {}
    for k, v in (meta or {}).items():
        if v is None:
            continue
        if isinstance(v, (str, int, float, bool)):
            clean[str(k)] = v
        elif isinstance(v, list):
            clean[str(k)] = _join_list(v, list_sep)
        elif isinstance(v, dict):
            clean[str(k)] = json.dumps(v, ensure_ascii=False)
        else:
            clean[str(k)] = str(v)

    if isinstance(meta.get("section_path"), list):
        clean["section_path_str"] = _join_list(meta["section_path"], list_sep)

    return clean
