from __future__ import annotations
import pdfplumber, docx
from pathlib import Path

def extract_text(path: str) -> str:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(path)
    if p.suffix.lower() == ".pdf":
        return _extract_pdf(path)
    if p.suffix.lower() in [".docx"]:
        return _extract_docx(path)
    return Path(path).read_text(encoding="utf-8", errors="ignore")

def _extract_pdf(path: str) -> str:
    texts = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            try:
                t = page.extract_text() or ""
            except Exception:
                t = ""
            if t:
                texts.append(t)
    return "\n".join(texts)

def _extract_docx(path: str) -> str:
    d = docx.Document(path)
    paras = [p.text for p in d.paragraphs]
    return "\n".join(paras)
