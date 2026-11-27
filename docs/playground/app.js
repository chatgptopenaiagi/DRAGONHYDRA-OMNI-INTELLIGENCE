(() => {
  "use strict";
  const R=window.DHResearch, archive=window.DH_DATA, registry=window.DH_MISSIONS;
  const $=id=>document.getElementById(id), all=s=>Array.from(document.querySelectorAll(s));
  const text=(tag,value,cls)=>{const n=document.createElement(tag);if(value!==undefined)n.textContent=value;if(cls)n.className=cls;return n;};
  const fmt=n=>n.toLocaleString("en-US");
  const showNotice=m=>{const n=$("notice");n.hidden=!m;n.textContent=m;};
  if(!archive || !Array.isArray(archive.matches) || !Array.isArray(archive.sources) || !R || !registry){
    showNotice("The research files could not be loaded. Extract the whole offline edition and open index.html beside its JavaScript files.");return;
  }
  const storageKey="dragonhydra.community.notebook.v1";
  let memory={imports:[],sources:[],history:[]},storageAvailable=true;
  try{const raw=localStorage.getItem(storageKey);if(raw){const obj=JSON.parse(raw);if(!["imports","sources","history"].every(k=>Array.isArray(obj[k])))throw Error("Unrecognized notebook format.");memory=obj;}}
  catch(e){storageAvailable=false;showNotice("Browser storage is unavailable or unreadable. Reports remain available for export in this session.");}
  function persist(next){
    if(storageAvailable){try{localStorage.setItem(storageKey,JSON.stringify(next));}catch{throw Error("Browser storage is full or unavailable. Export your current report, or use a smaller import.");}}
    memory=next;
  }
  let rows=[],scoped=[],sources=[],teamNames=[],page="overview",pageNumber=0,currentReport=null,chartType="goals",live=null,quotes=null;
  const pages={
    overview:["Research desk","Explore the historical football archive and its source records."],
    results:["Results explorer","Search full-time scores, inspect evidence and compare team records."],
    missions:["Intelligence missions","Run repeatable research against the selected competition and season."],
    tools:["Mathematical instruments","Convert odds, estimate event frequencies and analyze three-way markets."],
    notebook:["Research notebook","Import personal results, inspect source evidence and reopen reports."]
  };
  const selectOptions=(select,values,empty,prefer)=>{
    const previous=prefer===undefined?select.value:prefer;
    const opts=values.map(x=>typeof x==="string"?[x,x]:x);
    if(empty)opts.unshift(["",empty]);
    select.replaceChildren(...opts.map(([k,v])=>new Option(v,k)));
    if(opts.some(([k])=>String(k)===previous))select.value=previous;
  };
  function openPage(name,scroll=true){
    if(!(name in pages))name="overview";page=name;
    for(const section of all(".page"))section.hidden=section.id!==name;
    for(const b of all(".primary button")){if(b.dataset.page===name)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current");}
    $("page-title").textContent=pages[name][0];$("subtitle").textContent=pages[name][1];
    document.title=pages[name][0]+" · DRAGONHYDRA OMNI";
    document.querySelector(".filters").hidden=name==="tools";
    if(name==="notebook"){renderSource();renderHistory();}if(name==="results")renderResults();
    if(scroll)window.scrollTo(0,0);
  }
  function navigate(name){if(location.hash!==("#"+name))location.hash=name;openPage(name);}
  all("[data-page],[data-open]").forEach(b=>b.addEventListener("click",()=>navigate(b.dataset.page||b.dataset.open)));
  window.addEventListener("hashchange",()=>openPage(location.hash.slice(1)));
  function refreshRows(){rows=[...archive.matches,...memory.imports].sort(R.order);sources=[...archive.sources,...memory.sources];
    selectOptions($("league"),[...new Set(rows.map(r=>r[1]))].sort(),"All competitions");refreshSeasons();}
  function refreshSeasons(){
    const filtered=rows.filter(r=>!$("league").value || r[1]===$("league").value);
    selectOptions($("season"),[...new Set(filtered.map(r=>r[2]))].sort().reverse(),"All seasons");refreshScope();}
  function refreshScope(){
    scoped=R.scope(rows,$("league").value,$("season").value);teamNames=R.teams(scoped);pageNumber=0;
    selectOptions($("team-a"),teamNames);selectOptions($("team-b"),teamNames);
    if(teamNames.length>1 && $("team-b").value===$("team-a").value)$("team-b").value=teamNames.find(t=>t!==$("team-a").value);
    const ids=new Set(scoped.map(r=>r[7]));selectOptions($("source"),sources.filter(x=>ids.has(x.id)).map(x=>[String(x.id),x.filename||x.league+" · "+x.season]));
    renderOverview();renderResults();renderTeams();renderSource();updateMission();
  }
  $("league").onchange=refreshSeasons;$("season").onchange=refreshScope;
  function metric(label,value,note){const n=text("div",undefined,"metric");n.append(text("small",label),text("strong",value),text("span",note));return n;}
  function renderOverview(){
    const s=R.summary(scoped), count=s.count,leagues=new Set(scoped.map(r=>r[1])).size;
    $("metrics").replaceChildren(metric("Historical matches",fmt(count),"Completed fixtures"),metric("Teams",fmt(teamNames.length),leagues+" competitions"),
      metric("Goals per match",count?(s.goals/count).toFixed(2):"—",fmt(s.goals)+" total goals"),metric("Home wins",R.percent(s.outcomes[0],count),fmt(s.outcomes[0])+" full-time results"));
    const list=$("latest");list.replaceChildren();
    for(const r of scoped.slice(-4).reverse()){
      const entry=text("div",undefined,"latest-row"),left=text("div");left.append(text("small",r[0]+" · "+r[1]),text("b",r[3]+" v "+r[4]));entry.append(left,text("span",r[5]+"–"+r[6],"score"));list.append(entry);
    }
    if(!count)list.append(text("p","No matches in this selection."));
    renderChart(s);
  }
  function renderChart(s=R.summary(scoped)){
    $("chart-goals").setAttribute("aria-pressed",String(chartType==="goals"));$("chart-outcomes").setAttribute("aria-pressed",String(chartType==="outcomes"));
    const isGoals=chartType==="goals",labels=isGoals?["0","1","2","3","4","5+"]:["Home win","Draw","Away win"], values=isGoals?s.totals:s.outcomes;
    $("chart-caption").textContent=(isGoals?"Total goals in each match":"Full-time results by outcome")+" · "+fmt(s.count)+" matches";
    const chart=$("chart");chart.replaceChildren();chart.nextElementSibling?.classList.contains("chart-labels")&&chart.nextElementSibling.remove();
    const captions=text("div",undefined,"chart-labels");captions.setAttribute("aria-hidden","true");const max=Math.max(1,...values);
    const activate=i=>{Array.from(chart.children).forEach((b,j)=>b.setAttribute("aria-pressed",String(i===j)));
      $("chart-detail").textContent=(isGoals?labels[i]+" total goal"+(labels[i]==="1"?"":"s"):labels[i])+" · "+fmt(values[i])+" matches ("+R.percent(values[i],s.count)+")";};
    labels.forEach((label,i)=>{
      const b=text("button",undefined,"bar"), bar=text("i");bar.style.height=(values[i]/max*81)+"%";b.append(text("span",R.percent(values[i],s.count)),bar);
      b.setAttribute("aria-label",label+(isGoals?" goals":"")+", "+fmt(values[i])+" matches");b.addEventListener("click",()=>activate(i));chart.append(b);captions.append(text("span",label));});
    chart.after(captions);activate(values.indexOf(Math.max(...values)));
  }
  $("chart-goals").onclick=()=>{chartType="goals";renderChart();};$("chart-outcomes").onclick=()=>{chartType="outcomes";renderChart();};
  function inspectSource(id){navigate("notebook");$("source").value=String(id);renderSource();$("source").focus();}
  function renderResults(){
    const query=$("search").value.trim().toLocaleLowerCase();
    const result=scoped.filter(r=>!query||r[3].toLocaleLowerCase().includes(query)||r[4].toLocaleLowerCase().includes(query)).slice().reverse();
    const pages=Math.max(1,Math.ceil(result.length/15));pageNumber=Math.min(pageNumber,pages-1);
    $("result-count").textContent=fmt(result.length)+" matching fixtures · most recent first";
    const body=$("result-rows");body.replaceChildren();
    for(const r of result.slice(pageNumber*15,(pageNumber+1)*15)){const tr=text("tr");
      [r[0],r[1],r[3],r[5]+"–"+r[6],r[4]].forEach(v=>tr.append(text("td",v)));
      const cell=text("td"),button=text("button","Source");button.onclick=()=>inspectSource(r[7]);cell.append(button);tr.append(cell);body.append(tr);}
    $("pagenum").textContent="Page "+(pageNumber+1)+" of "+pages;$("prev").disabled=pageNumber===0;$("next").disabled=pageNumber>=pages-1;
  }
  $("search").oninput=()=>{pageNumber=0;renderResults();};$("prev").onclick=()=>{pageNumber--;renderResults();};$("next").onclick=()=>{pageNumber++;renderResults();};
  function renderTeams(){
    const table=text("table"),head=text("thead"),tr=text("tr"),a=R.stats(scoped,$("team-a").value),b=R.stats(scoped,$("team-b").value);
    ["Measure",a.team||"First team",b.team||"Second team"].forEach(v=>tr.append(text("th",v)));head.append(tr);table.append(head);
    const body=text("tbody");
    for(const [title,key] of [["Matches","n"],["Wins","w"],["Draws","d"],["Losses","l"],["Goals scored","gf"],["Goals conceded","ga"],["Points per match","ppg"],["Last five · oldest first","form"]]){
      const r=text("tr");[title,a[key]??"—",b[key]??"—"].forEach(v=>r.append(text("td",v)));body.append(r);}
    table.append(body);$("team-stats").replaceChildren(table);updateMission();
  }
  $("team-a").onchange=renderTeams;$("team-b").onchange=renderTeams;
  const links=(value,label)=>{try{const u=new URL(value);if(u.protocol!=="https:")return text("span",value);const a=text("a",label||value);a.href=u.href;a.target="_blank";a.rel="noopener noreferrer";return a;}catch{return text("span",value||"Local file");}};
  function facts(items){
    const dl=text("dl");for(const [k,v] of items){dl.append(text("dt",k));const dd=text("dd");if(v instanceof Node)dd.append(v);else dd.textContent=v;dl.append(dd);}return dl;
  }
  function renderSource(){
    const s=sources.find(x=>String(x.id)===$("source").value);$("source-detail").replaceChildren();
    if(!s){$("source-detail").textContent="No source documents in this selection.";return;}
    const items=[["Document",s.filename||s.league+" · "+s.season],["Collected (UTC)",s.collected_at],["SHA-256",s.sha256||"Unavailable"]];
    if(s.url)items.push(["Original",links(s.url,"Open source document ↗")]);
    if(s.played!==undefined)items.push(["Played / source rows",s.played+" / "+s.raw_rows]);$("source-detail").append(facts(items));
  }
  $("source").onchange=renderSource;
  function updateMission(){
    const m=registry.find(x=>x.id===$("mission").value)||registry[0];
    $("mission-id").textContent=m.id+" · "+m.category;$("mission-title").textContent=m.title;$("mission-desc").textContent=m.instruction;
    const scope=fmt(scoped.length)+" historical matches in scope.";
    $("mission-inputs").textContent=scope+(["Q04","Q12"].includes(m.id)?" Selected teams: "+$("team-a").value+" and "+$("team-b").value+". Change them in Results explorer.":["Q03","Q06","Q07"].includes(m.id)?" Apply price sets in Instruments before running.":" Information gaps are recorded with each report.");
  }
  selectOptions($("mission"),registry.map(m=>[m.id,m.id+" · "+m.title]));$("mission").onchange=updateMission;
  function renderReport(r){
    currentReport=r;const out=$("report");out.replaceChildren();
    out.append(text("h3",r.mission+" · "+r.title),text("p",r.generated_at+" · "+r.scope.league+" · "+r.scope.season,"muted"));
    if(r.findings.length)out.append(facts(r.findings.map(v=>[v.name,v.value])));
    if(r.gaps.length){out.append(text("h3","Information gaps"));const ul=text("ul");for(const gap of r.gaps)ul.append(text("li",gap));out.append(ul);}
    if(r.evidence.length){const det=text("details");det.append(text("summary","Historical evidence sample ("+r.evidence.length+")"));r.evidence.forEach(v=>det.append(text("p",v,"muted")));out.append(det);}
    const det=text("details");det.append(text("summary","Source documents ("+r.source_documents.length+")"));
    for(const s of r.source_documents){const line=text("p");line.append(links(s.url,s.filename||s.league+" · "+s.season),text("small"," · "+s.matches+" matches · "+s.collected_at));det.append(line);}
    if(r.connected_evidence){const l=text("p");l.append(links(r.connected_evidence.url,"Connected matchday"),text("span"," · "+r.connected_evidence.collected_at));det.append(l);}
    out.append(det);$("report-actions").hidden=false;$("save-report").textContent=r.bookmarked?"Remove bookmark":"Bookmark";
  }
  $("run").onclick=()=>{
    try{
      const id=$("mission").value,m=registry.find(x=>x.id===id),createdAt=new Date().toISOString();
      const r=R.mission(id,{rows:scoped,sources,team:$("team-a").value,otherTeam:$("team-b").value,live,quotes,createdAt,scope:{league:$("league").value||"All competitions",season:$("season").value||"All seasons"}});
      r.title=m.title;r.bookmarked=false;renderReport(r);persist({...memory,history:[r,...memory.history].slice(0,40)});
    }catch(e){showNotice("Research notebook: "+e.message);}
  };
  $("save-report").onclick=()=>{
    if(!currentReport)return;try{const r={...currentReport,bookmarked:!currentReport.bookmarked};const history=memory.history.filter(x=>!(x.generated_at===r.generated_at&&x.mission===r.mission));
      persist({...memory,history:[r,...history].slice(0,40)});renderReport(r);renderHistory();}catch(e){showNotice(e.message);}
  };
  function download(name,content,type){const url=URL.createObjectURL(new Blob([content],{type})),a=text("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);}
  $("export-report").onclick=()=>download(currentReport.mission+"-report.json",JSON.stringify(currentReport,null,2),"application/json");
  $("export-text").onclick=()=>{const r=currentReport;const lines=[r.mission+" · "+r.title,r.generated_at,r.scope.league+" · "+r.scope.season,r.matches+" historical matches","",
    ...r.findings.map(x=>x.name+": "+x.value),"","Information gaps",...r.gaps,"","Historical evidence",...r.evidence,"","Sources",...r.source_documents.map(x=>[x.url||x.filename,x.collected_at,x.sha256||"no hash"].join(" · "))];
    if(r.market_inputs)lines.push("Market inputs",JSON.stringify(r.market_inputs));if(r.connected_evidence)lines.push("Connected evidence",JSON.stringify(r.connected_evidence));download(r.mission+"-report.txt",lines.join("\n"),"text/plain;charset=utf-8");};
  function renderHistory(){const out=$("history");out.replaceChildren();const list=memory.history.filter(r=>!$("only-bookmarks").checked||r.bookmarked);
    if(!list.length)out.append(text("p","No saved reports in this view.","muted"));for(const r of list){const item=text("div",undefined,"history-item"),left=text("div");
      left.append(text("strong",(r.bookmarked?"★ ":"")+r.mission+" · "+r.title),text("small",r.generated_at+" · "+r.scope.league+" · "+r.scope.season));const b=text("button","Open report");b.onclick=()=>{navigate("missions");$("mission").value=r.mission;updateMission();renderReport(r);};item.append(left,b);out.append(item);}}
  $("only-bookmarks").onchange=renderHistory;
  $("converter").onsubmit=e=>{e.preventDefault();try{const d=R.decimalOdds($("odds-value").value,$("odds-format").value);
    const american=d>=2?"+"+Math.round(100*(d-1)):String(Math.round(-100/(d-1)));
    $("converted").replaceChildren(facts([["Decimal",+d.toFixed(5)],["Fractional (approx.)",R.fractional(d)],["American (rounded)",american],["Implied probability",(100/d).toFixed(2)+"%"]]));}catch(err){$("converted").textContent=err.message;}};
  $("probability-form").onsubmit=e=>{e.preventDefault();const k=Number($("successes").value),n=Number($("trials").value);
    $("probability-out").textContent=Number.isSafeInteger(k)&&Number.isSafeInteger(n)&&n>0&&k>=0&&k<=n?"Observed frequency: "+k+" / "+n+" = "+(100*k/n).toFixed(2)+"%. Complement: "+(100*(n-k)/n).toFixed(2)+"%.":"Enter integer counts with occurrences between zero and observations.";};
  $("market-form").onsubmit=e=>{e.preventDefault();try{
    const v=all(".odds-a").map(n=>n.value),w=all(".odds-b").map(n=>n.value),a=R.market(v),b=w.some(s=>s.trim())?R.market(w):null;
    quotes={a:a.odds,b:b?.odds||null,entered_at:new Date().toISOString(),origin:"User-entered scenario"};
    const lines=[["Input A overround",a.margin.toFixed(2)+"%"],["Normalized home / draw / away",a.normalized.map(x=>(100*x).toFixed(2)+"%").join(" / ")]];
    if(b)lines.push(["Input B overround",b.margin.toFixed(2)+"%"]);$("market-out").replaceChildren(facts(lines),text("small","Inputs available to Q03, Q06 and Q07 for this session."));}catch(err){quotes=null;$("market-out").textContent=err.message;}};
  $("import").onclick=async()=>{
    const status=$("import-status"),file=$("import-file").files[0];if(!file){status.textContent="Select a CSV or JSON file first.";return;}
    try{if(file.size>2097152 || !/\.(csv|json)$/i.test(file.name))throw Error("Choose a CSV or JSON file no larger than 2 MiB.");
      const data=await file.arrayBuffer(),raw=new TextDecoder("utf-8",{fatal:true}).decode(data),records=R.parseImport(raw,file.name.split(".").pop().toLowerCase());
      const hash=window.crypto?.subtle?Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",data)),n=>n.toString(16).padStart(2,"0")).join(""):null;
      const id="local-"+(hash||Date.now()),m=R.merge(rows,records,id);
      if(m.added.length){const src={id,filename:file.name,collected_at:new Date().toISOString(),sha256:hash,raw_rows:records.length,played:m.added.length};
        const docs=memory.sources.some(s=>s.id===id)?memory.sources:[...memory.sources,src];persist({...memory,imports:[...memory.imports,...m.added],sources:docs});refreshRows();}
      status.textContent=fmt(m.added.length)+" imported · "+fmt(m.duplicates)+" duplicate fixtures skipped"+(storageAvailable?".":" · this session only.");
    }catch(err){status.textContent="Import failed. "+err.message;}
  };
  const feedUrl="https://api.openligadb.de/getmatchdata/bl1";
  $("collect").onclick=async()=>{
    const button=$("collect"),status=$("feed-status"),controller=new AbortController(),timer=setTimeout(()=>controller.abort(),9000);
    button.disabled=true;status.textContent="Collecting Bundesliga matchday…";$("feed").replaceChildren();live=null;$("mode").textContent="Offline research";
    try{const res=await fetch(feedUrl,{signal:controller.signal,credentials:"omit",cache:"no-store",redirect:"error"});if(!res.ok)throw Error("Provider HTTP "+res.status+".");
      const reader=res.body.getReader(),chunks=[];let bytes=0;for(;;){const {done,value}=await reader.read();if(done)break;bytes+=value.length;if(bytes>1048576){controller.abort();throw Error("Provider payload exceeds 1 MiB.");}chunks.push(value);}
      const json=JSON.parse(await new Blob(chunks).text());if(!Array.isArray(json)||!json.length)throw Error("No matchday array returned.");
      const fixtures=json.slice(0,50).filter(x=>typeof x?.team1?.teamName==="string" && typeof x?.team2?.teamName==="string" && typeof x?.matchDateTimeUTC==="string").map(x=>({home:x.team1.teamName.slice(0,128),away:x.team2.teamName.slice(0,128),kickoff:x.matchDateTimeUTC.slice(0,40),finished:x.matchIsFinished===true}));
      if(!fixtures.length)throw Error("No usable fixtures returned.");
      live={url:feedUrl,collected_at:new Date().toISOString(),matches:fixtures};status.textContent=fixtures.length+" observations · collected "+live.collected_at+" · provider may be delayed.";
      for(const match of fixtures){$("feed").append(text("div",match.kickoff+" · "+match.home+" v "+match.away+" · "+(match.finished?"provider marked finished":"scheduled / unfinished"),"feed-row"));}
      $("mode").textContent="Matchday collected";
    }catch(err){status.textContent="Matchday unavailable. "+(err.name==="AbortError"?"The request timed out.":err.message)+" Historical tools remain available.";}
    finally{clearTimeout(timer);button.disabled=false;}
  };
  refreshRows();openPage(location.hash.slice(1)||"overview",false);
})();
