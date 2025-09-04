from __future__ import annotations
import argparse, json
from pathlib import Path
from dotenv import load_dotenv

# === 對齊你專案裡「已存在」的函式名稱 ===
from .text_extract import extract_text           # step 1
from .chunker import make_chunks                 # step 2
from .extract_triples import run_triples         # step 3
from .build_entities import run_entities         # step 4
from .dedup_entities import run_dedup            # step 5
from .build_edges_raw import run_edges_raw       # step 6
from .merge_edges_llm import run_merge_edges     # step 7
from .snippets import build_snippets_for_nodes   # step 8a
from .enrich_nodes_llm import run_enrich_nodes   # step 8b
from .export_graph import export_graph           # step 9

def main():
    load_dotenv()
    ap = argparse.ArgumentParser(description="文件 → 實體/關係 → Graph JSON（中文描述、無證據座標）")
    ap.add_argument("inputs", nargs="+", help="輸入檔（PDF/DOCX/TXT），可多個")
    ap.add_argument("--workdir", default="data", help="工作目錄（含 intermediate/out）")
    args = ap.parse_args()

    work = Path(args.workdir)
    inter = work / "intermediate"
    outd = work / "out"
    inter.mkdir(parents=True, exist_ok=True)
    outd.mkdir(parents=True, exist_ok=True)

    # Step 1: 文字抽取
    print("Step 1: 讀取文件並抽取文字...")
    texts_path = inter / "texts.jsonl"
    chunks_all = []
    with open(texts_path, "w", encoding="utf-8") as f_txt:
        for i, path in enumerate(args.inputs, start=1):
            docId = f"D{i}"
            print(f"  - 處理檔案 {path} → docId={docId}")
            text = extract_text(path)
            f_txt.write(json.dumps({"docId": docId, "text": text}, ensure_ascii=False) + "\n")

            # Step 2: 切片
            chunks = make_chunks(docId, text)
            chunks_all.extend(chunks)
    print(f"  ✔ 已產生 {texts_path}")

    # 寫出切片
    chunks_path = inter / "chunks.jsonl"
    with open(chunks_path, "w", encoding="utf-8") as f:
        for ch in chunks_all:
            f.write(json.dumps(ch, ensure_ascii=False) + "\n")
    print(f"Step 2: 切片完成 → {chunks_path}（共 {len(chunks_all)} 個 chunk）")

    # Step 3: Triples 抽取
    print("Step 3: 呼叫 LLM 抽取三元組...")
    triples_path = inter / "triples.jsonl"
    run_triples(chunks_all, "schemas/triples.schema.json", "prompts/triples_zh.md", str(triples_path))
    print(f"  ✔ 已產生 {triples_path}")

    # Step 4: 實體蒐集
    print("Step 4: 蒐集實體（raw entities）...")
    entities_raw = inter / "entities_raw.jsonl"
    run_entities(str(triples_path), str(entities_raw))
    print(f"  ✔ 已產生 {entities_raw}")

    # Step 5: 去重合併
    print("Step 5: 實體去重與合併（canonical_map / nodes_dedup）...")
    canonical_map_path = inter / "canonical_map.json"
    nodes_dedup_path = inter / "nodes_dedup.json"
    run_dedup(str(entities_raw), str(canonical_map_path), str(nodes_dedup_path))
    print(f"  ✔ 已產生 {canonical_map_path}, {nodes_dedup_path}")

    # Step 6: 初始邊
    print("Step 6: 由 triples 生成初始邊（from/to/label）...")
    edges_raw_path = inter / "edges_raw.jsonl"
    run_edges_raw(str(triples_path), str(canonical_map_path), str(edges_raw_path))
    print(f"  ✔ 已產生 {edges_raw_path}")

    # Step 7: 重邊合併（LLM）
    print("Step 7: LLM 合併重邊（label/alt_labels/detail）...")
    edges_merged_path = inter / "edges_merged.json"
    run_merge_edges(str(edges_raw_path), "schemas/edge_merge.schema.json", "prompts/edge_merge_zh.md", str(edges_merged_path))
    print(f"  ✔ 已產生 {edges_merged_path}")

    # Step 8a: 收集節點片段
    print("Step 8a: 收集節點原文片段（snippets）...")
    snippets_path = inter / "snippets.json"
    build_snippets_for_nodes(str(nodes_dedup_path), str(texts_path), str(snippets_path))
    print(f"  ✔ 已產生 {snippets_path}")

    # Step 8b: 節點增豐（LLM）
    print("Step 8b: LLM 產生節點 desc/detail（依 snippets）...")
    nodes_enriched_path = inter / "nodes_enriched.json"
    run_enrich_nodes(str(nodes_dedup_path), str(snippets_path), "schemas/node_enrich.schema.json", "prompts/node_enrich_zh.md", str(nodes_enriched_path))
    print(f"  ✔ 已產生 {nodes_enriched_path}")

    # Step 9: 匯出最終圖
    print("Step 9: 匯出最終 graph.json...")
    graph_out = outd / "graph.json"
    export_graph(str(nodes_enriched_path), str(edges_merged_path), str(graph_out))
    print(f"  🎉 完成！最終輸出：{graph_out}")

if __name__ == "__main__":
    main()
