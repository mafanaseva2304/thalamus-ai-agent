from __future__ import annotations
import subprocess, tempfile
from pathlib import Path

def make_searchable_pdf(src_pdf: str, lang: str = "rus+eng") -> str:
    src = Path(src_pdf)
    if not src.exists():
        raise FileNotFoundError(src)
    tmpdir = Path(tempfile.mkdtemp(prefix="ocrpdf_"))
    out = tmpdir / (src.stem + ".searchable.pdf")
    cmd = [
        "ocrmypdf",
        "--language", lang,
        "--rotate-pages",
        "--deskew",
        "--clean-final",
        "--optimize", "3",
        "--skip-text",
        str(src), str(out)
    ]
    subprocess.run(cmd, check=True)
    return str(out)
