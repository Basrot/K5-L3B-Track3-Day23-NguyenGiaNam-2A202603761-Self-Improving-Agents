# S4 — Claude Code CLI through OpenRouter

## Tool and model disclosure

Executed official Anthropic Claude Code CLI **2.1.337** with `claude.exe -p`, routed through `https://openrouter.ai/api` to **nvidia/nemotron-3.5-lightning:free**. This is Claude Code CLI with an NVIDIA backend, **not the Anthropic Claude model**. OpenRouter documents the gateway integration but only guarantees compatibility with Anthropic providers. The instructor decides whether the non-Anthropic backend satisfies the intended S4 interpretation; no guaranteed2-point claim is made.

## Input and isolation

Only20 reduced v0-dev trace rows and the v0 prompt/skill/memory configuration were provided through stdin. Reduction retained task_id, dev split, family, passed, failed_tags and redacted test_result event fields; it removed model/budget/evaluator hashes, usage and run metadata. No task issue/source, lab val, evaluator source, hidden test content or credentials were supplied in the prompt. Actual input and custom system prompt are retained in `results/stretch/s4/payload.json` and `system.txt`.

The CLI ran from an input-only directory with `--bare`, `--tools ""`, empty MCP configuration, `--strict-mcp-config`, empty setting sources, `--disable-slash-commands` and a replacement system prompt. CLI configuration and credentials remained in ignored local files. No login was changed. The returned server-tool counts and subagent count are0. The invocation set `--max-turns 1`; the CLI nevertheless reports num_turns=3 and OpenRouter reports3 additional free requests. These actual counters are retained.

## Actual diff

The following is the raw diff emitted by Claude Code. It was applied unchanged; the separately generated canonical candidate diff has equivalent content. Git accepted the one-line context with its normal hunk-offset handling. No sentence was rewritten by the operator.

```diff
--- a/system_prompt.md
+++ b/system_prompt.md
@@ -10,1 +10,2 @@
 Check that the repair addresses the cause in the report and preserves its other stated expectations.
+When inputs are empty, follow the issue contract and return the prescribed default.
```

The added sentence responds to the recurring dev `chunk:edge_empty` failures (3 tasks), without importing an expected behavior from another split. The instruction still needs the issue contract at repair time; available trace alone does not establish whether empty inputs should return or raise, so this is a hypothesis rather than a proven fix.

## Guard, lock and gate

The independent S4 workspace committed PREREG before creating the candidate. Guard **PASS**, exactly one changed file: `system_prompt.md`. Predictions were0pp pass change and+5% tokens, recorded before val. The candidate lock was committed before paired mock evaluation of40 tasks per branch. The gate was run twice and produced identical JSON.

- v0:20/40; candidate:21/40; delta:+2.5pp.
- b=3, c=2, protected regressions=0, critical=0.
- Token change:4.447540%; prediction:+5%.
- Decision:**REJECT**, exit code1: net gain1 is below min_net_gain4. No release.

Live generation and mock gating are explicitly different modes. Both measured branches used the same mock mode/model/budget/seed. Val stayed local and was never submitted to OpenRouter. This proves the CLI integration and safety-pipeline behavior, not live repair improvement. See the independent commit history, lock, traces and gate report under `results/stretch/s4/`.

## Usage and cost

The provider catalog reported prompt/completion prices0 for this exact `:free` model. OpenRouter account usage was0USD before and0USD after, and the free daily counter increased32→35 (3 requests). Its observed cost is **0USD**.

Claude Code reported estimated `total_cost_usd=0.177989` with `costBasis=unknown` for the unrecognized third-party model. This is not treated as the actual OpenRouter charge. Both original CLI accounting and authoritative provider-account counters are retained to make the discrepancy auditable.

## Core integrity and AI disclosure

All175 protected core files, including core reports, match their before-S4 SHA-256 values exactly. Core PREREG, candidate, trace, ledger, gate, snapshots and scores were not overwritten. Codex configured and validated the experiment; Claude Code CLI with the explicitly named NVIDIA model generated the diff. The local evaluator/guard/lock/gate and repeated hash checks were used for verification. No key is included in submitted artifacts.

References: [OpenRouter integration](https://openrouter.ai/docs/cookbook/coding-agents/claude-code-integration), [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference).

## Exact input-byte provenance

Git normalizes text files to LF. `payload_original_bytes.base64` preserves the original input-file bytes whose SHA-256 is in the invocation record; decoding it reproduces that hash. `payload.json` is the readable LF-normalized view with identical parsed JSON content. Both hashes are recorded in summary.json, so checkout newline conversion cannot invalidate the input audit.
