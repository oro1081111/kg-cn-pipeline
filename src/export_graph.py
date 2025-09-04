from __future__ import annotations
import json, datetime

def export_graph(nodes_path: str, edges_path: str, out_path: str, projectId: str = "demo-001"):
    nodes = json.loads(open(nodes_path, "r", encoding="utf-8").read())
    edges = json.loads(open(edges_path, "r", encoding="utf-8").read())
    out = {
        "nodes": nodes,
        "edges": edges,
        "meta": {"projectId": projectId, "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    return out_path
