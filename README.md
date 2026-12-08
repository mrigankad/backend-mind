<p align="center"><img src="assets/logo.png" width="88" alt="backend-mind logo"></p>
<h1 align="center">backend-mind</h1>
<p align="center">How a strong backend engineer thinks: data model first, idempotent writes, timeouts and retries, capacity math, observability.</p>
<p align="center"><a href="https://github.com/mrigankad/backend-mind/releases"><img src="https://img.shields.io/github/v/release/mrigankad/backend-mind?color=111111&label=release" alt="release"></a> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-111111" alt="MIT"></a> <img src="https://img.shields.io/badge/python-3.8%2B-111111?logo=python&logoColor=white" alt="python"> <img src="https://img.shields.io/badge/Claude%20Code-skill-111111?logo=anthropic&logoColor=white" alt="Claude Code skill"></p>
<p align="center"><img src="assets/hero.png" alt="backend-mind"></p>
## What it does
Makes the agent think like a strong backend engineer before and while it writes service code: data model first, contracts before code, idempotent writes, timeouts, retries with backoff and jitter, stated consistency, pagination and limits, observability from day one, per-endpoint authz, input validation, secrets, capacity math and backward-compatible migrations. Includes a checker that reviews a backend design doc for each of those items and for red-flag phrases, and scores it out of 100. Use when someone says "backend design", "service design", "design review for the API", "how should I build this endpoint", "is this design sound", "capacity plan", or asks for a design doc before a backend change.

## How it works
1. **Scope gate.** Write the problem in two sentences, the list of endpoints or jobs, the users or callers, and the stated load. Stop and ask if the load or the owner of the data is missing.
2. **Model the data.** List entities, keys, ownership, lifecycle states, and invariants (for example, "one active subscription per account"). Check the model against the top five read and write paths.
3. **Write the contract.** Request and response shapes, status codes, error codes, pagination, and auth per operation. Keep it in a file the consumers can read before any code exists.
4. **Walk the failure table.** For each dependency and each write, fill in timeout, retry policy, idempotency key, and the behaviour when the call still fails.
5. **Do the capacity math.** Peak QPS, payload size, bandwidth, row size times rows per day times retention. Write the numbers next to the decision they drive.
6. **Plan the rollout.** Migrations in expand and contract steps, feature flags, and the rollback path.
7. **Check and fix.** Run `python scripts/check_backend_design.py design.md` on the design doc. Fix every FAIL. Decide on each WARN and write one sentence on why it stays. Run again until there are no FAILs and the score is at least 90.
8. **Return the design with the check output** and the status line.

## Install
```sh
git clone https://github.com/mrigankad/backend-mind ~/.claude/skills/backend-mind
```
Restart Claude Code, then ask for it by name or run `/backend-mind`.

## Check the output
Every run ends with a checker pass. You can also run it yourself, no dependencies:
```sh
python scripts/check_backend_design.py scripts/examples/design.bad.md
```

## The rules (16)
| # | Rule |
|---|---|
| 1 | Model the data before the endpoints |
| 2 | Contracts before code |
| 3 | Every write is idempotent |
| 4 | Every outbound call has a timeout |
| 5 | Retry with backoff and jitter, only what is safe |
| 6 | State the consistency choice |
| 7 | Paginate and cap everything |
| 8 | Logs, metrics and traces from day one |
| 9 | Authorise every endpoint explicitly |
| 10 | Validate input at the edge and keep it typed |
| 11 | Secrets live outside code and logs |
| 12 | Do the capacity math before the design is locked |
| 13 | Migrations are backwards compatible |
| 14 | Design the failure path next to the happy path |
| 15 | Bound concurrency and queues |
| 16 | Explain the number |

Full rules with examples are in [SKILL.md](SKILL.md).

## Repo layout
| Path | What |
|---|---|
| `SKILL.md` | the skill Claude loads |
| `references/capacity-math.md` | capacity math |
| `references/design-doc-checklist.md` | design doc checklist |
| `references/timeouts-retries-and-idempotency.md` | timeouts retries and idempotency |
| `scripts/check_backend_design.py` | output checker |

## Part of a set
One of a family of Claude Code skills that ship with a checker and a designed README. See also [humanize](https://github.com/mrigankad/humanize).

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
[MIT](LICENSE)
