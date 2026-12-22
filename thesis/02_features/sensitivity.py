"""Separate sensitivity check. Excludes one local application or all local additions; class weights refit."""
import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import pandas as pd,numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
R=pd.read_csv
local=R('basis/local_371_corrected.csv').assign(y=0)
W=R('src/windows.csv',float_precision='round_trip')
lab=W.query('source=="lab" and window=="full"').copy()
F=['bidirectional_rate_gate','bidirectional_byte_gate','ratio_conflict_packet_byte','granularity_asymmetry_rev']
rows=[]
for i in range(1,15):
 sid=f'S{i:02}';base=R(f'basis/{sid}/train.csv');te=R(f'basis/{sid}/test.csv')
 for omit in ['none','all']+sorted(local.app_name.unique()):
  held=local if omit=='all' else local[local.app_name==omit]
  tr=pd.concat([base,local.drop(held.index)],ignore_index=True)
  fits={}
  for key,c in [('1',F[:1]),('1234',F)]:
   m=make_pipeline(StandardScaler(),LogisticRegression(class_weight='balanced',max_iter=5000,random_state=42)).fit(tr[c],tr.y)
   fits[key]=[m.predict(t[c]) if len(t) else np.array([],int) for t in (te,lab,held)]
  a,b,h=fits['1'];r,s,j=fits['1234']
  rows.append(dict(split=sid,omit=omit,internal_n=len(a),internal_diff=sum(a!=r),internal_errors_1=sum(a!=te.y),internal_errors_1234=sum(r!=te.y),lab_diff=sum(b!=s),lab_alerts_1=sum(b),lab_alerts_1234=sum(s),held_local_n=len(h),held_local_alerts_1=sum(h),held_local_alerts_1234=sum(j),held_local_diff=sum(h!=j)))
pd.DataFrame(rows).to_csv('sensitivity.csv',index=False)
