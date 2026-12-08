# Design doc checklist

The checker looks for each item below. A design passes an item when the section exists and the section names a concrete value, not only a heading. Use this list as the template for the design doc.

## 1. Data model
- Entities listed with a primary key for each.
- Invariants written as sentences ("one active subscription per account").
- Lifecycle states for any entity with a status column.
- Retention per table: how long rows live and why.
- Ownership: which service owns which table.

Good: "Invoice (id uuid, account_id, status in open, paid, void). Invariant: a paid invoice is never edited. Retention 7 years for tax."
Bad: "Invoices table with a status column."

## 2. Contract
- Every operation with method, path, and purpose.
- Request and response schema, or a link to the OpenAPI file.
- Error shape and the list of error codes.
- Pagination rule for each list.
- Idempotency rule for each write.
- Auth per operation.

## 3. Dependencies and failure
For every dependency (database, cache, queue, each third-party API, auth provider, feature flag service):
- Timeout in ms, connect and total.
- Retry policy: attempts, backoff base and cap, jitter, which errors are retried.
- Fallback when it still fails.

The sum of child timeouts must fit in the caller's deadline. Write the deadline next to the child timeouts.

## 4. Consistency
- Transaction boundary: which writes commit together.
- Isolation level, if not the default.
- Read path: primary or replica, and the maximum staleness in seconds.
- Repair path if a second write fails: outbox, saga, compensation, or a reconciliation job with a schedule.

## 5. Capacity
- Average and peak QPS per endpoint, with the peak factor used.
- Payload size per request and response, in KB.
- Bandwidth in MB/s at peak.
- Storage growth per year, with index overhead stated.
- The instance count the numbers imply, and the headroom.

## 6. Observability
- Log fields: request id, trace id, route, status, duration, tenant or account id (hashed if personal).
- RED metrics per route: rate, errors, duration histogram.
- Trace spans on every outbound call.
- Named alerts with a threshold and window, for example "p95 above 400 ms for 10 min".

## 7. Security
- Authentication method for each caller type.
- Authorisation rule per endpoint, including the ownership check.
- Validation rules: types, lengths, enums, ranges, unknown-field policy.
- Where each secret lives and how it rotates.
- Rate limit per client, in requests per minute.

## 8. Rollout
- Migration steps in expand, migrate, contract order.
- Feature flag name and default.
- Rollback steps with a time estimate.
- Compatibility window: how long old and new code run side by side.

## 9. Decisions and open questions
- Numbered decisions (D1, D2) with the reason for each.
- Open questions with an owner and a date.
