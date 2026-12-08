#!/usr/bin/env python3
"""Review a backend design doc (markdown) against the backend-mind checklist.

Usage:
    python check_backend_design.py design.md

Checks that the doc covers: data model and keys, contract and error shape,
idempotent writes, timeouts (with a number), deadlines, retries with backoff,
jitter and a budget, consistency and staleness, pagination and limits,
observability, authn and authz, validation, secrets, capacity figures,
backward-compatible migrations, the failure path, and queue bounds.
It also looks for red-flag phrases such as "retry forever" or "fast".

Each check prints OK, WARN or FAIL. Score: OK counts 1, WARN counts 0.5,
FAIL counts 0, over all checks, then each red flag takes points off
(FAIL 5, WARN 2), never below 0. Exit code is always 0.
"""
import argparse
import re

UNIT_NUMBER = re.compile(r"\d+(\.\d+)?\s*(ms|s|sec|secs|seconds|milliseconds)\b", re.I)
DIGIT = re.compile(r"\d")

# (label, patterns, need). OK when at least `need` patterns hit,
# WARN when at least one hits, FAIL when none hit.
KEYWORD_CHECKS = [
    ("data model: keys and invariants",
     [r"primary key|\bpk\b", r"invariant|must always|one active|at most one", r"lifecycle|states?\b|status"], 2),
    ("contract: operations and error shape",
     [r"\b(GET|POST|PUT|PATCH|DELETE)\s+/", r"error (code|shape|format|body)|problem\+json|\berrors?\[\]",
      r"status codes?|\b(201|409|422|429)\b"], 2),
    ("idempotency: key on every risky write", [r"idempot", r"dedup|deduplicat"], 1),
    ("idempotency: key storage and expiry",
     [r"expir|\bttl\b|retained for|kept for", r"unique (constraint|index|key)|stored|store the"], 2),
    ("deadline: budget passed down the call chain", [r"deadline|budget"], 1),
    ("retries: backoff, jitter, attempts and budget",
     [r"backoff", r"jitter", r"attempts?|max retries|retries (at most|up to)", r"retry budget|budget"], 3),
    ("retries: only idempotent or keyed operations", [r"retry only|only retry|retries? (are|is) (only )?safe|idempoten"], 1),
    ("consistency: transactions, isolation, staleness",
     [r"transaction", r"isolation|serializable|read committed|snapshot", r"stale|\blag\b|eventual|read[- ]your[- ]writes",
      r"outbox|saga|compensat|reconcil"], 2),
    ("pagination: cursor or keyset", [r"paginat|cursor|keyset|page size"], 1),
    ("limits: default, maximum and body caps", [r"\blimit\b|maximum|max\b|\bcap(ped)?\b", r"body|batch|page size"], 2),
    ("observability: logs, metrics and traces", [r"\blog(s|ging|ged)?\b", r"metric", r"trace|span"], 3),
    ("observability: alerts with thresholds", [r"alert"], 1),
    ("security: authentication", [r"authn|authentication|oauth|bearer|jwt|sign[- ]in|api key|mtls"], 1),
    ("security: authorisation per endpoint",
     [r"authz|authori[sz]ation|permission|\brole\b", r"ownership|owner|scope"], 2),
    ("security: input validation", [r"validat|allow[- ]?list|unknown field|reject"], 1),
    ("security: secrets storage and rotation", [r"secret|vault|key store|credential"], 1),
    ("capacity: figures named", [r"qps|rps|requests? per", r"peak", r"payload", r"storage", r"bandwidth"], 3),
    ("migrations: expand, migrate, contract", [r"expand", r"backfill|dual[- ]write|backward|backwards|compatib",
                                              r"contract|two releases|drop the old|later release"], 2),
    ("migrations: rollback path", [r"rollback|roll back|revert"], 1),
    ("failure path: dependencies and fallbacks",
     [r"dependenc", r"fallback|degrad|fail (closed|open)|serve stale|default value|dead[- ]letter"], 2),
]

# Each entry: regex, message, penalty, "always" or "no-number" (only lines without a digit count).
RED_FLAGS = [
    (r"no timeout|without a timeout|timeout\s*:?\s*(none|infinite|unlimited)", "timeout missing or unbounded", 5, "always"),
    (r"retry (forever|indefinitely|until it works|until success)|infinite retr|unlimited retr",
     "unbounded retry", 5, "always"),
    (r"no pagination|return (all|everything)|select \*|without (a )?limit", "list with no limit", 5, "always"),
    (r"(any )?(logged[- ]in|authenticated) users? can (read|write|update|delete|see)|requires only login",
     "authorisation missing", 5, "always"),
    (r"password\s*[:=]\s*\S+|api[_-]?key\s*[:=]\s*['\"]?[A-Za-z0-9]{8,}|hard-?coded (secret|password|key)",
     "secret written in the doc", 5, "always"),
    (r"eventual(ly)? consisten", "eventual consistency with no staleness number", 2, "no-number"),
    (r"infinite(ly)? scal|scales? infinite(ly)?|no bottleneck|unlimited scal|scales? (forever|fine)",
     "scale claim with no figure", 2, "no-number"),
    (r"optimi[sz]e later|figure (it )?out later|add (monitoring|alerts|logging|tests) later|(monitoring|tests) (later|after launch)",
     "work deferred to later", 2, "always"),
    (r"\bfast\b|\bsnappy\b|\binstant\b|\bblazing\b", "performance as an adjective", 2, "no-number"),
    (r"best[- ]effort", "best effort with no definition", 2, "always"),
    (r"\b(TBD|TODO)\b|\?\?\?", "unresolved TBD or TODO", 2, "always"),
    (r"drop (the )?column|rename (the )?column", "destructive schema change, check the rollout", 2, "always"),
]


