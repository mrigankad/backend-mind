---
name: backend-mind
description: |
  Makes the agent think like a strong backend engineer before and while it writes service code: data model first, contracts before code, idempotent writes, timeouts, retries with backoff and jitter, stated consistency, pagination and limits, observability from day one, per-endpoint authz, input validation, secrets, capacity math and backward-compatible migrations.
  Includes a checker that reviews a backend design doc for each of those items and for red-flag phrases, and scores it out of 100.
  Use when someone says "backend design", "service design", "design review for the API", "how should I build this endpoint", "is this design sound", "capacity plan", or asks for a design doc before a backend change.
metadata:
  version: "1.0.0"
---

# Backend mind

## Why it exists
Most backend incidents are not clever bugs. They are a missing timeout, a retry that doubled a charge, a list endpoint that returned 400,000 rows, an admin route nobody checked, or a migration that renamed a column while an old version was still running. A strong backend engineer asks the same boring questions every time, in the same order, before the first handler is written. This skill makes the agent ask them.

The thinking has three parts:
- **Shape first.** The data, the contract and the failure modes are decided before the code. Code is the last thing that gets decided.
- **Every call can fail.** Each network hop, database query and queue publish has a timeout, a retry policy and a plan for when it still fails.
- **Numbers, not adjectives.** Load, payload size, storage growth, and latency are written as figures with a method behind them.

## Working rules
- Scope gate first: name the service, the endpoints or jobs in scope, the expected load, and the data it stores. If any of these is unknown, write it as an open question with an owner. Do not guess a load figure silently.
- Decisions are numbered (D1, D2, ...) so a reviewer can point at one.
- Every claim about performance, capacity or safety carries its basis: the calculation, the measurement, or the named assumption.
- Do not add a feature, queue, cache or service that the problem does not need. Subtract before adding.
- The output is a design, a review, or a code change with its design attached. A design is never a list of technologies.

## How to work
1. **Scope gate.** Write the problem in two sentences, the list of endpoints or jobs, the users or callers, and the stated load. Stop and ask if the load or the owner of the data is missing.
2. **Model the data.** List entities, keys, ownership, lifecycle states, and invariants (for example, "one active subscription per account"). Check the model against the top five read and write paths.
3. **Write the contract.** Request and response shapes, status codes, error codes, pagination, and auth per operation. Keep it in a file the consumers can read before any code exists.
4. **Walk the failure table.** For each dependency and each write, fill in timeout, retry policy, idempotency key, and the behaviour when the call still fails.
5. **Do the capacity math.** Peak QPS, payload size, bandwidth, row size times rows per day times retention. Write the numbers next to the decision they drive.
6. **Plan the rollout.** Migrations in expand and contract steps, feature flags, and the rollback path.
7. **Check and fix.** Run `python scripts/check_backend_design.py design.md` on the design doc. Fix every FAIL. Decide on each WARN and write one sentence on why it stays. Run again until there are no FAILs and the score is at least 90.
8. **Return the design with the check output** and the status line.

## Output spec
A design doc with these sections, in this order:
- **Problem and scope**: two sentences, endpoints or jobs, callers, stated load.
- **Data model**: entities, keys, invariants, retention.
- **Contract**: operations, auth per operation, pagination, error shape, idempotency rules.
- **Dependencies and failure**: a table with timeout, retry policy, and fallback per dependency.
- **Consistency**: transaction boundaries, isolation level, staleness allowed in numbers.
- **Capacity**: peak QPS, payload size, bandwidth, storage per year.
- **Observability**: log fields, RED metrics per route, trace spans, alert names.
- **Security**: authn method, authz rule per endpoint, validation rules, secret locations.
- **Rollout**: migration steps, flags, rollback.
- **Decisions and open questions**: numbered, with owner for each open question.
- **Check**: checker score and each WARN kept, with the reason.

The same content must name every item the checker looks for. A design that has a section but no numbers fails the check.

## 1. Model the data before the endpoints
Trigger: any feature that stores state.
Do: write entities, primary keys, owners, lifecycle states and invariants in a table. Only then list endpoints.
Good: "Order (id, account_id, status in draft, placed, paid, shipped, cancelled). Invariant: an order moves forward only."
Bad: "We will have POST /orders and a status field" with no states and no owner.

