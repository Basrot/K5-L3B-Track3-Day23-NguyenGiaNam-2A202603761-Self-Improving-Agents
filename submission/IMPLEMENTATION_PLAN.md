# Execution plan and environment record

Branch: lab23/self-improving-agent-lifecycle. Keep main unchanged until final review.

Follow the supplied CP0–CP6 design and contracts without changing frozen files.
1. CP0: verify infrastructure, create mock baseline and initial report; commit.
2. CP1: implement dev-only clustering, validate supplied tests, record dev hypothesis; commit.
3. CP2: implement general guard, select template thresholds with rationale, lock PREREG; commit before candidate.
4. CP3: implement dev-only proposer, derive lesson from dev issue/source, predict pass/token changes, guard and lock; commit before val.
5. CP4: implement evidence integrity and paired statistics, run locked paired val, deterministic gate; commit traces.
6. CP5: implement approved release and atomic rollback, smoke drill, freeze; commit.
7. CP6: export replay cache, generate tables, complete report/reflection, submit-check and evaluate; commit.
8. S1–S6: use separate ignored workspaces and separate usage. Run actual experiments; never claim unavailable integrations ran.
9. Review frozen hashes, history, public score, secrets and clean status. Keep branch ready for later integration into main.

Verification: supplied checkpoint tests (initially 31 fail on unimplemented functions), each CP check, infrastructure suite, submit-check, public evaluator. Do not edit supplied tests.

Environment finding: native Python 3.12.16 works, but generator Path.write_text uses CRLF on Windows and regenerates a different task index despite frozen_ok=true and LF checkout. Use an unmodified Linux container with Python 3.11 (supported by pyproject and SETUP), pinned dependencies, rather than change generator or bypass checksum checks. Container-specific package files are ignored under .work.
