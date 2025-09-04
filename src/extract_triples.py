from __future__ import annotations
import json
from typing import List, Dict
from pathlib import Path
from .openai_client import get_client, get_model_id, responses_json
from .utils import write_jsonl

def run_triples(chunks: List[Dict], schema_path: str, prompt_path: str, out_path: str):
    client = get_client()
    model = get_model_id()
    schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
    system_prompt = Path(prompt_path).read_text(encoding="utf-8")

    rows = []
    for ch in chunks:
        user_prompt = ch["text"][:6000]
        data = responses_json(client, model, system_prompt, user_prompt, schema["schema"])
        rows.append({
            "docId": ch["docId"],
            "chunk_id": ch["chunk_id"],
            "triples": data.get("triples", [])
        })
    write_jsonl(out_path, rows)
    return out_path
