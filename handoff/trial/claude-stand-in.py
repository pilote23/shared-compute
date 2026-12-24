#!/usr/bin/python3 -I
# Stand-in for the Claude Code CLI, for tests: no network, no model, no allowance used.
# Install it as an executable named "claude" that comes FIRST on the daemon's PATH.
# $HOME/usage.json sets what it reports: {"five":0.62,"week":0.40,"reset5h":9000,"secs":2}
#   five/week = fraction of the 5-hour/weekly limit used, reset5h = seconds to reset, secs = run time.
# $HOME/ran.log gets one "start" and one "done" line per run, which shows duplicate runs.
import sys, os, json, time
if "--version" in sys.argv: print("2.1.358 (Claude Code)"); sys.exit(0)
home=os.environ["HOME"]; u=json.load(open(home+"/usage.json"))
open(home+"/ran.log","a").write(f"start {time.time():.1f} {os.getcwd()}\n")
def out(o): print(json.dumps(o), flush=True)
sid="00000000-0000-4000-8000-%012d"%os.getpid()
while True:
    l=sys.stdin.readline()
    if not l: sys.exit(1)
    m=json.loads(l)
    if m.get("type")=="control_request": out({"type":"control_response","response":{"subtype":"success","request_id":m["request_id"],"response":{}}}); continue
    if m.get("type")=="user": break
out({"type":"system","subtype":"init","session_id":sid,"model":"stand-in","tools":[],"mcp_servers":[]})
if m.get('uuid'):
    for st in ('queued','started'): out({'type':'command_lifecycle','command_uuid':m['uuid'],'state':st,'session_id':sid})
now=int(time.time())
out({"type":"rate_limit_event","session_id":sid,"rate_limit_info":{"status":"allowed","rateLimitType":"five_hour","resetsAt":now+u["reset5h"],"utilization":u["five"],"unifiedWindows":{"five_hour":{"utilization":u["five"],"resetsAt":now+u["reset5h"],"status":"allowed"},"seven_day":{"utilization":u["week"],"resetsAt":now+300000,"status":"allowed"}}}})
time.sleep(u.get("secs",2))
out({"type":"assistant","session_id":sid,"message":{"id":"m1","role":"assistant","model":"stand-in","content":[{"type":"text","text":"stand-in finished"}],"usage":{"input_tokens":10,"output_tokens":5}}})
out({"type":"result","subtype":"success","is_error":False,"result":"stand-in finished","session_id":sid,"num_turns":1,"duration_ms":1,"usage":{"input_tokens":10,"output_tokens":5}})
open(home+"/ran.log","a").write(f"done {time.time():.1f} {os.getcwd()}\n")
