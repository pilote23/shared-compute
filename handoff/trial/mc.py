"""Minimal client for the Multica API, plus helpers that start and kill the test daemons.
STATE (default ./state) holds test-only tokens and logs. Never commit it."""
import json, os, signal, subprocess, time, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.environ.get("STATE", os.path.join(HERE, "state"))
BIN = os.environ.get("BIN", os.path.join(HERE, "bin"))
SERVER = "http://127.0.0.1:18080"
_op = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def call(method, path, tok=None, body=None, ws=None, base=SERVER):
    h = {"Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    if ws: h["X-Workspace-ID"] = ws
    data = None if body is None else json.dumps(body).encode()
    try:
        with _op.open(urllib.request.Request(base + path, method=method, headers=h, data=data), timeout=20) as r:
            t = r.read(); return r.status, (json.loads(t) if t else None)
    except urllib.error.HTTPError as e:
        t = e.read().decode()
        try: return e.code, json.loads(t)
        except ValueError: return e.code, t[:300]

def load(): return json.load(open(STATE + "/state.json"))
def save(s): json.dump(s, open(STATE + "/state.json", "w"))
def usage(u, five, week=0.2, reset5h=9000, secs=2):
    json.dump(dict(five=five, week=week, reset5h=reset5h, secs=secs), open(f"{STATE}/{u}/home/usage.json", "w"))
    os.chmod(f"{STATE}/{u}/home/usage.json", 0o644)
def env(u, server):
    return {"HOME": f"{STATE}/{u}/home", "PATH": f"{STATE}/{u}/bin:/usr/bin:/bin", "SHELL": "/bin/sh",
            "NO_PROXY": "localhost,127.0.0.1", "MULTICA_SERVER_URL": server, "MULTICA_DAEMON_ID": f"trial-{u}", "DO_NOT_TRACK": "1"}
def _drop():
    import pwd; p = pwd.getpwnam(os.environ.get("TRIAL_USER", "trialuser")); os.setgroups([]); os.setgid(p.pw_gid); os.setuid(p.pw_uid)
def cli(u, *args, server=SERVER):
    return subprocess.run([BIN + "/multica", "--profile", u, *args], env=env(u, server), cwd=f"{STATE}/{u}/home", preexec_fn=_drop, capture_output=True, text=True, timeout=60)
def start_daemon(u, server="ws://127.0.0.1:18080/ws"):
    p = subprocess.Popen([BIN + "/multica", "--profile", u, "daemon", "start", "--foreground", "--no-auto-update", "--device-name", f"machine-{u}"],
        env=env(u, server), cwd=f"{STATE}/{u}/home", preexec_fn=_drop, stdin=subprocess.DEVNULL,
        stdout=open(f"{STATE}/{u}/daemon.log", "a"), stderr=subprocess.STDOUT, start_new_session=True)
    open(f"{STATE}/{u}/daemon.pid", "w").write(str(p.pid)); return p.pid
def kill_machine(u):
    """Like pulling the plug: the daemon and its agents die at once."""
    try: os.kill(int(open(f"{STATE}/{u}/daemon.pid").read()), signal.SIGKILL)
    except (OSError, ValueError): pass
    subprocess.run(["pkill", "-9", "-f", f"{STATE}/{u}/bin/claude"])
def ran(u):
    try: return [l.split()[0] for l in open(f"{STATE}/{u}/home/ran.log")]
    except FileNotFoundError: return []
def new_issue(S, title): 
    st, i = call("POST", "/api/issues", S["a"]["tok"], {"title": title, "status": "todo", "allow_duplicate": True}, ws=S["ws"]); assert st < 300, (st, i); return i
def runs(S, issue_id, who="a"):
    names = {S[u]["agent"]: u for u in "ab"}
    return [(r["status"], r.get("failure_reason"), names[r["agent_id"]], r["id"]) for r in call("GET", f"/api/issues/{issue_id}/task-runs", S[who]["tok"], ws=S["ws"])[1]]
def wait(cond, secs, step=0.5):
    end = time.time() + secs
    while time.time() < end:
        v = cond()
        if v: return v
        time.sleep(step)
    return cond()
