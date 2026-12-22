#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -c 'import sys; sys.exit("Disable Python optimization (-O)") if not __debug__ else None'
sha256sum --quiet -c MANIFEST.sha256
echo "PASS: repository integrity"
python verify_claims.py
case "${1:-claims}" in
  claims) exit 0 ;;
  c4|extensions|audit|[01][0-9]) ;;
  *) echo 'Use claims, c4, extensions, audit, or a stage number 01 to 12' >&2; exit 2 ;;
esac
python - <<'PY'
import sys
from importlib.metadata import version
if sys.version_info[:2] != (3,12):
    raise SystemExit("Use CPython 3.12 for the thesis environment")
for line in open("thesis/requirements.txt"):
    name, expected=line.strip().split("==")
    if version(name)!=expected:
        raise SystemExit("Install thesis/requirements.txt in a fresh Python 3.12 environment: "+name)
PY
if [[ "$1" == c4 ]]; then
  cmp extensions/Selection_C4/inputs/bounds.csv thesis/12_policy/bounds.csv
  case "${2:-}" in ""|--refit) bash extensions/Selection_C4/run.sh "${2:-}" ;; *) echo "Use c4 or c4 --refit" >&2; exit 2 ;; esac
  exit 0
fi
if [[ "$1" == audit || "$1" == extensions ]]; then
  if [[ "$1" == audit ]]; then bash thesis/audit.sh; fi
  bash extensions/check.sh
  exit 0
fi
case "$1" in
  07|08|09|11)
    if [[ "${2:-}" != --download ]]; then
      echo 'This stage retrieves external datasets. Review DATA.md and pass --download.' >&2
      exit 2
    fi ;;
esac
root=$PWD
work=$(mktemp -d)
export TMPDIR=$work
echo "Retained replay workspace: $work"
cp -R thesis/"$1"_* "$work/stage"
cd "$work/stage"
case "$1" in
  01) bash run.sh ;;
  02) bash reproduce.sh ;;
  03)
    bash replay_all.sh
    cp "$root"/thesis/01_controls/QUIC_Code_and_Counters_v1.2.0.zip .
    sha256sum -c source.sha256
    unzip -q QUIC_Code_and_Counters_v1.2.0.zip -d ../src
    (cd .. && python src/reconstruct.py src/counters basis)
    python freeze.py
    python explain.py
    python mechanism.py
    cmp frozen.json "$root/thesis/03_validation/frozen.json" ;;
  04|05|06|07|09|11) bash replay.sh ;;
  08) bash fetch.sh; python trade.py; python trade_check.py; cmp trade.csv "$root/thesis/08_tradeoff/trade.csv" ;;
  10) python verify.py; cmp thresholds.csv "$root/thesis/10_scores/thresholds.csv" ;;
  12) sha256sum -c lock; cmp bounds.csv "$root/thesis/11_update/bridge/bounds.csv"
      python test.py; python equal.py
      for f in decisions.csv per_capture.csv; do cmp "$f" "$root/thesis/12_policy/$f"; done ;;
  *) exit 2 ;;
esac
echo "Stage $1 completed. See the stage README for verification scope."
