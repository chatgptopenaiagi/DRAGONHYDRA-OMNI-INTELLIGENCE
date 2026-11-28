"use strict";
const el=id=>document.getElementById(id), pretty=x=>JSON.stringify(x,null,2);
const engines={K01:"Library",K02:"Evolution",K03:"Contradictions",K04:"Memory",K05:"Hypothesis laboratory"};
const states=["UNTESTED HYPOTHESIS","INSUFFICIENT EVIDENCE","UNDER INVESTIGATION","SUPPORTED WITHIN TESTED SCOPE","CONTRADICTED WITHIN TESTED SCOPE","INCONCLUSIVE","REPLICATION REQUIRED","SUPERSEDED"];
const mutations=new Set(["save_entry","plan","run","correct","restore","import_dataset","contradict"]);
let store,worker,revision=0,pending,currentEntry,currentReport,approved,lastClaims,ready=false;
const say=s=>el("status").textContent=s;
function options(name,items,keep=false){const box=el(name);if(keep)box.length=1;else box.length=0;for(const [k,v] of items)box.add(new Option(v,k));}
function show(x,receipt){el("result").textContent=pretty(x);currentReport=receipt||null;el("export").disabled=!currentReport;el("decision").textContent=x.classification||x.report?.classification||"";}
function halt(){if(worker)worker.terminate();worker=null;if(pending){const p=pending;pending=null;p.reject(Error("Research stopped"));}}
async function storage(){if(!store)store=await new Promise((ok,no)=>{const r=indexedDB.open("dragonhydra-knowledge-evolution",1);r.onupgradeneeded=()=>r.result.createObjectStore("notebook");r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error);});return store;}
async function snapshot(bytes){
    const db=await storage();
    return new Promise((ok,no)=>{const tx=db.transaction("notebook",bytes?"readwrite":"readonly"),s=tx.objectStore("notebook"),r=s.get("current");let value,conflict=false;
        r.onsuccess=()=>{value=r.result;if(bytes){if((value?.revision||0)!==revision){conflict=true;tx.abort();return;}value={revision:revision+1,bytes};s.put(value,"current");}};
        tx.oncomplete=()=>ok(value);tx.onerror=tx.onabort=()=>no(Error(conflict?"Another tab saved changes. Reopen this engine to read the latest notebook.":String(tx.error||"Storage unavailable")));
    });
}
async function request(action,body={}){
    if(pending)throw Error("One research operation is already running");
    let init={};
    if(!worker){
        const prior=await snapshot();revision=prior?.revision||0;
        const url=URL.createObjectURL(new Blob([window.PYTHON_WORKER,"\n",KNOWLEDGE.worker],{type:"text/javascript"}));
        worker=new Worker(url);URL.revokeObjectURL(url);
        init={db:prior?.bytes||Uint8Array.from(atob(KNOWLEDGE.seed),c=>c.charCodeAt(0)),games:[...DH_DATA.matches,...SUPPLEMENT.matches],modules:{...SCIENCE_MODULES,...KNOWLEDGE.modules},wheel:KNOWLEDGE.wheel,wheelName:KNOWLEDGE.wheelName};
    }
    const w=worker;
    return new Promise((resolve,reject)=>{
        pending={reject};
        w.onerror=e=>{halt();reject(Error(e.message));};
        w.onmessage=async ({data})=>{try{
            if(data.error)throw Error(data.error);
            if(data.bytes){const saved=await snapshot(data.bytes);revision=saved.revision;}
            pending=null;resolve(data.result);
        }catch(e){pending=null;halt();reject(e);}};
        w.postMessage({...init,action,request:body,mutate:mutations.has(action)});
    });
}
function activate(k){for(const section of document.querySelectorAll("[data-engine]"))section.hidden=section.dataset.engine!==k;for(const b of el("engines").children)b.setAttribute("aria-current",b.dataset.key===k?"page":"false");}
let active=false;
function bind(id,fn,event="click"){el(id).addEventListener(event,async e=>{e.preventDefault();if(active||!ready)return;active=true;try{say("Working…");await fn();say("Notebook ready");}catch(err){say(String(err.message||err));}finally{active=false;}});}
function item(parent,tag,text){const x=document.createElement(tag);x.textContent=text;parent.appendChild(x);return x;}
async function metrics(){const r=await request("dashboard"),box=el("metrics");box.replaceChildren();for(const [k,v] of Object.entries({Hypotheses:r.hypotheses,Experiments:r.completed,Negative:r.negative,Supported:r.statuses["SUPPORTED WITHIN TESTED SCOPE"]||0,Inconclusive:r.statuses.INCONCLUSIVE||0,"Open conflicts":r.unresolved,Datasets:r.dataset_versions,Replications:r.replications,Domains:r.domains,Instruments:r.instruments})){const d=item(box,"div","");item(d,"strong",v);item(d,"span",k);}el("lastRun").textContent="Last investigation · "+(r.last?.title||"none");}
async function inspect(){
    const id=el("entries").value, detail=el("detail");detail.replaceChildren();if(!id){currentEntry=null;el("entryEdit").value="";return;}
    const r=await request("inspect",{entry:id});currentEntry=r.entry;item(detail,"h3",r.entry.title);
    for(const [label,value] of [["Hypothesis",r.entry.hypothesis],["Source",r.entry.source],["Mathematical method",r.entry.formula],["Scientific status",r.entry.status],["Research history",r.experiments.length+" receipts · "+r.versions.length+" versions"]])item(detail,"p",label+" · "+value);
    el("entryEdit").value=pretty(r.entry);show(r,{entry:id});
}
async function library(){const rows=await request("search",{query:el("query").value,domain:el("domain").value,status:el("state").value,source:el("source").value});options("entries",rows.map(r=>[r.id,r.title]));await inspect();}
async function history(){const opts=(await request("runs",{state:el("runState").value,classification:el("runClass").value})).map(r=>[r.id,r.entry+" · "+r.classification+" · "+r.created]);options("runs",opts);options("otherRun",opts);if(opts.length>1)el("otherRun").selectedIndex=1;}
async function conflicts(){lastClaims=await request("contradictions");options("conflicts",lastClaims.map((r,i)=>[i,r.classification+" · "+r.left.text]));claims();}
function claims(){const r=lastClaims[el("conflicts").value];if(!r)return;el("comparison").textContent=pretty(r);el("leftClaim").value=pretty(r.left);el("rightClaim").value=pretty(r.right);}
function form(){const v={question:el("question").value,domain:el("planDomain").value,parameters:JSON.parse(el("params").value)};if(el("method").value)v.method=el("method").value;return v;}
function download(body,name){const ext=name.split(".").pop(),mime={json:"application/json",md:"text/markdown",html:"text/html"}[ext];if(window.ScienceExport?.saveAs){ScienceExport.saveAs(body,ext);return;}const u=URL.createObjectURL(new Blob([body],{type:mime})),a=document.createElement("a");a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}
async function execute(plan,replicate){const p=await request("plan",plan);const r=await request("run",{plan_id:p.plan_id,replicate});show(r,{id:r.report.id});await metrics();await history();return r.report;}
for(const [k,name] of Object.entries(engines)){const b=item(el("engines"),"button",k+" · "+name);b.dataset.key=k;b.onclick=()=>activate(k);}activate("K01");
bind("filters",library,"submit");bind("entries",inspect,"change");bind("history",history,"submit");
for(const [button,replace] of [["revise",true],["newEntry",false]])bind(button,async()=>{const entry=JSON.parse(el("entryEdit").value);if(!replace)delete entry.id;const r=await request("save_entry",{entry,expected_version:replace?currentEntry.version:0});await metrics();await library();el("entries").value=r.id;if(el("entries").value)await inspect();});
bind("evolve",async()=>{const r=await execute({entry:"over-15-foundation",question:"Seasonal evolution of the S01 Over 1.5 strategy",parameters:{filters:JSON.parse(el("evoParams").value)}},false);const chart=el("chart");chart.replaceChildren();item(chart,"h3","Observed frequency by season");for(const row of r.result.groups.filter(x=>x.group==="season")){const n=row.qualifying.n;if(!n)continue;const line=item(chart,"label",row.key);const bar=item(line,"meter","");bar.min=0;bar.max=1;bar.value=row.qualifying.frequency;item(line,"span",(100*bar.value).toFixed(1)+"%");line.title=n+" qualifiers";}});
bind("conflicts",claims,"change");bind("investigate",async()=>{const r=await request("contradict",{left:JSON.parse(el("leftClaim").value),right:JSON.parse(el("rightClaim").value)});show(r);await conflicts();await metrics();});
bind("receipt",async()=>{const id=el("runs").value;show(await request("receipt",{id}),{id});});
bind("compare",async()=>show(await request("compare",{left:el("runs").value,right:el("otherRun").value})));
bind("correct",async()=>show(await request("correct",{prior:el("runs").value,reason:el("correction").value})));
bind("backup",async()=>download(pretty(await request("backup")),"scientific-memory.json"));
async function inputJson(id){const f=el(id).files[0];if(!f||f.size>24e6)throw Error("Select a JSON file under 24 MB");return JSON.parse(await f.text());}
bind("restore",async()=>{const r=await request("restore",{archive:await inputJson("restore")});await refresh();show(r);},"change");
bind("importData",async()=>{const r=await request("import_dataset",{dataset:await inputJson("importData")});show(r);await metrics();},"change");
bind("datasets",async()=>show(await request("datasets")));bind("tools",async()=>show(await request("tools")));
bind("propose",async()=>{approved=form();const r=await request("propose",approved);el("plan").textContent=pretty(r);el("execute").disabled=false;});
for(const id of ["question","planDomain","method","params"])el(id).addEventListener("input",()=>{approved=null;el("execute").disabled=true;});
bind("execute",async()=>{if(approved)await execute(approved,el("replicate").checked);});
bind("export",async()=>{const fmt=el("format").value,r=await request("export",{...currentReport,format:fmt});download(r.text,"scientific-report."+fmt);});
el("stop").onclick=()=>{if(pending)halt();say("Research stopped");};
async function refresh(){await metrics();const rows=await request("search",{limit:500});options("source",[...new Set(rows.map(r=>r.source))].map(x=>[x,x]),true);await library();await history();await conflicts();}
(async()=>{try{const domains=Object.keys(await request("domains")).map(k=>[k,k]);for(const id of ["domain","planDomain"])options(id,domains,true);for(const id of ["state","runClass"])options(id,states.map(k=>[k,k]),true);await refresh();ready=true;say("Notebook ready");}catch(e){say(String(e.message||e));}})();
