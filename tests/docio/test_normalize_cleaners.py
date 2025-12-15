from thalamus.docio.normalize.cleaners import remove_headers_footers
from thalamus.config.settings import settings

def test_remove_headers_footers_basic(monkeypatch):
    # включаем хинт, чтобы функция считала "Лист №" колонтитулом
    monkeypatch.setattr(settings, "HEADER_FOOTER_HINTS", ["Лист №"], raising=False)

    pages = [
        "Лист №1\nКонтент A",
        "Лист №1\nКонтент B",
        "Лист №1\nКонтент C",
        "Лист №1\nКонтент D"
    ]
    out = remove_headers_footers(pages)
    assert all("Лист №1" not in p for p in out)
