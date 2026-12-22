#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
sha256sum -c input.sha256
wd=$(mktemp -d)
unzip -q QUIC_Code_and_Counters_v1.2.0.zip 'counters/*' 'results/*.csv' 'evidence/input_hashes.json' 'source/*.py' reconstruct.py windows.csv -d "$wd/src"
mkdir "$wd/cross"
cp -r *.py prior *.sha256 events.jsonl environment.json QUIC_Cross_Plan.txt "$wd/cross/"
here=$PWD
cd "$wd"
python src/reconstruct.py src/counters basis > rebuild.log
cd cross
python seed.py
python freeze.py
python score.py
python audit.py > audit.log
for f in plan.json models.json internal.csv diff.csv counts.csv across.csv external.csv scores.csv summary.csv; do cmp "$f" "$here/$f"; done
echo "All files matched"
