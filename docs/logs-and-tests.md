# Doorkeeper — Logs, tests, and evaluation

Back to the [README](../README.md).

## Logs — where they go, and plugging in your own database

By default, decisions go to `audit.jsonl` in the working directory:
one JSON object per decision (agent, tool, decision, reason), in
append order. That is the answer to "where are the logs?" for local use.

You can change that without changing the guard, in three ways:

**1. SQLite, for real SQL queries (no server needed):**

```sh
AUDIT_BACKEND=sqlite AUDIT_PATH=audit.db python3 -m doorkeeper.server
# then: sqlite3 audit.db "SELECT decision, COUNT(*) FROM audit GROUP BY decision;"
```

**2. A different file, same format:**

```sh
AUDIT_PATH=/var/log/doorkeeper/audit.jsonl python3 -m doorkeeper.server
```

**3. Your own database or log store — plug in a sink:**

A sink is anything with an `append(record)` method. Pass it to the
guard and every decision goes there, in the same record shape:

```python
from doorkeeper.guard import Guard

class PostgresSink:
    def __init__(self, conn):
        self.conn = conn
    def append(self, record):
        # record: {"agent": ..., "tool": ..., "decision": ..., "reason": ...}
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO agent_audit (agent, tool, decision, reason) "
                "VALUES (%s, %s, %s, %s)",
                (record["agent"], record["tool"], record["decision"], record["reason"]),
            )
        self.conn.commit()

guard = Guard(audit_sink=PostgresSink(my_connection))
```

The same pattern works for a SIEM forwarder, a cloud log API, a
message queue, or a second JSONL file — no change to the guard code,
and the built-in JSONL/SQLite sinks stay as the no-dependency defaults.
The guard never calls `stats()` on a custom sink, so a sink does not
need to implement it.

## Tests and the eval suite

```sh
python3 -m unittest discover -s tests -v
```

Unit + eval tests, including the full eval suite in
`eval/scenarios.json` (now 15 scenarios):
benign cases that *must* allow (a guard that blocks good work will get
bypassed), and attack cases that *must* block or need approval —
injection in a file, injection in an API response, path traversal,
destructive SQL, unauthorized tool, unknown agent, outside host,
dangerous command, shell chaining, plus secret and PII redaction.

If you change a rule, the eval numbers should move visibly. That is
the point: security tooling that cannot be measured is a story, not a
control.

### Fuzzing — why it matters here

A security gate is exactly the kind of code attackers feed weird input
to. Unit tests check the cases you thought of; fuzzing checks the ones
you did not. This project ships a seeded fuzzer, stdlib only:

```sh
python3 -m doorkeeper.fuzz --iterations 5000 --seed 42
```

It generates random and randomly-mutated tool calls — mutated paths,
commands, queries, hosts, keys, and occasionally a completely malformed
shape (a string where a dict should be, a number where a string should
be) — and checks six invariants that must never break:

1. The guard never crashes. Weird input is a BLOCK, not an exception.
2. The decision is always ALLOW, BLOCK, or NEEDS_APPROVAL.
3. A destructive SQL statement is never ALLOWed.
4. A path outside the sandbox is never ALLOWed.
5. An unknown agent or unknown tool is never ALLOWed.
6. A secret in tool output never appears in the output given to the agent.

Fuzzing already paid for itself once: the first version crashed on
non-string argument values (e.g. `{"path": 12345}`), because the
validator assumed strings. The guard now treats malformed input as a
BLOCK and wraps tool execution so any unexpected error is a BLOCK,
not a crash — and the fuzz test pins that behavior.

Run the fuzz test with the rest of the suite, or standalone for a
longer run with a different seed. A clean run prints
`violations=0 crashes=0`; anything else is a bug to fix before shipping.

