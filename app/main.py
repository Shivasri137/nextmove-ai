from contextlib import asynccontextmanager
from collections import Counter, deque
from pathlib import Path
from threading import Lock
import base64,json,os,re,secrets,time

from dotenv import load_dotenv
ROOT=Path(__file__).resolve().parents[1]
load_dotenv(ROOT/".env")
from fastapi import FastAPI, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from . import store,agent,llm,jobs,resume,evidence,decision

FIXTURES=json.loads((ROOT/"data/synthetic_jobs.json").read_text())
MICRO=json.loads((ROOT/"data/microchecks.json").read_text())
DEFAULT={"target":"AI Engineer","budget":None,"hours":None,"experience":None,"programming":None,"saturday":None,"placement_support":False}
EMPTY={"skills":[],"evidence":[],"experience_hint":"No profile yet.","assessment_note":"No skill claim verified."}
@asynccontextmanager
async def lifespan(app):
    store.init()
    yield
app=FastAPI(title="Alumnx NextMove",version="2.0.0",lifespan=lifespan,docs_url=None,redoc_url=None)
app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")

@app.middleware("http")
async def session(request:Request,call_next):
    password=os.getenv("DEMO_PASSWORD","")
    if password:
        auth=request.headers.get("Authorization","")
        try:credentials=base64.b64decode(auth.split(" ",1)[1],validate=True).decode("utf-8") if auth.lower().startswith("basic ") else ""
        except (IndexError,ValueError,UnicodeError):credentials=""
        if not secrets.compare_digest(credentials.encode(),("demo:"+password).encode()):
            return JSONResponse({"detail":"Demo login required"},status_code=401,headers={"WWW-Authenticate":'Basic realm="Alumnx NextMove"'})
    token=request.cookies.get("nextmove_session","")
    fresh=not bool(re.fullmatch(r"[a-f0-9]{64}",token))
    request.state.owner=secrets.token_hex(32) if fresh else token
    response=await call_next(request)
    if fresh:response.set_cookie("nextmove_session",request.state.owner,httponly=True,samesite="strict",max_age=15552000,secure=os.getenv("SECURE_COOKIES","false").lower()=="true")
    if request.url.path.startswith("/api"):response.headers["Cache-Control"]="no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="no-referrer"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    return response
def owner(request):return request.state.owner
requests_by_owner={};global_requests=deque();limit_lock=Lock()
def quota(request):
    tick=time.monotonic()
    with limit_lock:
        for queue in [global_requests,*requests_by_owner.values()]:
            while queue and queue[0]<tick-3600:queue.popleft()
        for key in [k for k,v in requests_by_owner.items() if not v]:requests_by_owner.pop(key,None)
        local=requests_by_owner.setdefault(owner(request),deque())
        if len(local)>=int(os.getenv("MAX_REQUESTS_PER_SESSION_HOUR","30")) or len(global_requests)>=int(os.getenv("MAX_REQUESTS_GLOBAL_HOUR","120")):
            raise HTTPException(429,"Hourly demo request limit reached. Try again later.")
        local.append(tick);global_requests.append(tick)

def read_state(request):
    raw,rev=store.workspace(owner(request))
    base={"preferences":dict(DEFAULT),"profile":dict(EMPTY),"jobs":[],"mode":"none","source_profile":"none","search_status":"No search run","search_term":"","checks":[],"scenario":None,"events":[]}
    return base|raw,rev
def event(s,name,detail,ms=0):
    s["events"]=(s.get("events",[])+[{"name":name,"detail":detail,"ms":ms,"created":store.now()}])[-100:]
def save(request,s,rev):
    if not store.save_workspace(owner(request),s,rev):raise HTTPException(409,"Workspace changed in another tab. Refresh and try again.")
def build(s):
    return decision.build(s["profile"],s["preferences"],s["jobs"],s["mode"],s["checks"])
