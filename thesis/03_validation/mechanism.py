"""Secondary retrospective checks on original 160, distinct from new validation."""
import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import json,numpy as np,pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
from frozen_features import FEATURES
F=list(FEATURES);R=pd.read_csv
local=R('../basis/local_371_corrected.csv').assign(y=0)
d=R('../src/windows.csv',float_precision='round_trip').query('source=="lab" and window=="full"').copy()
rows=[];eq=[];M=json.load(open('frozen.json'))
for i in range(1,15):
 sid=f'S{i:02}'
 base=R(f'../basis/{sid}/train.csv');te=R(f'../basis/{sid}/test.csv')
 aug=pd.concat([base,local],ignore_index=True)
 for key,cols in [('1234',F),('234',F[1:]),('134',[F[0],F[2],F[3]]),('124',[F[0],F[1],F[3]]),('123',F[:3]),('1',F[:1])]:
  sc=StandardScaler().fit(aug[cols])
  m=LogisticRegression(class_weight='balanced',random_state=42,max_iter=5000).fit(sc.transform(aug[cols]),aug.y)
  z=m.decision_function(sc.transform(d[cols]));p=m.predict(sc.transform(te[cols]))
  if key in ['1234','1']:
   ix=M[sid]['B' if key=='1234' else 'A']
   assert np.allclose(z,ix['raw_bias']+d[cols].values@ix['raw_coeff'],atol=1e-10,rtol=1e-11)
  rows.append(dict(split=sid,inputs=key,alerts=sum(z>0),tp=sum((z>0)*d.label),fp=sum((z>0)*(1-d.label)),internal_errors=sum(p!=te.y),auc=roc_auc_score(d.label,z),minimum=z.min(),maximum=z.max()))
 for scaler_name,scaler_data in [('base',base),('aug',aug)]:
  sc=StandardScaler().fit(scaler_data[F])
  for name,tr in [('base',base),('aug',aug)]:
   weight={k:len(base)/(2*sum(base.y==k)) for k in (0,1)}
   m=LogisticRegression(class_weight=weight,random_state=42,max_iter=5000).fit(sc.transform(tr[F]),tr.y)
   c=m.coef_[0]/sc.scale_;b=m.intercept_[0]-c@sc.mean_
   z=m.decision_function(sc.transform(d[F]))
   eq.append(dict(split=sid,scaler=scaler_name,training=name,internal_errors=sum(m.predict(sc.transform(te[F]))!=te.y),alerts=sum(z>0),minimum=z.min(),maximum=z.max(),bias=b,**dict(zip(['a1','a2','a3','a4'],c))))
pd.DataFrame(rows).to_csv('old_refits.csv',index=False)
pd.DataFrame(eq).to_csv('old_scale_control.csv',index=False)
print(pd.DataFrame(rows).groupby('inputs').alerts.agg(['min','max']))
print(pd.DataFrame(eq).head(4).to_string(index=False))
print(pd.DataFrame(eq).groupby(['scaler','training']).alerts.agg(['min','max']))
