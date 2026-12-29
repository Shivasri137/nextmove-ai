"""Deterministic, explainable alternative-path evaluation.

The official text supplies facts, never the LLM's math. Schedule is a
recommended workload (not a formal admission threshold).
"""
from . import evidence
from .knowledge import KB, SOURCE

GUIDE="https://docs.google.com/document/d/1A3hEAn0YzPu7wB-AS7Zqxe4izVH5P_uM_ogwtZ5ykTE/edit?usp=sharing"
FACTS={p["id"]:p for p in KB}
COURSES=[
 {"id":"standard","title":"Accelerator · Standard","price":20060,"support":False,"hours_min":4,"hours_max":5,"experience_min":1,"experience_max":8,"sources":["KB04","KB05","KB13"]},
 {"id":"placement","title":"Accelerator · Placement Support","price":25000,"support":True,"hours_min":4,"hours_max":5,"experience_min":1,"experience_max":8,"sources":["KB04","KB05","KB13"]},
]
CURRICULUM={
 "llm":("KB06","Week 1 · LLM foundations"),"agents":("KB07","Week 2 · Building AI agents"),
 "langchain":("KB07","Week 2 · Agent frameworks"),"langgraph":("KB07","Week 2 · Agent frameworks"),
 "observability":("KB07","Week 2 · Agent observability"),"ai evaluation":("KB10","Week 5 · RAG evaluation"),
 "ai security":("KB08","Week 3 · Security and guardrails"),"deployment":("KB08","Week 3 · Production applications"),
 "rag":("KB09","Week 4 · Retrieval-augmented generation"),"embeddings":("KB09","Week 4 · Embeddings"),
 "vector databases":("KB09","Week 4 · Vector databases"),"mcp":("KB11","Week 6 · MCP integration")
}
TASKS={
 "rag":"Build a document Q&A endpoint, attach source passages, and test an unanswerable question.",
 "mcp":"Connect a read-only MCP tool, inspect its schema, and capture success and failure traces.",
 "llm":"Build a structured-output LLM endpoint and measure its input/output tokens.",
 "ai evaluation":"Create a small labeled evaluation set; test groundedness and abstention.",
 "ai security":"Create an adversarial prompt-injection test set and document expected refusal behavior.",
 "agents":"Build a bounded tool-using workflow and test error recovery.",
 "deployment":"Deploy a small API with a health endpoint, environment secrets, and a rollback plan.",
 "vector databases":"Compare top-k retrieval from lexical and vector indexes on labeled queries.",
 "embeddings":"Compare semantic retrieval on paraphrased questions and record recall.",
 "docker":"Containerize a small Python service and show it starts with documented commands.",
 "fastapi":"Build and test an API with typed validation and a failure response.",
 "sql":"Write SQL queries for joins and aggregations; document sample outputs.",
 "python":"Implement a small Python module with tests for normal and edge cases."
}

def source(id):
    p=FACTS[id]
    return {"id":id,"title":p["title"],"text":p["text"],"url":GUIDE if id=="KB20" else SOURCE}

def check_row(key,label,state,detail,sid):
    return {"key":key,"label":label,"state":state,"detail":detail,"source_id":sid}

def evaluate_course(c,prefs):
    rows=[]
    budget=prefs.get("budget")
    rows.append(check_row("budget","Budget","unknown" if budget is None else ("fits" if budget>=c["price"] else "conflict"),
     f"Listed fee ₹{c['price']:,}, incl. GST. Budget not supplied." if budget is None else f"Listed fee ₹{c['price']:,}; your budget ₹{budget:,}." + (f" Short by ₹{c['price']-budget:,}." if budget<c["price"] else f" Within budget by ₹{budget-c['price']:,}."),"KB04"))
    hrs=prefs.get("hours")
    rows.append(check_row("hours","Weekday workload","unknown" if hrs is None else ("tension" if hrs<c["hours_min"] else "fits"),
     "Recommended 4–5 hours per weekday; your availability is not set." if hrs is None else f"You have {hrs:g} h/day; guide recommends about 4–5 h/day. This is planning advice, not an admissions rule.","KB05"))
    years=prefs.get("experience")
    rows.append(check_row("experience","Advertised audience","unknown" if years is None else ("fits" if c["experience_min"]<=years<=c["experience_max"] else "review"),
     "Guide targets engineers with 1–8 years of experience; yours is not confirmed." if years is None else f"Guide targets 1–8 years; candidate reports {years:g}. Confirm suitability with Alumnx if outside this range.","KB04"))
    comfort=prefs.get("programming")
    rows.append(check_row("programming","Programming comfort","unknown" if comfort is None else ("fits" if comfort else "review"),
     "Guide expects comfort with programming. " + ("Not confirmed." if comfort is None else ("Candidate reports comfort." if comfort else "Candidate reports needing foundation work.")),"KB04"))
    saturday=prefs.get("saturday")
    rows.append(check_row("saturday","Saturday project session","unknown" if saturday is None else ("fits" if saturday else "tension"),
     "Saturday project sessions: 11 AM–4 PM IST. "+("Availability not set." if saturday is None else ("Candidate reports availability." if saturday else "Candidate reports a scheduling conflict.")),"KB05"))
    states={r["state"] for r in rows}
    status="Outside stated budget" if "conflict" in states else "Review constraints" if states&{"tension","review"} else "Need more information" if "unknown" in states else "Compatible on stated constraints"
    return c|{"checks":rows,"status":status,"fit":states=={"fits"},"caveat":"This is a planning comparison, not admission approval or employment advice. No job guarantee."}