def view(s,rev):
    baseline=build(s);sim=decision.build(s["profile"],s["scenario"],s["jobs"],s["mode"],s["checks"]) if s.get("scenario") else None
    return {"version":rev,"baseline":baseline,"scenario":sim,"diff":decision.compare(baseline,sim) if sim else None,
            "source_profile":s["source_profile"],"search_status":s["search_status"],"search_term":s["search_term"],"checked":s["checks"],"events":s["events"]}
def get_view(request):s,rev=read_state(request);return view(s,rev)

def check_conv(request,cid):
    if not store.owns(owner(request),cid):raise HTTPException(404,"Conversation not found")

@app.get("/",include_in_schema=False)
def index():return FileResponse(ROOT/"static/index.html")
@app.get("/api/status")
def status():return {"gemini":llm.available(),"mcp":jobs.configured(),"pricing":llm.rate("GEMINI_INPUT_USD_PER_MILLION") is not None and llm.rate("GEMINI_OUTPUT_USD_PER_MILLION") is not None,"model":os.getenv("GEMINI_MODEL","gemini-3.1-flash-lite")}
@app.get("/api/workspace")
def workspace(request:Request):return get_view(request)
@app.post("/api/workspace/demo")
def demo(request:Request):
    _,rev=read_state(request)
    profile=evidence.profile_from_resume("Synthetic developer. Built REST APIs with Python and FastAPI. Designed SQL queries and deployed a small demo. Skills: Git, Docker. Experience: 1.5 years.")
    s={"profile":profile,"preferences":DEFAULT|{"budget":15000,"hours":2,"experience":1.5,"programming":True,"saturday":False},
       "jobs":FIXTURES,"mode":"synthetic","source_profile":"synthetic","search_status":"4 fictional postings. No network call.","search_term":"Synthetic AI developer walkthrough","checks":[],"scenario":None,"events":[]}
    event(s,"Synthetic walkthrough","Loaded labeled fictional profile and postings")
    save(request,s,rev);return view(s,rev+1)
@app.delete("/api/workspace")
def clear_workspace(request:Request):store.reset_workspace(owner(request));return {"deleted":True}

class Preferences(BaseModel):
    model_config=ConfigDict(extra="forbid")
    target:str=Field(default="AI Engineer",min_length=1,max_length=100)
    budget:int|None=Field(None,ge=0,le=10000000)
    hours:float|None=Field(None,ge=0,le=24)
    experience:float|None=Field(None,ge=0,le=60)
    programming:bool|None=None
    saturday:bool|None=None
    placement_support:bool=False

class WhatIf(BaseModel):
    model_config=ConfigDict(extra="forbid")
    budget:int|None=Field(None,ge=0,le=10000000)
    hours:float|None=Field(None,ge=0,le=24)
    experience:float|None=Field(None,ge=0,le=60)
    programming:bool|None=None
    saturday:bool|None=None
    placement_support:bool=False

@app.post("/api/workspace/preferences")
def preferences(request:Request,body:Preferences):
    s,rev=read_state(request);p=body.model_dump();p["target"]=p["target"].strip()
    if not p["target"]:raise HTTPException(422,"Enter a career target.")
    s["preferences"]=p;s["scenario"]=None
    event(s,"Baseline updated","Candidate-confirmed preferences saved")
    save(request,s,rev);return view(s,rev+1)
class ProfileInput(BaseModel):
    skills:list[str]=Field(max_length=50)
@app.post("/api/workspace/profile")
def profile_input(request:Request,body:ProfileInput):
    s,rev=read_state(request)
    profile=evidence.manual_profile(body.skills)
    if body.skills and not profile["skills"]:raise HTTPException(422,"None of those skills appear in the current supported skill taxonomy.")
    if s["mode"]=="synthetic":
        s.update(jobs=[],mode="none",search_term="",search_status="Synthetic postings cleared. Run a live search.")
    s.update(profile=profile,source_profile="self_reported",scenario=None,checks=[])
    event(s,"Manual profile","Updated candidate-declared skill evidence")
    save(request,s,rev);return view(s,rev+1)
@app.post("/api/workspace/simulate")
def simulate(request:Request,body:WhatIf):
    s,rev=read_state(request)
    # Omitted fields inherit baseline; explicit null means unknown.
    s["scenario"]=s["preferences"]|body.model_dump(exclude_unset=True)
    event(s,"What-if replay","Same job snapshot and profile · 0 model calls")
    save(request,s,rev);return view(s,rev+1)
