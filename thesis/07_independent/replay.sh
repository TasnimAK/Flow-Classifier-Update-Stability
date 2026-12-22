#!/bin/bash
set -eu
cd "$(dirname "$0")"
bash fetch.sh
sha256sum -c input.sha256
wd=$(mktemp -d)
mkdir "$wd/study"
cp -r *.py *.sha256 C T *.json *.jsonl training.csv testing.csv local_371_corrected.csv UNSW_Plan.txt "$wd/study/"
unzip -q QUIC_Code_and_Counters_v1.2.0.zip 'counters/*' 'results/*.csv' 'evidence/input_hashes.json' 'source/*.py' reconstruct.py windows.csv -d "$wd/src"
here=$PWD
cd "$wd"
python src/reconstruct.py src/counters basis > rebuild.log
cd study
python test.py
python check.py
python same.py
cmp results.csv "$here/results.csv"
cmp ustc.csv "$here/ustc.csv"
echo "All matched. Temporary directory $wd"
