from __future__ import annotations
from typing import List, Dict
from .config import CHUNK_SIZE, CHUNK_OVERLAP

def make_chunks(docId: str, text: str) -> List[Dict]:
    chunks = []
    i = 0
    n = len(text)
    while i < n:
        end = min(n, i + CHUNK_SIZE)
        chunk_text = text[i:end]
        chunk_id = f"{docId}-{len(chunks)+1:04d}"
        chunks.append({"docId": docId, "chunk_id": chunk_id, "text": chunk_text})
        if end == n:
            break
        i = end - CHUNK_OVERLAP
        if i < 0:
            i = 0
    return chunks