@app.post("/api/workspace/commit")
def commit(request:Request):
    s,rev=read_state(request)
    if not s["scenario"]:raise HTTPException(400,"No scenario to commit.")
    s["preferences"]=s["scenario"];s["scenario"]=None
    event(s,"Scenario committed","Previously simulated constraints saved")
    save(request,s,rev);return view(s,rev+1)
@app.delete("/api/workspace/simulate")
def discard(request:Request):
    s,rev=read_state(request);s["scenario"]=None;save(request,s,rev);return view(s,rev+1)

class SearchInput(BaseModel):
    kind:str=Field(default="keyword")
    query:str|None=Field(None,max_length=150)
@app.post("/api/workspace/search")
async def search(request:Request,body:SearchInput):
    if body.kind not in ("keyword","resume"):raise HTTPException(422,"Use read-only keyword or resume search.")
    s,rev=read_state(request)
    if body.kind=="resume" and not s["profile"]["skills"]:raise HTTPException(422,"Add a candidate profile first.")
    query=(body.query or s["preferences"]["target"]).strip() if body.kind=="keyword" else "Candidate skills: "+", ".join(s["profile"]["skills"])
    if not query:raise HTTPException(422,"Search target is empty.")
    quota(request);start=time.perf_counter()
    raw,detail=await jobs.search(body.kind,query)
    s.update(jobs=raw,mode="live" if raw else "unavailable",search_status=detail,search_term=query[:180],scenario=None)
    event(s,"Read-only MCP "+body.kind,detail,round(1000*(time.perf_counter()-start)))
    save(request,s,rev);return view(s,rev+1)
@app.get("/api/microchecks")
def microchecks():
    return [{k:v for k,v in q.items() if k not in ("answer","explanation")} for q in MICRO]
class CheckInput(BaseModel):
    answer:int=Field(ge=0,le=3)
@app.post("/api/microchecks/{id}")
def microcheck(request:Request,id:str,body:CheckInput):
    q=next((q for q in MICRO if q["id"]==id),None)
    if not q:raise HTTPException(404,"Unknown concept check.")
    if body.answer>=len(q["options"]):raise HTTPException(422,"Invalid option.")
    s,rev=read_state(request);rec={"id":id,"skill":q["skill"],"passed":body.answer==q["answer"],"attempted":store.now()}
    # Record latest answer only: this is practice, not formal verification.
    s["checks"]=[c for c in s["checks"] if c["id"]!=id]+[rec]
    event(s,"Concept check",f"{evidence.label(q['skill'])}: "+("correct" if rec["passed"] else "review"))
    save(request,s,rev)
    return {"result":rec,"explanation":q["explanation"],"correct_option":q["options"][q["answer"]],"workspace":view(s,rev+1)}

@app.get("/api/conversations")
def conversations(request:Request):return store.list_conversations(owner(request))
@app.post("/api/conversations")
def new(request:Request):return {"id":store.create(owner(request))}
@app.get("/api/conversations/{cid}")
def get(request:Request,cid:str):
    check_conv(request,cid);return {"messages":store.messages(owner(request),cid)}
@app.delete("/api/conversations/{cid}")
def delete(request:Request,cid:str):
    check_conv(request,cid);store.remove(owner(request),cid);return {"deleted":True}

class Message(BaseModel):
    text:str=Field(min_length=1,max_length=2500)

def what_if_parse(q):
    """Deliberately limited grammar. No guesses for ambiguous currency/units."""
    if not re.search(r"\bwhat if\b|\bsimulat(?:e|ion)\b",q,re.I):return None
    changes={}
    for m in re.finditer(r"(?:budget\s*(?:of|to|is|=)?\s*(?:₹|rs\.?\s*|inr\s*)?|₹\s*)([\d,]+(?:\.\d+)?)\s*(k\b|thousand\b)?",q,re.I):
        value=float(m.group(1).replace(",",""))*(1000 if m.group(2) else 1)
        if value<=10000000:changes["budget"]=int(value)
    h=re.search(r"(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\s*(?:per day|a day|each day|daily|per weekday|/day)",q,re.I)
    if h and float(h.group(1))<=24:changes["hours"]=float(h.group(1))
    return changes

