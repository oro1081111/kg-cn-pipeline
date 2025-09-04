from __future__ import annotations
import json
from .utils import jsonl_iter, write_jsonl

def run_edges_raw(triples_jsonl: str, canonical_map_path: str, edges_raw_out: str):
    canonical_map = json.loads(open(canonical_map_path, "r", encoding="utf-8").read())
    rows = []
    for row in jsonl_iter(triples_jsonl):
        for t in row.get("triples", []):
            h = canonical_map.get(t.get("head","").strip())
            r = (t.get("relation","") or "").strip()
            ta = canonical_map.get(t.get("tail","").strip())
            if not h or not r or not ta:
                continue
            rows.append({"from": h, "to": ta, "label": r})
    write_jsonl(edges_raw_out, rows)
    return edges_raw_out
