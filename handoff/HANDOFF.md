# Handoff: shared AI compute for a three-person team

Written 24 December 2026 for a new session that has not seen the earlier chat. It covers what to build, what was tested, and the code used to test it. It contains no passwords, tokens or login files.

**Labels:** *Tested* = run in the 24 December trial. *Read* = found in Multica's v0.17.3 source or docs, not run. *Assumed* = neither. Facts about hp-small and Cloudflare came from the homelab session and were not checked here.

## Contents

- `spec.md`: the current version 1 spec. The live copy is https://claude.ai/artifact/6oNK62WJuhc4WByjodkSiD
- `trial/`: the trial code to use. It ran against Multica v0.17.3.
- `original-trial/`: the first version of the trial, kept as a record. It has fixed `/tmp/trial` paths and ran on Multica's main branch at commit `ace6764`. Use `trial/` instead.

## Start here

1. Read `spec.md`, then section 6 below.
2. Do build step 1 (the real trial) before writing the worker. It settles the biggest unknowns: real Cloudflare Access, real Claude and Codex, the web interface's memory use, and pull requests without webhooks.
3. Then turn `trial/worker.py` and `trial/proxy/main.go` into real code. `worker.py` only shows the logic. `proxy/main.go` is short but close to usable.

Do not open issues or pull requests on the Multica repository without Hadrien's go-ahead.

## 1. What changed in the spec

- Multica is pinned to v0.17.3 and stays behind Cloudflare Access. Agents never run on hp-small.
- There is a new part, the local proxy, on each teammate's computer.
- Workers send usage to the team page, because Multica hides a private machine's usage from teammates.
- Release order is fixed: cancel the old run, clear the assignee, then claim.
- All three teammates must be Multica workspace admins.
- GitHub access uses our own GitHub App plus a branch rule. There are no webhooks in version 1.
- The game-file and cap rules, antpln's agreement and building on Multica are now listed as decided.

## 2. The trial

It ran two pretend teammates on one Linux machine, `a` (workspace owner) and `b` (member). Each had a daemon, a private agent and a stand-in `claude` program that prints the same kind of output as Claude Code, including usage. No real Claude or Codex allowance was used.

### Run it

It needs Linux, Docker, Go, git, Python 3, curl, openssl and root. control has no Docker, so run it elsewhere. It uses ports 18080, 18090, 19700 and 55432 on 127.0.0.1.

```bash
cd trial
bash run-server.sh          # builds Multica v0.17.3, starts Postgres and the server
. state/env.sh
python3 setup.py            # accounts, workspace, daemons, private agents
python3 test_core.py        # caps, usage privacy, claims, crash
python3 test_release.py     # release from a dead machine; one FAIL is expected here
python3 test_release.py admin   # same with b as admin; should pass
python3 test_proxy.py       # local proxy, WebSocket, revoked service token
bash stop.sh
```

- `state/` holds test tokens and the test database password. It is in `.gitignore`; never commit it. Delete it and run again for a clean start.
- The trial folder must be readable by the `trialuser` account that `run-server.sh` creates. A folder under `/root` won't work.
- *Not tested:* the part of `run-server.sh` that clones and builds Multica, because it ran here with programs built beforehand. The last line of `test_proxy.py`, which restarts `b`, was also added after its run.

### Results on v0.17.3

| Check | Result |
| --- | --- |
| Before the first run, usage is `null` | Pass |
| At 62% used with a 50% cap, the worker takes nothing | Pass |
| At 10% used, the other worker takes the task | Pass |
| A teammate, or the workspace owner, can't read a private machine's usage (404) | Pass |
| Two claims with the version number: one gets 200, one 409, and one run happens | Pass |
| The same race without the version number | Both claims succeed and **both machines run the task** |
| Machine killed mid-task, then back | Multica retries on the same machine |
| Release by the workspace owner | Pass, no duplicate run |
| Release by an ordinary member | **Fail:** cancelling gives 403, and the old machine runs the task again when it returns |
| Release by a workspace admin | Pass, no duplicate run |
| An admin assigns work to someone else's private agent | Refused (403), as wanted |
| Daemon and its WebSocket through the local proxy | Pass, against an imitation of Access |
| Service token revoked | New requests get 403, but **the open WebSocket stayed up** and Multica still showed the machine online |

Idle memory was about 69 MB for the server and 187 to 250 MB for Postgres. The web interface was not run, because the ready-made images could not be downloaded in the test environment.

## 3. Multica version and calls

Tested version: tag `v0.17.3`, commit `3c2aec8b4c038dd8c7dd0afe4885d64913f470f2`, server and CLI built from source. The official container images were not run. Set `MULTICA_IMAGE_TAG=v0.17.3`; the compose file defaults to `latest`.

