#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cp -R 0* 1* "$tmp/"
cd "$tmp"
echo "Working copy $tmp"
unzip -q 01_controls/QUIC_Code_and_Counters_v1.2.0.zip -d src
python src/reconstruct.py src/counters basis
(cd 01_controls && sha256sum -c inputs.sha256)
(cd 02_features && sha256sum -c input.sha256)
(cd 03_validation && python verify.py)
(cd 04_addition && python verify_new.py)
(cd 05_representations && python audit.py)
(cd 06_algorithms && cp tables.csv prior.csv && python summarize.py && cmp tables.csv prior.csv)
(cd 07_independent && python check.py)
(cd 08_tradeoff && python trade_check.py)
(cd 09_sources && sha256sum -c input.sha256)
(cd 10_scores && python verify.py)
(cd 11_update && sha256sum -c manifest.sha256 && cd bridge && python analysis.py && python check.py && sha256sum -c outputs.sha256)
(cd 12_policy && sha256sum -c lock && cp decisions.csv old.csv && cp per_capture.csv matched.csv && python test.py && python equal.py && cmp decisions.csv old.csv && cmp per_capture.csv matched.csv)
cmp 11_update/bridge/bounds.csv 12_policy/bounds.csv
echo 'PASS: thesis offline checks'
