"""Only read-only search tools are callable. Discover schema at runtime; no guessed job listings."""
import asyncio
import json
import os
import re
from datetime import timedelta
from urllib.parse import urlparse
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp.client.sse import sse_client

ALLOWED={"search_jobs_by_keyword","search_jobs_by_resume"}
def configured():
    return bool(os.getenv("ALUMNX_MCP_URL","").strip())

def arguments(schema,kind,text):
    props=schema.get("properties",{})
    required=schema.get("required",[])
    preferred=("resume","resume_text","resumeText","resume_content","resumeContent","text","query","content","resume_data") if kind=="resume" else ("keyword","keywords","query","search_query","search","text","job_title")
    key=next((k for k in preferred if k in props and props[k].get("type","string") in ("string","array")),None)
    if key is None:
        key=next((k for k,p in props.items() if p.get("type","string")=="string" and (k in required or len(props)==1)),None)
    if key is None:
        raise ValueError("Search tool has an unsupported input schema")
    args={key:[text] if props[key].get("type")=="array" else text}
    for name in required:
        if name==key: continue
        p=props[name]
        if "default" in p: args[name]=p["default"]
        elif name.lower() in ("limit","top_k","max_results","num_results","page_size","count"): args[name]=10
        elif name.lower()=="page": args[name]=1
        else: raise ValueError("Search tool requires additional inputs")
    return args

def valid_url(value):
    if not isinstance(value,str):return False
    try:
        p=urlparse(value)
        return p.scheme in ("https","http") and bool(p.hostname) and not p.username and not p.password
    except ValueError: return False

def parse_results(value):
    """Normalize nested structured MCP values or JSON text blocks while retaining returned links."""
    found=[]
    def walk(v):
        if isinstance(v,str):
            s=v.strip()
            try: walk(json.loads(s.removeprefix("```json").removesuffix("```").strip())); return
            except (ValueError,TypeError): pass
            # Some MCP servers return markdown/plain-text job cards.
            for line in re.split(r"\n\s*\n|(?=\n\d+\.\s)",s):
                links=re.findall(r"https?://[^\s<>\])]+",line)
                if not links: continue
                url=links[-1].rstrip(".,")
                title=next((x.strip(" #*-") for x in line.splitlines() if x.strip() and not x.strip().startswith("http")),"")
                title=re.sub(r"\[([^\]]+)\]\([^\)]+\)",r"\1",title)[:180]
                if title and valid_url(url):found.append({"title":title,"company":"","location":"","description":line[:2500],"url":url})
        elif isinstance(v,list):
            for item in v: walk(item)
        elif isinstance(v,dict):
            pick=lambda *keys: next((str(v[k]) for k in keys if v.get(k) not in (None,"")), "")
            title=pick("title","job_title","jobTitle","role","name","position")
            url=pick("job_url","job_link","jobUrl","jobLink","apply_url","applyUrl","application_url","applicationUrl","url","link","apply_link","applyLink","job_link_url")
            if title and valid_url(url):
                found.append({"title":title[:180],"company":pick("company","company_name","companyName","organization")[:150],
                              "location":pick("location","job_location","city","work_mode")[:100],
                              "description":pick("description","job_description","jobDescription","summary","details","skills","requirements")[:4000],
                              "url":url})
            else:
                for item in v.values(): walk(item)
    walk(value)
    unique={}
    for job in found:
        unique.setdefault(job["url"],job)
    return list(unique.values())[:50]

async def search(kind,text):
    if kind not in ("resume","keyword"): raise ValueError("Unsupported search")
    if not configured(): return [],"MCP not configured. Add your personal Alumnx MCP URL to the server environment."
    url=os.environ["ALUMNX_MCP_URL"].strip()
    # Only use the administrator-configured personal Alumnx server.
    parsed=urlparse(url)
    if parsed.scheme!="https" or not parsed.hostname or not (parsed.hostname=="alumnx.com" or parsed.hostname.endswith(".alumnx.com")):
        return [],"The configured MCP endpoint must be an HTTPS Alumnx domain."
    name="search_jobs_by_resume" if kind=="resume" else "search_jobs_by_keyword"
    async def call(transport):
        async with transport as streams:
            async with ClientSession(streams[0],streams[1],read_timeout_seconds=timedelta(seconds=25)) as session:
                await session.initialize()
                tools=await session.list_tools()
                tool=next((t for t in tools.tools if t.name==name and t.name in ALLOWED),None)
                if not tool: return [],"The Alumnx MCP server does not expose the required search tool."
                result=await session.call_tool(name,arguments(tool.inputSchema,kind,text))
                if result.isError: return [],"The Alumnx Jobs search returned an error."
                payload=result.model_dump(mode="json")
                jobs=parse_results(payload.get("structuredContent") or payload.get("content") or [])
                return jobs,("Live Alumnx Jobs search" if jobs else "No matching jobs with valid portal links were returned.")
    try:
        return await asyncio.wait_for(call(streamablehttp_client(url,timeout=15,sse_read_timeout=25)),timeout=35)
    except Exception:
        try:
            return await asyncio.wait_for(call(sse_client(url,timeout=10,sse_read_timeout=25)),timeout=35)
        except Exception:
            return [],"Could not connect to Alumnx Jobs. Check the private MCP URL and server availability."

SKILLS=["python","java","javascript","typescript","react","angular","node.js","fastapi","flask","django","sql","postgresql","mysql","mongodb","sqlite","selenium","playwright","testng","pytest","postman","api testing","manual testing","automation testing","rest api","git","github","docker","kubernetes","aws","azure","gcp","jenkins","ci/cd","jira","jira","machine learning","deep learning","pytorch","tensorflow","scikit-learn","pandas","numpy","langchain","langgraph","rag","llm","gemini","mcp","data analysis","power bi","excel","html","css","c++","c#","linux","communication","functional testing","regression testing","qa","software testing","test cases","api"]
def contains(text,skill):
    return bool(re.search(r"(?<![\w])"+re.escape(skill.lower())+r"(?![\w])",text.lower()))
def extract_skills(text):
    return sorted({s for s in SKILLS if contains(text,s)})
def rank_jobs(jobs,skills,roles=()):
    normalized=list(dict.fromkeys(s.lower() for s in skills if isinstance(s,str) and s.strip()))[:50]
    output=[]
    for j in jobs:
        desc=" ".join(j.get(k,"") for k in ("title","description"))
        matched=[s for s in normalized if contains(desc,s)]
        required=extract_skills(j.get("description","") or j.get("title",""))
        missing=[s for s in required if s not in normalized][:6]
        coverage=len(matched)/max(1,len(set(required)|set(matched))) if required or matched else 0
        role_fit=any(r and (r.lower() in j["title"].lower() or j["title"].lower() in r.lower()) for r in roles)
        score=round(100*(0.8*coverage+0.2*int(role_fit))) if normalized else None
        output.append(j|{"score":score,"matched":matched,"gaps":missing,"role_fit":role_fit})
    if normalized: output.sort(key=lambda j:(j["score"],len(j["matched"])),reverse=True)
    return output[:8]