Every call needs `Authorization: Bearer <that person's Multica token>` and `X-Workspace-ID: <workspace id>`.

| Action | Call |
| --- | --- |
| Find own machines | `GET /api/runtimes?owner=me` |
| Create the private agent | `POST /api/agents` with `name`, `runtime_id`, `visibility: "private"`, `max_concurrent_tasks: 1` |
| List the queue | `GET /api/issues?status=todo&limit=50`, then skip issues that have an `assignee_id` |
| Claim | `PUT /api/issues/{id}` with `assignee_type: "agent"`, `assignee_id`, `expected_revision` |
| Read own usage | `GET /api/runtimes/{id}/rate-limits` |
| See an issue's runs | `GET /api/issues/{id}/task-runs` |
| Cancel a run | `POST /api/tasks/{runId}/cancel` |
| Put a task back in the queue | `PUT /api/issues/{id}` with `assignee_type: null`, `assignee_id: null`, `status: "todo"`, `expected_revision` |
| Make someone an admin | `PATCH /api/workspaces/{ws}/members/{memberId}` with `role: "admin"` |

Assigning the issue to an agent is what starts the run. The CLI was used only for `multica --profile X login --token ...` and `multica --profile X daemon start --foreground --no-auto-update --device-name NAME`. `MULTICA_SERVER_URL` had the form `ws://host/ws`; through the local proxy it is `ws://127.0.0.1:19700/ws`.

### Surprises

- `expected_revision` is optional. Leave it out and duplicates happen silently. On 409, move on to the next task.
- Read the issue again after cancelling, so the version number is current.
- Clearing the assignee does not stop the old run. Cancel first.
- Claude Code refuses to run as root in the mode Multica uses, so the container needs a non-root user.
- Two daemons on one machine need different `--profile` names.
- Creating an issue with the same title as an open one gives 409 unless you send `allow_duplicate: true`.
- `POST /api/tasks/{id}/reassign` exists but accepts only queued runs. *Read.*
- After a machine drops, Multica waits up to 3 hours by default for it to return (`MULTICA_RUNTIME_RECONNECT_GRACE`). *Read.*

## 4. How usage is read

The worker reads both from Multica's `rate-limits` call, which returns this shape (*tested* with the stand-in):

```json
{"rate_limits": {"status": "...", "observed_at": "...", "windows": [
  {"kind": "session", "used_percent": 62, "window_minutes": 300, "resets_at": "...", "status": "..."},
  {"kind": "weekly", "used_percent": 40, "window_minutes": 10080, "resets_at": "...", "status": "..."}]}}
```

| | Claude | Codex |
| --- | --- | --- |
| Source | `rate_limit_event` lines in Claude Code's `stream-json` output | `account/rateLimits/read` on `codex app-server` |
| Fields | `rate_limit_info`: `status`, `rateLimitType`, `utilization` (0 to 1), `resetsAt`, `unifiedWindows.five_hour` and `.seven_day` | `primary` and `secondary`: `usedPercent`, `windowDurationMins` (300 or 10080), `resetsAt` |
| When | Only while a task runs | About 5 seconds after start, then every 10 minutes while idle |
| Status | *Tested* with stand-in output only | *Read* only, never run |

- **Missing:** `rate_limits` is `null`. That means unknown, not zero. Some Claude Code versions reportedly leave out `utilization` while the account is well under its limit, so this may be common.
- **Stale:** Multica keeps showing the old percentage after a window resets. Compare `resets_at` and `observed_at` with the current time. A reading whose `resets_at` has passed counts as unknown.
- **Unknown:** the spec's rule is to take one task, then cancel it if the first new reading is over the cap. Taking one task was tested. Cancelling on the new reading was not, and `worker.py` doesn't do it or check for stale readings.
- **Codex windows:** tell them apart by duration, not by the primary or secondary position.
- **API keys:** Multica skips the Codex check if `OPENAI_API_KEY` is set. Leave it unset in the container.
- **Delay:** the daemon sends usage at most every 30 seconds, so a cap can be overshot.

## 5. Decisions and open questions

### Decided

| Decision | Who and why |
| --- | --- |
| Build on Multica, with a separate worker | Hadrien. Multica covers the board, agents and reconnecting; a separate worker needs no change to it |
| Workers run while their owner sleeps | Hadrien |
| Any teammate reviews and merges | Hadrien |
| Version 1 is the shared queue, online status, usage and caps | Hadrien. Planning and ideas come later |
| Caps count all usage on the account, personal work included | Hadrien. The vendors report one total per account |
| Agents have no game files; reviewers check changes in the game | Hadrien. ReStreet2's tests need no game files |
| Multica stays behind Cloudflare Access | Hadrien |
| antpln is OK with the plan | Reported by Hadrien |

