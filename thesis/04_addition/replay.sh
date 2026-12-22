#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
sha256sum -c input.sha256
python score_new.py
python verify_new.py
wd=$(mktemp -d)
unzip -q QUIC_Code_and_Counters_v1.2.0.zip 'counters/*' 'results/*.csv' 'evidence/input_hashes.json' 'source/*.py' reconstruct.py windows.csv -d "$wd/src"
unzip -q QUIC_Validation_Evidence.zip -d "$wd/validation"
mkdir "$wd/test"
cp study.py lock.py frozen_features.py "$wd/test/"
here=$PWD
cd "$wd"
python src/reconstruct.py src/counters basis > rebuild.log
(cd validation && bash replay_all.sh > replay.log)
cd test
python lock.py
cmp models.json "$here/models.json"
cmp plan.json "$here/plan.json"
python study.py > results.log
cmp factorial.csv "$here/factorial.csv"
cmp deltas.csv "$here/deltas.csv"
echo "Matched all results. Temporary copy: $wd"