def has(text, pattern):
    return re.search(pattern, text, re.I) is not None


def lines_with(text, pattern):
    return [ln for ln in text.splitlines() if re.search(pattern, ln, re.I)]


def keyword_result(text, label, patterns, need):
    hits = [p for p in patterns if has(text, p)]
    if len(hits) >= need:
        return "OK", f"{label}: {len(hits)} of {len(patterns)} signals found"
    if hits:
        missing = [p for p in patterns if p not in hits]
        note = f"missing {missing[0]}" if missing else "more signals needed"
        return "WARN", f"{label}: {len(hits)} of {need} needed signals, {note}"
    return "FAIL", f"{label}: no signal found"


def timeout_result(text):
    lines = lines_with(text, r"timeout|connect|total \d|deadline")
    if not lines:
        return "FAIL", "timeouts: no timeout written for any call"
    if any(UNIT_NUMBER.search(ln) for ln in lines):
        return "OK", f"timeouts: {len(lines)} lines mention timeouts, with a number in ms or s"
    return "WARN", "timeouts: named but no number in ms or s"


def capacity_numbers_result(text):
    keys = [r"qps|rps", r"peak", r"payload", r"storage", r"bandwidth"]
    good = [k for k in keys if any(DIGIT.search(ln) for ln in lines_with(text, k))]
    if len(good) >= 3:
        return "OK", f"capacity: {len(good)} figures carry a number"
    if good:
        return "WARN", f"capacity: only {len(good)} figures carry a number (need 3)"
    return "FAIL", "capacity: no figure with a number"


def staleness_result(text):
    lines = lines_with(text, r"stale|\blag\b|eventual|read[- ]your[- ]writes")
    if not lines:
        return "FAIL", "staleness: no read-freshness wording"
    if any(DIGIT.search(ln) for ln in lines):
        return "OK", "staleness: freshness given with a number"
    return "WARN", "staleness: freshness named but no number"


def queue_result(text):
    if not has(text, r"\b(queues?|workers?|consumers?|jobs?|thread pools?)\b"):
        return "OK", "queues: not applicable, no queues, workers or jobs"
    hits = [p for p in [r"bound|max(imum)? (in-flight|concurrency|workers)", r"dead[- ]letter",
                        r"queue (size|limit)|limit"] if has(text, p)]
    if len(hits) >= 2:
        return "OK", "queues: bounds and dead-letter handling named"
    if hits:
        return "WARN", "queues: one of bound and dead-letter named, need both"
    return "FAIL", "queues: workers or queues present but no bound or dead-letter"


def run(text):
    res = []
    for label, patterns, need in KEYWORD_CHECKS:
        res.append(keyword_result(text, label, patterns, need))
    res.append(timeout_result(text))
    res.append(staleness_result(text))
    res.append(capacity_numbers_result(text))
    res.append(queue_result(text))
    return res


def red_flags(text):
    found = []
    for pattern, message, penalty, mode in RED_FLAGS:
        for ln in lines_with(text, pattern):
            if mode == "no-number" and DIGIT.search(ln):
                continue
            found.append((message, penalty, ln.strip()[:90]))
            break
    return found


def score(res, flags):
    total = len(res)
    base = 100 * (sum(1 for s, _ in res if s == "OK") + 0.5 * sum(1 for s, _ in res if s == "WARN")) / total
    penalty = sum(p for _, p, _ in flags)
    return max(0, round(base - penalty))


def main():
    ap = argparse.ArgumentParser(description="Review a backend design doc against the backend-mind checklist.")
    ap.add_argument("design", help="path to the design markdown file")
    args = ap.parse_args()
    try:
        with open(args.design, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"Could not read {args.design}: {exc}")
        print("Score: 0/100")
        return 0

    res = run(text)
    flags = red_flags(text)
    print(f"Backend design check: {args.design}")
    print()
    for status, msg in res:
        print(f"[{status:<4}] {msg}")
    for msg, penalty, ln in flags:
        status = "FAIL" if penalty >= 5 else "WARN"
        print(f"[{status:<4}] red flag: {msg} (-{penalty}): \"{ln}\"")
    ok = sum(1 for s, _ in res if s == "OK")
    warn = sum(1 for s, _ in res if s == "WARN")
    fail = sum(1 for s, _ in res if s == "FAIL")
    print()
    print(f"OK {ok}  WARN {warn}  FAIL {fail}  of {len(res)} checks, {len(flags)} red flags")
    print(f"Score: {score(res, flags)}/100")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
