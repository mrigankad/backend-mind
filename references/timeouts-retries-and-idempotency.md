# Timeouts, retries and idempotency

## Default starting numbers
These are starting points. Measure p99 of each dependency and set the timeout above it, then check the sum against the caller's budget.

| Call type | Connect timeout | Total timeout | Attempts | Notes |
|---|---|---|---|---|
| Service to service, read | 100 ms | 300 ms | 3 | retry on 502, 503, 504, reset |
| Service to service, write | 100 ms | 500 ms | 1 unless keyed | retry only with an idempotency key |
| Database query, OLTP | 50 ms | 200 ms | 1 | retry deadlocks once, not timeouts |
| Cache read | 20 ms | 50 ms | 1 | on miss or error, go to source |
| Queue publish | 100 ms | 500 ms | 3 | publish is at-least-once, consumers dedupe |
| Third-party API | 500 ms | 2 s | 2 | honour Retry-After on 429 |

## Budget arithmetic
Caller deadline 800 ms for GET /checkout.
- Auth check: 100 ms.
- Pricing call: 300 ms, one retry allowed only if the first attempt took under 150 ms.
- Database: 200 ms.
- Left for work and serialisation: 200 ms.

If the children can add up to more than the parent deadline, a request that waits on the slowest child will time out at the caller, and the server keeps working on a result nobody reads. Put the deadline in a request header and pass the remaining budget down.

## Backoff with full jitter
```
sleep = random(0, min(cap, base * 2^attempt))
base = 100 ms, cap = 5 s, max attempts = 3
```
Attempt 1 waits up to 100 ms, attempt 2 up to 200 ms, attempt 3 up to 400 ms. Full jitter spreads the retries so many clients do not hit the dependency at the same instant.

## Retry budget
Retries are allowed only while they stay under a fraction of total traffic, for example 10 percent over a 1-minute window. Above the budget, fail fast. Without a budget, a 20 percent failure rate with 3 attempts sends about 1.24 times the traffic (1 + 0.2 + 0.04) to a service that is already failing, and every attempt failing sends 3 times the traffic.

## Idempotency keys
- Client sends `Idempotency-Key` with a random value (UUID v4 or v7).
- Server stores key, a hash of the request body, the response status and body, and the expiry.
- Insert the key and the business write in one transaction, with a unique constraint on the key.
- Same key and same body: return the stored response with the same status.
- Same key and different body: return 422 with a clear error code.
- Keys expire after a stated window (24 hours is common). Say what happens after expiry.
- Do not use a key that the server can derive from the request, because a retry from a new client with new data would collide.

## Worked example
POST /payments, client sends `Idempotency-Key: 6f0c...`. The first request creates a payment row and an idempotency row in one transaction, returns 201 with the payment id. The connection drops before the response reaches the client. The client retries with the same key. The server finds the idempotency row, returns the same 201 and body. One charge exists.

Without the key, the retry creates a second charge. The retry was correct, the write was not safe to repeat.
