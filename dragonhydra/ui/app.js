"use strict";
const get = id => document.getElementById(id);
const token = document.querySelector("meta[name=session]").content;
let displayed;
function show(obj){displayed=obj;get("output").textContent=JSON.stringify(obj,null,2);get("export").disabled=false;}
function message(s){get("message").textContent=s;}
async function send(path,body){
  const r=await fetch("/api/"+path,{method:"POST",headers:{"Content-Type":"application/json","X-DH-Session":token},body:JSON.stringify(body)});
  const result=await r.json(); if(!r.ok)throw Error(result.error);return result;
}
async function refresh(){
  const state=await (await fetch("/api/state")).json();
  const s=state.status;
  get("status").textContent=s.matches.toLocaleString()+" historical results · "+s.leagues+" leagues · "+s.first_date+" to "+s.last_date+" · "+s.saved_reports+" saved reports";
  if(!get("mission").length) for(const [id,title] of Object.entries(state.missions))get("mission").add(new Option(id+" · "+title,id));
  get("saved").replaceChildren(new Option("Choose a report",""));
  for(const r of state.history)get("saved").add(new Option("#"+r.id+" · "+r.mission+" · "+r.created,r.id));
}
function action(id,fn){get(id).onsubmit=async e=>{e.preventDefault();const b=e.currentTarget.querySelector("button");b.disabled=true;message("Working…");try{await fn(e.target);message("Completed.");}catch(err){message(err.message);}finally{b.disabled=false;}};}
action("run",async()=>{const r=await send("run",{mission:get("mission").value,team:get("team").value,league:get("league").value,connected:get("online").checked});show(r);await refresh();get("saved").value=r.report_id;});
get("saved").onchange=async()=>{if(get("saved").value)show(await(await fetch("/api/report/"+get("saved").value)).json());};
get("file").onchange=async e=>{try{const f=e.target.files[0];if(!f)return;if(f.size>5000000)throw Error("Maximum file size is 5 MB");const data=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result.split(",")[1]);r.onerror=reject;r.readAsDataURL(f);});show(await send("import",{name:f.name,data}));await refresh();message("Import completed.");}catch(err){message(err.message);}finally{e.target.value="";}};
action("quote",async form=>{const b=Object.fromEntries(new FormData(form));b.prices=b.prices.split(",").map(v=>v.trim());show(await send("quote",b));});
action("ai",async form=>{if(!get("saved").value)throw Error("Choose a saved report first");const b=Object.fromEntries(new FormData(form));b.id=Number(get("saved").value);try{show(await send("interpret",b));}finally{form.elements.key.value="";}});
get("export").onclick=()=>{const u=URL.createObjectURL(new Blob([JSON.stringify(displayed,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=u;a.download="dragonhydra-research.json";a.click();setTimeout(()=>URL.revokeObjectURL(u),2000);};
get("stop").onclick=async()=>{try{const r=await send("stop",{});document.querySelector("main").textContent=r.status;}catch(e){message(e.message);}};
refresh().catch(e=>message(e.message));
