import sys,json,time,threading,os,signal,subprocess,importlib.util
sp=importlib.util.spec_from_file_location("w","/tmp/trial/lib/worker.py"); w=importlib.util.module_from_spec(sp); sp.loader.exec_module(w); s=w.s; S=w.S; ws=S["ws"]; A=S["agents"]
def new(n): 
    st,i=s.call("POST","/api/issues",S["a"]["tok"],{"title":n,"status":"todo"},ws=ws); assert st<300,(st,i); return i
def runs(i): return [(r["status"],r.get("failure_reason"),[k for k in A if A[k]==r["agent_id"]][0]) for r in s.call("GET",f"/api/issues/{i['id']}/task-runs",S["a"]["tok"],ws=ws)[1]]
def rtst(u): return [r["status"] for r in s.call("GET","/api/runtimes?owner=me",S[u]["tok"],ws=ws)[1]]
i=new("RACE3"); print("revision",i.get("revision")); res={}
def cl(u): res[u]=s.call("PUT",f"/api/issues/{i['id']}",S[u]["tok"],{"assignee_type":"agent","assignee_id":A[u],"expected_revision":i["revision"]},ws=ws)
th=[threading.Thread(target=cl,args=(u,)) for u in "ab"]; [t.start() for t in th]; [t.join() for t in th]
print({u:(r[0], r[1][:120] if r[0]>=300 else "ok") for u,r in res.items()}); time.sleep(6); print("runs",runs(i))
json.dump({"five":0.10,"week":0.20,"reset5h":2400,"secs":25},open("/tmp/trial/b/home/usage.json","w"))
j=new("DROP2"); print("assign",s.call("PUT",f"/api/issues/{j['id']}",S["b"]["tok"],{"assignee_type":"agent","assignee_id":A["b"]},ws=ws)[0]); time.sleep(4); print("before drop",runs(j))
pid=int(open("/tmp/trial/b/daemon.pid").read()); os.kill(pid,signal.SIGKILL); subprocess.run(["pkill","-9","-u","trialuser","-f","/tmp/trial/b/bin/claude"]); time.sleep(2)
json.dump({"five":0.10,"week":0.20,"reset5h":2400,"secs":2},open("/tmp/trial/b/home/usage.json","w"))
print("machine killed; run:",runs(j)); subprocess.run(["bash","/tmp/trial/start.sh","b"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(25); print("machine back:",rtst("b"),runs(j))
