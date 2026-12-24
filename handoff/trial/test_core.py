"""1 caps and usage, 2 claim race, 3 crash and retry."""
import threading
from mc import *; import worker
S = load(); ok = lambda n, c, d="": print(("PASS " if c else "FAIL ") + n, d)
done = lambda i, n=1: wait(lambda: [r for r in runs(S, i["id"]) if r[0] == "completed"], 20)
rl = lambda who, of: call("GET", f"/api/runtimes/{S[of]['rt']}/rate-limits", S[who]["tok"], ws=S["ws"])
# 1
[new_issue(S, f"caps {n}") for n in range(4)]
ok("no reading before the first run", rl("a", "a")[1]["rate_limits"] is None)
for u in "ab": r = worker.tick(S, u, 50); ok(f"{u} takes one task while usage is unknown", r[0] == "claimed", r[1]); done(r[2])
r = worker.tick(S, "a", 50); ok("a at 62% with a 50% cap takes nothing", r[0] == "at cap", r[1])
r = worker.tick(S, "b", 50); ok("b at 10% takes a task", r[0] == "claimed", r[1]); done(r[2])
ok("b cannot read a's private usage", rl("b", "a")[0] == 404, rl("b", "a"))
ok("a, the workspace owner, cannot read b's either", rl("a", "b")[0] == 404)
print("snapshot:", json.dumps(rl("a", "a")[1]))
# 2
for checked in (False, True):
    i = new_issue(S, f"race checked={checked}"); out = {}
    def go(u):
        body = {"assignee_type": "agent", "assignee_id": S[u]["agent"]}
        if checked: body["expected_revision"] = i["revision"]
        out[u] = call("PUT", f"/api/issues/{i['id']}", S[u]["tok"], body, ws=S["ws"])
    t = [threading.Thread(target=go, args=(u,)) for u in "ab"]; [x.start() for x in t]; [x.join() for x in t]; time.sleep(6)
    rr = [r[:3] for r in runs(S, i["id"])]
    codes = sorted(v[0] for v in out.values())
    if checked: ok("race with expected_revision: one 200, one 409, one run", codes == [200, 409] and len(rr) == 1, rr)
    else: print("INFO race without expected_revision:", codes, rr)
# 3
usage("b", 0.10, secs=25); i = new_issue(S, "crash"); worker.claim(S, "b", i); wait(lambda: any(r[0] == "running" for r in runs(S, i["id"])), 10); time.sleep(1)
kill_machine("b"); usage("b", 0.10); time.sleep(1); start_daemon("b"); done(i)
rr = [r[:3] for r in runs(S, i["id"])]; ok("killed machine comes back: Multica retries there", ("completed", None, "b") in rr, rr)
