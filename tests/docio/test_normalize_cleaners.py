from thalamus.docio.normalize.cleaners import remove_headers_footers, dehyphenate, normalize_spaces

def test_remove_headers_footers_basic():
    pages = [
        "Лист №1\nКонтент A",
        "Лист №1\nКонтент B",
        "Лист №1\nКонтент C",
        "Лист №1\nКонтент D"
    ]
    out = remove_headers_footers(pages)
    assert all("Лист №1" not in p for p in out)

def test_dehyphenate_and_spaces():
    t = "Сло-\nманный текст  \n\n\nещё"
    t2 = normalize_spaces(dehyphenate(t))
    assert "Сломанный текст" in t2
    assert "\n\n\n" not in t2