def build(profile,prefs,raw_jobs,mode,checks=()):
    ranked=evidence.rank(raw_jobs,profile,checks,prefs.get("target"))
    sample=evidence.market(ranked)
    courses=[evaluate_course(c,prefs) for c in COURSES]
    covered=set(profile.get("skills",[]))
    counts={}
    for j in ranked[:5]:
        for row in j["ledger"]:
            if row["skill"] in covered:continue
            cur=counts.setdefault(row["skill"],{"total":0,"must":0,"jobs":[]})
            cur["total"]+=1;cur["must"]+=int(row["priority"]=="required")
            cur["jobs"].append({"title":j["title"],"id":j["id"],"priority":row["priority"],"excerpt":row["excerpt"],"url":j.get("url","")})
    ranked_gaps=sorted(counts,key=lambda k:(counts[k]["must"],counts[k]["total"],k),reverse=True)
    roadmap=[]
    for k in ranked_gaps[:5]:
        mapped=CURRICULUM.get(k)
        roadmap.append({"skill":k,"label":evidence.label(k),"jobs":counts[k]["jobs"],"postings":counts[k]["total"],
         "explicit_required":counts[k]["must"],"curriculum":mapped[1] if mapped else None,"source_id":mapped[0] if mapped else None,
         "task":TASKS.get(k,f"Build and document a small project demonstrating {evidence.label(k)} against a concrete requirement."),
         "note":"Proposed exercise, not a promised result or official course assignment."})
    aligned=[j for j in ranked if j["observed"] and j["required_missing"]==0 and j["claimed"]]
    fit_courses=[c for c in courses if c["fit"]]
    recommendation="Gather more evidence"
    rationale="No job data or candidate skill evidence is available. Search live roles or load the labeled synthetic walkthrough."
    if profile.get("skills"):
        if aligned:
            target_aligned=[j for j in aligned if j["title_alignment"]=="Target title terms present"]
            recommendation="Explore target openings now" if target_aligned else "Explore adjacent openings; review target skills"
            rationale=f"{len(aligned)} sampled posting(s) have claimed skill overlap and no gap among recognized explicit requirements; {len(target_aligned)} also have target-specific title terms. Read the full description; eligibility is not established."
        elif ranked:
            recommendation="Target the observed gaps first"
            rationale="The retrieved descriptions contain gaps or little supporting skill evidence. Start with a small practical exercise and review the original listings."
        else:
            recommendation="Search live roles before deciding"
            rationale="We cannot infer current employment opportunities from the course catalog alone."
    if fit_courses and roadmap and any(r["curriculum"] for r in roadmap):
        chosen=fit_courses[-1] if prefs.get("placement_support") else fit_courses[0]
        rationale+=f" {chosen['title']} is also compatible with the stated constraints and covers at least one observed gap; compare against targeted self-study."
    elif not fit_courses:
        rationale+=" No Accelerator plan is fully compatible on all supplied constraints."
    paths=[
        {"id":"apply","title":"Explore jobs now","status":"Explore" if aligned else ("Review gaps" if ranked else "No postings"),"detail":f"{len(aligned)} sampled listing(s) have claimed overlap without recognized explicit gaps. This is not an eligibility determination."},
        {"id":"learn","title":"Focused self-directed project","status":"Plan" if roadmap else "Needs job evidence","detail":"Target the observed requirements using practice and portfolio evidence. Cost and completion time are not known."},
        *[{"id":c["id"],"title":c["title"],"status":c["status"],"detail":f"₹{c['price']:,} incl. GST; recommended 4–5 h/weekday. No placement guarantee."} for c in courses]
    ]
    refs=list(dict.fromkeys(["KB04","KB05","KB13","KB14","KB15"]+[r["source_id"] for r in roadmap if r["source_id"]]))
    return {"profile":profile,"preferences":prefs,"jobs":ranked[:20],"mode":mode,"roadmap":roadmap,"courses":courses,
            "sources":[source(id) for id in refs],"market":sample,"paths":paths,"recommendation":recommendation,"rationale":rationale,
            "scope":"Only the supplied job snapshot and recognized skills were evaluated; no employment probability or hiring decision."}

def compare(before,after):
    changes=[]
    p0,p1=before["preferences"],after["preferences"]
    for key,new in p1.items():
        old=p0.get(key)
        if old!=new:changes.append({"field":key,"before":old,"after":new})
    course_changes=[]
    for a,b in zip(before["courses"],after["courses"]):
        details=[{"label":x["label"],"before":x["state"],"after":y["state"]} for x,y in zip(a["checks"],b["checks"]) if x["state"]!=y["state"]]
        course_changes.append({"title":a["title"],"before":a["status"],"after":b["status"],"checks":details})
    return {"preferences":changes,"courses":course_changes,"recommendation_before":before["recommendation"],
            "recommendation_after":after["recommendation"],"same_job_snapshot":True,"model_calls":0}
