# Doorkeeper — Policy templates

Back to the [README](../README.md).

## Policy templates — basic configurations to choose from

Don't start from a blank policy. Pick a template, then
customise it — that is the intended workflow, and the full
guide is in `TEMPLATES.md` and in `doorkeeper/templates.py`.

| Template | Risk | Tools | Rate | Approval | Best for |
| --- | --- | --- | --- | --- | --- |
| `lockdown` | Lowest | read_file | 10/min | Off (destructive = block) | Untrusted / public-facing agents, new agents on probation |
| `research-readonly` | Low | read_file, query_db, call_api | 30/min | On | Research, summarisation, RAG — safest default |
| `data-analyst` | Low | read_file, query_db | 60/min | On | Data / BI, reporting, findings only |
| `support-api` | Low | read_file, call_api | 60/min | On | Support, internal API + docs, no DB, no commands |
| `ci-compliance` | Low | read_file, query_db | 20/min | Off (destructive = block) | CI, audit, unattended agents — no human watching |
| `ops-limited` | Medium | all four | 10/min | On | Ops / SRE, ls/echo only, destructive needs a human |
| `sandbox-developer` | High — local dev only | all four | 100/min | On | Local demos on demo data only, never production |

**How to use a template:**

```sh
# In the UI: /admin → "Start from a template" → pick one →
# "Use this template in the form" → edit if you like → Save policy
# From the CLI:
python3 -m doorkeeper.manage add --file policies.json \
  --template research-readonly --agent-id analyst --key key-analyst-789
# From the API:
curl -X POST http://127.0.0.1:8080/admin/templates/apply \
  -H "X-Admin-Key: ..." -d '{"template": "support-api", "agent_id": "support-agent", "key": "key-support-1"}'
# From code:
from doorkeeper.templates import policy_from_template
policy = policy_from_template("research-readonly", "research-agent", "key-research-123")
```

**Strong advice — do not move away from the protected rules.**
Customising a template can change tools, rate, hosts, tables,
tenant, and expiry. It cannot turn off: sandbox-only paths,
no dangerous commands (even if `run_command` is ticked), no
outside hosts, no auto-destructive actions (approval on →
NEEDS_APPROVAL, approval off → BLOCK), unknown = block, output
scanning / redaction, table allowlists, rate limits that cannot
be unlimited, or expired-key blocks. Those are hard-coded in
the guard, not policy fields. Changing them would mean editing
guard code — a security change, not a config change — and
should be reviewed and tested as one. If you want to loosen
something, start stricter, read the audit log, and loosen one
field at a time with a reason.

See `TEMPLATES.md` for the full per-template detail, the
protected-rules list with examples, broadened use cases
(classroom, customer demo, RAG, finance reporting, on-call,
release gate, multi-tenant SaaS, hackathon, compliance), and
a customisation guide for what is safe vs. not safe to change.

