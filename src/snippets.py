from __future__ import annotations
import re, json
from .config import MAX_SNIPPETS_PER_NODE, SNIPPET_MAX_CHARS

def build_snippets_for_nodes(nodes_path: str, texts_jsonl: str, out_path: str):
    texts = {}
    with open(texts_jsonl, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            texts[row["docId"]] = row["text"]
    nodes = json.loads(open(nodes_path, "r", encoding="utf-8").read())

    out = []
    for n in nodes:
        cand = set()
        pats = [re.escape(n["label"])] + [re.escape(a) for a in n.get("aliases", [])]
        pat = re.compile("|".join(pats)) if pats else None
        if not pat:
            out.append({"id": n["id"], "snippets": []})
            continue
        for docId, txt in texts.items():
            for m in pat.finditer(txt):
                start = max(0, txt.rfind("。", 0, m.start()) + 1)
                end = txt.find("。", m.end())
                if end == -1:
                    end = min(len(txt), m.end() + 60)
                snippet = txt[start:end].strip()
                snippet = snippet[:SNIPPET_MAX_CHARS]
                if snippet:
                    cand.add(snippet if snippet.endswith("。") else (snippet + "。"))
                if len(cand) >= MAX_SNIPPETS_PER_NODE:
                    break
            if len(cand) >= MAX_SNIPPETS_PER_NODE:
                break
        out.append({"id": n["id"], "snippets": list(cand)})
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    return out_path
