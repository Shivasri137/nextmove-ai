"use strict";
const $=id=>document.getElementById(id);
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined&&text!==null)n.textContent=String(text);return n;};
const append=(p,...nodes)=>{for(const n of nodes)if(n!==null&&n!==undefined)p.append(n);return p;};
const set=(n,...nodes)=>{n.replaceChildren(...nodes.filter(x=>x!==null&&x!==undefined));return n;};
const button=(text,fn,cls="button ghost small")=>{let b=el("button",cls,text);b.type="button";b.addEventListener("click",fn);return b;};
const formatMoney=n=>n===null||n===undefined?"Unknown":Number(n).toLocaleString("en-IN",{style:"currency",currency:"INR",maximumFractionDigits:0});
const num=n=>(Number(n)||0).toLocaleString("en-IN");
const usd=n=>"$"+Number(n||0).toFixed(6);
const state={w:null,conversations:[],cid:null,messages:[],page:"studio",busy:false,checks:[],skills:[],status:null,checkId:null};
const names={studio:"Decision Studio",chat:"AI Advisor",insights:"Insights",quality:"Evaluation Lab"};
const claimLabels={contextual_claim:"Contextual claim",listed_claim:"Listed claim",self_reported:"Self-reported",concept_check:"Concept check only",no_evidence:"No supplied evidence"};
const checkLabels={fits:"Fits",conflict:"Conflict",tension:"Schedule tension",review:"Review",unknown:"Unknown"};
function safeLink(url,text,cls=""){try{let u=new URL(url);if(!["http:","https:"].includes(u.protocol)||u.username||u.password)return el("span",cls,text);let a=el("a",cls,text);a.href=u.href;a.target="_blank";a.rel="noopener noreferrer";return a;}catch{return el("span",cls,text);}}
function tag(text,color="gray"){return el("span","tag "+color,text);}
function statusColor(t){if(/fit|compatible|explore role|^explore$|local logic/i.test(t)&&!/outside|unknown|not|no /i.test(t))return"mint";if(/review|gap|outside|conflict|tension|insufficient|unavailable/i.test(t))return"warn";return"gray";}
function checkColor(t){return t==="fits"?"mint":t==="unknown"?"gray":"warn";}
function empty(text){return el("div","empty-state",text);}
function currency(t){if(!t)return"Unavailable";if(!t.measured_stages)return t.unavailable_stages?"Unmeasured":"$0 local";return (t.unpriced_stages?"Known subtotal ":"")+usd(t.cost_usd);}
function when(val){try{return new Date(val).toLocaleString("en-IN",{dateStyle:"medium",timeStyle:"short"});}catch{return String(val||"");}}
function alertMsg(msg,error=false){const n=$("notification");n.textContent=msg;n.className="notification"+(error?" error":"");n.hidden=false;clearTimeout(alertMsg.timer);alertMsg.timer=setTimeout(()=>{n.hidden=true;},5500);}
async function api(path,method="GET",body=null){let opts={method,credentials:"same-origin"};if(body!==null){if(body instanceof FormData)opts.body=body;else{opts.headers={"Content-Type":"application/json"};opts.body=JSON.stringify(body);}}let resp=await fetch(path,opts);let data;try{data=await resp.json();}catch{throw Error("The service returned an unexpected response.");}if(!resp.ok){let msg=typeof data.detail==="string"?data.detail:Array.isArray(data.detail)?data.detail.map(x=>x.msg).join("; "):"Request failed";throw Error(msg);}return data;}
async function task(label,fn){if(state.busy){alertMsg("Another operation is running. Please wait.");return;}state.busy=true;alertMsg(label);try{await fn();}catch(e){alertMsg(e.message||"Something went wrong",true);}finally{state.busy=false;}}
function sourceLink(p){return append(el("div","source-row"),el("span","",p.id),safeLink(p.url,p.title));}
function setValue(id,val){$(id).value=val===null||val===undefined?"":String(val);}
function nullableNumber(id){const v=$(id).value;return v===""?null:Number(v);}
function nullableBool(id){const v=$(id).value;return v===""?null:v==="true";}
function formatValue(value,key){if(value===null||value===undefined)return"Unknown";if(key==="budget")return formatMoney(value);if(key==="hours")return value+" h/day";if(key==="saturday")return value?"Available":"Unavailable";if(typeof value==="boolean")return value?"Yes":"No";return String(value);}
function humanKey(x){return ({budget:"Budget",hours:"Hours per weekday",experience:"Experience",saturday:"Saturday availability",programming:"Programming comfort",placement_support:"Placement preference"})[x]||x;}
function setWorkspace(w){state.w=w;renderWorkspace();}
function renderWorkspace(){
  if(!state.w)return;
  const w=state.w,d=w.baseline,p=d.preferences;
  const active=d.profile.skills.length>0||d.mode!=="none"||p.budget!==null||p.hours!==null;
  $("studio-empty").hidden=active;
  $("sample-banner").hidden=!(d.mode==="synthetic"||w.source_profile==="synthetic");
  $("sample-banner").textContent=d.mode==="synthetic"?"SYNTHETIC WALKTHROUGH • The candidate and all postings here are fictional. No live job search has taken place.": "FICTIONAL CANDIDATE • Current profile is synthetic. Any live returned jobs are marked separately.";
  $("mode").textContent=d.mode==="synthetic"?"Synthetic walkthrough":d.mode==="live"?"Live job snapshot":d.mode==="unavailable"?"No live results":"Local workspace";
  const reco=el("div");append(reco,el("div","eyebrow","NEXT MOVE · CURRENT BASELINE"),el("h2","",d.recommendation),el("p","",d.rationale));
  const stats=el("div","feature-stats");
  for(const [v,k] of [[d.profile.skills.length,"Recognized skills"],[d.market.postings,"Sampled postings"],[d.courses.filter(c=>c.fit).length,"Constraint-compatible plans"]])append(stats,append(el("div"),el("b","",v),el("small","",k)));
  append(reco,stats,el("p","tiny",d.scope));set($("recommendation"),reco);
  const cards=d.paths.map(path=>{
    let card=el("article","path");append(card,el("h3","",path.title),tag(path.status,statusColor(path.status)));
    const course=d.courses.find(c=>c.id===path.id);
    if(course){
      append(card,el("div","money",formatMoney(course.price)),el("p","", "Incl. GST · 6-week live program"));
      const details=el("details","details course-details");append(details,el("summary","","Inspect 5 constraint checks"));
      for(const c of course.checks){let row=el("div","checkrow");append(row,append(el("div","row-head"),el("b","",c.label),tag(checkLabels[c.state],checkColor(c.state))),el("small","",c.detail),el("small","",c.source_id));append(details,row);}
      append(card,details,el("p","",course.caveat));
    }else append(card,el("p","",path.detail));
    return card;
  });
  set($("paths"),...cards);
  for(const k of ["target","budget","hours","experience","programming","saturday"])setValue(k,p[k]);
  $("placement-support").checked=p.placement_support;
  const s=w.scenario?w.scenario.preferences:p;
  setValue("sim-budget",s.budget);setValue("sim-hours",s.hours);setValue("sim-saturday",s.saturday);
  renderScenario(w);
  $("search-query").placeholder=p.target||"AI Engineer";
  $("search-status").textContent=w.search_status+" · "+(w.search_term||"No search query yet");
  $("job-count").textContent=d.market.postings+" posting"+(d.market.postings===1?"":"s");
  $("search-help").textContent=d.mode==="live"?"Returned by read-only Alumnx MCP. Validate full original listing.":"No fabricated live jobs. The synthetic walkthrough uses fictional descriptions.";
  set($("job-list"),...(d.jobs.length?d.jobs.map(jobCard):[empty("No posting snapshot yet. Search Alumnx Jobs or explore the clearly labeled fictional walkthrough.")]));
  set($("roadmap"),...(d.roadmap.length?d.roadmap.map(r=>{
    const item=el("article","roadmap-item");
    append(item,append(el("div","row-head"),el("h3","",r.label),tag(r.explicit_required+" explicit gaps",r.explicit_required?"warn":"gray")),el("p","",r.task),el("p","tiny",r.note));
    if(r.source_id){let src=d.sources.find(a=>a.id===r.source_id);append(item,append(el("p"),el("b","","Alumnx curriculum: "),safeLink(src?.url,r.curriculum+" ["+r.source_id+"]")));}
    else append(item,el("p","tiny","No explicit matching topic in the supplied curriculum. Do not assume it is covered."));
    const details=el("details","details");append(details,el("summary","",r.postings+" sampled posting(s) with this gap"));
    for(const j of r.jobs)append(details,append(el("div","checkrow"),el("b","",j.title+" · "+j.priority),el("small","",j.excerpt),j.url?safeLink(j.url,"Original listing ↗"):el("small","","Fictional posting")));
    append(item,details);
    return item;
  }):[empty("Priority gaps appear when a profile and returned descriptions are available.")]));
  $("profile-note").textContent=(d.profile.assessment_note||"No skill claim verified.")+" "+(d.profile.experience_hint||"")+(d.profile.qualifications?.length?" Qualifications claimed: "+d.profile.qualifications.join("; "):"");
  $("skill-count").textContent=d.profile.skills.length;
  $("skills-input").value=d.profile.skills.join(", ");
  set($("profile-evidence"),...(d.profile.evidence.length?d.profile.evidence.map(e=>append(el("div","profile-row"),append(el("div","row-head"),el("b","",e.label),tag(claimLabels[e.status]||e.status,e.status==="contextual_claim"?"mint":"gray")),el("p","",e.excerpt),el("small","",e.source))):[empty("No candidate evidence yet.")]));
  set($("source-list"),...d.sources.map(sourceLink));
  renderChecks();
  set($("chat-context"),el("p","tiny","Target: "+p.target),el("p","tiny","Budget: "+formatMoney(p.budget)+" · "+formatValue(p.hours,"hours")),el("p","tiny",d.recommendation));
}
function jobCard(job){
  let card=el("article","job-card");
  const intro=append(el("div"),el("h3","",job.title),el("div","job-company",[job.company,job.location].filter(Boolean).join(" · ")),tag(job.source||"Live Alumnx MCP",job.synthetic_id?"warn":"mint"));
  let score=append(el("div","job-score"),el("b","",job.coverage),el("small","","Recognized claims"));
  append(card,append(el("div","job-top"),intro,score));
  const summary=append(el("div","job-summary"),tag(job.status,statusColor(job.status)),tag(job.contextual+" contextual claim(s)"),tag(job.required_missing+" explicit gap(s)",job.required_missing?"warn":"gray"));
  if(job.title_alignment&&job.title_alignment!=="Target not compared")append(summary,tag(job.title_alignment));
  if(job.url&&!job.synthetic_id)append(summary,safeLink(job.url,"Original listing ↗","job-link"));
  append(card,summary,el("p","tiny",job.evidence_note));
  const details=el("details","details ledger");append(details,el("summary","","Inspect requirement-by-requirement evidence"));
  if(!job.ledger.length)append(details,empty("The search returned no usable skill requirements. Inspect the original listing."));
  for(const r of job.ledger){
    const row=append(el("div","ledger-entry"),append(el("div","row-head"),el("b","",r.label+" · "+r.priority),tag(claimLabels[r.state]||r.state,r.state==="contextual_claim"?"mint":r.state==="no_evidence"?"warn":"gray")),append(el("p"),el("span","ledger-label","Posting: "),document.createTextNode(r.excerpt)),append(el("p"),el("span","ledger-label","Candidate: "),document.createTextNode(r.candidate_excerpt||r.candidate_source)));
    if(r.concept_check_passed)append(row,el("small","","Concept check passed; no claim of professional verification."));
    append(details,row);
  }
  append(card,details);return card;
}
function renderScenario(w){
  const out=$("scenario-results");if(!w.diff){set(out,el("p","tiny","Change your budget, availability or Saturday commitment to inspect how the plan changes. Your baseline remains saved."));return;}
  const result=append(el("div","scenario-result"),el("h3","","Decision replay"),el("div","scenario-meta","Same job snapshot · 0 model calls · 0 additional MCP searches"));
  let changes=w.diff.preferences.map(c=>humanKey(c.field)+": "+formatValue(c.before,c.field)+" → "+formatValue(c.after,c.field));
  append(result,el("p","",changes.length?changes.join(" · "):"No change in the supplied preferences."));
  for(const c of w.diff.courses){
    let section=append(el("div","scenario-line"),el("b","",c.title),append(el("div","diff-row"),tag(c.before,statusColor(c.before)),el("span","arrow","→"),tag(c.after,statusColor(c.after))));
    if(c.checks.length)append(section,el("p","",c.checks.map(a=>a.label+": "+checkLabels[a.before]+" → "+checkLabels[a.after]).join(" · ")));
    append(result,section);
  }
  append(result,el("p","scenario-meta","Scenario recommendation: "+w.scenario.recommendation),el("p","tiny",w.scenario.rationale),append(el("div","inline-actions"),button("Commit as new baseline",()=>task("Saving new baseline…",async()=>{setWorkspace(await api("/api/workspace/commit","POST"));alertMsg("New baseline saved.");}),"button primary"),button("Discard scenario",()=>task("Discarding scenario…",async()=>{setWorkspace(await api("/api/workspace/simulate","DELETE"));alertMsg("Baseline unchanged.");}))));
  set(out,result);
}
function renderChecks(){
  if(!state.w)return;
  const relevant=new Set(state.w.baseline.roadmap.map(x=>x.skill));
  const ordered=[...state.checks].sort((a,b)=>Number(relevant.has(b.skill))-Number(relevant.has(a.skill)));
  set($("micro-list"),...ordered.slice(0,5).map(q=>{
    let last=state.w.checked.find(c=>c.id===q.id);let label=state.skills.find(s=>s.key===q.skill)?.label||q.skill;
    return append(el("div","micro-row"),append(el("div"),el("b","",label),el("small","",last?(last.passed?"Concept check correct":"Review & retry"):"Not attempted")),button(last?"Retry":"Check",()=>openCheck(q.id)));
  }));
}
function openCheck(id){
  const q=state.checks.find(x=>x.id===id);if(!q)return;
  state.checkId=id;$("check-title").textContent=state.skills.find(s=>s.key===q.skill)?.label||q.skill;$("check-question").textContent=q.question;
  set($("check-options"),...q.options.map((x,i)=>{let row=el("label"),input=el("input");input.type="radio";input.name="check-option";input.value=String(i);input.required=true;return append(row,input,document.createTextNode(x));}));
  set($("check-feedback"));$("check-submit").disabled=false;$("check-dialog").showModal();
}
$("check-form").addEventListener("submit",e=>{e.preventDefault();const choice=e.currentTarget.querySelector("input:checked");if(!choice)return;task("Checking answer…",async()=>{const r=await api("/api/microchecks/"+encodeURIComponent(state.checkId),"POST",{answer:Number(choice.value)});setWorkspace(r.workspace);set($("check-feedback"),tag(r.result.passed?"Correct":"Needs review",r.result.passed?"mint":"warn"),el("p","",r.explanation),el("p","tiny","Correct answer: "+r.correct_option));$("check-submit").disabled=true;alertMsg("Concept check recorded, not a verified professional skill.");});});
$("close-check").addEventListener("click",()=>$("check-dialog").close());
function openUpload(){$("upload-form").reset();$("upload-dialog").showModal();}
for(const id of ["resume-cta","start-upload","chat-upload"])$(id).addEventListener("click",openUpload);
for(const id of ["close-upload","cancel-upload"])$(id).addEventListener("click",()=>$("upload-dialog").close());
async function ensureConversation(){if(!state.cid){const x=await api("/api/conversations","POST");state.cid=x.id;await getConversations();}return state.cid;}
$("upload-form").addEventListener("submit",e=>{e.preventDefault();task("Reading resume and searching read-only jobs…",async()=>{await ensureConversation();const f=new FormData();f.append("file",$("resume-file").files[0]);f.append("consent",String($("consent").checked));const r=await api("/api/conversations/"+state.cid+"/resume","POST",f);$("upload-dialog").close();setWorkspace(r.workspace);state.messages=r.messages;renderChat();await getConversations();go("studio");alertMsg("Resume claims analyzed. Inspect the decision studio.");});});
async function demo(){if(state.w?.baseline.profile.skills.length&&!confirm("Replace the current decision profile and snapshot with the fictional walkthrough?"))return;task("Loading synthetic walkthrough…",async()=>{setWorkspace(await api("/api/workspace/demo","POST"));go("studio");alertMsg("Fictional walkthrough loaded; no live job results.");});}
$("demo").addEventListener("click",demo);$("start-demo").addEventListener("click",demo);
$("reset").addEventListener("click",()=>{if(!confirm("Remove the decision workspace profile, job snapshot and concept-check history? Conversations are not deleted."))return;task("Resetting workspace…",async()=>{await api("/api/workspace","DELETE");setWorkspace(await api("/api/workspace"));alertMsg("Decision workspace reset.");});});
$("preferences-form").addEventListener("submit",e=>{e.preventDefault();task("Saving baseline…",async()=>{const p={target:$("target").value.trim(),budget:nullableNumber("budget"),hours:nullableNumber("hours"),experience:nullableNumber("experience"),programming:nullableBool("programming"),saturday:nullableBool("saturday"),placement_support:$("placement-support").checked};setWorkspace(await api("/api/workspace/preferences","POST",p));alertMsg("Baseline saved.");});});
$("simulation-form").addEventListener("submit",e=>{e.preventDefault();task("Replaying constraints…",async()=>{setWorkspace(await api("/api/workspace/simulate","POST",{budget:nullableNumber("sim-budget"),hours:nullableNumber("sim-hours"),saturday:nullableBool("sim-saturday")}));alertMsg("What-if replay complete — baseline unchanged.");});});
$("skills-form").addEventListener("submit",e=>{e.preventDefault();task("Saving declared skills…",async()=>{let entries=$("skills-input").value.split(",").map(x=>x.trim()).filter(Boolean);setWorkspace(await api("/api/workspace/profile","POST",{skills:entries}));alertMsg("Self-reported skill profile saved.");});});
$("search-form").addEventListener("submit",e=>{e.preventDefault();task("Searching live Alumnx Jobs…",async()=>{let query=$("search-query").value.trim()||state.w.baseline.preferences.target;setWorkspace(await api("/api/workspace/search","POST",{kind:"keyword",query}));alertMsg(state.w.search_status);});});
$("resume-search").addEventListener("click",()=>task("Searching with professional skill summary…",async()=>{setWorkspace(await api("/api/workspace/search","POST",{kind:"resume"}));alertMsg(state.w.search_status);}));
async function getConversations(){state.conversations=await api("/api/conversations");renderConversations();}
function renderConversations(){
  set($("conversation-list"),...state.conversations.map(c=>button(c.title,()=>openConversation(c.id),"conversation-item"+(c.id===state.cid?" selected":""))));
  const select=$("chat-history-select");set(select,...state.conversations.map(c=>{let o=el("option","",c.title);o.value=c.id;return o;}));if(state.cid)select.value=state.cid;
}
async function openConversation(id){await task("Loading conversation…",async()=>{state.cid=id;state.messages=(await api("/api/conversations/"+id)).messages;renderConversations();renderChat();go("chat",false);});}
$("chat-history-select").addEventListener("change",e=>openConversation(e.target.value));
async function newConversation(){await task("Starting a new conversation…",async()=>{const r=await api("/api/conversations","POST");state.cid=r.id;state.messages=[];await getConversations();renderChat();go("chat",false);});}
$("new-chat").addEventListener("click",newConversation);$("chat-new").addEventListener("click",newConversation);
$("delete-chat").addEventListener("click",()=>{if(!state.cid||!confirm("Delete this conversation and its feedback?"))return;task("Deleting conversation…",async()=>{await api("/api/conversations/"+state.cid,"DELETE");state.cid=null;state.messages=[];await getConversations();renderChat();alertMsg("Conversation deleted.");});});
function renderBody(t){let node=el("div","message-body");let parts=String(t||"").split("**");for(let i=0;i<parts.length;i++)append(node,i%2?el("b","",parts[i]):document.createTextNode(parts[i]));return node;}
function renderChat(){
  let holder=$("chat-messages");set(holder);
  if(!state.messages.length)append(holder,append(el("div","message"),el("div","message-meta","NEXTMOVE ADVISOR"),el("div","message-body","Hello! I can help you explore official Alumnx programs, find live job opportunities, and compare career paths against your circumstances.")));
  for(const m of state.messages){
    const meta=m.meta||{};const row=el("div","message "+(m.role==="user"?"user":"assistant"));append(row,el("div","message-meta",m.role==="user"?"You":"NextMove · "+(meta.mode||"Assistant")+" · "+when(m.created)),renderBody(m.body));
    if(m.role==="assistant"){
      if(meta.sources?.length){let sources=el("div","sources");for(const s of meta.sources)append(sources,safeLink(s.url,s.id+" · "+s.title+" ↗"));append(row,sources);}
      if(meta.claim_receipts?.length){const details=append(el("details","details"),el("summary","","Evidence receipts"));for(const c of meta.claim_receipts)append(details,append(el("div","receipt"),el("b","",c.source_id+" · "+c.claim),el("p","","“"+c.quote+"”")));append(row,details);}
      if(meta.jobs?.length){
        const details=append(el("details","details"),el("summary","","Returned job links & evidence ("+meta.jobs.length+")"));
        for(const j of meta.jobs)append(details,append(el("div","receipt"),el("b","",j.title+" · "+j.coverage),el("p","",j.status),j.url?safeLink(j.url,"Original listing ↗"):null));
        append(row,details,button("Inspect in Decision Studio ↗",()=>go("studio")));
      }
      if(meta.stages?.length){const details=append(el("details","details"),el("summary","","Execution & usage · "+num(meta.latency_ms)+" ms"));
        for(const s of meta.stages){append(details,append(el("div","receipt"),el("b","",s.stage+" · "+s.status),el("p","",num(s.input_tokens)+" input / "+num(s.output_tokens)+" output · "+(s.cost_usd===null?(s.status==="local"?"local processing":"unpriced") : usd(s.cost_usd))+" · "+num(s.duration_ms)+" ms"),s.error?el("p","",s.error):null));}
        append(row,details);
      }
      const feed=el("div","feedback-row");append(feed,el("span","","How was this response?"));
      for(const [value,label] of [["happy","Happy"],["neutral","Neutral"],["not_happy","Not happy"]]){
        let b=button(label,()=>task("Saving feedback…",async()=>{await api("/api/conversations/"+state.cid+"/messages/"+m.id+"/feedback","POST",{sentiment:value});m.feedback=value;renderChat();alertMsg("Feedback recorded.");}),m.feedback===value?"selected":"");append(feed,b);
      }append(row,feed);
    }
    append(holder,row);
  }
  holder.scrollTop=holder.scrollHeight;
  const stages=state.messages.flatMap(m=>m.meta?.stages||[]);let t={input_tokens:0,output_tokens:0,cost_usd:0,measured_stages:0,unpriced_stages:0,unavailable_stages:0};
  for(const s of stages){t.input_tokens+=s.input_tokens||0;t.output_tokens+=s.output_tokens||0;if(s.status==="measured"){t.measured_stages++;if(s.cost_usd===null)t.unpriced_stages++;else t.cost_usd+=s.cost_usd;}else if(s.status==="unavailable")t.unavailable_stages++;}
  set($("chat-usage"),el("p","","Input: "+num(t.input_tokens)+" tokens"),el("p","","Output: "+num(t.output_tokens)+" tokens"),el("p","tiny","Estimated cost: "+currency(t)));
}
async function sendQuestion(q){
  if(!q.trim())return;
  await task("Running the advisor…",async()=>{
    await ensureConversation();$("question").value="";
    const pending=append(el("div","message"),el("div","message-meta","NextMove"),el("div","message-body","Working on your request…"));
    append($("chat-messages"),append(el("div","message user"),renderBody(q)),pending);$("chat-messages").scrollTop=$("chat-messages").scrollHeight;
    try{const r=await api("/api/conversations/"+state.cid+"/chat","POST",{text:q});state.messages=r.messages;setWorkspace(r.workspace);await getConversations();alertMsg("Response ready.");}
    catch(e){$("question").value=q;throw e;}
    finally{renderChat();}
  });
}
$("chat-form").addEventListener("submit",e=>{e.preventDefault();sendQuestion($("question").value);});
$("question").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();sendQuestion($("question").value);}});
document.querySelectorAll("[data-prompt]").forEach(x=>x.addEventListener("click",()=>{go("chat");$("question").value=x.dataset.prompt;sendQuestion(x.dataset.prompt);}));

