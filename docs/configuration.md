# Doorkeeper — Configuration

Back to the [README](../README.md).

## Configuration

Configuration is three layers, in order of permanence: environment
variables for the server, a policies file for agents, and code for
everything else. You do not need all three — start with env vars
and the admin UI, add a policies file when you want persistence.

### Environment variables (server)

| Variable | Default | What it does |
| --- | --- | --- |
| `HOST` | `127.0.0.1` | Bind address. Keep `127.0.0.1` for local use. `0.0.0.0` is what Docker uses, and it disables `/admin/*` unless `ADMIN_KEY` is set. |
| `PORT` | `8080` | Listen port. |
| `ADMIN_KEY` | *(unset)* | If set, `/admin/*` requires `X-Admin-Key` to match. If unset, admin is only open on loopback. **Set this before publishing any port.** |
| `POLICIES_PATH` | *(unset)* | JSON file to load policies from at startup and persist web-UI changes to. Without it, policies live in memory only and reset on restart. |
| `APPROVALS_PATH` | `approvals.json` | JSON file for pending approvals (server only). Set to `""` for in-memory only. Library `Guard()` with no path stays in-memory. |
| `AUDIT_BACKEND` | `jsonl` | `jsonl` or `sqlite`. |
| `AUDIT_PATH` | `audit.jsonl` (or `audit.db` for sqlite) | Where audit records go. |
| `REAL_TOOLS` | *(unset)* | Set to `1` for the real file/ls/SQLite executor instead of mocks. See [V2](project.md#v2--what-the-simulated-feedback-changed). |
| `GENERIC_TOOL_REASONS` | *(unset)* | Set to `1` to return `reason: "blocked"` for every BLOCK, with detail only in the audit log. Use it if untrusted callers can reach the server. |
| `SCANNER` | `regex` | `regex` or `classifier`. The classifier (Naive Bayes, stdlib only) is opt-in: it catches hard-corpus paraphrases the regex misses (hard FN 12 → 0) but adds false positives (core 2 FP, hard 2 FP), so it did not clear the adoption bar — see `eval/classifier_eval.md`. |

Example — a persistent, admin-protected local server:

```sh
ADMIN_KEY='use-a-real-secret-here' \
POLICIES_PATH=policies.json \
AUDIT_BACKEND=sqlite AUDIT_PATH=audit.db \
python3 -m doorkeeper.server
```

### Policies — what a policy is

A policy is plain data, not code. One policy per agent key:

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `agent_id` | string | — | Human name for the agent, shown in audit + UI. |
| `key` | string | — | The `X-Agent-Key` value. Treat it like a password: long, random, rotated. Demo keys are not secrets. |
| `allowed_tools` | list | `[]` | Only these tools may run. Anything else is `BLOCK (tool_not_allowed)`. |
| `rate_limit_per_minute` | int, 1–1000 | `30` | Per-agent total, sliding window over the last 60 seconds. A looping agent hits this fast. |
| `requires_approval_for_high_risk` | bool | `true` in demo | If true, destructive actions return `NEEDS_APPROVAL`. If false, they are `BLOCK`ed outright. Never auto-executed either way. |
| `allowed_hosts` | list | `[]` | Only these hosts may be called via `call_api`. Suffix tricks (`api.internal.example.evil.example`) do not match. |
| `sandbox_root` | string | `data/` | Files must resolve inside this directory (symlinks resolved, `..` canonicalised). |
| `allowed_tables` | list | `[]` = no restriction in code | Read-only queries must only touch these tables. Demo policies set `["findings"]`, so `SELECT * FROM users` is `BLOCK (table_not_allowed)`. |
| `tenant_id` | string | `default` | Namespace for the agent, shown in audit records. Useful when several teams share one guard. |
| `expires_at` | epoch seconds, or `null` | `null` | Key expiry. An expired key is `BLOCK (key_expired)`, even if otherwise valid. In JSON / the UI you can pass `expires_in_minutes` instead and it converts. |

**A policies file (`policies.json`) looks like this:**

```json
{
  "key-analyst-789": {
    "agent_id": "analyst-agent",
    "key": "key-analyst-789",
    "allowed_tools": ["read_file", "query_db"],
    "rate_limit_per_minute": 20,
    "requires_approval_for_high_risk": true,
    "allowed_hosts": ["api.internal.example"],
    "sandbox_root": "data/",
    "allowed_tables": ["findings"],
    "tenant_id": "acme",
    "expires_at": null
  }
}
```

Start the server with `POLICIES_PATH=policies.json` and that
agent is live on startup. Web-UI changes are saved back to the
same file; CLI changes are picked up with `POST /admin/reload`
or a restart. `policies.json` is in `.gitignore` on purpose —
it will contain real keys, so never commit it.

**In code, the same policy is one constructor:**

```python
from doorkeeper.policy import Policy
from doorkeeper.guard import Guard

policies = {
    "key-analyst-789": Policy(
        agent_id="analyst-agent",
        key="key-analyst-789",
        allowed_tools={"read_file", "query_db"},
        rate_limit_per_minute=20,
        requires_approval_for_high_risk=True,
        allowed_hosts={"api.internal.example"},
        allowed_tables={"findings"},
        tenant_id="acme",
    )
}
guard = Guard(policies=policies)
```

To add an agent, add a policy: an ID, a key, allowed tools, a rate
limit, and allowed hosts. A new agent gets least privilege by
editing a file, not by rewriting the gate.

### Choosing your configuration

- **Trying it out:** defaults + demo keys + mock tools. Nothing to configure.
- **A personal agent on your laptop:** `POLICIES_PATH` + `ADMIN_KEY`
  + `AUDIT_BACKEND=sqlite`, real keys, mock tools until you trust
  the executor, then `REAL_TOOLS=1`.
- **A shared demo / published port:** all of the above, plus
  `GENERIC_TOOL_REASONS=1`, TLS + real auth in front of the server
  (a reverse proxy), and demo keys rotated out. Do not publish
  `0.0.0.0` without that stack.

