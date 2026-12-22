"""Refit the four matched classifiers per scenario and compare against archived outputs."""

import os

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"
from reconstruct import ROOT, FEATURES, RAW
from pathlib import Path
import numpy as np, pandas as pd, joblib, sys
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import (
    confusion_matrix,
    balanced_accuracy_score,
    f1_score,
    roc_auc_score,
)

base = Path(sys.argv[1])
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=False)
local = pd.read_csv(base / "local_371_corrected.csv")
if len(local) != 371:
    raise ValueError("Incorrect number of local observations")
result = []
audit = []
for n in range(1, 15):
    sid = f"S{n:02d}"
    tr, te = [pd.read_csv(base / sid / (role + ".csv")) for role in ("train", "test")]
    if len(tr) + len(te) != 31955 or set(tr.member_name) & set(te.member_name):
        raise ValueError(sid)
    x = pd.concat([tr, local], ignore_index=True)
    y = tr.y.astype(str).tolist() + ["0"] * 371
    pred = te[["combined_flow_id", "y"]].copy()
    for name in ("RF4", "LR4", "RFraw", "LRraw"):
        columns = list(FEATURES if name.endswith("4") else RAW)
        m = (
            RandomForestClassifier(
                n_estimators=300, random_state=42, class_weight="balanced", n_jobs=4
            )
            if name.startswith("RF")
            else make_pipeline(
                StandardScaler(),
                LogisticRegression(
                    class_weight="balanced", max_iter=5000, random_state=42
                ),
            )
        )
        m.fit(x[columns], y)
        if n == 1:
            joblib.dump(m, out / (name + ".joblib"), compress=3)
        s = m.predict_proba(te[columns])[:, 1]
        p = m.predict(te[columns]).astype(int)
        pred[name] = p
        pred[name + "_score"] = s
        tn, fp, fn, tp = confusion_matrix(te.y, p).ravel()
        result.append(
            dict(
                scenario=sid,
                model=name,
                tn=tn,
                fp=fp,
                fn=fn,
                tp=tp,
                BA=balanced_accuracy_score(te.y, p),
                F1=f1_score(te.y, p),
                AUC=roc_auc_score(te.y, s),
            )
        )
    pred.to_csv(out / (sid + ".csv"), index=False)
    ref = pd.read_csv(ROOT / "results" / (sid + ".csv"), float_precision="round_trip")
    if not ref[["combined_flow_id", "y"]].equals(pred[["combined_flow_id", "y"]]):
        raise ValueError(sid)
    for name in ("RF4", "LR4", "RFraw", "LRraw"):
        key = name + "_score"
        audit.append(
            dict(
                scenario=sid,
                model=name,
                n=len(te),
                changed=int((pred[name] != ref[name]).sum()),
                max_score_difference=float(abs(pred[key] - ref[key]).max()),
            )
        )
    print(sid, audit[-4:], flush=True)
pd.DataFrame(result).to_csv(out / "metrics.csv", index=False)
report = pd.DataFrame(audit)
report.to_csv(out / "refit_audit.csv", index=False)
if report.changed.sum() or report.max_score_difference.max() > 1e-12:
    raise ValueError("See refit_audit.csv")
print("All 56 fits verified")
