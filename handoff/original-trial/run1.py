import sys,json,time; sys.path.insert(0,"/tmp/trial/lib")
import importlib.util
sp=importlib.util.spec_from_file_location("w","/tmp/trial/lib/worker.py"); w=importlib.util.module_from_spec(sp); sp.loader.exec_module(w); s=w.s; S=w.S; ws=S["ws"]
A={}
for u in "ab":
    t=S[u]["tok"]; rt=s.call("GET","/api/runtimes?owner=me",t,ws=ws)[1]; print(u,[(r["name"],r["status"]) for r in rt])
    ex=[x for x in s.call("GET","/api/agents",t,ws=ws)[1] if x["name"]==f"Worker {u}"]
    st,a=(200,ex[0]) if ex else s.call("POST","/api/agents",t,{"name":f"Worker {u}","runtime_id":rt[0]["id"],"visibility":"private","max_concurrent_tasks":1},ws=ws)
    print("agent",u,st,a if st>=300 else ""); A[u]=a["id"]; S[u]["rt"]=rt[0]["id"]
S["agents"]=A; json.dump(S,open("/tmp/trial/state.json","w"))
for n in range(1,4):
    st,i=s.call("POST","/api/issues",S["a"]["tok"],{"title":f"Task {n}","status":"todo"},ws=ws); print("issue",st,i if st>=300 else i["identifier"])
print("first round, no usage known yet")
w.tick("a",50,A["a"]); 
time.sleep(12)
for u in "ab":
    st,r=s.call("GET",f"/api/runtimes/{S[u]['rt']}/rate-limits",S[u]["tok"],ws=ws); print("own usage",u,st,json.dumps(r)[:500])
st,r=s.call("GET",f"/api/runtimes/{S['a']['rt']}/rate-limits",S["b"]["tok"],ws=ws); print("b reading a's private usage:",st,r)
print("b's runtime list:",[r["name"] for r in s.call("GET","/api/runtimes",S["b"]["tok"],ws=ws)[1]])
print("a's runtime list (workspace owner):",[r["name"] for r in s.call("GET","/api/runtimes",S["a"]["tok"],ws=ws)[1]])
print("second round"); w.tick("a",50,A["a"]); w.tick("b",50,A["b"])
time.sleep(10)
for i in s.call("GET","/api/issues?limit=50",S["a"]["tok"],ws=ws)[1]["issues"]: print(i["identifier"],i["title"],i["status"],i["assignee_id"] and [k for k in A if A[k]==i["assignee_id"]])
