#!/bin/bash
set -eu
cd "$(dirname "$0")"
sha256sum -c manifest.sha256
wd=$(mktemp -d)
cp -r selection independent bridge "$wd/"
echo "Working in $wd"
cd "$wd"
(cd independent; bash fetch.sh)
(cd selection; python fetch.py; python prep.py)
unzip -q selection/QUIC_Code_and_Counters_v1.2.0.zip 'counters/*' 'results/*.csv' 'evidence/input_hashes.json' 'source/*.py' reconstruct.py windows.csv -d src
python src/reconstruct.py src/counters basis > rebuild.log
cd bridge
sha256sum -c lock
sha256sum -c lock2
python ces.py
python run.py
python analysis.py
python mechanism.py
python check.py
sha256sum -c outputs.sha256
