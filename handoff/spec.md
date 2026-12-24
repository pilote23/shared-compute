# Version 1 spec: shared AI compute

Dec 24, 2026 · @Hadrien

Three teammates share one task queue. Each person’s machine takes work from it, using its owner’s Claude and Codex logins, until that person’s cap is reached. [Multica](https://github.com/multica-ai/multica) provides the board and runs the agents. We build a small worker, a local proxy and a team page.

## Scope

**In version 1**

- A shared queue that any teammate can add to
- Who is online and ready to work
- Everyone’s 5-hour and weekly usage
- Personal caps, for Claude and Codex separately
- Automatic work while the owner is away or asleep
- Review and merge by any teammate

**Later:** agentic planning, a space for ideas, automatic in-game checks, and support for other teams. Multica already has shared docs and planning agents, so those can be tried without waiting for us.

## How it works

| Part | Runs on | Does | Who makes it |
| --- | --- | --- | --- |
| Multica server and database | hp-small | Board, queue, run history, accounts | Multica v0.17.3, unchanged |
| Team page | hp-small | Shows online status and usage, stores caps and release requests | Us |
| Multica daemon | Each teammate’s computer | Starts Claude Code or Codex for a task | Multica v0.17.3, unchanged |
| Worker | Each teammate’s computer | Checks the cap, takes a task, sends usage to the team page | Us |
| Local proxy | Each teammate’s computer | Gets the daemon and worker through Cloudflare Access | Us |

The code is written on control. No agents run on hp-small, because it also holds the tunnel and unrelated services.

A task goes through these steps:

1. A teammate adds a task to the shared queue and leaves it unassigned.
2. Each worker checks whether its owner has allowance left under the cap.
3. One worker takes the task and assigns it to its owner’s own agent.
4. The agent works on a branch, pushes as it goes and opens a pull request.
5. Any teammate reviews and merges it. Agents never merge.
6. If changes are needed, the reviewer adds a comment, clears the assignee and moves the task back to Todo. Any worker can then take it.

Each person’s agent stays private in Multica, so teammates can’t start work on someone else’s account. This holds even for workspace admins.

Private agents also hide their owner’s usage from teammates. That is why each worker sends its owner’s usage to the team page.

### Caps on the team page

- The page knows who is calling from the Cloudflare login for people, and from a separate token for each worker. People can change only their own settings.
- Workers fetch their settings before every claim. If the page can’t be reached, a worker uses its last settings for 15 minutes, then takes nothing new.
- The page never holds a Multica, Claude or Codex login.

## Worker rules

### Caps

- Each person sets four caps: 5-hour and weekly, for Claude and for Codex. The suggested starting value is 50% for all four.
- A cap can be changed for the current 5-hour window only. It goes back to normal at the reset.
- The cap applies to total account usage, including the owner’s own work. The vendors report one percentage for the whole account, not one per project.
- At the cap, the worker takes nothing new. A running task is allowed to finish, so usage can end above the cap.
- Everyone has a pause button and can choose the hours when their worker may run.

### Usage readings

- **Codex** can be read while idle.
- **Claude** updates mainly while a task runs, so a reading can be out of date. The team page shows the age of every reading.
- When a reading is missing, or its window has reset, the worker takes one task only. If the first new reading is already over the cap, it cancels that task.

### Choosing and taking a task

- Workers take the highest priority first, then the oldest. Each machine runs one task at a time.
- A label can limit a task to Claude or to Codex. Without one, either can take it.
- When several machines could take a task, the one whose allowance resets soonest goes first. The others wait up to two minutes.
- The worker sends the task’s version number when it claims it. If another worker got there first, Multica refuses the claim.

### When a machine disconnects

- If it comes back, Multica retries the interrupted task on the same machine.
- After 30 minutes offline, the team page offers a **Release task** button to any teammate.
- The next worker that can take a released task first cancels the old run, then clears the assignee and claims the task. It continues from the last pushed branch.
- Cancelling comes first because otherwise the old machine runs the task again when it returns.
- All three teammates must be workspace admins in Multica. An ordinary member is refused when cancelling someone else’s run.

### Online status

| Status | Meaning |
| --- | --- |
| Ready | Connected, under the cap and inside the allowed hours |
| Working | Running a task |
| At cap | Connected, but waiting for a reset |
| Paused | Paused by its owner or outside the allowed hours |
| Offline | Asleep, off or disconnected |

## Security

Multica gives agents the full access of the user account they run under, as its [security page](https://github.com/multica-ai/multica/blob/main/apps/docs/content/docs/security-model.mdx) explains. Version 1 limits that in these ways:

- **Containers:** the daemon, the worker and the agents run in a Linux container on every machine, as a non-root user. Only their own work folder is shared with the computer.
- **Logins:** each person signs in to Claude and Codex inside their own container. Those logins never go to the HP server or to teammates.
- **GitHub:** agents use our own GitHub App, which antpln installs on ReStreet2 only. The App’s write access could technically allow a merge, so ReStreet2 also needs a branch rule that requires a pull request and one approval.
- **Game files:** they stay out of the container. Agents run the repository’s tests, which need no game files, and the reviewer checks the change in the game.
- **People:** Multica and the team page sit behind Cloudflare Access, which allows only the three teammates’ email addresses. Multica’s own login stays on, limited with `ACCESS_ALLOWED_EMAILS`.
- **Daemons and workers:** each teammate has their own Cloudflare service token. The local proxy adds it to every request and listens only inside that container.
- **Removing someone:** revoke both the service token and the Multica token, then restart the Multica server. In a test, an open connection survived when only the service token was revoked.
- **Webhooks:** version 1 has no GitHub webhooks, so nothing bypasses Cloudflare Access.
- **Backups:** hp-small saves a copy of the database every night. A second copy goes off-site, and its destination is still to be chosen.

## Subscription rules

Running tasks that a teammate queued is a grey area, and everyone should accept that risk before joining.

- [Anthropic](https://www.anthropic.com/legal/consumer-terms) and [OpenAI](https://openai.com/policies/row-terms-of-use/) both forbid making your account available to others.
- Claude’s advertised limits assume [“ordinary, individual usage”](https://code.claude.com/docs/en/legal-and-compliance).
- Both vendors document unattended runs on your own computer, for [Claude](https://code.claude.com/docs/en/desktop-scheduled-tasks) and [Codex](https://learn.chatgpt.com/docs/automations).

The design keeps every login with its owner, and each machine picks its own work under its owner’s rules. This lowers the risk but doesn’t remove it.

## Build order

| Step | What we do | Done when |
| --- | --- | --- |
| 1. Real trial | Install Multica on hp-small and connect one computer through Cloudflare Access | One Claude and one Codex task each produce a pull request, both show usage, the daemon stays connected, and a revoked token loses access |
| 2. Worker | Caps, claiming, pause and allowed hours | A worker over its cap takes nothing, and two workers never run the same task |
| 3. Team page | Status, usage and cap settings | Each teammate sees everyone’s status and usage, but can change only their own caps |
| 4. Recovery | Release and continue from the branch | A task from a switched-off machine is finished by another, with no duplicate run |
| 5. Whole team | Connect all three computers for one week | Each person’s usage stays near their cap, and unused allowance is lower than the week before |

### Tested so far

Trials on 24 December 2026 used Multica v0.17.3, two pretend teammates, stand-in agents and an imitation of Cloudflare Access.

- **Worked:** the 5-hour cap check, claims without duplicates, a retry after a machine was killed, releasing a task to another machine, and the daemon and its WebSocket through the local proxy.
- **Not tested:** real Claude and Codex runs, real Cloudflare, Multica’s web interface, the container setup and the GitHub App.

### To check in step 1

- [ ] hp-small has enough memory with limits set. The nearly empty test server and database used about 320 MB, without the web interface.
- [ ] Path rules send `/ws` and `/api/daemon/ws` straight to the Multica backend.
- [ ] The daemon stays connected overnight through the local proxy and Cloudflare Access, including its WebSocket.
- [ ] A revoked service token and Multica token lose access, including connections that were already open.
- [ ] Claude and Codex can both sign in and stay signed in inside the container.
- [ ] The GitHub App can open a pull request on ReStreet2 but can’t merge it.
- [ ] Pull requests show up on the board without webhooks.
- [ ] Sign-in codes arrive by email, through Resend or SMTP.

## Decisions

| Decided | Why |
| --- | --- |
| Build on Multica, with our own worker beside it | It already covers the board, agents, accounts and reconnecting |
| Caps count all account usage, including the owner’s own work | The vendors report only one total per account |
| Agents don’t get the game files in version 1 | The setup stays simpler, and in-game checks need a graphics chip |
| Workers run while their owner sleeps, and any teammate can merge | Hadrien’s answers of 24 December 2026 |
| Multica stays behind Cloudflare Access | Hadrien’s decision |
| antpln agrees to the plan | Hadrien confirmed this on 24 December 2026 |

### Still open

| Question | Suggested answer |
| --- | --- |
| What starting caps should each person use? | 50% for all four |
| Where does the off-site backup go? | Anywhere outside the physical host that runs hp-small |
| Which email service sends sign-in codes? | Resend or an SMTP account the team already has |
| Has the third teammate accepted the subscription risk? | Ask before they connect a computer |

Multica is free to use inside one organization. Hosting it for people outside needs a [commercial licence](https://github.com/multica-ai/multica/blob/main/LICENSE), which matters if this grows beyond the team. The worker and the team page are our own code, so we choose their licence.
