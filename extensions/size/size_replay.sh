#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")"
root=$PWD
sha256sum --quiet -c MANIFEST.sha256
python offline.py
if [[ "${1:-}" != --refit ]];then exit 0;fi
work=$(mktemp -d)
echo "Workspace: $work"
cp -r selection independent bridge archive reference_results day.sha256 sensitivity.py analyze_size.py "$work/"
cd "$work"
(cd independent; bash fetch.sh)
(cd selection; python fetch.py)
python "$root/article/reconstruct.py" "$root/article/counters" basis > rebuild.log
(cd bridge; python expanded.py)
sha256sum -c day.sha256
sha256sum -c "$root/large.sha256"
python sensitivity.py
python analyze_size.py
for f in "$root"/verified/*.csv;do cmp "$f" "size_results/$(basename "$f")";done
echo "PASS: all CSVs reproduced."
