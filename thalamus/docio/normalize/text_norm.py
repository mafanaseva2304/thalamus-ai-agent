import re

LOOKALIKE = {
    "оС": "°C",
    "СО2": "CO2",
    "СО": "CO",
    "Н2": "H2",
    "С2Н6": "C2H6",
}

def unify_lookalikes(text: str) -> str:
    for k, v in LOOKALIKE.items():
        text = text.replace(k, v)
    return text

def normalize_units(text: str) -> str:
    text = text.replace(" %", "%")
    text = re.sub(r"\bград\.\s*С\b", "°C", text, flags=re.IGNORECASE)
    return text

def normalize_text(text: str) -> str:
    text = unify_lookalikes(text)
    text = normalize_units(text)
    return text
