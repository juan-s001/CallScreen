# Doorkeeper — Frequently asked questions

Back to the [README](../README.md).

## Frequently asked questions

**Can I swap out the model?**
Yes. Doorkeeper never calls a model — there is no model code in it at
all. It only sees a tool call and a tool's output. Swap GPT for Claude
for Gemini for a local model and the gate does not change, as long as
the agent still emits tool calls. The scanner is also pluggable: it is
rules-based today, and could be swapped for a classifier or a model
judge later without changing the gate's flow — but only if it beats
the rules on false positives *and* missed attacks in the eval suite.

**Is this a platform?**
No. It is a local gate, not a hosted platform: no cloud account, no
vendor SDK, no control plane. That is a feature for local deployment.
A hosted platform version — central policy, a UI, multi-user
management — would be a separate project on top of this core.

**Can I use it with real tools, not mocks?**
Yes, narrowly, in V2 — and that narrowness is deliberate. Set
`REAL_TOOLS=1` and you get real sandbox files, `ls`/`echo` with
no shell, and a real SQLite demo DB, all behind the same guard
decisions. `call_api` is now a real HTTPS fetch (SSRF-checked), and the real executor is
not a general sandbox: do not point it at a production shell
or a production database. For real production execution you
still want a container sandbox (no network, read-only
filesystem) in front of the executor — that is on the roadmap,
not a claim this repo makes today.

