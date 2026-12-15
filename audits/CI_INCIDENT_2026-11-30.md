# CI incident classification — 2026-11-30

This is an observed failure signature, not a verified root cause.

## Latest runner diagnostic evidence

- Football King: SUCCESS — https://github.com/CHANCHUNWA1989/football-king-report/actions/runs/46381420981
- Global Quant AI: FAILURE — https://github.com/CHANCHUNWA1989/global-quant-ai/actions/runs/46381422395
- Global Basketball AI: FAILURE — https://github.com/CHANCHUNWA1989/global-basketball-ai/actions/runs/46381432496
- HK Racing King: FAILURE — https://github.com/CHANCHUNWA1989/hk-racing-king/actions/runs/46381439362

For all three failures, GitHub Jobs API showed an empty runner_name, no steps, and a roughly one-second job lifetime. Job log download returned 404 BlobNotFound. This suggests pre-step scheduling/policy/runner failure; it does NOT prove a billing, quota, permission, or workflow syntax root cause.

## Triage without changing model code

1. Review the Actions run UI for workflow-level annotations and account/repository Actions restrictions.
2. Check whether runner assignment, usage limits, approval gates, or repository policy prevented execution.
3. If the job can start, rerun isolated runner diagnostic and record job steps.
4. Only after runner diagnostics pass, rerun offline evidence gate and inspect actual failed test output.
5. Never turn on orders, betting, or production model promotion to work around CI failures.

## Acceptance

- Record the run URL, commit SHA, runner name, step list and conclusion.
- Distinguish confirmed cause from plausible hypothesis.
- Keep production DISABLED/HOLD.
