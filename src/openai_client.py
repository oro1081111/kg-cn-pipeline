import os, json
from typing import Any, Dict
from dotenv import load_dotenv

try:
    from openai import OpenAI
except Exception:
    raise RuntimeError("OpenAI 套件未安裝或版本不符，請先 `pip install -U openai`")

load_dotenv()

def get_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("缺少 OPENAI_API_KEY，請在 .env 設定")
    return OpenAI(api_key=api_key)

def get_model_id() -> str:
    return os.getenv("MODEL_ID", os.getenv("MODEL_ID_DEFAULT", "gpt-4o-mini"))

def _try_responses_api(client: OpenAI, model: str, system_prompt: str, user_prompt: str, schema: Dict[str, Any]) -> Dict[str, Any]:
    """
    嘗試用 Responses API（支援 JSON Schema 的版本）。
    如果參數不被接受（例如不支援 response_format），會丟例外。
    """
    resp = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        response_format={
            "type": "json_schema",
            "json_schema": schema
        }
    )
    # 取文字輸出（不同版本欄位名稱可能不同）
    txt = getattr(resp, "output_text", None)
    if not txt:
        try:
            txt = resp.output[0].content[0].text
        except Exception:
            txt = None
    if not txt:
        raise RuntimeError("模型沒有回傳可解析的文字輸出")
    return json.loads(txt)

def _fallback_chat_api(client: OpenAI, model: str, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
    """
    回退方案：用 Chat Completions，要求只輸出 JSON。
    有些版本支援 response_format={'type':'json_object'}；若不支援就拿掉該參數。
    """
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt + "\n\n請僅輸出 JSON，不要額外說明。"},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"}
        )
    except TypeError:
        # 更舊版不支援 response_format：移除該參數
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt + "\n\n請僅輸出 JSON，不要額外說明。"},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0
        )
    content = resp.choices[0].message.content
    return json.loads(content)

def responses_json(client: OpenAI, model: str, system_prompt: str, user_prompt: str, schema: Dict[str, Any]) -> Dict[str, Any]:
    """
    統一入口：
    1) 先試 Responses API（含 JSON Schema）
    2) 失敗則回退到 Chat Completions（純 JSON 對象）
    """
    try:
        return _try_responses_api(client, model, system_prompt, user_prompt, schema)
    except Exception as e:
        # 僅在參數/版本不符時回退；其餘錯誤照拋
        if isinstance(e, (TypeError, AttributeError)):
            return _fallback_chat_api(client, model, system_prompt, user_prompt)
        msg = str(e)
        if "response_format" in msg or "json_schema" in msg or "Responses" in msg:
            return _fallback_chat_api(client, model, system_prompt, user_prompt)
        raise
