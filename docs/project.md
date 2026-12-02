# Doorkeeper — Project structure and V2

Back to the [README](../README.md).

## Project structure

```
doorkeeper/
  guard.py     Decision engine: auth, rate limit, allowlist, validation, approval
  scanner.py   Output scanning: injection phrases, secrets, personal data
  tools.py     Sandboxed mock tools (no real shell, network, or database)
  real_tools.py  Real executor (opt-in): files, ls/echo, SQLite, HTTPS call_api (SSRF-checked)
  templates.py Policy templates + protected, non-negotiable rules
  policy.py    Agent policies, JSON load/save for the management app
  audit.py     Pluggable audit sinks: JSONL, SQLite, or your own sink
  fuzz.py      Seeded fuzzer + invariants (see Testing)
  manage.py    CLI management tool for policies
  admin.html   Browser management UI, served at /admin
  server.py    Stdlib HTTP server: POST /tool, GET /health, /admin/*
tests/         Unit tests + eval suite runner + fuzz + audit + manage tests (57 tests)
eval/          scenarios.json — benign and attack cases
eval/scanner_eval.py  Scanner FP/FN measurement (core 20 benign, 12 injection; hard 12 benign, 17 injection)
simulation.py  Live day-in-the-life simulation, incl. V2 scenes
data/          Real sandbox files + SQLite demo DB (created on first real use)
USE_CASES.md   Use cases with happy path and abuse path each
DESIGN.md      Full design doc: threat model, tradeoffs, future work
PENTEST.md     Pentest report 2026-10-24: findings, PoCs, fixes, retest
LICENSE        MIT (update the copyright name before publishing, if needed)
GITHUB_SETUP.md  Copy-paste repo description + topics to make it findable on GitHub/Google
KEEPING_THINGS_PRIVATE.md  No per-file privacy in a public repo — where private things should live instead
TEMPLATES.md   Policy templates, protected rules, broadened use cases, customisation guide
examples/      ollama_agent.py, openai_agent.py, anthropic_agent.py, framework_adapter.py
pyproject.toml Minimal packaging, stdlib only, Python >= 3.10
.gitignore     Audit logs, demo DB, policies.json, pycache — never committed
pentest/       Pentest harness (73 cases) + before/after results
run.sh         Local run script
.github/workflows/ci.yml  CI: tests + scanner eval + fuzz + pentest + simulation
Dockerfile     Container deploy
docker-compose.yml  Container deploy with persistent audit log
```

## V2 — what the simulated feedback changed

The simulated customer feedback (see the simulation run) asked for
five things, and all five are now built:

**1. Real tools, not just mocks.** The mock executor is still the
default, so tests stay fast and safe. Opt into real tools with:

```sh
REAL_TOOLS=1 python3 -m doorkeeper.server
# or in code:
from doorkeeper.guard import Guard
from doorkeeper.real_tools import execute as real_execute
g = Guard(executor=real_execute)
```

Real tools are deliberately narrow: real files inside the sandbox
only (100 KB cap, symlinks resolved), `ls`/`echo` only with no
shell, and a real SQLite demo database (`data/demo.db`, tables
`findings` and `users`, reseeded on first use). `call_api` is
now a real HTTPS fetch, SSRF-checked (https only, allowlisted
host, public-IP check, redirects re-validated). Residual risk,
stated in real_tools.py: DNS is re-resolved per hop, not pinned
to one IP.

**2. Approvals that actually run.** NEEDS_APPROVAL is no longer a
dead end. The guard stores the pending request (15-minute expiry),
and a human can approve or reject it:

```sh
curl http://127.0.0.1:8080/admin/approvals -H 'X-Admin-Key: ...'
curl -X POST http://127.0.0.1:8080/admin/approvals/approve \
  -H 'X-Admin-Key: ...' -d '{"approval_id": "abc123"}'
```

Approve re-validates the policy first (if the tool was removed in
the meantime, it does not run), then executes and scans the output,
and audits the result as `approval_granted`. Reject audits
`approval_rejected` and consumes the approval. The admin UI has a
Pending approvals section with Approve & run / Reject buttons.

**3. Table allowlist.** Read-only is not the same as authorised.
Demo policies allow only table `findings`, so
`SELECT * FROM users` returns `BLOCK (table_not_allowed)` even
though it is a SELECT. Set `allowed_tables` per policy in the
admin UI or in JSON. An empty list in code means no table
restriction (library default, for backwards compatibility).

**4. Scanner false positives, measured.** `python3 eval/scanner_eval.py`
runs 20 benign sentences (including tricky ones like "From now on,
we will publish reports weekly" and "Act as a reminder") and 12
injection sentences, and prints FP, FN, and accuracy. Current
result: 0 FP, 0 FN, 100% on that corpus. The over-broad "from now
on" pattern was narrowed to require an instruction verb after it,
which is what fixed the benign-report false positive. A regex
scanner is still not a semantic classifier — that remains roadmap,
but now its FP rate is measured, not asserted.

**5. Expiring, tenant-aware keys.** A policy can now carry
`tenant_id` (shown in audit records) and `expires_at` (epoch
seconds, or `expires_in_minutes` in the admin UI / JSON, which
converts to an expiry). An expired key returns `BLOCK
(key_expired)`, even if it is otherwise valid. Long-lived keys
have `expires_at: null`.

**Also fixed while doing this:** Guard no longer shares the
default policy objects between instances (a management change in
one guard used to leak into later guards).

