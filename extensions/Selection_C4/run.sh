#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c --quiet MANIFEST.sha256
p=$(mktemp -d)
echo "Results directory $p"
cp -r *.py *.sh plan.sha256 PLAN.txt manifest.tsv input.sha256 article independent selection bridge "$p/"
mkdir -p "$p/inputs" "$p/out"
cp inputs/bounds.csv "$p/inputs"
if [[ ${1:-} == --refit ]]; then
 (cd "$p"; bash fetch.sh; python prep.py; bash independent/fetch.sh; (cd selection; python fetch.py); python article/reconstruct.py article/counters basis; (cd bridge; python expanded.py); cp bridge/large*.csv inputs; cp basis/S01/train.csv inputs/USTC.csv; cp independent/testing.csv inputs/UNSW.csv; bash runfit.sh)
else
 cp out/counts.csv "$p/out/"
fi
(cd "$p"; python policy.py; python verify.py; python diagnostics.py; python linkage.py)
for file in out/*.csv;do cmp "$file" "$p/$file";done
echo 'PASS: all output tables match'
