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
from sklearn.metrics import confusion_matrix
subprocess.run(['sha256sum','-c','locked.sha256'],check=True)
subprocess.run(['sha256sum','-c','unsw.sha256'],check=True)
U=data(Path('.')); C=data(Path('C')); T=data(Path('T'))
assert U.profile.value_counts().min()==60
K=['packets_fwd','packets_rev','bytes_fwd','bytes_rev','duration_seconds']
def rebuild(d,offset=0):
 d=d.copy()
 for s in ['fwd','rev']:d['bytes_'+s]+=offset*d['packets_'+s]
 d['bidirectional']=(d.packets_rev>0).astype(int)
 d[list(FEATURES)]=pd.DataFrame([frozen_features(r) for r in d[K+['bidirectional']].to_dict('records')]).values
 return d
from frozen_features import FEATURES
def load(file,n,normal):
 d=pd.read_csv(file+'.csv')
 assert len(d)==n and sum(d.label==0)==normal
 d=d.query("proto=='udp'").rename(columns=dict(spkts=K[0],dpkts=K[1],sbytes=K[2],dbytes=K[3],dur=K[4],label='y'))
 return rebuild(d[['id','y']+K].reset_index(drop=True))
A=load('testing',175341,56000);B=load('training',82332,37000)
L=pd.read_csv('local_371_corrected.csv').assign(y=0)
assert np.allclose(rebuild(L)[list(FEATURES)],L[list(FEATURES)])
D=pd.MultiIndex.from_frame(B[K]).isin(pd.MultiIndex.from_frame(A[K]))
print('Overlap',sum(D),'of',len(B),flush=True)
views={0:[L,U,C,T],28:[rebuild(x,28) for x in [L,U,C,T]]}
def work(task):
 name,kind,tag=task
 l,u,c,t=views[28 if kind=='header28' else 0]
 x=A.drop_duplicates(K) if kind=='unique' else A
 w={k:len(x)/(2*sum(x.y==k)) for k in (0,1)}
 def X(d):
  if kind=='counts':return d[[K[0],K[1],K[4]]].to_numpy(float)
  if kind in ('Raw6','Volume8'):return reps(d)[kind]
  return d[list(FEATURES)].to_numpy(float)
 a=X(x);sc=StandardScaler().fit(a)
 transform=sc.transform if name in ('LR','LinearSVC') else lambda x:x
 if tag=='base':d=x
 else:d=pd.concat([x,l if tag=='local' else x.query('y==0').sample(371,replace=True,random_state=1000+int(tag[-2:]))])
 args=dict(random_state=42,class_weight=w)
 m=dict(LR=LogisticRegression(max_iter=5000,**args),RF=RandomForestClassifier(n_estimators=300,n_jobs=1,**args),CART=DecisionTreeClassifier(**args),Extra=ExtraTreesClassifier(n_estimators=300,n_jobs=1,**args),HGB=HistGradientBoostingClassifier(early_stopping=False,**args),LinearSVC=LinearSVC(dual=False,max_iter=20000,**args))[name]
 m.fit(transform(X(d)),d.y)
 v=B[~D].drop_duplicates(K) if kind=='unique' else B
 Z=transform(np.vstack([X(q) for q in [v,u,c,t]]))
 z=m.decision_function(Z) if name=='LinearSVC' else m.predict_proba(Z)[:,1]
 p=z>(0 if name=='LinearSVC' else 0.5)
 return np.split(p,[len(v),len(v)+240,len(v)+480]),z
if __name__=='__main__':
 prim=['LR','RF'];names=prim+['CART','Extra','HGB','LinearSVC']
 jobs=[(n,'main',tag) for n in names for tag in ['base','local']]+[(n,kind,tag) for kind in ['header28','counts','Raw6','Volume8','unique'] for n in prim for tag in ['base','local']]+[(n,'main','src%02d'%k) for k in range(20) for n in prim]
 rows=[];out=[];base={}
 with Pool(7) as pool:
  for idx,((n,kind,tag),(ps,z)) in enumerate(zip(jobs,pool.imap(work,jobs))):
   v=B[~D].drop_duplicates(K) if kind=='unique' else B
   if tag=='base':base[n,kind]=ps
   if kind=='main' and tag in ['base','local']:
    out.append(pd.DataFrame(dict(model=n,tag=tag,sample=np.repeat(['source','U','C','T'],[len(v),240,240,240]),id=np.concatenate([q.id.values for q in [v,U,C,T]]),z=z,decision=np.concatenate(ps).astype(int))))
   for i,(lab,q) in enumerate([('source',v),('U',U),('C',C),('T',T),('unseen',v)]):
    if i==4 and kind=='unique':continue
    j=i if i!=4 else 0
    a=base[n,kind][j];b=ps[j]
    if i==4:a=a[~D];b=b[~D];q=q[~D]
    metrics=[balanced_accuracy_score(q.y,b),*confusion_matrix(q.y,b,labels=[0,1]).ravel()] if j==0 else [None]*5
    profiles=[sum((q.profile==k)&a&~b) for k in ['short','medium','large','varied']] if j!=0 else [None]*4
    rows.append([n,kind,tag,lab,len(a),sum(a),sum(b),sum(a!=b),sum(a&~b),sum(~a&b),*metrics,*profiles])
   if idx in (11,31,71):
    df=pd.DataFrame(rows,columns='model kind tag sample N before after changed down up BA TN FP FN TP short medium large varied'.split())
    df.to_csv('results.csv',index=False)
    print('finished',idx+1,flush=True)
 pd.concat(out).to_csv('decisions.csv.gz',index=False)