@app.post("/api/conversations/{cid}/chat")
async def chat(request:Request,cid:str,body:Message):
    check_conv(request,cid);q=body.text.strip()
    if not q:raise HTTPException(422,"Enter a question.")
    s,rev=read_state(request);history=store.messages(owner(request),cid)
    simulation=what_if_parse(q) if not agent.injection(q) else None
    if simulation is not None:
        tick=time.perf_counter()
        if simulation:
            s["scenario"]=s["preferences"]|simulation
            baseline=build(s);alt=decision.build(s["profile"],s["scenario"],s["jobs"],s["mode"],s["checks"])
            diff=decision.compare(baseline,alt)
            answer="I replayed your current job snapshot against the hypothetical constraints, without any model or MCP call for the replay itself. Your baseline has not changed.\n\n"+"\n".join(f"**{c['title']}**: {c['before']} → {c['after']}" for c in diff["courses"])+"\n\nOpen Decision Studio to inspect the comparison and commit it only if you want."
            event(s,"Chat what-if","Same job snapshot · 0 model calls")
            save(request,s,rev)
        else:answer="Specify a clear hypothetical budget in INR or weekday hours per day, for example ‘What if my budget is ₹25,000 and I have 5 hours per day?’ Or edit the scenario in Decision Studio."
        meta={"category":"Decision","mode":"Local replay","sources":[],"stages":[agent.local_trace("Constraint what-if",tick)],"outcome":"answered","latency_ms":agent.elapsed(tick),"ai_sentiment":None}
    elif re.search(r"\b(my (?:career|decision|next move|plan)|compare my paths)\b",q,re.I) and not agent.injection(q):
        tick=time.perf_counter()
        d=build(s)
        answer=f"**{d['recommendation']}**\n\n{d['rationale']}\n\nOpen Decision Studio for the full evidence and alternative paths."
        meta={"category":"Decision","mode":"Local decision","sources":[{k:p[k] for k in ("id","title","url")} for p in d["sources"]],"stages":[agent.local_trace("Decision evaluation",tick)],"outcome":"answered","latency_ms":agent.elapsed(tick),"ai_sentiment":None}
    else:
        quota(request);answer,meta=await agent.chat(q,history,s["profile"],s["checks"])
        raw=meta.pop("raw_jobs",None)
        if raw is not None:
            s.update(jobs=raw,mode="live" if raw else "unavailable",search_status=meta.get("job_status",""),search_term=agent.search_term(q),scenario=None)
            event(s,"Chat MCP search",s["search_status"],meta.get("latency_ms",0))
            save(request,s,rev)
    if meta.get("mode") in ("Local replay","Local decision"):
        if llm.available():
            quota(request)
            tick=time.perf_counter()
            sentiment,reason,stage=await agent.assess(q,answer,history)
            meta["stages"].append(stage);meta["ai_sentiment"]=sentiment;meta["ai_reason"]=reason
            meta["latency_ms"]+=agent.elapsed(tick)
        else:meta["stages"].append(agent.local_trace("AI sentiment evaluation",error="Gemini not configured"))
    store.save_exchange(owner(request),cid,q,answer,meta)
    return {"messages":store.messages(owner(request),cid),"workspace":get_view(request)}

