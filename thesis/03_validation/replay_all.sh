#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python verify.py
python score.py
python paired_summary.py
python verify.py
