"""5 daemon -> local proxy -> (imitation) Cloudflare Access -> Multica, WebSocket included, then revoke the service token.
Needs a running trial (run-server.sh, setup.py). Tests against real Cloudflare are still to do."""
import secrets
from mc import *; import worker
S = load(); ok = lambda n, c, d="": print(("PASS " if c else "FAIL ") + n, d)
tid, sec = "teammate-b.access", secrets.token_hex(16)
open(STATE + "/tokens", "w").write(f"{tid} {sec}\n")
for n, v in (("cf-id", tid), ("cf-secret", sec)):
    open(f"{STATE}/{n}", "w").write(v); os.chmod(f"{STATE}/{n}", 0o600)
def bg(name, **e):
    p = subprocess.Popen([f"{BIN}/{name}"], env={"PATH": "/usr/bin", **e}, stdout=open(f"{STATE}/{name}.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
    open(f"{STATE}/{name}.pid", "w").write(str(p.pid))
bg("fakeaccess", LISTEN="127.0.0.1:18090", UPSTREAM=SERVER, TOKENS=STATE + "/tokens")
bg("proxy", LISTEN="127.0.0.1:19700", UPSTREAM="http://127.0.0.1:18090", CF_ACCESS_CLIENT_ID_FILE=STATE + "/cf-id", CF_ACCESS_CLIENT_SECRET_FILE=STATE + "/cf-secret")
time.sleep(1); GATE, PROXY = "http://127.0.0.1:18090", "http://127.0.0.1:19700"
ok("without the token, Access refuses", call("GET", "/api/runtimes", S["b"]["tok"], ws=S["ws"], base=GATE)[0] == 403)
ok("through the proxy it works", call("GET", "/api/runtimes", S["b"]["tok"], ws=S["ws"], base=PROXY)[0] == 200)
ok("the service token alone is not a Multica login", call("GET", "/api/runtimes", ws=S["ws"], base=PROXY)[0] == 401)
kill_machine("b"); usage("b", 0.1); time.sleep(1); start_daemon("b", "ws://127.0.0.1:19700/ws"); time.sleep(8)
log = lambda: open(STATE + "/fakeaccess.log").read().splitlines()
ok("daemon opened its WebSocket through the proxy", any("ok=true ws=true" in l for l in log()), [l.split(" ", 2)[2] for l in log() if "ws=true" in l][:2])
i = new_issue(S, "via proxy"); worker.claim(S, "b", i); t0 = time.time()
ok("a task runs through the proxy", wait(lambda: any(r[0] == "completed" and r[2] == "b" for r in runs(S, i["id"])), 20), f"{time.time() - t0:.1f}s")
open(STATE + "/tokens", "w").close(); n = len(log())
ok("revoked token: new requests refused", call("GET", "/api/runtimes", S["b"]["tok"], ws=S["ws"], base=PROXY)[0] == 403)
i = new_issue(S, "after revoke"); worker.claim(S, "b", i); time.sleep(12)
print("INFO run claimed for b after revocation:", [r[:3] for r in runs(S, i["id"])], "| starts:", ran("b").count("start"))
print("INFO daemon requests refused since:", sum("ok=false" in l for l in log()[n:]), "| WebSocket reopened:", sum("ws=true" in l for l in log()[n:]))
print("INFO b's status in Multica:", [x["status"] for x in call("GET", "/api/runtimes?owner=me", S["b"]["tok"], ws=S["ws"])[1]])
# put things back so that other tests can run
kill_machine("b"); time.sleep(1); start_daemon("b")
