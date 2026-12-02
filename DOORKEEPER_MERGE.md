# Doorkeeper — AgentFort merge

Date: 2026-12-01
Decision: CallScreen is renamed to Doorkeeper, via FortGate and
Fortify earlier the same day. AgentFort is not a second company.
It is folded into Doorkeeper as the assessment layer.

Why rename: CallScreen sounds like a phone spam filter. "Screen" is
passive. Doorkeeper is one simple word, a noun: a person who guards
a door, decides who gets in. That is exactly what this does for
agent tools: authorization outside the model.

Why not AgentFort as the name: `agentfort` is already taken on PyPI
(v0.1.5, a CVE-style advisory DB and static scanner for AI agent
security risks). Same space, direct confusion. `doorkeeper` was free
on PyPI on 2026-12-01.

Note: Doorkeeper is also the name of a well-known Ruby OAuth gem.
PyPI being free does not clear trademark / confusion. That gem is
in a different ecosystem (Ruby OAuth vs Python AI-agent security),
but check before public launch. Fortify was rejected for the
stronger conflict: OpenText Fortify SAST, the tool John uses at BAE.

## Merged product: Assess, Enforce, Verify

1. Assess — from AgentFort
   - Agent inventory: name, purpose, model, framework, tools, MCP
     servers, APIs, databases, RAG, auth, human approval
   - Threat model per architecture: trust boundaries, untrusted
     inputs, tool execution, data retrieval, identity, inter-agent
     communication, logging
   - Red-team engine: direct and indirect prompt injection, tool
     misuse, unauthorized tool execution, excessive permissions,
     sensitive data disclosure, cross-user leakage, RAG
     authorization failures, MCP tool poisoning, insecure memory,
     unsafe autonomous execution
   - Every test produces structured evidence: test ID, category,
     input, expected vs actual behavior, control result, evidence,
     severity, mitigation, retest status

2. Enforce — from CallScreen, the existing engine
   - Per-agent allowlists, rate limits, argument validation
   - Output scanning: indirect prompt injection, secrets, PII
   - Audited approvals for destructive actions, JSONL / SQLite audit
   - Scoped expiring tenant-aware agent identity, credential broker
     (V2, next after the classifier is out of shadow)
   - Cedar policy engine later, as a milestone, not a rewrite

3. Verify — the differentiator, from AgentFort
   - Preserve the original test and result for each finding
   - After remediation, re-run the exact same test
   - Record whether the vulnerability is still reproducible
   - Report distinguishes confirmed findings from theoretical risks
     and untested areas

## What is NOT built now

Do not build in v0.3.0: full runtime monitoring, an MCP gateway,
an identity provider, a general AI firewall, a governance platform,
Kubernetes distribution, or autonomous production remediation.
Those are Phase 4-5 in the AgentFort doc. Build only what repeats
across paid pilots.

## Wedge

If a wedge is needed for first pilots, use MCP security assessment:
tool poisoning, excessive MCP permissions, confused identity across
servers. It is concrete, demonstrable in minutes, and underserved
compared to generic prompt injection testing.

## Naming in code

- Display name: Doorkeeper
- Repo: github.com/juan-s001/Doorkeeper
- PyPI / pip: `pip install doorkeeper`
- Python package: `doorkeeper`, subpackage `doorkeeper.integrations`
- Old names: CallScreen (formerly Agent Guard / PurpleGuard),
  AgentFort (working name in the Dec 1 design doc, now merged in)

## Release status

v0.3.0 release prep was renamed from callscreen-release to
doorkeeper-release on 2026-12-01. Integrations tests: 16 passed.
Demo: exit 0, 2 allowed, 2 injections blocked, 1 secret redacted.
Full test suite was not re-verified in the temp renamed copy
because of a pre-existing collection import for the classifier
eval in that snapshot, unrelated to the rename. Re-run the full
suite from the live repo after the GitHub rename.
