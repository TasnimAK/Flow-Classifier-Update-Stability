#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
wd=$(mktemp -d)
unzip -q QUIC_Cross_Evidence.zip -d "$wd/cross"
mkdir "$wd/algo"
cp *.py "$wd/algo/"
here=$PWD
cd "$wd"
cp cross/QUIC_Code_and_Counters_v1.2.0.zip .
sha256sum -c "$here/input.sha256"
unzip -q QUIC_Code_and_Counters_v1.2.0.zip 'counters/*' 'results/*.csv' 'evidence/input_hashes.json' 'source/*.py' reconstruct.py windows.csv -d src
python src/reconstruct.py src/counters basis > rebuild.log
cd algo
python run.py
python summarize.py
cmp results.csv "$here/results.csv"
cmp tables.csv "$here/tables.csv"
echo "Matched tables. Temporary folder: $wd"