@app.post("/api/conversations/{cid}/resume")
async def upload(request:Request,cid:str,file:UploadFile=File(...),consent:bool=Form(False)):
    check_conv(request,cid)
    if not consent:raise HTTPException(400,"Confirm own or fictional resume and processing consent.")
    data=await file.read(resume.MAX_BYTES+1);await file.close()
    try:text=resume.extract(file.filename or "",data)
    except ValueError as e:raise HTTPException(400,str(e)) from None
    s,rev=read_state(request);quota(request)
    answer,meta=await agent.resume_analysis(text,store.messages(owner(request),cid))
    raw=meta.pop("raw_jobs");s.update(profile=meta["profile"],source_profile="resume_claims",checks=[],jobs=raw,
        mode="live" if raw else "unavailable",search_status=meta.get("job_status",""),search_term="Resume skill summary",scenario=None)
    event(s,"Resume analysis",s["search_status"],meta.get("latency_ms",0));save(request,s,rev)
    store.save_exchange(owner(request),cid,"Uploaded a candidate resume",answer,meta)
    return {"messages":store.messages(owner(request),cid),"workspace":get_view(request)}

class Rating(BaseModel):sentiment:str
@app.post("/api/conversations/{cid}/messages/{mid}/feedback")
def feedback(request:Request,cid:str,mid:str,body:Rating):
    check_conv(request,cid)
    if body.sentiment not in ("happy","neutral","not_happy"):raise HTTPException(422,"Invalid feedback")
    if not store.feedback(owner(request),cid,mid,body.sentiment):raise HTTPException(404,"Response not found")
    return {"saved":True}

def summarize(replies):
    totals={"input_tokens":0,"output_tokens":0,"cost_usd":0.0,"unpriced_stages":0,"measured_stages":0,"unavailable_stages":0}
    stages={};categories=Counter();human=Counter();explicit_ai=Counter();outcomes=Counter();latencies=[]
    for m in replies:
        meta=m["meta"];categories[meta.get("category","Other")]+=1;outcomes[meta.get("outcome","unknown")]+=1
        if m.get("feedback"):human[m["feedback"]]+=1
        elif meta.get("ai_sentiment"):explicit_ai[meta["ai_sentiment"]]+=1
        if isinstance(meta.get("latency_ms"),int):latencies.append(meta["latency_ms"])
        for s in meta.get("stages",[]):
            stage=stages.setdefault(s["stage"],{"input_tokens":0,"output_tokens":0,"cost_usd":0.0,"unpriced_stages":0,"measured_stages":0,"unavailable_stages":0})
            for t in (totals,stage):
                t["input_tokens"]+=s["input_tokens"];t["output_tokens"]+=s["output_tokens"]
                if s["status"]=="measured":
                    t["measured_stages"]+=1
                    if s["cost_usd"] is None:t["unpriced_stages"]+=1
                    else:t["cost_usd"]+=s["cost_usd"]
                elif s["status"]=="unavailable":t["unavailable_stages"]+=1
    return {"totals":totals,"stages":stages,"categories":dict(categories),"human":dict(human),"ai":dict(explicit_ai),"outcomes":dict(outcomes),
        "unrated":len(replies)-sum(human.values())-sum(explicit_ai.values()),"responses":len(replies),
        "median_latency_ms":sorted(latencies)[len(latencies)//2] if latencies else None}
@app.get("/api/analytics")
def analytics(request:Request):
    rows=store.analytics(owner(request));all_replies=[r for c in rows for r in c["replies"]]
    # Keep unresolved content scoped to current owner; don't expose cross-user
    # chats or fabricate knowledge improvements.
    gaps=[]
    for c in rows:
        previous=""
        for m in store.messages(owner(request),c["id"]):
            if m["role"]=="user":previous=m["body"]
            elif m["meta"].get("outcome")=="unsupported":gaps.append({"question":previous[:180],"created":m["created"]})
    s,_=read_state(request);d=build(s)
    return summarize(all_replies)|{"conversations":[{k:v for k,v in c.items() if k!="replies"}|summarize(c["replies"]) for c in rows],
        "knowledge_gaps":gaps[:20],"market":d["market"],"market_mode":d["mode"],"roadmap":d["roadmap"],"events":s["events"],"scope":"Your current workspace only; market counts represent this search snapshot."}

@app.get("/api/evaluation")
def evaluation():
    p=ROOT/"evals/results.json"
    return json.loads(p.read_text()) if p.exists() else {"status":"Offline benchmark not run"}
@app.get("/api/skills")
def skills():return [{"key":k,"label":evidence.label(k)} for k in evidence.ALIASES]
