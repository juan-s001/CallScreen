# Doorkeeper — Admin UI and managing policies

Back to the [README](../README.md).

## Manage policies — the management app

You do not need to edit Python to change who can do what.

**In a browser (easiest):** start the server, then open
`http://127.0.0.1:8080/admin`. You get a table of policies and a form
to add or edit one: agent ID, key, ticked tools, rate limit, allowed
hosts, and a "high-risk actions need approval" checkbox.

- **Allow** = tool ticked.
- **Block** = tool unticked, or unknown agent/tool.
- **Needs approval** = approval box ticked, so destructive actions
  return `NEEDS_APPROVAL` instead of running; untick it and the same
  action is blocked outright. Destructive actions are never
  auto-executed either way.

Changes take effect immediately — no restart.

**From the command line (run from the project folder):**

```sh
python3 -m doorkeeper.manage list --file policies.json
python3 -m doorkeeper.manage add --file policies.json \
  --agent-id analyst --key key-analyst-789 \
  --tools read_file query_db --rate 20 --approval
python3 -m doorkeeper.manage allow --file policies.json \
  --key key-analyst-789 --tool run_command
python3 -m doorkeeper.manage block --file policies.json \
  --key key-analyst-789 --tool run_command
```

**From code / API:** `Guard.list_policies()`, `upsert_policy()`,
`remove_policy()`, `set_tool_allowed()`, `set_requires_approval()`,
and the HTTP API under `/admin/policies` (same allow/block/approval
model). If the server was started with `POLICIES_PATH=policies.json`,
web changes are saved to that file; CLI changes are picked up with
`POST /admin/reload` or a restart.

**Protecting the admin UI:** if `ADMIN_KEY` is set, `/admin/*`
requires the `X-Admin-Key` header to match. If it is not set, admin
is only open when the server binds loopback (localhost by default).
Binding `0.0.0.0` — which the Dockerfile does — without `ADMIN_KEY`
disables `/admin/*` entirely (403). Do not publish the port without
`ADMIN_KEY` plus TLS and real auth in front of it, and rotate the
demo keys in this repo before any real deployment — they are in the
code, so they are not secrets.

**Generic reasons (optional hardening):** detailed BLOCK reasons help
a legitimate agent debug, but they also let a key-guesser tell "wrong
key" from "right key, wrong tool". Set `GENERIC_TOOL_REASONS=1` to
return `reason: "blocked"` for every BLOCK, with the detail only in
the audit log.

## The admin UI

`/admin` is a dashboard in a warm, Claude-style look — paper
background, serif headings, terracotta accent, generous
whitespace — not a dark ops console. It has:

- **Overview card** — stat cards for total / ALLOW / BLOCK /
  NEEDS_APPROVAL, plus the admin-key field and a Refresh button.
- **Pending approvals card** — every `NEEDS_APPROVAL` request
  with agent, tool, request, and expiry, and Approve & run /
  Reject buttons. Approving actually runs the action (after
  re-validating policy) and audits it; rejecting drops it.
- **Policies table** — agent, tenant, masked key, tools, rate,
  approval badge, tables, and hosts, with Edit / Delete per row.
- **Add / edit form** — agent ID, key, tenant, rate, hosts,
  tables, sandbox root, and key-expiry (minutes, blank = no
  expiry), plus tool pills and the high-risk-approval checkbox.
  Changes take effect immediately, no restart.

All policy values are still HTML-escaped, and Edit/Delete/
Approve still look policies up by index, never by building code
from a policy value — the pentest XSS fix is preserved under
the new styling. The UI is a single file,
`doorkeeper/admin.html`, served by the stdlib server; there
is no build step, no JavaScript framework, and no external
assets to load.

