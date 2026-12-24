"""Creates two teammates (a = workspace owner, b = member), signs in and starts their daemons, and gives each a private agent."""
import os, pwd, shutil
from mc import *
code = os.environ["MULTICA_DEV_VERIFICATION_CODE"]
u_ = pwd.getpwnam(os.environ.get("TRIAL_USER", "trialuser"))
S = {}
for u in "ab":
    for d in ("bin", "home"): os.makedirs(f"{STATE}/{u}/{d}", exist_ok=True)
    shutil.copy(HERE + "/claude-stand-in.py", f"{STATE}/{u}/bin/claude"); os.chmod(f"{STATE}/{u}/bin/claude", 0o755)
    os.chown(f"{STATE}/{u}/home", u_.pw_uid, u_.pw_gid)
    call("POST", "/auth/send-code", body={"email": f"{u}@example.com"})
    st, r = call("POST", "/auth/verify-code", body={"email": f"{u}@example.com", "code": code}); assert st == 200, (st, r)
    st, t = call("POST", "/api/tokens", r["token"], {"name": "trial"}); assert st < 300, (st, t)
    S[u] = {"uid": r["user"]["id"], "tok": t["token"]}
st, w = call("POST", "/api/workspaces", S["a"]["tok"], {"name": "Trial", "slug": "trial"}); assert st < 300, (st, w); S["ws"] = w["id"]
st, r = call("POST", f"/api/workspaces/{S['ws']}/members", S["a"]["tok"], {"email": "b@example.com", "role": "member"}); assert st < 300, (st, r)
st, l = call("GET", "/api/invitations", S["b"]["tok"]); st, r = call("POST", f"/api/invitations/{l[0]['id']}/accept", S["b"]["tok"], {}); assert st < 300, (st, r)
usage("a", 0.62, 0.40, 9000); usage("b", 0.10, 0.20, 2400)
for u in "ab":
    r = cli(u, "login", "--token", S[u]["tok"]); assert r.returncode == 0, r.stderr
    start_daemon(u)
for u in "ab":
    rt = wait(lambda: [x for x in call("GET", "/api/runtimes?owner=me", S[u]["tok"], ws=S["ws"])[1] if x["provider"] == "claude" and x["status"] == "online"], 25); assert rt, u
    S[u]["rt"] = rt[0]["id"]
    st, a = call("POST", "/api/agents", S[u]["tok"], {"name": f"Worker {u}", "runtime_id": S[u]["rt"], "visibility": "private", "max_concurrent_tasks": 1}, ws=S["ws"]); assert st < 300, (st, a)
    S[u]["agent"] = a["id"]
save(S); print("ready:", {u: "online" for u in "ab"})
