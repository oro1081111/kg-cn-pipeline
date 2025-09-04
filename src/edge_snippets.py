# src/edge_snippets.py
from __future__ import annotations
import re, json
from typing import List, Dict
from .config import EDGE_MAX_SNIPPETS, EDGE_WINDOW, EDGE_SNIPPET_MAX_CHARS

def _compile_names_regex(names: List[str]) -> re.Pattern:
    # names 皆已是原文（label+aliases）
    safe = [re.escape(n) for n in names if n]
    if not safe:
        # 退路：匹配不到就給個不會命中的 regex
        return re.compile(r"(?!x)x")
    return re.compile("|".join(safe))

def _sentences(txt: str) -> List[str]:
    # 簡單中文句子切分，可自行強化
    parts = re.split(r"[。！？!?\n\r]+", txt)
    return [p.strip() for p in parts if p.strip()]

def collect_edge_snippets_for_pair(
    texts_by_doc: Dict[str, str],
    from_names: List[str],
    to_names: List[str],
    max_snips: int = EDGE_MAX_SNIPPETS,
    window: int = EDGE_WINDOW,
    max_chars: int = EDGE_SNIPPET_MAX_CHARS,
) -> List[str]:
    """
    先找『句子級共現』，若不足再用『滑動視窗共現』。
    回傳最多 max_snips 條，並裁切到 max_chars 字元。
    """
    out: List[str] = []
    rx_from = _compile_names_regex(from_names)
    rx_to   = _compile_names_regex(to_names)

    # 1) 句子級
    for _docId, txt in texts_by_doc.items():
        for s in _sentences(txt):
            if rx_from.search(s) and rx_to.search(s):
                s = s.strip()
                if len(s) > max_chars:
                    s = s[:max_chars].rstrip("，；、, ") + "…"
                out.append(s if s.endswith("。") else s + "。")
                if len(out) >= max_snips:
                    return out

    # 2) 視窗共現
    for _docId, txt in texts_by_doc.items():
        for m in rx_from.finditer(txt):
            start = max(0, m.start() - window)
            end   = min(len(txt), m.end() + window)
            seg = txt[start:end]
            if rx_to.search(seg):
                seg = seg.strip()
                if len(seg) > max_chars:
                    seg = seg[:max_chars].rstrip("，；、, ") + "…"
                out.append(seg if seg.endswith("。") else seg + "。")
                if len(out) >= max_snips:
                    return out

    return out
