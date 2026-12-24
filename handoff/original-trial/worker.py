"""Prototype worker: one per member, uses only that member's own token and Multica's public endpoints."""
import sys,json,time,importlib.util
sp=importlib.util.spec_from_file_location("s","/tmp/trial/lib/setup.py"); s=importlib.util.module_from_spec(sp); sp.loader.exec_module(s)
S=json.load(open("/tmp/trial/state.json"))
def tick(u,cap5,agent,log=print):
    t=S[u]["tok"]; ws=S["ws"]
    rt=[r for r in s.call("GET","/api/runtimes?owner=me",t,ws=ws)[1] if r["provider"]=="claude"][0]
    if rt["status"]!="online": return log(u,"offline")
    snap=s.call("GET",f"/api/runtimes/{rt['id']}/rate-limits",t,ws=ws)[1]["rate_limits"]
    used=None
    if snap:
        w=[x for x in snap["windows"] if x["kind"]=="session"]; used=w[0].get("used_percent") if w else None
    if used is not None and used>=cap5: return log(u,f"used {used}% >= cap {cap5}%: takes nothing")
    q=s.call("GET","/api/issues?status=todo&limit=50",t,ws=ws)[1]["issues"]
    q=[i for i in q if not i.get("assignee_id")]
    if not q: return log(u,"queue empty")
    i=q[0]
    st,r=s.call("PUT",f"/api/issues/{i['id']}",t,{"assignee_type":"agent","assignee_id":agent},ws=ws)
    log(u,f"used {used}% < cap {cap5}%: claimed {i['title']} ->",st, r if st>=300 else "")
    return i["id"]
