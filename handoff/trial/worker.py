"""Prototype worker, one per teammate. Uses only that teammate's own Multica token.
Shows the logic only: no pause, allowed hours, labels, weekly cap or reset ordering yet."""
from mc import call

def session_used(S, u):
    st, r = call("GET", f"/api/runtimes/{S[u]['rt']}/rate-limits", S[u]["tok"], ws=S["ws"])
    snap = r["rate_limits"] if st == 200 else None
    w = [x for x in (snap or {}).get("windows", []) if x["kind"] == "session"]
    return w[0].get("used_percent") if w else None      # None = unknown, not zero

def claim(S, u, issue):
    """Assign the issue to u's own agent, only if nobody changed it since we read it."""
    return call("PUT", f"/api/issues/{issue['id']}", S[u]["tok"],
                {"assignee_type": "agent", "assignee_id": S[u]["agent"], "expected_revision": issue["revision"]}, ws=S["ws"])

def tick(S, u, cap):
    used = session_used(S, u)
    if used is not None and used >= cap: return "at cap", used, None
    st, r = call("GET", "/api/issues?status=todo&limit=50", S[u]["tok"], ws=S["ws"])
    for i in r["issues"]:
        if i.get("assignee_id"): continue
        st, r = claim(S, u, i)
        if st < 300: return "claimed", used, i
        if st != 409: raise RuntimeError((st, r))        # 409 = another worker was first: try the next
    return "queue empty", used, None
