import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import numpy as np,pandas as pd,json,itertools
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from pathlib import Path
F=['bidirectional_rate_gate','bidirectional_byte_gate','ratio_conflict_packet_byte','granularity_asymmetry_rev']
R=pd.read_csv
local=R('../basis/local_371_corrected.csv').assign(y=0)
W=R('../src/windows.csv',float_precision='round_trip')
lab=W.query("source=='lab' and window=='full'")
frozen={};rows=[]
for i in range(1,15):
 sid=f'S{i:02}';base=R(f'../basis/{sid}/train.csv');te=R(f'../basis/{sid}/test.csv');ref=R(f'../src/results/{sid}.csv')
 aug=pd.concat([base,local],ignore_index=True);frozen[sid]={}
 for key,cols in [('A',F[:1]),('B',F)]:
  m=make_pipeline(StandardScaler(),LogisticRegression(class_weight='balanced',max_iter=5000,random_state=42)).fit(aug[cols],aug.y)
  sc,lr=m.steps[0][1],m.steps[1][1]; beta=lr.coef_[0];a=beta/sc.scale_;b=lr.intercept_[0]-a@sc.mean_
  val=dict(features=cols,mean=list(sc.mean_),scale=list(sc.scale_),standard_coeff=list(beta),standard_bias=lr.intercept_[0],raw_coeff=list(a),raw_bias=b)
  frozen[sid][key]=val
  for name,d in [('test',te),('oldlab',lab)]:
   z=m.decision_function(d[cols]);raw=d[cols].to_numpy()@a+b
   assert np.allclose(z,raw,atol=1e-10,rtol=1e-11) and np.array_equal(z>0,raw>0)
   if key=='B' and name=='test':assert np.array_equal(z>0,ref.LR4)
   if key=='B' and name=='oldlab' and i==1:assert np.array_equal(z>0,d.LR4)
   rows.append(dict(split=sid,model=key,group=name,n=len(z),pos=int(sum(z>0)),minimum=z.min(),maximum=z.max(),max_error=abs(raw-z).max()))
json.dump(frozen,open('frozen.json','w'),indent=2)
pd.DataFrame(rows).to_csv('algebra_check.csv',index=False)
print(frozen['S01'])
