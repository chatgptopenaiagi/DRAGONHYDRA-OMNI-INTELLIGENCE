"use strict";
const el=id=>document.getElementById(id);
const fmt=n=>n==null?"Unknown":(100*n).toFixed(2)+"%";
const definitions=JSON.parse(SCIENCE_MODULES["assets/strategies.json"]);
const matches=[...DH_DATA.matches,...SUPPLEMENT.matches];
const documents=[...DH_DATA.sources,...SUPPLEMENT.sources,...PUBLISHED.documented.sources];
const archive={matches,tournament:SUPPLEMENT.tournament,sources:documents};
let worker, pending, busy=false, generation=0, last, currentLabel, runtimeScript;
let notebook;
function storage() {
    if (!notebook) notebook=new Promise((resolve,reject)=>{
        const req=indexedDB.open("dragonhydra-scientific-v1",1);
        req.onupgradeneeded=()=>{req.result.createObjectStore("reports",{autoIncrement:true});req.result.createObjectStore("inputs",{keyPath:"canonical"});};
        req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);
    });
    return notebook;
}
async function database(store,mode,task) {
    const db=await storage();
    return new Promise((resolve,reject)=>{
        const tx=db.transaction(store,mode);
        const request=task(tx.objectStore(store));
        tx.oncomplete=()=>resolve(request?.result);
        tx.onabort=tx.onerror=()=>reject(tx.error);
    });
}
async function inputs(){return (await database("inputs","readonly",s=>s.getAll())).map(x=>x.row);}
function canonical(x){
    if(Array.isArray(x))return x.map(canonical);
    if(x && typeof x==="object")return Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])]));
    return x;
}
function option(parent,value,text){const o=new Option(text,value);parent.add(o);}
function text(id,value){el(id).textContent=value;}
function json(data){return JSON.stringify(data,null,2);}
function download(data,name){
    const value=json(data);
    if(window.ScienceExport){window.ScienceExport.save(value);return;}
    const url=URL.createObjectURL(new Blob([value],{type:"application/json"}));
    const a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
}
function render(report,label){
    last=report;currentLabel=label;
    text("provenance",label);
    text("verdict",report.classification||"Frozen chronological model comparison");
    text("method",[report.method,report.uncertainty,...(report.missing||[]),...(report.limitations||[])].filter(Boolean).join(" "));
    const f=report.findings||{},metrics=el("metrics"),chart=el("chart");
    metrics.replaceChildren();chart.replaceChildren();text("caption","");
    function metric(title,value){
        const d=document.createElement("div");d.className="stat";
        const b=document.createElement("b"),s=document.createElement("small");b.textContent=value;s.textContent=title;
        d.append(b,s);metrics.append(d);
    }
    function bar(label,v,description,max=1){
        const b=document.createElement("button");b.className="bar";b.textContent=label;
        b.style.setProperty("--width",Math.max(0,Math.min(100,100*v/max))+"%");b.onclick=()=>text("caption",description);chart.append(b);
    }
    if(f.overall){
        metric("Qualifying fixtures",f.overall.qualifying.n.toLocaleString());metric("Observed Over 1.5",fmt(f.overall.qualifying.frequency));
        metric("League baseline",fmt(f.overall.baseline.frequency));
        for(const [p,r] of Object.entries(f.periods)){bar(p+" · "+fmt(r.qualifying.frequency),r.qualifying.frequency,p+" · "+r.qualifying.successes+" successes in "+r.qualifying.n+" qualifying fixtures. Wilson 95% "+(r.qualifying.wilson95||[]).map(fmt).join(" – "));}
    }else if(report.sample_size!==undefined){metric(report.basis==="synthetic example"?"Historical observations / example size":"Reported sample",report.sample_size.toLocaleString());}
    if(f.goal_distribution){const max=Math.max(...Object.values(f.goal_distribution));for(const [g,n] of Object.entries(f.goal_distribution))bar(g+" goals · "+n,n,n+" fixtures ended with "+g+" goals.",max);}
    if(f.ledgers){for(const ledger of f.ledgers){const v=ledger.curve,max=Math.max(1,...v.map(r=>r.drawdown));for(const r of v.filter((_,i)=>i%Math.max(1,Math.floor(v.length/12))===0))bar(r.record.settled.slice(0,10)+" · drawdown "+r.drawdown.toFixed(2),r.drawdown,"Cumulative "+r.cumulative.toFixed(2)+" virtual units. Exposure "+r.exposure,max);}}
    text("results",json(report.findings||report));
    el("observations").hidden=report.mission!=="S01";
}
function select(){
    const id=el("instrument").value,d=definitions.instruments.find(x=>x.id===id);
    text("title",d.title);text("hypothesis",d.hypothesis);text("formula",d.method);text("required","Required evidence · "+d.required);
    text("availability","Bundled · league scores, partial half-times and tournament events. Cited local records can extend coverage.");
    el("params").value=json(PUBLISHED.defaults[id]||{});
    const host=el("sources");host.replaceChildren();
    for(const s of definitions.sources.filter(x=>d.sources.includes(x.id))){
        const p=document.createElement("p"),a=document.createElement("a");a.href=s.url;a.textContent=s.title+" · "+s.creator;p.append(a);host.append(p);
    }
    const note=document.createElement("p");note.textContent=definitions.source_basis;host.append(note);
    el("history-list").replaceChildren();
    render(PUBLISHED.reports[id],"Published experiment · all competitions · version 1");
}
function request(job,token){
    return new Promise(async(resolve,reject)=>{
        try{
            if(!window.PYTHON_WORKER){
                if(!runtimeScript)runtimeScript=new Promise((ok,bad)=>{const s=document.createElement("script");s.onload=ok;s.onerror=()=>bad(Error("Offline Python runtime could not load"));s.src="python-runtime.js";document.head.append(s);});
                await runtimeScript;
            }
            if(token!==generation)throw Error("Research stopped");
            let init=false;
            if(!worker){
                const url=URL.createObjectURL(new Blob([PYTHON_WORKER,"\n",SCIENCE_CODE],{type:"text/javascript"}));
                worker=new Worker(url);URL.revokeObjectURL(url);init=true;
            }
            pending=reject;
            worker.onerror=e=>{worker?.terminate();worker=null;pending=null;reject(Error(e.message));};
            worker.onmessage=({data})=>{pending=null;data.error?reject(Error(data.error)):resolve(data.result);};
            worker.postMessage(init?{job,archive,modules:SCIENCE_MODULES}:{job});
        }catch(e){reject(e);}
    });
}
function controls(flag){
    busy=flag;
    for(const id of ["execute","backtest","models","all","import","instrument","scope","observations","params","history"])el(id).disabled=flag;
    el("stop").disabled=!flag;
}
async function run(action,file){
    if(busy)return;
    const token=++generation;controls(true);
    try{
        const records=[...PUBLISHED.documented.records,...await inputs()];
        const id=el("instrument").value,league=el("scope").value;
        const params=JSON.parse(el("params").value);
        if(!params||Array.isArray(params)||typeof params!=="object")throw Error("Parameters must be a JSON object");
        if(action==="import"){
            if(file.size>10_000_000)throw Error("Maximum observation file size is 10 MB");
            const rows=JSON.parse(await file.text());
            if(!Array.isArray(rows))throw Error("Expected a JSON array");
            await request({action:"validate",records:records.concat(rows)},token);
            await database("inputs","readwrite",s=>{for(const row of rows)s.put({canonical:JSON.stringify(canonical(row)),row});});
            text("status","Imported and validated "+rows.length+" records.");return;
        }
        const ids=action==="all"?definitions.instruments.map(x=>x.id):[id];
        for(const key of ids){
            text("status","Running "+key+" · "+(ids.indexOf(key)+1)+" of "+ids.length);
            const report=await request({id:key,action,params:key===id?params:{},records,league,details:action==="details"},token);
            if(token!==generation)return;
            if(action==="details"){download(report,key+"-fixture-evidence.json");text("status","Exported fixture evidence.");return;}
            if(action==="models"){render({findings:report,method:"Fixed training period. Multiclass Brier, log loss and calibration by league."},"Model comparison · "+(league||"all leagues"));break;}
            report.created=new Date().toISOString();report.league=league||null;
            await database("reports","readwrite",s=>s.add(report));
            render(report,"Local "+action+" · "+report.created+" · "+(league||"all competitions"));
        }
        text("status","Research complete.");
    }catch(e){if(token===generation)text("status",String(e.message||e));}
    finally{if(token===generation)controls(false);}
}
el("stop").onclick=()=>{generation++;worker?.terminate();worker=null;pending?.(Error("Stopped"));pending=null;controls(false);text("status","Research stopped. Completed reports are saved.");};
for(const id of ["execute","backtest","all","models"])el(id).onclick=()=>run(id);
el("import").onchange=e=>{if(e.target.files[0])run("import",e.target.files[0]);};
el("observations").onclick=()=>run("details");
el("export").onclick=()=>download(last,(last.mission||"models")+"-report.json");
el("history").onclick=async()=>{
    const list=el("history-list");list.replaceChildren();
    try{
        const history=(await database("reports","readonly",s=>s.getAll())).filter(r=>r.mission===el("instrument").value).reverse();
        if(!history.length)list.textContent="No saved local experiments for this instrument.";
        for(const r of history){const b=document.createElement("button");b.textContent=r.created+" · "+r.classification;b.onclick=()=>render(r,"Saved experiment · "+r.created);list.append(b);}
    }catch(e){text("status",String(e));}
};
for(const d of definitions.instruments)option(el("instrument"),d.id,d.id+" · "+d.title);
for(const lg of [...new Set(matches.map(g=>g[1]).concat(archive.tournament.map(g=>g.competition)))].sort())option(el("scope"),lg,lg);
for(const s of documents)option(el("source-list"),s.id,s.title||((s.league||"StatsBomb")+" · "+(s.season||s.url.split("/").slice(-2).join("/"))));
el("source-list").onchange=()=>text("source-detail",json(documents.find(s=>String(s.id)===el("source-list").value)));
el("source-list").onchange();el("instrument").onchange=select;
text("inventory",matches.length.toLocaleString()+" league fixtures · "+archive.tournament.length+" tournament fixtures · "+documents.length+" historical documents");
select();

