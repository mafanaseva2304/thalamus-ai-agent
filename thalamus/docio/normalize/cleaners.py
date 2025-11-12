import re
from collections import Counter
from typing import List
from ...config.settings import settings

def remove_headers_footers(pages: List[str]) -> List[str]:
    top_lines, bottom_lines = [], []
    for p in pages:
        lines = [l.strip() for l in p.splitlines() if l.strip()]
        if not lines:
            top_lines.append(""); bottom_lines.append(""); continue
        top_lines.append(lines[0]); bottom_lines.append(lines[-1])

    # кандидаты по частоте и подсказкам
    cnt_top = Counter(top_lines); cnt_bottom = Counter(bottom_lines)
    top_noise = {s for s, n in cnt_top.items() if n > 2 and any(h in s for h in settings.HEADER_FOOTER_HINTS)}
    bot_noise = {s for s, n in cnt_bottom.items() if n > 2 and any(h in s for h in settings.HEADER_FOOTER_HINTS)}

    out = []
    for p in pages:
        lines = [l for l in p.splitlines()]
        if lines and lines[0].strip() in top_noise: lines = lines[1:]
        if lines and lines[-1].strip() in bot_noise: lines = lines[:-1]
        out.append("\n".join(lines))
    return out

def dehyphenate(text: str) -> str:
    text = re.sub(r"(\S)-\n(\S)", r"\1\2", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    return text

def normalize_spaces(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text
