"""Small-corpus, auditable lexical retrieval. All entries are paraphrased from the supplied Alumnx overview."""
import json
import math
import re
from collections import Counter
from pathlib import Path

SOURCE="https://docs.google.com/document/d/12lz4L7rbOod86ouZ_ir5pd_uwySbnuw6uUKwNaZcd84/edit?usp=sharing"
KB=json.loads((Path(__file__).resolve().parents[1]/"data/knowledge.json").read_text(encoding="utf-8"))
STOP=set("a an the is are was were what when where who why how does do did can could should would will i me my you your it they them its for in on at of and or to with about tell please show find give have has be as from this that these those more much cost pay".split())
ALIASES={"fees":"price pricing fee cost","fee":"price pricing fee cost","cost":"price pricing fee","price":"price pricing fee","placement":"placement job support referral","timings":"schedule sessions time dates","timing":"schedule sessions time dates","ceo":"founder vijender","internship":"talent hunt internship","course":"program accelerator curriculum","courses":"program accelerator curriculum","batch":"cohort schedule","syllabus":"curriculum week","contact":"phone email address whatsapp","salary":"lpa","alumni":"success stories","fresher":"freshers career","duration":"six week schedule","gst":"pricing fee","mcp":"mcp model context protocol"}
def words(s):
    return [w for w in re.findall(r"[a-z0-9]+",s.lower()) if w not in STOP and len(w)>1]
DOCS=[Counter(words(d["title"]+" "+d["title"]+" "+d["category"]+" "+d["text"])) for d in KB]
DF=Counter(w for d in DOCS for w in d)
AVG=sum(map(lambda d:sum(d.values()),DOCS))/len(DOCS)
def retrieve(query,history=(),limit=5):
    q=words(query)
    raw=re.findall(r"[a-z0-9]+",query.lower())
    for s in raw:
        if s in ALIASES: q+=ALIASES[s].split()
    # Follow-up pronouns or very short queries inherit a small amount of user context.
    followup=len(words(query))<=4 or bool(re.search(r"\b(it|that|those|they|them|this|same|there|its)\b",query.lower()))
    weights=Counter(q)
    if followup and history:
        last=next((m["body"] for m in reversed(history) if m["role"]=="user"),"")
        for w in words(last): weights[w]+=0.65
    ranked=[]
    for d,tf in zip(KB,DOCS):
        score=0
        dl=sum(tf.values())
        for w,weight in weights.items():
            if w in tf:
                idf=math.log(1+(len(DOCS)-DF[w]+0.5)/(DF[w]+0.5))
                score+=weight*idf*tf[w]*2.2/(tf[w]+1.2*(0.25+0.75*dl/AVG))
        ranked.append((score,d))
    ranked.sort(key=lambda x:x[0],reverse=True)
    if not ranked or ranked[0][0]<1.2: return []
    top=ranked[0][0]
    return [d|{"score":round(score,2),"url":SOURCE} for score,d in ranked if score>=max(1.2,top*0.22)][:limit]
