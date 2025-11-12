from thalamus.docio.readers.text_md import TextReader, MarkdownReader

def test_text_reader(tmp_doc_txt):
    r = TextReader()
    assert r.can_handle(str(tmp_doc_txt))
    res = r.parse(str(tmp_doc_txt))
    assert res and len(res.text_blocks) >= 2
    assert all(tb.page == 1 for tb in res.text_blocks)

def test_md_reader(tmp_doc_md):
    r = MarkdownReader()
    assert r.can_handle(str(tmp_doc_md))
    res = r.parse(str(tmp_doc_md))
    heads = [tb for tb in res.text_blocks if tb.is_heading]
    assert heads and heads[0].text.startswith("#")
