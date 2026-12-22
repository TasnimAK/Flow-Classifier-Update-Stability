"""Recreate the superseded column mapping for an audit only, never for deployment."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
article = Path(__file__).resolve().parents[1] / "article"
sys.path.insert(0,str(article))
from reconstruct import FEATURES
F=list(FEATURES)
basis=Path(sys.argv[1])
local=pd.read_csv(basis/'local_371_corrected.csv')
old=local.copy()
old[F]=local[['bidirectional','bytes_fwd','bytes_fwd','bytes_rev']].to_numpy()
changes=(old[F]!=local[F]).sum().tolist()
print('Changed cells by column',changes,flush=True)
assert changes==[252,371,371,252]
win=pd.read_csv(article/'windows.csv')
merlin=win.query('source=="Merlin" and window=="full"')[F]
audit=pd.read_csv(article/'evidence/comparison.csv').set_index('scenario_id')
for sid,row in audit.iterrows():
 tr=pd.read_csv(basis/sid/'train.csv')
 te=pd.read_csv(basis/sid/'test.csv')
 ref=pd.read_csv(article/'results'/(sid+'.csv'),float_precision='round_trip')
 assert te.combined_flow_id.equals(ref.combined_flow_id)
 m=RandomForestClassifier(n_estimators=300,n_jobs=4,class_weight='balanced',random_state=42)
 m.fit(pd.concat([tr[F],old[F]],ignore_index=True),tr.y.astype(str).tolist()+['0']*len(old))
 p=m.predict_proba(te[F])[:,1]
 n=int(((p>.5)!=ref.RF4).sum())
 delta=int((abs(p-ref.RF4_score)>1e-12).sum())
 print(sid,n,delta,flush=True)
 assert n==row.changed and delta==row.score_changes_gt_1e_12
 if sid=='S01':
  score=m.predict_proba(merlin)[0,1]
  np.testing.assert_allclose(score,287/300,atol=1e-12,rtol=0)
  print('Superseded Merlin score',score)
assert audit.changed.sum()==102
print('PASS: historical mapping audit')
