"""4 release a task from a dead machine to another worker, then bring the dead machine back. Tried in both directions,
because the person releasing may be the workspace owner or an ordinary member."""
import sys
from mc import *; import worker
S = load()
# "python3 test_release.py admin" first makes b a workspace admin and tries only the direction that fails for a plain member.
admin = "admin" in sys.argv
if admin:
    m = [x for x in call("GET", f"/api/workspaces/{S['ws']}/members", S["a"]["tok"], ws=S["ws"])[1] if x["user_id"] == S["b"]["uid"]][0]
    print("make b admin:", call("PATCH", f"/api/workspaces/{S['ws']}/members/{m['id']}", S["a"]["tok"], {"role": "admin"}, ws=S["ws"])[0])
    i = new_issue(S, "can an admin start a's agent?")
    print("admin b assigns work to a's private agent:", *[str(x)[:140] for x in call("PUT", f"/api/issues/{i['id']}", S["b"]["tok"], {"assignee_type": "agent", "assignee_id": S["a"]["agent"], "expected_revision": i["revision"]}, ws=S["ws"])])
for dead, live in ((("a", "b"),) if admin else (("b", "a"), ("a", "b"))):
    print(f"--- {dead}'s machine dies; {live} ({'workspace owner' if live == 'a' else 'admin' if admin else 'member'}) releases and takes over")
    usage(dead, 0.1, secs=40); usage(live, 0.1)
    i = new_issue(S, f"release {dead}->{live}"); print("claim", worker.claim(S, dead, i)[0])
    wait(lambda: any(r[0] == "running" for r in runs(S, i["id"])), 10); time.sleep(1); kill_machine(dead); usage(dead, 0.1)
    run = runs(S, i["id"], live)[0]
    print("cancel run:", *[str(x)[:160] for x in call("POST", f"/api/tasks/{run[3]}/cancel", S[live]["tok"], {}, ws=S["ws"])])
    cur = call("GET", f"/api/issues/{i['id']}", S[live]["tok"], ws=S["ws"])[1]; print("issue now:", cur["status"], "revision", cur["revision"])
    st, r = call("PUT", f"/api/issues/{i['id']}", S[live]["tok"], {"assignee_type": None, "assignee_id": None, "status": "todo", "expected_revision": cur["revision"]}, ws=S["ws"])
    print("clear assignee:", st, "" if st < 300 else r); print("runs:", [x[:3] for x in runs(S, i["id"])])
    cur = call("GET", f"/api/issues/{i['id']}", S[live]["tok"], ws=S["ws"])[1]
    print("take over:", worker.claim(S, live, cur)[0]); wait(lambda: any(r[0] == "completed" and r[2] == live for r in runs(S, i["id"])), 15)
    before = ran(dead).count("start"); start_daemon(dead); time.sleep(12)
    print("runs after it returned:", [x[:3] for x in runs(S, i["id"])]); print("PASS" if ran(dead).count("start") == before else "FAIL", "returned machine did not run it again")
