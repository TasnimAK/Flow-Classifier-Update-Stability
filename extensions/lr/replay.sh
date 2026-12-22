#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
root=$(cd "$(dirname "$0")" && pwd)
cd "$root"
sha256sum --quiet -c MANIFEST.sha256
python -c 'import sys;sys.exit(0 if __debug__ and sys.version_info[:2]==(3,12) else 1)'
work=$(mktemp -d)
echo "Results retained under $work"
cp -r bridge independent selection archive compare.py "$work/"
cd "$work"
mkdir outputs
(cd independent && bash fetch.sh)
(cd selection && python fetch.py)
python "$root/article/reconstruct.py" "$root/article/counters" basis > rebuild.log
(cd bridge && python ces.py)
sha256sum -c "$root/day.sha256"
python compare.py
for path in "$root"/reference_results/*.csv; do
  cmp "$path" "outputs/$(basename "$path")"
done
echo 'PASS: All output CSVs matched exactly.'
