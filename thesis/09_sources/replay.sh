#!/bin/bash
set -eu
cd "$(dirname "$0")"
sha256sum -c input.sha256
wd=$(mktemp -d)
mkdir "$wd/selection" "$wd/selection/clean" "$wd/independent"
cp fetch.py prep.py evaluate.py dns.py manifest.tsv ceslist "$wd/selection/"
cp events.jsonl local_371_corrected.csv "$wd/independent/"
unzip -q QUIC_Code_and_Counters_v1.2.0.zip 'counters/*' 'results/*.csv' 'evidence/input_hashes.json' 'source/*.py' reconstruct.py windows.csv -d "$wd/src"
here=$PWD
cd "$wd"
python src/reconstruct.py src/counters basis > rebuild.log
cd selection
python fetch.py
python prep.py
python evaluate.py
python dns.py
for f in compare.csv duration.csv port53.csv; do cmp "$f" "$here/$f"; done
