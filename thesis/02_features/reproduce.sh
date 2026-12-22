#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c input.sha256
dir=$(mktemp -d "$PWD/check.XXXXXX")
cp *.py "$dir/"
cd "$dir"
unzip -q ../QUIC_Code_and_Counters_v1.2.0.zip 'counters/*' 'results/*.csv' 'evidence/input_hashes.json' 'source/*.py' reconstruct.py windows.csv -d src
python src/reconstruct.py src/counters basis
python paired.py
python sensitivity.py
python weights.py
python validate.py
echo "New results: $dir"
