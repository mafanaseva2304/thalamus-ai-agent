from __future__ import annotations
from typing import Protocol, Optional, Dict, Any, List

class PromptBuilder(Protocol):
    def build_messages(
        self,
        *,
        prompt: str,
        context: Optional[str],
        dialog_context: Optional[str],
        max_context_chars: int | None = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, str]]: ...

def _trim_dialog_context(base_len: int, dialog_text: Optional[str], max_chars: int | None) -> Optional[str]:
    if not dialog_text or not max_chars or max_chars <= 0:
        return dialog_text
    budget = max_chars - base_len
    if budget <= 0:
        return None
    if len(dialog_text) <= budget:
        return dialog_text
    parts = dialog_text.split("\n\n")
    while len(parts) > 1 and len("\n\n".join(parts)) > budget:
        parts.pop(0)
    out = "\n\n".join(parts)
    return out or None

class BasicPromptBuilder:
    """
    Нейтральный билдер:
      - system задается параметром (можно передать свой),
      - умеет триммить dialog_context по символам,
      - 'extra' зарезервировано под будущие фичи (tool-calls...)
    """
    def __init__(self, system_prompt: str | None = None):
        self.system_prompt = system_prompt or "Ты технический ассистент"

    @staticmethod
    def _approx_len(chunks: List[str]) -> int:
        return sum(len(c or "") for c in chunks)

    def build_messages(
        self,
        *,
        prompt: str,
        context: Optional[str],
        dialog_context: Optional[str],
        max_context_chars: int | None = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, str]]:
        user_parts: List[str] = []

        # информация о режиме ретривала / наличии изображений
        if extra:
            info_bits = []
            rm = extra.get("retrieval_mode")
            if rm:
                info_bits.append(f"режим поиска: {rm}")
            if extra.get("has_images"):
                info_bits.append(
                    "в контексте есть фрагменты, полученные по изображениям, "
                    "они помечены тегами [IMG-*] и могут содержать подписи к рисункам"
                )
            if info_bits:
                user_parts.append("[Служебная информация]\n" + "; ".join(info_bits))

        if context:
            user_parts.append(f"[Контекст]\n{context}")
        if dialog_context:
            user_parts.append(f"[История диалога]\n{dialog_context}")
        user_parts.append(f"[Вопрос]\n{prompt}\n\nAnswer:")

        base_len = len(self.system_prompt) + self._approx_len(user_parts)
        trimmed_dialog = _trim_dialog_context(base_len + 1000, dialog_context, max_context_chars)

        if dialog_context and trimmed_dialog != dialog_context:
            # перестроим без длинной истории
            user_parts = []
            if extra:
                info_bits = []
                rm = extra.get("retrieval_mode")
                if rm:
                    info_bits.append(f"режим поиска: {rm}")
                if extra.get("has_images"):
                    info_bits.append(
                        "в контексте есть фрагменты, полученные по изображениям, "
                        "они помечены тегами [IMG-*] и могут содержать подписи к рисункам"
                    )
                if info_bits:
                    user_parts.append("[Служебная информация]\n" + "; ".join(info_bits))

            if context:
                user_parts.append(f"[Контекст]\n{context}")
            if trimmed_dialog:
                user_parts.append(f"[История диалога]\n{trimmed_dialog}")
            user_parts.append(f"[Вопрос]\n{prompt}\n\nAnswer:")

        return [
            {"role": "system", "content": self.system_prompt},
            {"role": "user",   "content": "\n\n".join(user_parts)},
        ]
