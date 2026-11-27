/* Community Edition browser research engine. Full-time scores only. */
(function (root) {
  "use strict";
  const [DATE, LEAGUE, SEASON, HOME, AWAY, HG, AG, SOURCE] = [0,1,2,3,4,5,6,7];
  const fields = ["date","league","season","home","away","hg","ag"];
  const result = r => r[HG] === r[AG] ? 1 : r[HG] > r[AG] ? 0 : 2;
  const number = n => Number(n.toFixed(3));
  const percent = (n,d) => d ? (100*n/d).toFixed(1)+"%" : "—";
  const mean = values => values.length ? values.reduce((s,x)=>s+x,0)/values.length : null;
  const rowLabel = r => r[DATE]+" · "+r[HOME]+" "+r[HG]+"–"+r[AG]+" "+r[AWAY];
  const key = r => JSON.stringify([r[DATE], r[LEAGUE], r[HOME], r[AWAY]]);
  const order = (a,b) => a[DATE].localeCompare(b[DATE]) || a[LEAGUE].localeCompare(b[LEAGUE]) || a[HOME].localeCompare(b[HOME]) || a[AWAY].localeCompare(b[AWAY]);
  function scope(rows, league, season) {
    return rows.filter(r=>(!league || r[LEAGUE]===league) && (!season || r[SEASON]===season));
  }
  function summary(rows) {
    const outcomes=[0,0,0], totals=[0,0,0,0,0,0];
    let goals=0, both=0, over=0;
    for (const r of rows) {
      const g=r[HG]+r[AG]; goals+=g; both+=Number(r[HG]>0 && r[AG]>0); over+=Number(g>2);
      totals[Math.min(g,5)]++; outcomes[result(r)]++;
    }
    return {count:rows.length, goals, both, over, outcomes, totals};
  }
  function teams(rows) {
    return Array.from(new Set(rows.flatMap(r=>[r[HOME],r[AWAY]]))).sort();
  }
  function stats(rows, team) {
    const matches=rows.filter(r=>r[HOME]===team || r[AWAY]===team).sort(order);
    let w=0,d=0,l=0,gf=0,ga=0;
    const form=[];
    for(const r of matches) {
      const home=r[HOME]===team, own=home?r[HG]:r[AG], other=home?r[AG]:r[HG];
      gf+=own; ga+=other;
      if(own>other){w++;form.push("W");}else if(own===other){d++;form.push("D");}else{l++;form.push("L");}
    }
    return {team,n:matches.length,w,d,l,gf,ga,form:form.slice(-5).join(" "),last:matches.slice(-5),ppg:matches.length?number((3*w+d)/matches.length):null};
  }
  function decimalOdds(input, format="decimal") {
    const raw=String(input).trim(); if(!raw)throw Error("Enter odds to convert.");
    let d;
    if(format==="fractional"){
      const m=raw.match(/^(\d+(?:\.\d+)?)\s*\/\s*(\d+(?:\.\d+)?)$/);
      if(!m || +m[2]<=0 || +m[1]<=0)throw Error("Enter positive fractional odds such as 3/2.");
      d=1+(+m[1]/+m[2]);
    }else if(format==="american"){
      const a=Number(raw);
      if(!Number.isFinite(a)||Math.abs(a)<100)throw Error("American odds must be at least +100 or at most −100.");
      d=a>0?1+a/100:1-100/a;
    }else if(format==="probability"){
      const p=Number(raw); if(!Number.isFinite(p)||p<=0||p>=100)throw Error("Probability must be between 0 and 100 percent, exclusive.");
      d=100/p;
    }else{d=Number(raw);}
    if(!Number.isFinite(d)||d<=1||d>1000000)throw Error("Decimal odds must exceed 1 and be at most 1,000,000.");
    return d;
  }
  function fractional(d) {
    let best={a:1,b:1,error:Infinity};
    for(let b=1;b<=100;b++){const a=Math.round((d-1)*b), err=Math.abs(d-1-a/b);if(a>0 && err<best.error)best={a,b,error:err};}
    return best.error===Infinity?"< 1/100":best.a+"/"+best.b;
  }
  function market(values) {
    if(values.length!==3)throw Error("Enter all three decimal odds: home, draw and away.");
    const ds=values.map(x=>decimalOdds(x));
    const p=ds.map(d=>1/d), total=p.reduce((a,b)=>a+b);
    return {odds:ds,total,margin:100*(total-1),normalized:p.map(q=>q/total)};
  }
  function groups(rows,i) {
    const map=new Map();
    for(const r of rows){if(!map.has(r[i]))map.set(r[i],[]);map.get(r[i]).push(r);}
    return Array.from(map).sort(([a],[b])=>String(a).localeCompare(String(b)));
  }
  // Training ends strictly before the first test date. Predictions are fixed for the holdout.
  function validate(rows) {
    const sorted=rows.slice().sort(order);
    if(sorted.length<20)return null;
    const cut=sorted[Math.floor(sorted.length*.8)][DATE];
    const train=sorted.filter(r=>r[DATE]<cut),test=sorted.filter(r=>r[DATE]>=cut);
    if(!train.length || !test.length)return null;
    const probabilities=rs=>summary(rs).outcomes.map(n=>(n+1)/(rs.length+3));
    const pooled=probabilities(train), byLeague=new Map(groups(train,LEAGUE).map(([l,rs])=>[l,probabilities(rs)]));
    const models=[["Uniform ⅓",[1/3,1/3,1/3]],["Pooled frequencies",pooled],["League frequencies",null]];
    const scores=models.map(([name,fixed])=>{
      let brier=0,loss=0;
      for(const r of test){const p=fixed||byLeague.get(r[LEAGUE])||pooled,k=result(r);
        brier+=p.reduce((sum,x,i)=>sum+(x-Number(i===k))**2,0);loss-=Math.log(p[k]);}
      return {name,brier:number(brier/test.length),logLoss:number(loss/test.length)};
    });
    return {cut,nTrain:train.length,nTest:test.length,scores,pooled,observed:summary(test).outcomes.map(n=>n/test.length)};
  }
  function csv(text) {
    const rows=[];let row=[],field="",state="start";
    for(let i=0;i<text.length;i++){
      const c=text[i];
      if(state==="quoted"){
        if(c==='"'){if(text[i+1]==='"'){field+='"';i++;}else state="closed";}else field+=c;
      }else if(c===","){row.push(field);field="";state="start";}
      else if(c==="\n"||c==="\r"){if(c==="\r"&&text[i+1]==="\n")i++;row.push(field);if(row.some(x=>x.trim()))rows.push(row);row=[];field="";state="start";}
      else if(c==='"'&&state==="start"){state="quoted";}
      else if(state==="closed"||c==='"'){throw Error("Invalid CSV quoting.");}
      else{field+=c;state="plain";}
    }
    if(state==="quoted")throw Error("Unclosed quoted CSV field.");
    row.push(field);if(row.some(x=>x.trim()))rows.push(row);
    if(!rows.length)throw Error("The CSV is empty.");
    const header=rows.shift().map(x=>x.trim().toLowerCase());
    if(new Set(header).size!==header.length||fields.some(f=>!header.includes(f)))throw Error("CSV requires unique columns date, league, season, home, away, hg, ag.");
    return rows.map((cells,i)=>{if(cells.length!==header.length)throw Error("CSV row "+(i+2)+" has the wrong number of fields.");return Object.fromEntries(header.map((f,j)=>[f,cells[j]]));});
  }
  function parseImport(text, ext) {
    text=text.replace(/^\uFEFF/,"");const objs=ext==="json"?JSON.parse(text):csv(text);
    if(!Array.isArray(objs)||!objs.length||objs.length>10000)throw Error("Import 1 to 10,000 records in one file.");
    return objs.map((o,i)=>{
      const fail=m=>{throw Error("Record "+(i+1)+": "+m);};
      if(!o||typeof o!=="object"||Array.isArray(o))fail("expected an object with named fields.");
      const row=fields.map((f,j)=>{
        if(j>=5){if(!["string","number"].includes(typeof o[f]) || !/^\d{1,3}$/.test(String(o[f]).trim()) || +o[f]>100)fail("goals must be whole numbers from 0 to 100.");return +o[f];}
        if(typeof o[f]!=="string"||!o[f].trim()||o[f].trim().length>128)fail("invalid "+f+".");return o[f].trim();
      });
      if(!/^\d{4}-\d{2}-\d{2}$/.test(row[DATE]) || !Number.isFinite(Date.parse(row[DATE])) || new Date(row[DATE]).toISOString().slice(0,10)!==row[DATE])fail("use a real date in YYYY-MM-DD form.");
      if(row[HOME]===row[AWAY])fail("home and away teams must differ.");
      return row;
    });
  }
  function merge(existing, input, source) {
    const seen=new Map(existing.map(r=>[key(r),r])),added=[];let duplicates=0;
    for(const r of input){const k=key(r),old=seen.get(k);
      if(old){if(old[HG]!==r[HG] || old[AG]!==r[AG] || old[SEASON]!==r[SEASON])throw Error("Conflicting existing fixture: "+r[DATE]+" "+r[HOME]+" v "+r[AWAY]);duplicates++;continue;}
      const row=[...r,source];added.push(row);seen.set(k,row);
    }
    return {added,duplicates};
  }
  function mission(id, context) {
    const {rows,sources,team,otherTeam,live,quotes,createdAt}=context, s=summary(rows);
    const evidence=rows.slice().sort(order).slice(-3).reverse().map(rowLabel);
    const counts=new Map(); for(const r of rows)counts.set(r[SOURCE],(counts.get(r[SOURCE])||0)+1);
    const documents=sources.filter(x=>counts.has(x.id)).map(x=>({id:x.id,url:x.url||null,league:x.league,season:x.season,filename:x.filename||undefined,sha256:x.sha256,collected_at:x.collected_at,matches:counts.get(x.id)}));
    const report={mission:id,generated_at:createdAt,scope:context.scope,matches:s.count,findings:[],gaps:[],evidence,source_documents:documents};
    const fact=(name,value)=>report.findings.push({name,value:String(value)});
    const gap=x=>report.gaps.push(x);
    const latest=rows.slice().sort(order).at(-1), earliest=rows.slice().sort(order)[0];
    const coverage=()=>{fact("Competition coverage",groups(rows,LEAGUE).map(([l,v])=>l+" ("+v.length+")").join(", ")||"No records");if(earliest)fact("Historical window",earliest[DATE]+" to "+latest[DATE]);};
    const frequency=()=>{if(!s.count)return;fact("Home / draw / away",s.outcomes.map(v=>percent(v,s.count)).join(" / "));fact("Historical match count",s.count);};
    const feed=()=>{if(!live){gap("No connected observation in this session. Refresh the Bundesliga matchday on the overview.");return;}
      report.connected_evidence={url:live.url,collected_at:live.collected_at,scope:"Bundesliga current matchday, independent of archive filters",fixtures:live.matches};
      fact("Connected Bundesliga observation",live.matches.length+" fixtures, collected "+live.collected_at);
      fact("Provider marked finished",live.matches.filter(m=>m.finished).length);};
    if(!s.count)gap("The archive filters match zero historical records.");
    switch(id){
      case "Q01": coverage();frequency();feed();gap("Tomorrow’s global fixtures and bookmaker evidence require additional sources.");break;
      case "Q02": coverage();feed();gap("Connected observation covers a single football competition.");break;
      case "Q03": case "Q06": case "Q07":{
        if(!quotes){gap("Apply three-way market inputs in Instruments to analyze quoted prices.");break;}
        report.market_inputs=quotes;
        const a=market(quotes.a);fact("Input A overround",a.margin.toFixed(2)+"%");
        fact("Input A normalized probabilities",a.normalized.map(v=>percent(v,1)).join(" / "));
        if(id==="Q03"||id==="Q06"){
          if(!quotes.b){gap("Enter a second comparable price set in Instruments.");break;}
          const b=market(quotes.b);
          if(id==="Q03"){fact("Best decimal odds per outcome",a.odds.map((v,i)=>Math.max(v,b.odds[i])).join(" / "));fact("Input B overround",b.margin.toFixed(2)+"%");}
          else{fact("Change A → B, implied percentage points",a.odds.map((v,i)=>(100/b.odds[i]-100/v).toFixed(2)).join(" / "));}
        }
        gap("Price sets are user-entered scenarios. Bookmaker identity, market equivalence and quote chronology are unverified.");break;}
      case "Q04": case "Q12":{
        for(const t of [...new Set([team,otherTeam].filter(Boolean))]){
          const st=stats(rows,t);fact(t,st.n+" matches · "+st.w+"W "+st.d+"D "+st.l+"L · "+st.gf+" scored, "+st.ga+" conceded");
          if(id==="Q12")fact(t+" last five",st.form||"No matches");
        }
        gap("Team names use source spellings. Form follows match date.");break;}
      case "Q05":{
        frequency(); if(s.count){const n=s.count,p=s.outcomes[0]/n,z=1.96,center=(p+z*z/(2*n))/(1+z*z/n),half=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n);
          fact("Home-win 95% Wilson interval",percent(center-half,1)+" to "+percent(center+half,1));}
        gap("The interval treats matches as independent observations; teams and seasons can be correlated.");break;}
      case "Q08":if(s.count){fact("Goals per match",(s.goals/s.count).toFixed(2));fact("Over 2.5 goals",percent(s.over,s.count));fact("Both teams scored",percent(s.both,s.count));}break;
      case "Q09":feed();gap("Scheduled times and final flags come from the provider. Play-by-play and in-play prices are unavailable.");break;
      case "Q10": for(const [season,rr] of groups(rows,SEASON)){const z=summary(rr);fact(season,rr.length+" matches · "+(z.goals/rr.length).toFixed(2)+" goals/match · "+percent(z.outcomes[0],rr.length)+" home wins");}gap("Season differences describe past results and do not establish causality.");break;
      case "Q11":coverage();fact("Sports represented","Association football");gap("Cross-sport analysis requires comparable records for another sport.");break;
      case "Q13": case "Q17":{
        const v=validate(rows);if(!v){gap("Validation needs at least 20 matches and distinct dates on both sides of the split.");break;}
        fact("Chronological holdout",v.nTrain+" training, "+v.nTest+" test, first test date "+v.cut);
        if(id==="Q13"){for(const m of v.scores)fact(m.name,"Brier "+m.brier+" · log loss "+m.logLoss);gap("Lower scores are better. Brier sums squared errors over home, draw and away.");}
        else{fact("Training home / draw / away",v.pooled.map(x=>percent(x,1)).join(" / "));fact("Observed in holdout",v.observed.map(x=>percent(x,1)).join(" / "));fact("Pooled model Brier",v.scores[1].brier);}
        gap("Historical frequency baselines use add-one smoothing. A single time split gives no guarantee about future fixtures.");break;}
      case "Q14":coverage();fact("Distinct team names",teams(rows).length);fact("Source documents",documents.length);break;
      case "Q15":fact("Archive source documents",documents.length);fact("Documents with a recorded SHA-256",documents.filter(x=>x.sha256).length);feed();break;
      case "Q16":for(const [l,rr] of groups(rows,LEAGUE)){const z=summary(rr);fact(l,rr.length+" matches · "+(z.goals/rr.length).toFixed(2)+" goals/match · "+percent(z.outcomes[0],rr.length)+" home wins");}break;
      case "Q18":feed();gap("No news corpus with dated articles and match identifiers is bundled. News correlation cannot be computed.");break;
      case "Q19":case "Q20":coverage();frequency();if(s.count)fact("Goals per match",(s.goals/s.count).toFixed(2));
        fact("Historical source documents",documents.length);feed();if(id==="Q20")fact("Available model competition",validate(rows)?"Chronological holdout can run in Q13":"Insufficient dated results");gap("Archive statistics describe completed matches. No AI interpretation is included.");break;
      default:throw Error("Unknown mission.");
    }
    return report;
  }
  root.DHResearch={scope,summary,teams,stats,order,result,decimalOdds,fractional,market,validate,parseImport,merge,mission,percent,rowLabel,groups};
  if(typeof module!=="undefined")module.exports=root.DHResearch;
})(typeof window==="undefined"?globalThis:window);