## 2. Contracts before code
Trigger: two services talk, or a client and a server will be built in parallel.
Do: write the request and response schema, the error codes and the status codes. Get the consumer to read it. Implement against it.
Good: the OpenAPI file is merged, and the handler tests are generated from it.
Bad: the handler ships first, and the consumer reads the code to learn the shape.

## 3. Every write is idempotent
Trigger: any POST, PUT or job that creates, charges, sends, or changes a counter.
Do: accept an idempotency key, store it with a unique constraint in the same transaction as the write, and return the stored response on a repeat. Say how long keys live (for example, 24 hours).
Good: a retried POST /payments with the same key returns the first 201 and creates one charge.
Bad: "We retry on timeout" with no key, so the charge happens twice.

## 4. Every outbound call has a timeout
Trigger: any HTTP call, database query, cache read, queue publish or lock acquisition.
Do: set a connect timeout and a total timeout. Derive the child timeout from the caller's deadline so the sum of child timeouts fits inside the parent budget.
Good: caller deadline 800 ms, pricing call 300 ms, database 200 ms, leaves 300 ms for work.
Bad: the HTTP client default, which is often infinite, or "we will tune it later".

## 5. Retry with backoff and jitter, only what is safe
Trigger: transient failures such as timeouts, 429, 502, 503 and connection resets.
Do: exponential backoff starting at 100 ms, capped at 5 s, with full jitter, at most 3 attempts in total, and a retry budget (for example, retries stay under 10% of requests). Retry only idempotent operations, or ones with a key.
Good: attempts at about 100 ms, 200 ms, then give up, each with random jitter up to the step.
Bad: a loop that retries at once and forever, which turns a brief outage into a retry storm.

## 6. State the consistency choice
Trigger: data written to two places, or a read that follows a write.
Do: name the transaction boundary, the isolation level, and how stale a read may be, in seconds. Say what happens if the second write fails (outbox, saga, or compensating action).
Good: "Order and outbox row commit in one transaction. Search index lags up to 5 s. Read-your-writes on GET /orders/{id} from the primary."
Bad: "Eventually consistent" with no number and no repair path.

## 7. Paginate and cap everything
Trigger: any list, search, export, batch input or request body.
Do: keyset (cursor) pagination, default page size 50, maximum 200, reject larger requests with 400. Cap request bodies (for example, 1 MB) and batch items (for example, 100). Exports run as jobs that return a download link.
Good: GET /orders?limit=50&cursor=... returns next_cursor, and limit=5000 returns 400.
Bad: SELECT * with no LIMIT behind a list endpoint that grows with the business.

## 8. Logs, metrics and traces from day one
Trigger: any new service, route or job.
Do: structured JSON logs with request id, trace id, route, status and duration. RED metrics per route: request rate, error rate, duration histogram. Trace spans on every outbound call. Propagate trace context across queues.
Good: alert "checkout p95 above 400 ms for 10 min" is backed by a histogram that exists today.
Bad: "We will add monitoring before launch", with no metric named.