function metric(label,value,desc){return append(el("div","metric"),el("small","",label),el("b","",value),el("p","",desc));}
function bar(label,n,max,cls=""){let r=el("div","bar-row"),track=el("div","bar-track "+cls),bar=el("span");bar.style.width=(max?Math.min(100,n/max*100):0)+"%";return append(r,el("span","",label),el("b","",num(n)),append(track,bar));}
function table(headers,rows){let t=el("table"),thead=el("thead"),tr=el("tr");append(tr,...headers.map(x=>el("th","",x)));append(t,append(thead,tr));let tb=el("tbody");for(const row of rows)append(tb,append(el("tr"),...row.map(x=>{let cell=el("td");if(x instanceof Node)append(cell,x);else cell.textContent=x??"—";return cell;})));return append(t,tb);}
async function insights(){const d=await api("/api/analytics");
  const t=d.totals;
  set($("metrics"),metric("Responses",num(d.responses),"All conversations in this workspace"),metric("Model tokens",num(t.input_tokens+t.output_tokens),num(t.input_tokens)+" input · "+num(t.output_tokens)+" output"),metric("Estimated model cost",currency(t),t.unpriced_stages+" unpriced · "+t.unavailable_stages+" unavailable stage(s)"),metric("Median latency",d.median_latency_ms===null?"—":num(d.median_latency_ms)+" ms","Measured chat response latency"));
  let entries=Object.entries(d.categories);set($("categories"),...(entries.length?entries.map(([k,n])=>bar(k,n,d.responses)):[empty("No responses recorded yet.")]));
  let sentiments=["happy","neutral","not_happy"];const human=append(el("div"),el("div","metric-group","Human feedback"));for(const k of sentiments)append(human,bar(k.replace("_"," "),d.human[k]||0,d.responses));
  const ai=append(el("div"),el("div","metric-group","AI inferred (unrated responses only)"));for(const k of sentiments)append(ai,bar(k.replace("_"," "),d.ai[k]||0,d.responses,"ai"));
  set($("sentiment"),human,ai,el("p","tiny","Unrated / unavailable: "+num(d.unrated)));
  $("market-label").textContent=(d.market_mode==="synthetic"?"FICTIONAL WALKTHROUGH · ":"")+(d.market.postings?d.market.postings+" unique postings in the current retrieved snapshot; counts are sample only and not representative of the labor market.":"No retrieved posting snapshot. No market demand inferred.");
  set($("market"),...(d.market.skills.length?d.market.skills.map(x=>bar(x.label,x.postings,d.market.postings)):[empty("Search roles in Decision Studio or load the synthetic walkthrough.")]));
  if(d.roadmap.length)append($("market"),el("div","metric-group","Curriculum review candidates"),...d.roadmap.slice(0,3).map(r=>append(el("div","event"),el("b","",r.label+" · "+r.postings+" observed gap(s)"),el("p","",r.curriculum?"Existing documented coverage: "+r.curriculum+" ["+r.source_id+"]. Review practical depth.":"No explicit topic in the supplied knowledge base. Review before suggesting a new module."))));
  set($("gaps"),...(d.knowledge_gaps.length?d.knowledge_gaps.map(g=>append(el("div","event"),el("b","",g.question),el("small","",when(g.created)))):[empty("No unsupported questions recorded.")]));
  set($("events"),...(d.events.length?[...d.events].reverse().slice(0,8).map(x=>append(el("div","event"),el("b","",x.name),el("p","",x.detail),el("small","",when(x.created)+(x.ms?" · "+num(x.ms)+" ms":"")))):[empty("No decision operations recorded.")]));
  let stages=Object.entries(d.stages).map(([name,s])=>[name,num(s.input_tokens),num(s.output_tokens),currency(s),num(s.measured_stages),num(s.unavailable_stages)]);
  set($("stage-table"),stages.length?table(["Stage","Input","Output","Estimated USD","Measured","Unavailable"],stages):empty("No stage measurements yet."));
  let conv=d.conversations.map(c=>[c.title,num(c.responses),num(c.totals.input_tokens),num(c.totals.output_tokens),currency(c.totals),Object.values(c.human).reduce((a,b)=>a+b,0),Object.values(c.ai).reduce((a,b)=>a+b,0),c.unrated]);
  set($("conv-table"),conv.length?table(["Conversation","Responses","Input","Output","Cost","Human","AI inferred","Unrated"],conv):empty("Start a conversation to see usage."));
}
async function quality(){
  const r=await api("/api/evaluation");
  if(!r.metrics){set($("quality-summary"),empty(r.status||"Run the offline benchmark."));return;}
  const summary=append(el("div","banner"),document.createTextNode("OFFLINE EVALUATION · "+r.generated+" · Synthetic job fixtures; live Gemini/MCP checks are pending. Results are not employment outcomes."));
  const kpis=el("div","quality-kpis");
  for(const m of r.metrics)append(kpis,metric(m.name,m.actual,m.note));
  set($("quality-summary"),summary,kpis);
  const cards=[];
  const baseline=append(el("div","card quality-result"),el("h2","","Retrieval comparison"),el("p","","Same labeled question set. Metric: all expected sources in top 5."));
  append(baseline,table(["Method","Pass / total","Recall check"],r.retrieval.map(x=>[x.method,x.passed+" / "+x.total,x.rate+"%"])));
  cards.push(baseline);
  const cases=append(el("div","card quality-result"),el("h2","","Decision and evidence cases"),el("p","","Deterministic expectations against synthetic profiles and job descriptions."));
  append(cases,table(["Case","Expected","Result"],r.cases.map(x=>[x.name,x.expected,tag(x.passed?"PASS":"FAIL",x.passed?"mint":"warn")])));
  cards.push(cases);
  const live=append(el("div","card quality-result"),el("h2","","Live acceptance gates"),el("p","","Must be executed with your own authorized credentials and a deployed URL before final submission."));
  for(const c of r.live_gates)append(live,append(el("div","event"),el("b","",c),el("p","","Pending · requires live verification")));
  cards.push(live);
  set($("quality-details"),...cards);
}
$("refresh-insights").addEventListener("click",()=>task("Refreshing analytics…",async()=>{await insights();alertMsg("Analytics refreshed.");}));
$("refresh-quality").addEventListener("click",()=>task("Refreshing evaluation report…",async()=>{await quality();alertMsg("Evaluation report refreshed.");}));
function go(page,load=true){if(!names[page])return;state.page=page;for(const key of Object.keys(names))$(key).hidden=key!==page;for(const b of document.querySelectorAll(".nav"))b.classList.toggle("active",b.dataset.page===page);
  set($("breadcrumb"),document.createTextNode("Workspace "),el("span","","/"),el("b","",names[page]));
  if(page==="chat"&&load){if(!state.cid&&state.conversations.length)openConversation(state.conversations[0].id);else renderChat();}
  if(page==="insights"&&load)insights().catch(e=>alertMsg(e.message,true));if(page==="quality"&&load)quality().catch(e=>alertMsg(e.message,true));window.scrollTo({top:0,behavior:"instant"});
}
document.querySelectorAll("[data-page]").forEach(b=>b.addEventListener("click",()=>go(b.dataset.page)));
$("brand").addEventListener("click",e=>{e.preventDefault();go("studio");});
async function init(){try{
  const status=await api("/api/status");
  const [w,checks,skills,convs]=await Promise.all([api("/api/workspace"),api("/api/microchecks"),api("/api/skills"),api("/api/conversations")]);
  state.status=status;state.checks=checks;state.skills=skills;state.conversations=convs;renderConversations();
  $("integration").textContent=status.gemini&&status.mcp?"Credentials configured":"Local + optional live mode";$("integration-detail").textContent="Gemini: "+(status.gemini?"configured":"not configured")+" · MCP: "+(status.mcp?"configured":"not configured");$("integration-dot").classList.toggle("ready",status.gemini&&status.mcp);
  setWorkspace(w);renderChat();
}catch(e){alertMsg(e.message,true);}}
init();
