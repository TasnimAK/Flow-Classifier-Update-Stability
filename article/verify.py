"""Offline verification of the frozen revision. Run in the extracted directory."""
import hashlib
import sys
import subprocess
from pathlib import Path
if not __debug__:
    raise RuntimeError("Run without optimization")
for line in Path("SHA256SUMS.txt").read_text().splitlines():
    expected, file = line.split("  ", 1)
    if hashlib.sha256(Path(file).read_bytes()).hexdigest()!=expected:
        raise RuntimeError("Checksum failure: "+file)
print("Checksums verified",flush=True)
for program in ("replay.py","check_internal.py"):
    subprocess.run([sys.executable,program],check=True)
import pandas as pd
import numpy as np
import joblib
from sklearn.metrics import confusion_matrix
w=pd.read_csv("windows.csv",float_precision="round_trip")
m=w[(w.source=="Merlin") & (w.id=="case") & (w.window=="full")]
assert len(m)==1 and int(m.RF4.iloc[0])==0
np.testing.assert_allclose(m.RF4_score,1/60,atol=1e-12,rtol=0)
print("Table 6: corrected RF4, class 0, score",m.RF4_score.iloc[0])
assert len(w[w.source=="Merlin"])==18
lab=w[w.source=="lab"].merge(pd.read_csv("evidence/lab_groups.csv"),on="id",validate="many_to_one")
assert len(lab)==800 and lab.id.nunique()==160
for row in pd.read_csv("evidence/lab.csv").itertuples():
    sample=lab[lab.window==row.seconds]
    assert len(sample)==160
    np.testing.assert_array_equal(confusion_matrix(sample.label,sample[row.model]).ravel(),[row.tn,row.fp,row.fn,row.tp])
print("Table 8: 20 checkpoint comparisons verified")
a=joblib.load("evidence/S01_A.joblib")
assert int(a.predict(lab.loc[lab.window=="full",a.feature_names_in_]).astype(int).sum())==160
assert lab[(lab.label==0)&(lab.RF4==1)].id.nunique()==3
s=pd.read_csv("evidence/cesnet_decisions.csv")
assert len(s)==7000 and s.record.is_unique
c=s.groupby("scope")[["RF4","LR4","RFraw","LRraw"]].sum()
np.testing.assert_array_equal(c.loc[["complete","prefix"]],[[1462,1,2728,9],[326,3,652,12]])
print("Table 7: archived alert counts verified. Fresh scoring requires CESNET data.")
means=pd.read_csv("results/metrics.csv").groupby("model")[["BA","F1","AUC"]].mean()
np.testing.assert_allclose(means,pd.read_csv("results/means.csv",index_col=0).loc[means.index],atol=1e-12,rtol=0)
assert pd.read_csv("evidence/comparison.csv").changed.sum()==102
print("PASS: frozen replay and stored-result checks")
