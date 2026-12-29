"""Gemini REST adapter with measured usage. No credentials are written to disk."""
import json
import os
import re
import httpx

def available():
    return bool(os.getenv("GEMINI_API_KEY","").strip())

def rate(name):
    try:
        value=float(os.getenv(name,""))
        return value if value>=0 else None
    except ValueError:
        return None

def usage(stage, data=None, error=None):
    data=data or {}
    inp=int(data.get("promptTokenCount",0) or 0)
    output=int(data.get("candidatesTokenCount",0) or 0)
    reasoning=int(data.get("thoughtsTokenCount",0) or 0)
    ir,orr=rate("GEMINI_INPUT_USD_PER_MILLION"),rate("GEMINI_OUTPUT_USD_PER_MILLION")
    measured=bool(data)
    cost=(inp*ir+(output+reasoning)*orr)/1e6 if measured and ir is not None and orr is not None else None
    return {"stage":stage,"input_tokens":inp,"output_tokens":output+reasoning,"reasoning_tokens":reasoning,
            "cost_usd":cost,"status":"measured" if measured else ("unavailable" if error else "local"),
            "error":error}

async def generate(stage,system,payload):
    if not available():
        return None,usage(stage,error="Gemini not configured")
    model=os.getenv("GEMINI_MODEL","gemini-3.1-flash-lite")
    if not re.fullmatch(r"[A-Za-z0-9._-]+",model):
        return None,usage(stage,error="Invalid model configuration")
    url=f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body={"system_instruction":{"parts":[{"text":system}]},
          "contents":[{"role":"user","parts":[{"text":json.dumps(payload,ensure_ascii=False)}]}],
          "generationConfig":{"temperature":0.1,"responseMimeType":"application/json","maxOutputTokens":4096}}
    info=None
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            res=await client.post(url,headers={"x-goog-api-key":os.environ["GEMINI_API_KEY"],"Content-Type":"application/json"},json=body)
        if res.status_code!=200:
            return None,usage(stage,error=f"Gemini HTTP {res.status_code}")
        obj=res.json()
        info=usage(stage,obj.get("usageMetadata"))
        parts=obj.get("candidates",[])[0].get("content",{}).get("parts",[])
        raw="".join(p.get("text","") for p in parts if not p.get("thought"))
        result=json.loads(raw.strip().removeprefix("```json").removesuffix("```").strip())
        if not isinstance(result,dict): raise ValueError("Expected an object")
        return result,info
    except (httpx.HTTPError,ValueError,KeyError,IndexError,TypeError):
        return None,(info|{"error":"Model response could not be parsed"} if info else usage(stage,error="Gemini request or response unavailable"))
