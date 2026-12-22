#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -c 'import sys; assert sys.version_info[:3]==(3,10,19) and __debug__' || { echo 'Use CPython 3.10.19 without -O'; exit 1; }
(cd article && python verify.py && python test_extraction.py)
python checks/lab.py
python checks/paired.py
if [[ "${1:-}" == "--refit" ]]; then
  run=$(mktemp -d)
  echo "Refit directory $run"
  (cd article && python reconstruct.py counters "$run/basis" && python refit.py "$run/basis" "$run/fits")
  python checks/correction.py "$run/basis"
fi
