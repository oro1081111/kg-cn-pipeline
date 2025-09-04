# src/merge_edges_llm.py
from __future__ import annotations
import json, re
from collections import defaultdict, Counter
from pathlib import Path
from .openai_client import get_client, get_model_id, responses_json
from .edge_snippets import collect_edge_snippets_for_pair

def _clip_detail(detail: str, max_chars: int = 120) -> str:
    d = (detail or "").strip().replace("\n", " ")
    if len(d) > max_chars:
        d = d[:max_chars].rstrip("，；。,… ") + "。"
    # 最多兩句
    parts = [p for p in re.split(r"[。!?]", d) if p.strip()]
    if len(parts) > 2:
        d = "。".join(parts[:2]) + "。"
    elif not d.endswith("。"):
        d = d + "。"
    return d

def _majority(labels):
    return Counter(labels).most_common(1)[0][0]

def _load_texts(texts_jsonl_path: Path) -> dict:
    texts = {}
    if not texts_jsonl_path.exists():
        return texts
    with open(texts_jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            texts[row["docId"]] = row["text"]
    return texts

def _load_nodes(nodes_path: Path) -> dict:
    # 回傳 {node_id: {"label":..., "aliases":[...]}}
    if not nodes_path.exists():
        return {}
    arr = json.loads(nodes_path.read_text(encoding="utf-8"))
    return {n["id"]: {"label": n["label"], "aliases": n.get("aliases", [])} for n in arr}

def run_merge_edges(edges_raw_jsonl: str, schema_path: str, prompt_path: str, edges_merged_out: str):
    """
    版本 2：labels + 關係片段 snippets
    - 自動讀取同一工作目錄下的 texts.jsonl 與 nodes_dedup.json
    - 對每個 (from,to) 蒐集 snippets，一起送進 LLM
    """
    edges_raw_path = Path(edges_raw_jsonl)
    workdir = edges_raw_path.parent  # data/intermediate
    texts_by_doc = _load_texts(workdir / "texts.jsonl")
    nodes_map    = _load_nodes(workdir / "nodes_dedup.json")

    groups = defaultdict(list)
    with open(edges_raw_jsonl, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            key = (row["from"], row["to"])
            groups[key].append(row["label"])

    client = get_client()
    model = get_model_id()
    schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
    system_prompt = Path(prompt_path).read_text(encoding="utf-8")

    merged = []
    rid = 1

    for (frm, to), labels in groups.items():
        uniq_labels = list(dict.fromkeys([l for l in labels if l]))
        # 準備 from/to 的名字清單（label+aliases）
        from_info = nodes_map.get(frm, {"label": frm, "aliases": []})
        to_info   = nodes_map.get(to,   {"label": to,   "aliases": []})
        from_names = [from_info["label"], *from_info.get("aliases", [])]
        to_names   = [to_info["label"], *to_info.get("aliases", [])]

        # 蒐集邊的原文片段
        rel_snippets = collect_edge_snippets_for_pair(texts_by_doc, from_names, to_names)

        from_name = from_info["label"]
        to_name   = to_info["label"]
        payload = {
            "from_name": from_name,
            "to_name": to_name,
            "labels": uniq_labels,
            "snippets": rel_snippets
        }
        user_prompt = json.dumps(payload, ensure_ascii=False)

        try:
            data = responses_json(client, model, system_prompt, user_prompt, schema["schema"])
            label = data.get("label") or _majority(uniq_labels)
            alt   = data.get("alt_labels", [])
            detail= _clip_detail(data.get("detail",""))
        except Exception:
            label = _majority(uniq_labels)
            alt   = [l for l in uniq_labels if l != label][:5]
            detail= _clip_detail(label if not alt else f"{label}；另有表述：{'、'.join(alt)}")

        merged.append({
            "id": f"R_{rid:03d}",
            "from": frm,
            "to": to,
            "label": label,
            "alt_labels": alt,
            "detail": detail
        })
        rid += 1

    with open(edges_merged_out, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    return edges_merged_out
