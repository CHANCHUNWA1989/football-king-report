#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
python3 -c 'import sys; assert sys.version_info[:2] == (3,12), "Python 3.12 required"'
python3 -m venv .venv
.venv/bin/python -m pip --isolated install --only-binary=:all: --index-url https://pypi.org/simple -r requirements.lock.txt
.venv/bin/python -m pip check
export DLT_TELEMETRY=false RUNTIME__DLTHUB_TELEMETRY=false XDG_CACHE_HOME="$PWD/.cache" OPENBLAS_NUM_THREADS=1
.venv/bin/python verify_install.py
