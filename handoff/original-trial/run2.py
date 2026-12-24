import sys,json,time,threading,importlib.util
sp=importlib.util.spec_from_file_location("w","/tmp/trial/lib/worker.py"); w=importlib.util.module_from_spec(sp); sp.loader.exec_module(w); s=w.s; S=w.S; ws=S["ws"]; A=S["agents"]
def new(n): 
    st,i=s.call("POST","/api/issues",S["a"]["tok"],{"title":n,"status":"todo"},ws=ws); assert st<300,(st,i); return i
def show(tag):
    print("--",tag)
    for i in s.call("GET","/api/issues?limit=50",S["a"]["tok"],ws=ws)[1]["issues"]:
        if i["title"].startswith(tag): print("  ",i["title"],i["status"],[k for k in A if A[k]==i["assignee_id"]])
def usage(u): return s.call("GET",f"/api/runtimes/{S[u]['rt']}/rate-limits",S[u]["tok"],ws=ws)[1]["rate_limits"]
for n in range(1,5): new(f"R2-{n}")
print("round 1: usage unknown"); w.tick("a",50,A["a"]); w.tick("b",50,A["b"]); time.sleep(9); show("R2")
for u in "ab": print("usage",u,json.dumps(usage(u))[:420])
print("round 2: a is over its 50% cap, b is under"); w.tick("a",50,A["a"]); w.tick("b",50,A["b"]); time.sleep(7); show("R2")
print("race: both claim the same task at once")
i=new("RACE"); res={}
def cl(u): res[u]=s.call("PUT",f"/api/issues/{i['id']}",S[u]["tok"],{"assignee_type":"agent","assignee_id":A[u]},ws=ws)[0]
th=[threading.Thread(target=cl,args=(u,)) for u in "ab"]; [t.start() for t in th]; [t.join() for t in th]; print(res); time.sleep(8); show("RACE")
print("runs for RACE:",[(r["status"],[k for k in A if A[k]==r["agent_id"]]) for r in s.call("GET",f"/api/issues/{i['id']}/task-runs",S["a"]["tok"],ws=ws)[1]])
