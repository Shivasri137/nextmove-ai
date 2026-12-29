"""Deterministic evidence extraction and job requirement ledger.

Resume excerpts establish that a skill was claimed in supplied material;
they do NOT verify actual competence. Explicit concept checks are separate.
"""
import hashlib
import re
from collections import Counter

ALIASES = {
    "python": ["python"], "java": ["java"], "javascript": ["javascript", "js"],
    "typescript": ["typescript"], "react": ["react", "react.js", "reactjs"],
    "fastapi": ["fastapi", "fast api"], "flask": ["flask"], "django": ["django"],
    "sql": ["sql"], "postgresql": ["postgresql", "postgres"], "mysql": ["mysql"],
    "mongodb": ["mongodb", "mongo"], "sqlite": ["sqlite"], "redis": ["redis"],
    "rest api": ["rest api", "restful api", "rest apis", "restful apis"],
    "api integration": ["api integration", "api integrations", "integrate apis", "integrated apis"],
    "llm": ["llm", "llms", "large language model", "large language models", "llm apis"],
    "rag": ["rag", "retrieval augmented generation", "retrieval-augmented generation"],
    "mcp": ["mcp", "model context protocol"],
    "agents": ["ai agent", "ai agents", "agentic ai", "agentic applications", "tool calling", "tool-calling"],
    "langchain": ["langchain"], "langgraph": ["langgraph"],
    "embeddings": ["embedding", "embeddings"], "vector databases": ["vector database","vector databases","vector db","vector search","chromadb","pinecone"],
    "ai evaluation": ["ai evaluation","llm evaluation","agent evaluation","agent evals","rag evaluation","rag evals","evals","ragas"],
    "observability": ["observability","langsmith","tracing"],
    "ai security": ["ai security","llm security","prompt injection","guardrails"],
    "docker": ["docker", "containers", "containerization"], "kubernetes": ["kubernetes","k8s"],
    "deployment": ["deployment", "deployed", "deploy", "production deployment"],
    "aws": ["aws", "amazon web services"], "azure": ["azure"], "gcp": ["gcp", "google cloud"],
    "git": ["git","github"], "ci/cd": ["ci/cd", "continuous integration","continuous delivery"],
    "machine learning": ["machine learning","ml"], "pytorch": ["pytorch"], "tensorflow": ["tensorflow"],
    "pandas": ["pandas"], "numpy": ["numpy"], "data analysis": ["data analysis","data analytics"],
    "pytest": ["pytest"], "selenium": ["selenium"], "playwright": ["playwright"],
    "postman": ["postman"], "software testing": ["software testing","qa","quality assurance","manual testing"],
    "linux": ["linux"], "customer communication": ["customer communication","client communication","stakeholder communication"]
}
LABELS = {"python":"Python","java":"Java","javascript":"JavaScript","typescript":"TypeScript","fastapi":"FastAPI",
          "sql":"SQL","postgresql":"PostgreSQL","mysql":"MySQL","mongodb":"MongoDB","rest api":"REST APIs",
          "api integration":"API integration","llm":"LLM APIs","rag":"RAG","mcp":"MCP","agents":"AI agents",
          "langchain":"LangChain","langgraph":"LangGraph","ai evaluation":"AI evaluation","ai security":"AI security",
          "vector databases":"Vector databases","ci/cd":"CI/CD","aws":"AWS","gcp":"GCP","pytest":"Pytest","git":"Git/GitHub"}
def label(skill): return LABELS.get(skill, skill.title())
def normalize(text): return re.sub(r"\s+"," ",str(text)).strip()
def contains(text, term):
    return bool(re.search(r"(?<![\w])"+re.escape(term)+r"(?![\w])",text,re.I))
def skills_in(text):
    return [key for key,terms in ALIASES.items() if any(contains(text,t) for t in terms)]
def canonical_skill(s):
    s=normalize(s)
    if not s or len(s)>64:return None
    return next((key for key,terms in ALIASES.items() if s.lower()==key or any(s.lower()==t.lower() for t in terms)),None)
