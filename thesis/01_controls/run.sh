#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c inputs.sha256
root=$PWD
work=$(mktemp -d "$root/replay.XXXXXX")
echo "$work"
cp models.py simple.py diagnose.py summarize.py "$work"
cd "$work"
mkdir out
unzip -q "$root/QUIC_Code_and_Counters_v1.2.0.zip" 'counters/*' 'results/*.csv' 'evidence/*.csv' 'evidence/input_hashes.json' 'source/*.py' reconstruct.py windows.csv -d src
unzip -q "$root/tasnim_controlled_quic_results_20261023_RESULT.zip" train.csv final_test_ground_truth.csv final_test_features.csv PREDICTIONS_BEFORE_TEST_LABEL_READ.csv REGISTERED_DESIGN.json -d lab
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install numpy==2.3.5 pandas==2.2.3 scipy==1.17.0 joblib==1.5.3 scikit-learn==1.7.2 threadpoolctl==3.6.0
python src/reconstruct.py src/counters basis
python models.py
python simple.py
python diagnose.py
mv out/lab_refits.csv out/lab_sensitivity_172.csv
python -m pip install scikit-learn==1.9.1 narwhals==2.31.0
python diagnose.py
python summarize.py
echo "Replay results: $work/out"
