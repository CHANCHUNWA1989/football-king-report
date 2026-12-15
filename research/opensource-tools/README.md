# Offline research tools

Pinned dependencies: DuckDB 2.0.1, dlt 1.33.0, StatsForecast 2.1.1. From the repository root on Linux with Python 3.12:

```bash
bash research/opensource-tools/install-and-verify.sh
```

The installer downloads wheels from PyPI into a directory-local virtual environment. Verification uses only embedded synthetic fixtures: strictly prior quote matching, a deduplicating local dlt merge, and rolling baseline validation. No keys, provider requests, live trades, betting recommendations, or GitHub Actions are required. The package is opt-in and does not modify the production runtime.
