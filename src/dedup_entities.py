from __future__ import annotations
import json
from typing import List
from .utils import jsonl_iter, similar
from .config import DEDUP_SIM_THRESHOLD

def run_dedup(entities_raw_jsonl: str, canonical_map_out: str, nodes_dedup_out: str):
    names = []
    types = {}
    for row in jsonl_iter(entities_raw_jsonl):
        names.append(row["name"])
        types[row["name"]] = row.get("type", "item")

    clusters = []
    for name in names:
        placed = False
        for cl in clusters:
            if any(similar(name, x) >= DEDUP_SIM_THRESHOLD for x in cl):
                cl.append(name)
                placed = True
                break
        if not placed:
            clusters.append([name])

    canonical_map = {}
    nodes = []
    def node_id_for(t: str, idx: int) -> str:
        prefix = {"person":"P","company":"O","event":"E","location":"L"}.get(t, "I")
        return f"{prefix}_{idx:03d}"

    for idx, cl in enumerate(clusters, start=1):
        label = max(cl, key=lambda s: (len(s), s))
        t = types.get(label, "item")
        node_id = node_id_for(t, idx)
        aliases = sorted(set(cl) - {label})
        nodes.append({"id": node_id, "type": t, "label": label, "aliases": aliases})
        for n in cl:
            canonical_map[n] = node_id

    with open(canonical_map_out, "w", encoding="utf-8") as f:
        json.dump(canonical_map, f, ensure_ascii=False, indent=2)
    with open(nodes_dedup_out, "w", encoding="utf-8") as f:
        json.dump(nodes, f, ensure_ascii=False, indent=2)
    return canonical_map_out, nodes_dedup_out
