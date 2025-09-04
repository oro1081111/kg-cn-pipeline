# kg-cn-pipeline（文件 → 實體/關係 → 中文描述 Graph JSON）

本專案實作「0～9 步」：  
- 邊 = **全中文自由文字**，重邊合併由 **LLM** 產生主 `label` + `detail`；失敗回退到「最高頻 label」。  
- 節點增豐 = **依原文片段**（從全文/切片自動蒐集句子），LLM 僅可基於片段產生 `desc/detail`。  
> 本版不做證據座標/evidence 對位。

## 安裝
```bash
cd kg-cn-pipeline
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows
# .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# 編輯 .env，填入你的 OPENAI_API_KEY（建議 MODEL_ID 使用 gpt-4o-mini）
使用方法
把文件放到 data/docs/，執行：

bash
複製程式碼
python -m src.pipeline data/docs/D1.pdf data/docs/D2.txt
產物
data/intermediate/* 中繼輸出

data/out/graph.json 最終圖（給你的前端直接載入）

Graph JSON 結構
json
複製程式碼
{
  "nodes": [{
    "id":"P_001","type":"person","label":"張三","aliases":["張某"],
    "desc":"鴻海董事成員之一。",
    "detail":"張三於文件中被描述為鴻海董事，參與公司治理與相關活動。",
    "notes":""
  }],
  "edges": [{
    "id":"R_001","from":"P_001","to":"O_001",
    "label":"擔任董事","alt_labels":["就職於"],
    "detail":"張三與鴻海的關係可概括為擔任董事；部分表述以就職於該公司呈現。"
  }],
  "meta":{"projectId":"demo-001","created_at":"YYYY-MM-DD HH:MM"}
}
可調參（src/config.py）
CHUNK_SIZE / CHUNK_OVERLAP：切片大小與重疊

DEDUP_SIM_THRESHOLD：節點名稱相似度合併門檻

MAX_SNIPPETS_PER_NODE / SNIPPET_MAX_CHARS：節點片段數與長度上限

MODEL_ID_DEFAULT：預設模型

LLM 步驟對應
抽 triples → prompts/triples_zh.md + schemas/triples.schema.json

重邊合併 → prompts/edge_merge_zh.md + schemas/edge_merge.schema.json

節點增豐 → prompts/node_enrich_zh.md + schemas/node_enrich.schema.json