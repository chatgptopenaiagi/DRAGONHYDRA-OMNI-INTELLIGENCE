let engine;
self.onmessage=async ({data})=>{
    try {
        if(!engine){
            embedded[data.wheelName]=data.wheel;
            engine=await loadPyodide({indexURL:"https://offline.invalid/"});
            await engine.loadPackage("sqlite3");
            const root="/home/pyodide/dragonhydra";
            engine.FS.mkdirTree(root+"/assets");
            for(const [name,body] of Object.entries(data.modules))engine.FS.writeFile(root+"/"+name,body);
            engine.FS.writeFile("/home/pyodide/notebook.sqlite3",data.db);
            engine.globals.set("fixtures",JSON.stringify(data.games));
            engine.runPython(`import json,sqlite3
from dragonhydra.knowledge_service import command
games=json.loads(fixtures)
del fixtures
db=sqlite3.connect("/home/pyodide/notebook.sqlite3")
db.execute("PRAGMA foreign_keys=ON")
def dispatch(action,request):
    with db:
        result=command(db,games,action,json.loads(request))
    return json.dumps(result,ensure_ascii=False,allow_nan=False)`);
        }
        engine.globals.set("action",data.action);
        engine.globals.set("request",JSON.stringify(data.request));
        const result=JSON.parse(engine.runPython("dispatch(action,request)"));
        const bytes=data.mutate?engine.FS.readFile("/home/pyodide/notebook.sqlite3"):null;
        self.postMessage({result,bytes},bytes?[bytes.buffer]:[]);
    } catch(err){self.postMessage({error:String(err.message||err)});}
};
