from __future__ import annotations
from collections import defaultdict
from .utils import jsonl_iter, normalize_name, heuristic_type, write_jsonl

def run_entities(triples_jsonl: str, entities_raw_out: str):
    counter = defaultdict(lambda: {"type": None, "source": set()})
    for row in jsonl_iter(triples_jsonl):
        for t in row.get("triples", []):
            for role in ["head", "tail"]:
                name = t.get(role, "").strip()
                if not name:
                    continue
                norm = normalize_name(name)
                if norm not in counter:
                    counter[norm]["type"] = heuristic_type(name)
                counter[norm]["source"].add(row["chunk_id"])
    rows = []
    for name, info in counter.items():
        rows.append({"name": name, "type": info["type"], "source": sorted(info["source"])})
    write_jsonl(entities_raw_out, rows)
    return entities_raw_out
