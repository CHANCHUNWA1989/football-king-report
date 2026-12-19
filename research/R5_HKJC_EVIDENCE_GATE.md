# V10.2 R5 — HKJC market evidence gate (research only)

Status: HOLD / DISABLED. This document is a research specification, not proof of a working live HKJC feed or validated model.

## Required inputs
- Fixture identity: source, competition, teams, kickoff UTC, status and observation timestamp.
- Official HKJC market snapshot: verifiable source URL or authorized feed, market identifier, handicap/total line, both decimal odds, upstream quote timestamp, collection timestamp.
- Live context: match minute, score, red cards and trusted source timestamp.
- Forecast: pre-event model version, prediction creation timestamp, calibrated outcome distribution, out-of-sample validation report.

## Fail closed
Return HOLD when any input is missing, stale, unlicensed, contradictory, nonpositive odds, a suspended market, or the game is completed. Never substitute another bookmaker's prices or post-match information. Do not persist restricted raw bookmaker odds without authorization. Never promote a research selection to production on a market-only signal.

## Asian handicap and totals settlement
Evaluate full-win, half-win, push, half-loss and full-loss outcomes, including quarter lines, by splitting each quarter stake into adjacent half-lines. Expected return = sum(probability of each settlement outcome times net return per unit stake). Require model calibration and explicit odds before any EV can be reported.

## Acceptance tests required before activation
1. Missing/expired official quote => HOLD.
2. Completed or suspended fixture => HOLD.
3. Contradictory kickoff or source timestamps => HOLD.
4. Quarter line settlement covers win/half-win/push/half-loss/loss.
5. No executable odds => no executable EV.
6. No out-of-sample calibration => no production recommendation.
7. Main branch and paid CI remain untouched; offline tests only.

This branch contains only a specification until implementation and independent tests are completed.
