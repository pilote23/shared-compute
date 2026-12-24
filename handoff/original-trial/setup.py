import json,urllib.request,subprocess,os,time
B="http://localhost:18080"
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(m,p,tok=None,body=None,ws=None):
    h={"Content-Type":"application/json"}
    if tok: h["Authorization"]="Bearer "+tok
    if ws: h["X-Workspace-ID"]=ws
    try:
        r=op.open(urllib.request.Request(B+p,method=m,headers=h,data=None if body is None else json.dumps(body).encode()))
        t=r.read(); return r.status,(json.loads(t) if t else None)
    except urllib.error.HTTPError as e: return e.code,e.read().decode()[:400]
if __name__=="__main__":
    S={}
    for u in "ab":
        em=f"{u}@example.com"
        call("POST","/auth/send-code",body={"email":em}); s,r=call("POST","/auth/verify-code",body={"email":em,"code":"424242"})
        assert s==200,(s,r); jwt=r["token"]; S[u]={"uid":r["user"]["id"]}
        s,r=call("POST","/api/tokens",jwt,{"name":"trial"}); assert s<300,(s,r); S[u]["tok"]=r["token"]
    s,w=call("POST","/api/workspaces",S["a"]["tok"],{"name":"Trial","slug":"trial"}); assert s<300,(s,w); S["ws"]=w["id"]
    s,i=call("POST",f"/api/workspaces/{w['id']}/members",S["a"]["tok"],{"email":"b@example.com","role":"member"}); print("invite",s, i if s>=300 else "")
    s,l=call("GET","/api/invitations",S["b"]["tok"]); s,r=call("POST",f"/api/invitations/{l[0]['id']}/accept",S["b"]["tok"],{}); print("accept",s)
    json.dump(S,open("/tmp/trial/state.json","w"))
    for n,u in enumerate("ab"):
        H=f"/tmp/trial/{u}/home"; env={"HOME":H,"PATH":f"/tmp/trial/{u}/bin:/usr/bin:/bin","MULTICA_SERVER_URL":"ws://localhost:18080/ws","MULTICA_DAEMON_PORT":str(19610+n),"MULTICA_DAEMON_ID":f"trial-{u}","NO_PROXY":"localhost,127.0.0.1","SHELL":"/bin/sh"}
        c=subprocess.run(["/tmp/trial/multica","login","--token",S[u]["tok"]],env={**env,"MULTICA_SERVER_URL":"http://localhost:18080"},capture_output=True,text=True,timeout=40); print(u,"login",c.returncode,(c.stdout+c.stderr)[-300:])
        p=subprocess.Popen(["/tmp/trial/multica","daemon","start","--foreground","--no-auto-update","--device-name",f"machine-{u}"],env=env,stdout=open(f"/tmp/trial/{u}/daemon.log","w"),stderr=subprocess.STDOUT,start_new_session=True)
        open(f"/tmp/trial/{u}/daemon.pid","w").write(str(p.pid))
    time.sleep(8)
    for u in "ab":
        s,r=call("GET","/api/runtimes?owner=me",S[u]["tok"],ws=S["ws"]); print(u,s,[(x["name"],x["provider"],x["status"],x.get("visibility")) for x in r] if s==200 else r)