def parts(text):
    return [normalize(p) for p in re.split(r"[\n\r•]+|(?<=[.!?])\s+(?=[A-Z])|;\s*",text) if normalize(p)]
def excerpts(text, key):
    terms=ALIASES[key]; candidates=[]
    for fragment in parts(text):
        for t in terms:
            m=re.search(r"(?<![\w])"+re.escape(t)+r"(?![\w])",fragment,re.I)
            if m:
                if len(fragment)>260:
                    left=max(0,m.start()-100);right=min(len(fragment),m.end()+120)
                    frag=fragment[left:right].strip()
                else: frag=fragment
                candidates.append(frag);break
    return list(dict.fromkeys(candidates))
ACTION=re.compile(r"\b(built|developed|implemented|designed|maintained|integrated|deployed|created|automated|tested|shipped|optimized|wrote|delivered|processed|engineered)\b",re.I)
NEGATED=re.compile(r"\b(no experience|not familiar|never used|no knowledge|without experience|not yet|no hands.on|learning only)\b",re.I)

def profile_from_resume(text):
    result=[]
    for key in skills_in(text):
        hits=excerpts(text,key)
        contexts=[x for x in hits if ACTION.search(x) and not NEGATED.search(x)]
        nonneg=[x for x in hits if not NEGATED.search(x)]
        if not nonneg:continue
        chosen=(contexts or nonneg)[0]
        # Contact details are redacted at parsing. Do not persist names or
        # unrelated text: retain only a short skill-containing excerpt.
        result.append({"skill":key,"label":label(key),"status":"contextual_claim" if contexts else "listed_claim",
                       "source":"Resume · supplied by candidate","excerpt":chosen[:220]})
    years_matches=re.findall(r"(?<!\d)(\d+(?:\.\d+)?)\s*\+?\s*years?\b",text,re.I)
    quals=[]
    for fragment in parts(text):
        if re.search(r"\b(?:b\.?tech|m\.?tech|b\.?e\.?|bachelor(?:s|’s|'s)?|master(?:s|’s|'s)?|b\.?sc|m\.?sc|mba|bca|mca|phd|diploma|certified|certification)\b",fragment,re.I):
            quals.append(fragment[:160])
    return {"qualifications":list(dict.fromkeys(quals))[:5],"evidence":result[:40],"experience_hint":f"{years_matches[0]} years mentioned; confirm the total in Decision Studio." if years_matches else "Experience not reliably established; confirm in Decision Studio.",
            "skills":[r["skill"] for r in result[:40]], "assessment_note":"Resume claims are not independently verified."}

def manual_profile(skills):
    unique=list(dict.fromkeys(k for s in skills if (k:=canonical_skill(s))))
    return {"evidence":[{"skill":k,"label":label(k),"status":"self_reported","source":"Candidate input","excerpt":f"Candidate reported {label(k)}."} for k in unique],
            "skills":unique,"experience_hint":"Candidate-supplied profile; no independent verification.","assessment_note":"Self-reported skills are not independently verified."}

def job_id(job):
    return hashlib.sha256(str(job.get("url") or job.get("title","")).encode()).hexdigest()[:14]

