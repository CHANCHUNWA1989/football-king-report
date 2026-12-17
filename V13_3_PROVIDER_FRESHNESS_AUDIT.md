# V13.3 Provider Freshness Audit (Draft PR)

This change adds an offline audit of existing provider snapshot freshness.
It does not call any API, read secrets, spend provider quota, publish picks, or
enable production recommendations.

## Run
```bash
python -m unittest discover -s ops/tests -p 'test_provider_freshness_audit.py' -v
python ops/provider_freshness_audit.py --root . --as-of 2026-11-30T00:47:00+08:00 --output provider_freshness_report.json
```

## Policy
- Main 1X2 market snapshot freshness threshold: 6 hours.
- Auxiliary fixture/research snapshots: 24 hours.
- Missing, invalid, naive or future timestamps => HOLD.
- Fresh means only recently collected. It does not establish source independence,
  official result authenticity, executable odds, calibrated probabilities or EV.
- This audit is diagnostic and does not modify the existing data or workflows.
