"""Post-hoc paired decision audit. Run after basis reconstruction from the supplied source archive."""
import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import pandas as pd,numpy as np,itertools as it
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
R=pd.read_csv
local=R('basis/local_371_corrected.csv').assign(y=0)
W=R('src/windows.csv',float_precision='round_trip')
lab=W.query('source=="lab" and window=="full"').copy()
assert len(lab)==lab.id.nunique()==160 and lab.label.sum()==80
F=['bidirectional_rate_gate','bidirectional_byte_gate','ratio_conflict_packet_byte','granularity_asymmetry_rev']
out=[]; pairs=[];changed=[];gap=[]
for i in range(1,15):
 sid=f'S{i:02}'
 tr=pd.concat([R(f'basis/{sid}/train.csv'),local],ignore_index=True)
 te=R(f'basis/{sid}/test.csv')
 ref=R(f'src/results/{sid}.csv')
 assert ref.combined_flow_id.equals(te.combined_flow_id) and ref.y.equals(te.y)
 v=tr.query('bidirectional==1')
 m=DecisionTreeClassifier(max_depth=1,class_weight='balanced',random_state=42).fit(v[['duration_seconds']],v.y)
 g=int(tr.query('bidirectional==0').y.mean()>.5)
 def rule(t):return np.where(t.bidirectional==1,m.predict(t[['duration_seconds']]),g)
 sets={'Dgate':[rule(t) for t in (te,lab,local)]}
 for n in range(1,5):
  for ix in it.combinations(range(4),n):
   key=''.join(str(j+1) for j in ix);c=[F[j] for j in ix]
   lr=make_pipeline(StandardScaler(),LogisticRegression(class_weight='balanced',max_iter=5000,random_state=42)).fit(tr[c],tr.y)
   sets[key]=[lr.predict(t[c]) for t in (te,lab,local)]
 assert (sets['1234'][0]==ref.LR4).all()
 if i==1:assert (sets['1234'][1]==lab.LR4).all()
 for k,(p,q,l) in sets.items():
  out.append(dict(split=sid,inputs=k,internal_n=len(p),internal_errors=sum(p!=te.y),lab_alerts=sum(q),lab_tp=sum(q*lab.label),lab_fp=sum(q*(1-lab.label)),training_local_alerts=sum(l)))
 for a,b in it.combinations(sets,2):
  p,q,l=sets[a];r,s,j=sets[b]
  pairs.append(dict(split=sid,a=a,b=b,internal_n=len(p),internal_diff=sum(p!=r),lab_diff=sum(q!=s),training_local_diff=sum(l!=j)))
 idx=sets['Dgate'][0]!=ref.LR4
 for j in te.index[idx]:changed.append(dict(split=sid,id=te.combined_flow_id[j],y=te.y[j],duration_rule=sets['Dgate'][0][j],lr4=ref.LR4[j]))
 gap.append(dict(split=sid,train_cut_us=m.tree_.threshold[0]*1e6,oneway_class=g,test_max_service_us=1e6*te.query('bidirectional==1 and y==0').duration_seconds.max(),test_min_malware_us=1e6*te.query('bidirectional==1 and y==1').duration_seconds.min()))
for n,data in [('models',out),('pairs',pairs),('differences',changed),('cutoffs',gap)]:pd.DataFrame(data).to_csv(n+'.csv',index=False)
