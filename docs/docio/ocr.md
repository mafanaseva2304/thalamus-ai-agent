# OCR

Есть два уровня:
1) **Пред-OCR PDF** через `ocrmypdf` — создает PDF со слоем текста
    Используется опционально внутри `process_document(pre_ocr=True)`:
    ```python
    from thalamus.docio.ocr.ocrmypdf import make_searchable_pdf
    searchable = make_searchable_pdf("/path/doc.pdf", lang="rus+eng")
    ```

2) **Страничный OCR** для пустых страниц FitZ-ридера — `TesseractOcrEngine`:
    ```python
    from thalamus.docio.ocr.engines import TesseractOcrEngine
    from thalamus.docio.readers.pdf_fitz import FitZReader

    ocr = TesseractOcrEngine(lang="rus+eng", dpi=300)
    reader = FitZReader(ocr=ocr)
    ```

Зависимости:
* `ocrmypdf` — системная утилита (ставится вне pip), запускается через subprocess
* `pytesseract` и `tesseract-ocr` — для постраничного распознавания (нужны bin и языковые пакеты)