import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys

from . import ALL_INSTRUMENTS, INSTRUMENTS, STRATEGIES, run_strategy, import_observations, MISSIONS, __version__, calculate_market, connect, history, import_results, run_mission, save_quote, sources, status
from .desktop import serve
from .network import collect, interpret
from .store import MAX_FILE


def main(argv=None):
    p = argparse.ArgumentParser(prog="dragonhydra",description="Explore sporting evidence and run reproducible research missions.")
    p.add_argument("--version",action="version",version=__version__)
    commands = p.add_subparsers(dest="cmd",required=True)
    web = commands.add_parser("dashboard",help="Open the local research notebook")
    web.add_argument("--no-browser",action="store_true")
    web.add_argument("--ready-file",type=Path,help=argparse.SUPPRESS)
    web.add_argument("--port",type=int,default=None)
    math = commands.add_parser("calculator",help="Calculate an exhaustive two-way or 1X2 market")
    math.add_argument("prices",nargs="*",default=[],help="Two or three quoted prices; default scenario 2, 3, 4")
    math.add_argument("--format",choices=["decimal","american","fractional"],default="decimal")
    imp = commands.add_parser("import",help="Add historical results from CSV or JSON")
    imp.add_argument("file",type=Path)
    missions = commands.add_parser("missions").add_subparsers(dest="action",required=True)
    missions.add_parser("list")
    run = missions.add_parser("run")
    run.add_argument("id",choices=ALL_INSTRUMENTS)
    run.add_argument("--team")
    run.add_argument("--league")
    run.add_argument("--connected",action="store_true")
    run.add_argument("--output",type=Path)
    run.add_argument("--parameters",type=json.loads,default={})
    run.add_argument("--details",action="store_true")
    observation=commands.add_parser("observations",help="Import cited strategy observations from a JSON array")
    observation.add_argument("file",type=Path)
    commands.add_parser("database").add_subparsers(dest="action",required=True).add_parser("status")
    src = commands.add_parser("sources").add_subparsers(dest="action",required=True)
    src.add_parser("status")
    probe = src.add_parser("collect")
    probe.add_argument("provider",choices=["openliga","football","basketball","news"])
    quotes = commands.add_parser("quotes").add_subparsers(dest="action",required=True).add_parser("add")
    for name in ["event","book","observed","reference"]:
        quotes.add_argument("--"+name,required=True)
    quotes.add_argument("prices",nargs=3)
    reports = commands.add_parser("reports").add_subparsers(dest="action",required=True)
    reports.add_parser("list")
    read = reports.add_parser("show")
    read.add_argument("id",type=int)
    ai = commands.add_parser("interpret",help="Send a saved report to your chosen model endpoint")
    ai.add_argument("id",type=int)
    ai.add_argument("--endpoint",required=True)
    ai.add_argument("--model",required=True)
    ai.add_argument("--style",choices=["compatible","ollama"],default="compatible")
    knowledge=commands.add_parser("knowledge",help="Query the scientific library or execute a bounded research plan")
    knowledge.add_argument("operation")
    knowledge.add_argument("--input",type=Path,help="JSON command object")
    knowledge.add_argument("--output",type=Path)
    knowledge.add_argument("--db",type=Path)
    args = p.parse_args(argv)
    try:
        if args.cmd=="dashboard":
            serve(not args.no_browser,args.ready_file,args.port)
            return 0
        if args.cmd=="knowledge":
            from .knowledge_io import native,knowledge_db,queue,tick
            request=json.loads(args.input.read_text(encoding="utf-8-sig")) if args.input else {}
            if args.operation=="watch":
                import time
                duration=request.get("seconds",300)
                if type(duration)!=int or not 1<=duration<=3600:raise ValueError("Choose a 1–3600 second monitoring window")
                end=time.monotonic()+duration;result=[]
                while time.monotonic()<end:
                    event=tick(args.db)
                    if event["state"]=="DISABLED":break
                    if event["state"] not in ("IDLE","BUSY"):result.append(event)
                    time.sleep(min(1,max(0,end-time.monotonic())))
            elif args.operation=="suggest":
                from .knowledge import propose,bounded_text
                question=bounded_text(request["question"],"scientific question",3000)
                task={"task":"Select one registered method and domain for this question, returning a JSON object with only method and domain. Use insufficient when unavailable.",
                      "method_domains":{"co2":"climate","recovery":"sports","over15":"sports","evolution":"sports","insufficient":"general"},
                      "question":question}
                suggestion=interpret(task,request["endpoint"],request["model"],request.get("style","compatible"),os.environ.get("DRAGONHYDRA_AI_KEY"))
                try:
                    fields=json.loads(suggestion["text"].strip().removeprefix("```json").removesuffix("```").strip())
                    proposed=propose(question,fields["domain"],request.get("parameters",{}),fields["method"])
                except (ValueError,KeyError,TypeError):
                    proposed=propose(question,request.get("domain",""),request.get("parameters",{}))
                result={"ai_interpretation":suggestion,"proposed_plan":proposed,"execution":"Requires a separate plan and run command"}
            elif args.operation=="interpret":
                from .knowledge_service import fetch_run,command
                with knowledge_db(args.db) as db:
                    report=fetch_run(db,request["id"])
                    interpretation=interpret(report,request["endpoint"],request["model"],request.get("style","compatible"),os.environ.get("DRAGONHYDRA_AI_KEY"))
                    result=command(db,[],"interpretation",{"id":request["id"],"model":request["model"],"text":json.dumps(interpretation,ensure_ascii=False)})
            elif args.operation=="tick":result=tick(args.db)
            elif args.operation=="queue":
                with knowledge_db(args.db) as db:result=queue(db,request.pop("action","status"),request)
            else:result=native(args.operation,request,args.db)
        elif args.cmd=="calculator":
            prices = args.prices or ["2","3","4"]
            names = ("first","second") if len(prices)==2 else ("home","draw","away")
            result = calculate_market({"market":"two-way" if len(prices)==2 else "1X2",
                                       "format":args.format,"prices":dict(zip(names,prices,strict=True))})
        elif args.cmd=="missions" and args.action=="list":
            result = ALL_INSTRUMENTS
        elif args.cmd=="sources" and args.action=="collect":
            result = collect(args.provider)
        else:
            with connect() as db:
                if args.cmd=="observations":
                    result = import_observations(db,json.loads(args.file.read_text(encoding="utf-8-sig")))
                elif args.cmd=="missions" and args.id in STRATEGIES:
                    result = run_strategy(db,args.id,league=args.league,params=args.parameters,details=args.details)
                elif args.cmd=="missions":
                    result = run_mission(db,args.id,team=args.team,league=args.league,connected=args.connected)
                elif args.cmd=="database":
                    result = status(db)
                elif args.cmd=="sources":
                    result = sources(db)
                elif args.cmd=="import":
                    with args.file.open("rb") as f:
                        result = import_results(db,args.file.name,f.read(MAX_FILE+1))
                elif args.cmd=="quotes":
                    result = save_quote(db,args.event,args.book,args.observed,args.reference,args.prices)
                elif args.cmd=="reports" and args.action=="list":
                    result = history(db)
                else:
                    row = db.execute("SELECT body FROM reports WHERE id=?",(args.id,)).fetchone()
                    if not row:
                        raise ValueError("Unknown report ID")
                    result = json.loads(row[0])
                    if args.cmd=="interpret":
                        result = interpret(result,args.endpoint,args.model,args.style,os.environ.get("DRAGONHYDRA_AI_KEY"))
        output = json.dumps(result,ensure_ascii=False,indent=2)
        if getattr(args,"output",None):
            args.output.write_text(output+"\n",encoding="utf-8")
        else:
            print(output)
        return 0
    except (ValueError,KeyError,TypeError,OSError,sqlite3.Error) as exc:
        print(f"dragonhydra: {exc}",file=sys.stderr)
        return 2