PREF=re.compile(r"\b(preferred|nice.to.have|bonus|desirable|a plus|advantage)\b",re.I)
MUST=re.compile(r"\b(required|must.have|must know|minimum|essential|mandatory|requirements?|responsibilities|qualifications)\b",re.I)
NEG_REQ=re.compile(r"\b(not required|no experience required|not necessary|optional)\b",re.I)
def requirements(job):
    desc=str(job.get("description") or "")
    found={}
    section="mentioned"
    # Split by line/sentence. Preserve only explicit evidence, avoid guessing
    # that every mentioned technology is a required qualification.
    for fragment in parts(desc):
        pref=PREF.search(fragment);must=MUST.search(fragment)
        if pref and must:
            section="mentioned" # Mixed clauses cannot safely be categorized.
        elif pref: section="preferred"
        elif must: section="required"
        priority="mentioned" if NEG_REQ.search(fragment) else section
        for skill in skills_in(fragment):
            previous=found.get(skill)
            rank={"mentioned":0,"preferred":1,"required":2}
            if previous is None or rank[priority]>rank[previous["priority"]]:
                found[skill]={"skill":skill,"label":label(skill),"priority":priority,
                              "excerpt":(excerpts(fragment,skill) or [fragment])[0][:230]}
    if not found:
        for skill in skills_in(job.get("title","")):
            found[skill]={"skill":skill,"label":label(skill),"priority":"mentioned","excerpt":str(job["title"])[:230]}
    return list(found.values())[:32]

def ledger(job, profile, checks=()):
    req=requirements(job)
    evidence={r["skill"]:r for r in profile.get("evidence",[])}
    passed={r["skill"] for r in checks if r.get("passed")}
    lines=[]
    for r in req:
        ev=evidence.get(r["skill"])
        state=ev["status"] if ev else ("concept_check" if r["skill"] in passed else "no_evidence")
        lines.append(r|{"state":state,"candidate_excerpt":ev["excerpt"] if ev else "",
                        "candidate_source":ev["source"] if ev else ("Concept question passed" if state=="concept_check" else "No evidence supplied"),
                        "concept_check_passed":r["skill"] in passed})
    claimed=sum(x["state"] in ("contextual_claim","listed_claim","self_reported") for x in lines)
    contextual=sum(x["state"]=="contextual_claim" for x in lines)
    required_missing=sum(x["priority"]=="required" and x["state"] in ("no_evidence","concept_check") for x in lines)
    required_total=sum(x["priority"]=="required" for x in lines)
    if not lines: status="No usable skill details"
    elif required_missing: status="Explicit gaps to review"
    elif claimed: status="Explore role"
    else: status="Insufficient candidate evidence"
    return {**job,"id":job_id(job),"ledger":lines,"claimed":claimed,"contextual":contextual,
            "required_missing":required_missing,"required_total":required_total,
            "observed":len(lines),"status":status,"coverage":f"{claimed}/{len(lines)}" if lines else "—",
            "evidence_note":"Coverage is of recognized skills in returned text, not a hiring score. Unrecognized requirements and eligibility may remain."}

def title_alignment(title,target):
    if not target:return "Target not compared"
    generic={"junior","senior","associate","engineer","developer","intern","lead","software","role","job"}
    wanted=set(re.findall(r"[a-z0-9]+",target.lower()))-generic
    actual=set(re.findall(r"[a-z0-9]+",title.lower()))-generic
    if wanted and wanted<=actual:return "Target title terms present"
    if wanted&actual:return "Some target title terms"
    return "Adjacent or different title"

def rank(jobs,profile,checks=(),target=None):
    records=[ledger(j,profile,checks)|{"title_alignment":title_alignment(j["title"],target)} for j in jobs]
    # Coverage is a transparent recognized-claim measure; title match is
    # shown separately because adjacent roles can have better evidence.
    align={"Target title terms present":2,"Some target title terms":1}
    records.sort(key=lambda v:(bool(v["observed"]),v["claimed"]/max(v["observed"],1),-v["required_missing"],align.get(v["title_alignment"],0),v["contextual"]),reverse=True)
    return records

def market(rows):
    """Count unique postings (deduplicated by returned URL), not occurrences.
    This is a retrieved sample, never population-level market demand."""
    dedup={}
    for j in rows:dedup[j["id"]]=j
    counts=Counter();req=Counter()
    for j in dedup.values():
        for r in j.get("ledger",[]):
            counts[r["skill"]]+=1
            if r["priority"]=="required":req[r["skill"]]+=1
    return {"postings":len(dedup),"skills":[{"skill":s,"label":label(s),"postings":n,"explicit_required":req[s]} for s,n in counts.most_common(15)]}
