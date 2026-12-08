# Design: order service

## Problem and scope
Customers place orders and look up their status. The order service owns orders and their line items. Callers are the web checkout and the mobile app. Expected load is 2,000,000 requests a day, 80 percent reads, with peak factor 5.

## Data model
- Order: primary key `id` (uuid), `account_id`, `status` with lifecycle draft, placed, paid, shipped, cancelled.
- OrderLine: primary key `id`, `order_id`, `sku`, `quantity`.
- Invariant: an order moves forward only. At most one open cart per account.
- Retention: orders kept 7 years for tax. Idempotency keys kept 24 hours.

## Contract
- POST /v1/orders creates an order. Returns 201 with the order and a Location header. Errors use problem+json with an `errors[]` array of code and field.
- GET /v1/orders/{id} returns one order. 404 when the order belongs to another account.
- GET /v1/orders?limit=50&cursor=... lists the caller's orders. Default page size 50, maximum 200, keyset pagination on `created_at` and `id`, returns `next_cursor`.
- Status codes used: 200, 201, 400, 401, 403, 404, 409, 422, 429, 503.

## Idempotency
Every POST takes an `Idempotency-Key` header. The key and a hash of the body are stored in the same transaction as the order, under a unique constraint. A repeat with the same key returns the stored 201. A repeat with a different body returns 422. Keys expire after 24 hours.

## Dependencies and failure
| Dependency | Timeout | Retry | Fallback |
|---|---|---|---|
| Pricing service | connect 100 ms, total 300 ms | 2 attempts, backoff 100 ms, jitter, retry on 503 only | fail the request with 503 and Retry-After |
| Inventory service | connect 100 ms, total 300 ms | 1 attempt, read only | show order as held, reconcile in a job |
| Primary database | total 200 ms | 1 retry on deadlock | fail with 503 |
| Search index | total 50 ms | none | serve stale list from replica, max age 5 s |

Deadline for POST /v1/orders is 800 ms passed down as a header. Children must fit inside it. Circuit breaker opens after 50 percent errors over 20 calls in 30 s, and half-opens after 30 s.

## Consistency
Order and outbox row commit in one transaction at isolation read committed. A relay publishes the outbox to the queue, bounded at 10,000 messages, with 32 workers and dead-letter after 5 attempts. Search index lags up to 5 s behind the primary. Read-your-writes on GET /v1/orders/{id} reads from the primary.

## Capacity
- Average QPS: 2,000,000 / 86,400 = about 23. Peak QPS at factor 5: about 116.
- Payload: 6 KB per read response, 2 KB per write request.
- Bandwidth at peak: about 0.6 MB/s.
- Storage: 400,000 orders a day at 1.2 KB, about 175 GB a year, about 260 GB with indexes.
- Load test on staging: 250 QPS per instance at p95 280 ms. Two instances plus headroom.

## Observability
- Logs: JSON with request id, trace id, route, status, duration, account id hashed.
- Metrics: RED per route. Histogram order_create_duration_seconds.
- Traces: span on each pricing and inventory call, trace context on the outbox message.
- Alerts: checkout p95 above 400 ms for 10 min. Error rate above 1 percent for 5 min.

## Security
- Authentication: bearer JWT from the identity provider, scopes `orders:read` and `orders:write`.
- Authorisation: ownership checked at query time on every /orders/{id} route. Admin routes sit on a separate router with role `ops`.
- Validation: amount between 1 and 10,000,000, currency from a fixed list, unknown fields rejected with 422. Body limit 1 MB.
- Secrets: database credentials from the secret store, rotated every 90 days. Never logged.
- Rate limit: 600 requests per minute per account.

## Rollout
- Migration: add `display_name` (expand), backfill in batches of 1,000, switch reads behind flag `orders.display_name`, drop `name` two releases later (contract).
- Rollback: disable flag, redeploy previous image, under 10 minutes.
- Old and new code run side by side for one release, so the schema must stay compatible.

## Decisions and open questions
- D1: outbox over dual write, because a failed second write must not leave an order without its event.
- D2: keyset pagination, because offset pagination slows down past 100,000 rows.
- Open: confirm peak factor 5 with product analytics before launch. Owner: product analytics.

## Check
Score and kept WARNs are filled in by running `check_backend_design.py` on this file.