## 9. Authorise every endpoint explicitly
Trigger: any route, RPC method or job entry point.
Do: declare who may call it and at which resource scope. Check ownership at query time (the order belongs to the caller's account), not only the role. Deny by default. Keep admin routes on a separate router with their own checks.
Good: GET /orders/{id} returns 404 when the order belongs to another account, and the test covers it.
Bad: "Authenticated users can read orders" with no ownership check, so any user reads any order by id.

## 10. Validate input at the edge and keep it typed
Trigger: any data that crosses into the process: body, query, header, file, message.
Do: validate types, lengths, enums and ranges. Reject unknown fields on writes. Never take ownership ids (account_id, tenant_id) from the client body.
Good: amount is an integer between 1 and 10,000,000, currency is one of three enums, unknown fields return 422.
Bad: amount is a free string and the server trusts account_id from the body.

## 11. Secrets live outside code and logs
Trigger: any credential, token, key, certificate or connection string.
Do: load from a secret store or an environment variable injected at deploy. Rotate on a stated schedule. Redact in logs and error messages. Scan the repo for committed secrets before merge.
Good: DB password comes from the secret store, rotates every 90 days, and never appears in a log line.
Bad: a connection string in a config file committed to the repo.

## 12. Do the capacity math before the design is locked
Trigger: any design with a stated user count, request volume, or data growth.
Do: peak QPS = daily requests / 86,400 times a peak factor (3 to 5 for consumer traffic). Bandwidth = QPS times payload size. Storage per year = rows per day times row bytes times 365, plus indexes (add 50 percent as a rough rule). Write the figure next to the decision it drives.
Good: 2 million requests a day gives about 23 average QPS, about 116 at peak factor 5, so one service instance is not enough.
Bad: "It should scale fine."

## 13. Migrations are backwards compatible
Trigger: any schema change, contract change, or message format change.
Do: expand (add nullable column, new endpoint field, new topic), migrate (backfill, dual write behind a flag), then contract (drop, after two releases and no readers). Never rename a column in the same release that switches the code.
Good: add `display_name`, backfill in batches of 1,000, switch reads behind a flag, drop `name` two releases later.
Bad: ALTER TABLE ... RENAME COLUMN in the same deploy as the code that reads it.

## 14. Design the failure path next to the happy path
Trigger: any design with a dependency.
Do: for each dependency decide one behaviour when it is down: fail the request, serve stale data with a max age, use a default, or queue the work. Write the choice in the failure table.
Good: recommendations service down means the product page shows no recommendations and logs a warning. Checkout is not affected.
Bad: a design with a happy-path sequence diagram and no failure column.

## 15. Bound concurrency and queues
Trigger: worker pools, consumers, background jobs, thread pools.
Do: cap in-flight work per instance, bound every queue, send failed messages to a dead-letter queue after N attempts (for example, 5), and alert when the dead-letter queue grows.
Good: 32 workers, queue bound 1,000, dead-letter after 5 attempts, alert at 10 messages in 5 min.
Bad: an unbounded in-memory queue that grows until the process runs out of memory.

## 16. Explain the number
Trigger: any performance or reliability claim in a design, review or PR.
Do: write the value, the method, the environment, the sample size and the date. Latency is a percentile, not an average.
Good: "p95 180 ms at 300 QPS, 10-minute run on staging with production-sized data, 2026-11-02."
Bad: "It is fast enough."

## Questions this role asks before coding
- What is the unit of data, and what is one row in plain words?
- Which write must never happen twice, and what key stops it?
- Which call has no timeout today, and what is its budget?
- Who is allowed to call this, and how is ownership checked?
- What is the peak QPS, the largest payload, and the storage after one year?
- If this dependency is down for 10 minutes, what do users see?
- Can the old version of the code still run against the new schema?
- What do we log, measure and alert on before the first user arrives?

## Red flags
- A design with no timeout, no retry policy, or "retry until it works".
- POST or job with side effects and no idempotency key.
- A list endpoint with no limit, no cursor, or "return everything".
- An authorisation section that says only "requires login".
- Secrets in a config file, a URL, or a log example.
- "Eventually consistent" with no staleness number.
- "Scales infinitely", "no bottleneck", "we will optimise later" with no load figure.
- A migration that renames or drops in the same release as the code change.
- Performance written as "fast", "snappy" or "instant".
- No failure path for any dependency.

## When not to act
- The change is a one-line fix with no new state, call, or endpoint. Note the concern and move on.
- The service is a throwaway script that runs once and is not deployed. Skip the capacity and rollout sections.
- The user only asks for a naming opinion or a library choice. Answer the question. Do not produce a full design.
- The load is unknown and the owner cannot be reached. Write the design with the figure as a labelled assumption, and mark the decision as blocked on it.

## What to return
- The design doc in the output spec order, or the review with the numbered findings.
- The checker score, for example "Score: 92/100", and each WARN kept with one sentence on why.
- The list of open questions with owners.
- One status line: `DONE`, `DONE_WITH_CONCERNS` (name each concern), or `BLOCKED` (name the missing input).

## References
- `references/design-doc-checklist.md`: the item-by-item checklist the checker enforces, with what a good answer looks like.
- `references/timeouts-retries-and-idempotency.md`: default numbers, retry tables, idempotency key rules and worked examples.
- `references/capacity-math.md`: formulas, a worked example for QPS, bandwidth and storage, and how to state the assumptions.
- `scripts/check_backend_design.py`: dependency-free checker for a design markdown file. Samples are in `scripts/examples/`.
