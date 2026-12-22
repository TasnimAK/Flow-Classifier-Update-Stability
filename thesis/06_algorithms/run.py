import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import numpy as np,pandas as pd,sklearn,json,subprocess
from sklearn.ensemble import RandomForestClassifier,ExtraTreesClassifier,HistGradientBoostingClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import balanced_accuracy_score
from features import reps
from frozen_features import frozen_features
from pathlib import Path
from multiprocessing import Pool
assert sklearn.__version__=='1.7.2'
def data(folder):
 subprocess.run(['sha256sum','-c','capture.sha256'],cwd=folder,check=True)
 plan=json.load(open(folder/'plan.json'));ev=list(map(json.loads,open(folder/'events.jsonl')))
 assert len(ev)==len(plan)==240
 rows=[]
 for p,e in zip(plan,ev):
  assert p['id']==e['id'] and e['valid']
  a=e['events'];f=[v for _,s,v in a if s==1];r=[v for _,s,v in a if s==-1]
  x=dict(id=e['id'],profile=p['profile'],packets_fwd=len(f),packets_rev=len(r),bytes_fwd=sum(f),bytes_rev=sum(r),duration_seconds=(a[-1][0]-a[0][0])/1e9,bidirectional=1)
  rows.append(dict(**x,**frozen_features(x)))
 return pd.DataFrame(rows)
C=data(Path('../cross'));T=data(Path('../cross/prior'))
L=pd.read_csv('../basis/local_371_corrected.csv').assign(y=0)
names=['LR','RF','CART','Extra','HGB','LinearSVC']
def work(task):
 i,name,rep,seed,adaptive=task
 sid=f'S{i:02}';x=pd.read_csv('../basis/'+sid+'/train.csv');t=pd.read_csv('../basis/'+sid+'/test.csv')
 wt={k:len(x)/(2*sum(x.y==k)) for k in (0,1)}
 w='balanced' if adaptive else wt
 def X(d):return reps(d)['Project4'][:,:3] if rep=='Drop4' else reps(d)[rep]
 a=X(x);sc=StandardScaler().fit(a)
 transform=sc.transform if name in ('LR','LinearSVC') else lambda x:x
 Z=transform(np.vstack([X(t),X(C),X(T)]));rows=[];detail=[]
 controls=i==1 and seed==42 and rep=='Project4' and not adaptive
 tags=['base','local']+(['src%02d'%j for j in range(20)] if controls else [])
 for tag in tags:
  if tag=='base':d=x
  else:d=pd.concat([x,L if tag=='local' else x.query('y==0').sample(371,replace=True,random_state=1000+int(tag[-2:]))])
  args=dict(random_state=seed,class_weight=w)
  m=dict(LR=LogisticRegression(max_iter=5000,**args),RF=RandomForestClassifier(n_estimators=300,n_jobs=1,**args),CART=DecisionTreeClassifier(**args),Extra=ExtraTreesClassifier(n_estimators=300,n_jobs=1,**args),HGB=HistGradientBoostingClassifier(early_stopping=False,**args),LinearSVC=LinearSVC(dual=False,max_iter=20000,**args))[name]
  m.fit(transform(X(d)),d.y)
  z=m.decision_function(Z) if name=='LinearSVC' else m.predict_proba(Z)[:,1]
  p=z>(0 if name=='LinearSVC' else 0.5)
  if tag=='base':p0=p
  if adaptive and tag=='local':
   ref=pd.read_csv('../src/results/'+sid+'.csv')
   assert np.array_equal(p[:len(t)],ref.RF4)
  for sample,s,df in [('source',slice(0,len(t)),t),('C',slice(len(t),len(t)+240),C),('T',slice(len(t)+240,None),T)]:
   u=p0[s];v=p[s];y=df.y if sample=='source' else None
   rows.append([sid,name,rep,seed,int(adaptive),tag,sample,len(v),sum(v),sum(u!=v),sum(u&~v),sum(~u&v),balanced_accuracy_score(y,v) if y is not None else None,*([sum((df.profile==k)&u&~v) for k in ['short','medium','large','varied']] if sample!='source' else [None]*4)])
   if i==1 and seed==42 and tag in ['base','local'] and rep=='Project4':
    detail.append(pd.DataFrame(dict(model=name,adaptive=int(adaptive),tag=tag,sample=sample,id=df.combined_flow_id if sample=='source' else df.id,z=z[s],decision=v.astype(int))))
 return rows,detail
if __name__=='__main__':
 tasks=[(1,n,'Project4',42,False) for n in names]+[(1,'RF','Project4',42,True)]+[(1,n,r,42,False) for n in names for r in ['Drop4','Volume8']]+[(i,n,'Project4',42,False) for i in range(2,15) for n in names]+[(1,n,'Project4',k,False) for k in [0,1,2,3,4] for n in ['RF','Extra','CART']]
 with Pool(7) as pool:
  res=[pool.apply_async(work,(q,)) for q in tasks]
  completed=[];detail=[]
  for j,(q,v) in enumerate(zip(tasks,res)):
   rows,det=v.get();completed+=rows;detail+=det
   print(j,q,flush=True)
   if j in (6,18,len(tasks)-1):
    pd.DataFrame(completed,columns='split model rep seed adaptive tag sample n alerts changes down up BA short medium large varied'.split()).to_csv('results.csv',index=False)
    pd.concat(detail).to_csv('decisions.csv.gz',index=False)
