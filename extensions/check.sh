#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
for name in lr size SixModels; do
  (cd "$name" && sha256sum --quiet -c MANIFEST.sha256)
  cmp "$name/requirements.txt" ../thesis/requirements.txt
done
for table in mechanism contrasts results; do
  cmp "lr/archive/$table.csv" "../thesis/11_update/bridge/$table.csv"
done
cmp lr/reference_results/cells.csv size/reference_results/cells.csv
cmp size/verified/cells.csv SixModels/verified/cells.csv
(cd lr && python audit.py)
bash size/size_replay.sh
bash SixModels/run.sh
python - <<'PY'
import csv
from collections import Counter
from pathlib import Path
def rows(name):
    with (Path("SixModels/outputs")/(name+".csv")).open(newline="") as f:
        return list(csv.DictReader(f))
for mode in ["primary","historical_seeds"]:
    samples=rows(mode+"_effects")
    assert len(samples)==864
    assert Counter((r["rep"],r["winner"]) for r in samples)=={("P","packet"):432,("F","packet"):416,("F","duration"):8,("F","tie"):8}
anchors=rows("primary_anchors")
assert len(anchors)==432 and sum(r["L"]==r["H"]=="packet" for r in anchors)==335
matched=rows("replication")
assert len(matched)==1152 and all(r["identical"]=="True" for r in matched)
print("PASS: stage 11 extensions. Direct 432/432. Derived mean 416/432. Both byte levels 335/432 (seed 42).")
PY

cmp Selection_C4/inputs/bounds.csv ../thesis/12_policy/bounds.csv
cmp Selection_C4/requirements.txt ../thesis/requirements.txt
bash Selection_C4/run.sh
echo "PASS: stage 12 controlled C4"
