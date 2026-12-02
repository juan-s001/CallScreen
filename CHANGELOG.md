# Changelog

All notable changes to Doorkeeper will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased] — 2026-12-01

- Renamed CallScreen to Doorkeeper, via FortGate and Fortify
  earlier the same day. Package `callscreen` is now `doorkeeper`,
  repo is `github.com/juan-s001/Doorkeeper`, install is
  `pip install doorkeeper`. AgentFort (Dec 1 design doc) is merged
  in as the assessment layer, not a second company: Assess,
  Enforce, Verify. See `DOORKEEPER_MERGE.md`. AgentFort was not
  used as the name because `agentfort` is already taken on PyPI
  by a scanner in the same space. Note: Doorkeeper is also a
  well-known Ruby OAuth gem; check before public launch. Fortify
  was rejected for the stronger OpenText Fortify SAST conflict.

## [0.3.0] — 2026-11-30

Version 0.3.0 as declared in `pyproject.toml`. This is the first
release with a changelog, CI, and framework integrations. It is
still a local-first, stdlib-only library: `dependencies = []` in
`pyproject.toml`, Python >= 3.10.

### Added

- **Framework integrations** (`doorkeeper/integrations/`, new in this
  release) — drop-in guarded tools for two popular agent frameworks,
  both lazily imported (no hard dependency; a missing framework gives
  a clear `ImportError` with the install command, not a startup failure):
  - LangChain (`langchain.py`): `make_langchain_tool()` /
    `guarded_tools()` wrap `read_file`, `query_db`, `call_api`,
    `run_command` as LangChain `StructuredTool`s (requires
    `langchain-core`, not installed by Doorkeeper).
  - OpenAI (`openai.py`): `handle_tool_calls()` /
    `handle_tool_call()` guard Chat Completions tool calls with
    stdlib only (no `openai` package needed), returning
    `role="tool"` messages; `make_agents_function_tool()` wraps an
    OpenAI Agents SDK `FunctionTool` (requires `openai-agents`).
  - 16 new tests in `tests/test_integrations.py` (73 tests total,
    57 pre-existing + 16 new, 6 subtests).
- **Demo script** (`demo_block_injection.py`, repo root): stdlib-only,
  runnable with no server, model, or API key. Shows a benign read
  allowed, two indirect prompt injections blocked (a poisoned file
  and a poisoned API response), and an AWS key redacted in an
  otherwise allowed read. Intended as the asciinema/GIF source for
  the README.
- **CI** (added 2026-11-30): `.github/workflows/ci.yml` runs
  `pytest tests/ -q` on Python 3.10 / 3.11 / 3.12 on push and pull
  request to `main`. First run passed (2026-12-01). The CI badge is
  at the top of the README.
- **This changelog** (`CHANGELOG.md`).

### What was already in 0.3.0 (not new in this release)

Everything below shipped in the 0.3.0 code before this release prep;
it is listed here so the changelog is an accurate record of the
version, not a list of only the newest files.

- **Policy gateway** (`doorkeeper/guard.py`): `Guard.handle(key, tool, args)`
  returns `ALLOW` / `BLOCK` / `NEEDS_APPROVAL`. In order, fail-closed:
  agent-key authentication (unknown key = block, expired key = block),
  sliding-window rate limits (per-agent and per-agent+tool), per-agent
  tool allowlist, argument validation (path traversal incl. encoded
  `..`, shell metacharacters, host allowlist, endpoint validation,
  table allowlist), destructive SQL routed to human approval instead
  of auto-executing.
- **Output scanning** (`doorkeeper/scanner.py`): every tool output is
  scanned *before* it returns to the agent. Indirect prompt injection
  (original, unicode-normalised, space-squashed, and base64-decoded
  forms) blocks the output; secrets (AWS, OpenAI, GitHub, Slack, JWT,
  private keys, passwords) and PII (SSN, email, card numbers) are
  redacted and the output is still delivered.
- **Classifier scanner, shadow / opt-in only** (`doorkeeper/classifier.py`):
  multinomial Naive Bayes, stdlib only, over word unigrams+bigrams and
  character 4-grams. Opt-in via `Guard(scanner="classifier")` or
  `SCANNER=classifier`; regex stays the default; any classifier error
  falls back to regex. Honest eval (see `eval/classifier_eval.md`):
  hard corpus 93.1% accuracy, 0/17 false negatives — but 2/12 false
  positives on hard and 2/20 on core, so the adoption bar (hard FP
  < 5% and core 0 FP / 0 FN) is **not** cleared. It stays opt-in
  until more benign training data and a larger held-out set exist.
- **Audited approvals**: destructive actions return `NEEDS_APPROVAL`
  with a full-UUID approval id; `guard.approve()` re-validates the
  policy and runs the action, `guard.reject()` drops it; approvals
  expire after 15 minutes and can persist to `approvals.json`.
- **Audit logging** (`doorkeeper/audit.py`): JSONL file by default,
  SQLite sink (stdlib), or any object with `append(record)`.
  Every decision is recorded with agent, tenant, tool, decision,
  reason.
- **Mock tools + real tools**: `doorkeeper/tools.py` (sandboxed mocks,
  no real shell/network/database) is the default executor;
  `doorkeeper/real_tools.py` provides real files / `ls` / SQLite.
  The guard validates first and never trusts the executor to
  re-validate.
- **Server + admin UI** (`doorkeeper/server.py`, `doorkeeper/admin.html`):
  threaded HTTP server with `/tool` endpoint and an approval UI.
- **Policy templates** (`doorkeeper/templates.py`): named templates
  with protected rules, via `policy_from_template()`.
- **Examples**: Ollama, OpenAI, and Anthropic agent loops (all stdlib
  HTTP, no SDK needed) plus a framework-agnostic adapter
  (`examples/framework_adapter.py`) whose LangChain pseudocode the
  new `integrations/langchain.py` now implements for real.
- **Eval suite** (`eval/`): core + hard injection corpora
  (`scanner_eval.py`, `scenarios.json`) and the classifier eval note.
- **Tests**: 57 tests + 6 subtests, all passing (`pytest tests/ -q`).

### Fixed

- Staging files `GITHUB_SETUP.md` and `KEEPING_THINGS_PRIVATE.md`
  removed from the repo root (2026-11-30). They were publish
  checklists, not code, and did not belong in the public repo.
  (Deleting them does not remove them from git history.)
- Profile README links updated from the old username to `juan-s001`.

### Known limitations (stated honestly — see README "Limitations")

- The regex scanner is not a semantic classifier: paraphrase and
  obfuscation beyond the normalised / squashed / base64 checks can
  still get through. The classifier closes the hard-corpus false
  negatives but over-triggers; that is why it is opt-in.
- The mock executor is not a sandbox: real command execution needs
  a container with no network and a read-only filesystem (roadmap).
- Approvals are in-memory unless `approvals_path` / the server
  default is set.
- History still contains the author's personal email on older
  commits (see README / release checklist). New commits use the
  GitHub noreply address; history was deliberately not rewritten.
- `pyproject.toml` project URLs were updated in this rename from
  `github.com/Juan-Smith000/CallScreen` to
  `github.com/juan-s001/Doorkeeper`. The package name is now lowercase
  `doorkeeper` (renamed from `callscreen` on 2026-12-01).
- `pyproject.toml` now lists `packages = ["doorkeeper",
  "doorkeeper.integrations"]`, so the new `doorkeeper.integrations`
  subpackage ships in the PyPI wheel. Verified by building the
  wheel in this release prep — the integrations were absent from
  the wheel until that line is fixed.
