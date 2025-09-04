from __future__ import annotations
import re, json
from typing import Iterable
from rapidfuzz import fuzz

COMPANY_SUFFIX = r"(股份有限公司|有限公司|公司|集團|控股|股份|Co\.?|Ltd\.?|Inc\.?|LLC|有限責任公司)$"

def normalize_name(s: str) -> str:
    x = s.strip()
    x = re.sub(r"\s+", "", x)
    x = x.replace("　", "")
    return x

def heuristic_type(name: str) -> str:
    n = name.strip()
    if re.search(COMPANY_SUFFIX, n):
        return "company"
    if any(k in n for k in ["事件","會議","計畫","方案","協議","合約","發布會","起訴","併購","罷工","裁決"]):
        return "event"
    if any(k in n for k in ["市","縣","省","區","鎮","街道","大學","學院","醫院","局","部","署","廳"]):
        return "location"
    if re.fullmatch(r"[\u4e00-\u9fa5]{2,4}", n):
        return "person"
    return "item"

def similar(a: str, b: str) -> float:
    return fuzz.token_set_ratio(a, b) / 100.0

def jsonl_iter(path: str) -> Iterable[dict]:
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)

def write_jsonl(path: str, rows: Iterable[dict]):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
