let runtime;
self.onmessage=async ({data})=>{
    try {
        if (!runtime) {
            runtime=await loadPyodide({indexURL:"https://offline.invalid/"});
            const root="/home/pyodide/dragonhydra";
            runtime.FS.mkdirTree(root+"/assets");
            for (const [file,contents] of Object.entries(data.modules)) runtime.FS.writeFile(root+"/"+file,contents);
            runtime.globals.set("archive_json",JSON.stringify(data.archive));
            runtime.runPython(`import json
from dragonhydra.strategy_lab import execute, benchmark, validate_records
archive=json.loads(archive_json)
del archive_json`);
        }
        runtime.globals.set("payload",JSON.stringify(data.job));
        const raw=runtime.runPython(`
job=json.loads(payload)
games=archive["matches"]
cup=archive["tournament"]
league=job.get("league")
if league:
    games=[g for g in games if g[1]==league]
    cup=[g for g in cup if g["competition"]==league]
if job["action"]=="validate":
    validate_records(job["records"])
    result={"accepted":len(job["records"])}
elif job["action"]=="models":
    result=benchmark(games)
else:
    result,rows=execute(job["id"],games,cup,job["records"],job["params"],job.get("details",False))
    if job.get("details"):
        result["observations"]=rows
    result["evidence"]=[s for s in archive["sources"] if s["id"] in result["source_ids"]]
json.dumps(result,ensure_ascii=False,allow_nan=False)`);
        self.postMessage({result:JSON.parse(raw)});
    } catch (error) {
        self.postMessage({error:String(error.message||error)});
    }
};

