# Bonus readiness and review record

## S3 — DSPy/GEPA: BLOCKED, NOT RUN
The user confirmed on 2026-12-09 that no OpenRouter account/key is available. No metric calls or live measurements have been made; no S3 points are claimed. Do not replace the required model call with mock and label it DSPy.

To complete: create an independent workspace from this branch, install `uv sync --locked --extra stretch` or `requirements-stretch.lock` in a separate venv, configure OPENROUTER_API_KEY locally, and set a cost cap. Use only dev traces/configuration as optimizer input, DSPy with GEPA and max_metric_calls <=60. Metric uses the provided evaluator with textual feedback; reserve an independent evaluation set. Every final candidate must pass the same guard, preregistration/lock and paired gate. Record actual calls, diff, decision in results/s3_gepa.json and DSPy LM usage in results/s3_usage.jsonl. Preserve core locks/traces unchanged.

## S4 — Claude Code: BLOCKED, NOT RUN
The user confirmed no Claude Code access is available. No Claude subprocess or measurement was made; no S4 points are claimed.

To complete: authenticate Claude Code locally, use a separate workspace, prepare sanitized dev cluster cards and v0 configuration only, and invoke `claude -p` to obtain one relative diff. Do not expose val/evaluator/budget/threshold content. Apply to a fresh snapshot, run guard, lock and paired gate. Save actual input summary, diff, decision and rationale in results/s4_claude_code.md. Never place credentials in Git.

## Core independent review
Three reproducible cases were found by a separate reviewer and then blocked: an extra __pycache__/extra.py bypassing the surface check; base64 JSON val_output inside a memory note; blank run_id and non-string call IDs. Supplied guard/gate tests passed after fixes. No PREREG, candidate or recorded trace was changed.

## Environment and history
Initial CP0 commit recorded an invalid infrastructure run before isolated Python had pytest in its actual site-packages. Follow-up CP0 commit replaced the baseline with a verified 9/20 dev run before CP1. Ledger retains the genuine earlier calls for transparency; cache export includes those calls. Python 3.11.18 Linux uses LF and the required pinned core dependencies. Native Windows generator rewrites temporary source with CRLF and fails task-index regeneration, so core preflight/submit/evaluate runs on Linux. Frozen files remain unchanged.

## Interpretation
Core gate is REJECT (c=3 > 2), so ACTIVE stays v0. No claim of deployment or held-out performance is made. S1 TTL measurements must be read in their measured direction: expiring the old memory reduced drift score (4/6 to 3/6). That counterexample shows TTL can also discard useful context, not that expiry always improves an agent.

## Re-run checks on this machine

Docker Desktop must be running. The existing Linux container has the pinned core dependencies and Git installed:

```powershell
docker start lab23-core
docker exec lab23-core python run.py submit-check
docker exec lab23-core python run.py test --include-todo
docker exec lab23-core python evaluate.py
```

The container mounts this checkout at /lab. Do not rerun propose/val or change PREREG/candidate to improve the core score. Read-only gate rechecks are safe. Bonus evidence is under results/stretch, with independent usage ledgers. The source for repeatable experiments is embedded in STRETCH_METHODS.md; copy it to an ignored .work script to run. A new stretch run requires fresh workspace names because overwriting experiments is refused.

After reviewing this branch, merge it into main with an ordinary merge or fast-forward that preserves CP history. Do not squash CP2/CP3/CP4, rewrite their history, or submit only a copied final file tree. Push the branch/main to the personal fork and use the exact final 40-character SHA for LMS. This work does not push, merge or submit on behalf of the learner.

## Measured completion record

| Work | Observed result |
|---|---|
| Core CP0–CP6 | 74/74 tests; public D 85/85; submit-check ready; no rule violations |
| Core decision | REJECT, b=13 c=3, delta=25 pp, token +19.3977%; ACTIVE=v0 |
| S1 | Primary drift 4/6 before TTL vs 3/6 after; transfer test 3/6 vs 2/6. Both include real flips; neither establishes a TTL benefit. |
| S2 | Val 21,18,28,23,27 /40; search3 selected, val_b 12/20; simulation mean_best=0.69013 at true_rate=0.60 |
| S3 | BLOCKED, no OpenRouter access; not run |
| S4 | BLOCKED, no Claude Code access; not run |
| S5 | Docker and subprocess both pass, no error/timeout, match=true; compose down completed |
| S6 | Three independent mock workspaces, each 30/40; pass@3=pass^3=0.75; weekly alerts 3,4 |

S1/S2/S5/S6 have a nominal total of 10 bonus points, but the instructor determines the awarded score. R10 and hidden checks are not graded by the public 85/85 result. Final score is not claimed. Independent bonus traces, candidates, usage and exported caches are under results/stretch; core ledger remains separate.