These are design proposals that Hadrien has not commented on one by one: 50% starting caps, the 30-minute release delay, the 2-minute wait for the machine that resets soonest, the 15 minutes on last-known settings, and all three teammates as admins.

### Rejected

- **Writing everything from scratch:** repeats what Multica already does.
- **A Multica pull request first:** quota-aware routing is still an open proposal ([issue 6650](https://github.com/multica-ai/multica/issues/6650)), so it could be slow. Small upstream changes can come later.
- **Pooling logins behind one proxy:** conflicts with the vendors' account rules.
- **Sharing machines in Multica to make usage visible:** it also lets teammates run work on that account.
- **Claiming without a version number:** caused duplicate runs in the trial.

### Open

- Whether running a teammate's queued tasks fits the Claude and OpenAI terms. It is a grey area, and nothing found clearly allows or forbids it. The third teammate should accept this before joining.
- Starting caps, the off-site backup destination and the email service for sign-in codes.
- How the next agent learns which branch to continue from after a release. Suggestion: name branches after the issue, and have the agent instructions check for that branch first. *Assumed.*
- Whether the Claude and Codex sign-ins last inside a container on Linux, Mac and Windows. *Assumed.*
- Whether one computer per person means one Linux laptop, one Mac and one Windows machine. That is a reading of Hadrien's message.

## 6. Answers to the homelab session's points

**Local proxy (point 2): yes, use it.** No built-in way to add Access headers was found in the daemon. The proxy in `trial/proxy/main.go` carried the API, the WebSocket and a full task, against an imitation of Access and never real Cloudflare. It refuses to listen on anything but a loopback address. Two cautions:

- Anything in the container can use the proxy, agents included. If the proxy runs as the same user as the agents, they can also read the service token file. Run it as a separate user.
- Revoking the service token did not close an open WebSocket in the test. To remove someone, also revoke their Multica token and membership, then restart the Multica server. Check how real Cloudflare behaves; the restart step is *assumed* to be enough.

**GitHub webhooks (point 4): the design doesn't depend on them.** Claims, caps, usage and release never touch GitHub. Only pull request cards on the board do. Without webhooks:

- With the GitHub App, a pull request probably won't appear on its own. Paste its address under **Add → Pull request** on the issue. The docs describe this for repositories without the App, so test it with the App in step 1. `multica issue pull-requests link` won't help, because it needs a pull request Multica already knows. Linked ones are refreshed when viewed and periodically. *Read.*
- Multica's automatic sync through a local `gh` login works only for repositories that don't use the App. *Read.*
- Moving an issue to Done after a merge may not happen by itself. Check this in step 1, and do it by hand if needed.
- If that proves annoying, add a hostname that exposes only `/api/webhooks/github`. Multica checks each delivery against the webhook secret.

**GitHub access (point 7): use our own GitHub App with Managed Bot identity, limited to ReStreet2.**

- It keeps personal GitHub logins out of the containers, and any teammate can approve because the bot is the author. With a personal login, GitHub doesn't let authors approve their own pull requests.
- It needs `GITHUB_APP_SLUG`, `GITHUB_APP_ID`, `GITHUB_APP_CLIENT_ID`, `GITHUB_APP_CLIENT_SECRET`, `GITHUB_APP_PRIVATE_KEY` and `GITHUB_WEBHOOK_SECRET`. The docs require the last one to connect the App, even if no webhook is delivered. *Read.*
- Permissions: write for Contents and Pull requests; read for Metadata, Checks and Commit statuses. Leave out Workflows and Actions write.
- **It does not prevent merging.** Write access to Contents is enough to merge. antpln should add a branch rule on `main` that requires a pull request and one approval, with no bypass for the App. The repository's current protection could not be read from here.

**Points that conflict with the design or need care**

- **Release needs admins.** An ordinary member can't cancel someone else's run, and without that the task runs twice.
- **The team page can't read usage from Multica.** Each worker has to send its own, so the page needs one token per worker as well as the Access login for people.
- **WebSockets:** sending `/ws` and `/api/daemon/ws` (and `/collab` if used) straight to the backend matches what was found here. The cloudflared path rules are untested.
- **Rate limits:** behind cloudflared, set `RATE_LIMIT_TRUSTED_PROXIES`, or all users may share one limit. Set `FRONTEND_ORIGIN` and `CORS_ALLOWED_ORIGINS` to the public address. *Read.*
- **Licence:** Multica is free inside one organization. Hosting it for outsiders needs a commercial licence, which matters if this is later opened to other teams.
- `ACCESS_ALLOWED_EMAILS`, `DO_NOT_TRACK=1`, a free `BACKEND_PORT`, memory limits and one service token per teammate all fit the design.
