from __future__ import annotations
import json
from pathlib import Path
from .openai_client import get_client, get_model_id, responses_json

def run_enrich_nodes(nodes_path: str, snippets_path: str, schema_path: str, prompt_path: str, out_path: str):
    client = get_client()
    model = get_model_id()
    schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
    system_prompt = Path(prompt_path).read_text(encoding="utf-8")

    nodes = json.loads(open(nodes_path, "r", encoding="utf-8").read())
    sn_by_id = {r["id"]: r.get("snippets", []) for r in json.loads(open(snippets_path,"r",encoding="utf-8").read())}

    enriched = []
    for n in nodes:
        payload = {
            "node": {"id": n["id"], "type": n["type"], "label": n["label"], "aliases": n.get("aliases", [])},
            "snippets": sn_by_id.get(n["id"], [])
        }
        user_prompt = json.dumps(payload, ensure_ascii=False)
        try:
            data = responses_json(client, model, system_prompt, user_prompt, schema["schema"])
            n["desc"] = data.get("desc","")
            n["detail"] = data.get("detail","")
            n["notes"] = data.get("notes","")
        except Exception:
            n["desc"] = f"文本中出現的{_type2zh(n['type'])}。"
            n["detail"] = "根據可用內容，該實體在文本中被提及，但缺乏更多可整合的描述。"
            n["notes"] = "fallback: enrich failed"
        enriched.append(n)

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(enriched, f, ensure_ascii=False, indent=2)
    return out_path

def _type2zh(t: str) -> str:
    return {
        "person":"人物","company":"公司","org":"組織","event":"事件","location":"地點","item":"項目"
    }.get(t, "實體")
