#!/usr/bin/env bash
set -eu -o pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
sha256sum -c --quiet MANIFEST.sha256
job=$(mktemp -d)
echo "Run directory: $job"
cp -r verified analyze.py verify.py extra_checks.py "$job/"
mkdir -p "$job/outputs"
if [[ "${1:-}" == --refit ]];then
  cp -r article independent selection bridge day.sha256 large.sha256 check_features.py experiment.py "$job/"
  (cd "$job"; bash independent/fetch.sh; (cd selection; python fetch.py)
  python article/reconstruct.py article/counters basis
  (cd bridge; python expanded.py)
  sha256sum -c day.sha256 large.sha256
  python check_features.py
  python experiment.py
  python analyze.py --collect)
else
  cp outputs/cells.csv "$job/outputs/"
  (cd "$job"; python analyze.py)
fi
(cd "$job"; python extra_checks.py; python verify.py)
for f in "$job"/outputs/*.csv;do cmp "$f" "outputs/$(basename "$f")";done
echo "PASS. All regenerated output tables match."
