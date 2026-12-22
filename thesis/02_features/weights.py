"""Local inclusion by class-weight reference, keeping class counts used for weights fixed within each contrast."""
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

rows=[];audit=[];cut=[]
for i in range(1,15):
 sid=f'S{i:02}';base=R(f'basis/{sid}/train.csv');te=R(f'basis/{sid}/test.csv')
 aug=pd.concat([base,local],ignore_index=True)
 for wname,ref in [('base',base),('aug',aug)]:
  weights={c:len(ref)/(2*int((ref.y==c).sum())) for c in (0,1)}
  preds={}
  for fitname,tr in [('base',base),('aug',aug)]:
   for key,c in [('1',F[:1]),('1234',F)]:
    m=make_pipeline(StandardScaler(),LogisticRegression(class_weight=weights,max_iter=5000,random_state=42)).fit(tr[c],tr.y)
    p=m.predict(te[c]);q=m.predict(lab[c])
    preds[fitname,key]=p,q
    score=m.predict_proba(te[c])[:,1]; ext=m.predict_proba(lab[c])[:,1]
    cut.append(dict(split=sid,weight_source=wname,training=fitname,inputs=key,max_negative_score=score[p==0].max(),min_positive_score=score[p==1].min(),min_lab_score=ext.min(),max_lab_score=ext.max()))
    rows.append(dict(split=sid,weight_source=wname,training=fitname,inputs=key,internal_errors=sum(p!=te.y),lab_alerts=sum(q),lab_tp=sum(q*lab.label),lab_fp=sum(q*(1-lab.label)),w0=weights[0],w1=weights[1]))
  for key in ('1','1234'):
   p,q=preds['base',key];r,s=preds['aug',key]
   audit.append(dict(split=sid,weight_source=wname,inputs=key,internal_diff=sum(p!=r),lab_diff=sum(q!=s)))
pd.DataFrame(cut).to_csv('score_ranges.csv',index=False)
pd.DataFrame(audit).to_csv('change.csv',index=False)
pd.DataFrame(rows).to_csv('weights.csv',index=False)
