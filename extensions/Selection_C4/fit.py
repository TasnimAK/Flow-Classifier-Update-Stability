import os
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[k]='1'
import pandas as pd,numpy as np,sklearn,warnings,itertools,time
from pathlib import Path
from multiprocessing import get_context
from sklearn.ensemble import RandomForestClassifier,ExtraTreesClassifier,HistGradientBoostingClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC
from sklearn.linear_model import LogisticRegression
from sklearn.exceptions import ConvergenceWarning
warnings.simplefilter('error',ConvergenceWarning)
assert sklearn.__version__=='1.7.2' and __debug__
def features(d,rep):
 f,r,b,c,t=d[['f','r','b','c','t']].values.T
 if rep=='P':return np.c_[f,r,t]
 g=(r>0)/(t+1e-6)
 return np.c_[(f+r)*g,(b+c)*g,((f+1)/(r+1))/((b+1)/(c+1)+1e-6),c/(f+r+1)]
def predict(job):
 src,rep,m,day,arm,n=job
 X,y,sc,w=train[src,rep];Z=tests[rep][0]
 if n:
  X=np.vstack([X,updates[rep,day,arm][:n]])
  y=np.r_[y,np.zeros(n)]
 if m in ['LR','LinearSVC']:X=sc.transform(X);Z=sc.transform(Z)
 args=dict(random_state=42,class_weight=w)
 model=dict(RF=RandomForestClassifier(n_estimators=100,n_jobs=1,**args),
  Extra=ExtraTreesClassifier(n_estimators=300,n_jobs=1,**args),
  LR=LogisticRegression(max_iter=5000,**args),CART=DecisionTreeClassifier(**args),
  HGB=HistGradientBoostingClassifier(early_stopping=False,**args),
  LinearSVC=LinearSVC(dual=False,max_iter=20000,**args))[m]
 model.fit(X,y)
 return model.decision_function(Z)>0 if m=='LinearSVC' else model.predict_proba(Z)[:,1]>.5
def calc(job):
 s,r,m,*_=job
 a=base[s,r,m];b=predict(job)
 _,idx,sl=tests[r]
 x=a[idx];y=b[idx]
 return [[*job,t,l,len(x[h]),x[h].sum(),y[h].sum(),(x[h]&~y[h]).sum(),(~x[h]&y[h]).sum()] for t,l,h in sl]
if __name__=='__main__':
 start=time.time()
 train={};updates={};tests={}
 names=['ctu'+str(i) for i in range(42,55)]+['ton']
 data=[pd.read_pickle('raw/'+t+'.pkl') for t in names]
 assert sum(x.y.sum() for x in data[:-1])==148437
 for r in 'PF':
  sl=[];i=0
  for t,d in zip(names,data):
   for l in [0,1]:
    h=np.where(d.y.values==l)[0]+i
    if len(h):sl.append((t,l,h))
   i+=len(d)
  Z,idx=np.unique(np.vstack([features(d,r) for d in data]),axis=0,return_inverse=True)
  tests[r]=Z,idx.ravel(),sl
  print('test',r,i,len(Z),flush=True)
  for src in ['USTC','UNSW']:
   d=pd.read_csv('inputs/'+src+'.csv')
   d=d[['packets_fwd','packets_rev','bytes_fwd','bytes_rev','duration_seconds','y']] if src=='USTC' else d.query("proto=='udp'")[['spkts','dpkts','sbytes','dbytes','dur','label']]
   d.columns=['f','r','b','c','t','y']
   X=features(d,r);y=d.y.values
   train[src,r]=X,y,StandardScaler().fit(X),{k:len(y)/(2*sum(y==k)) for k in [0,1]}
  for j in range(3):
   d=pd.read_csv(f'inputs/large{j}.csv')
   assert len(d)==1000 and np.array_equal(d.long,np.tile([0,1],500)) and (d.groupby(['cat','bin','j']).size()==2).all()
   for i,arm in enumerate(['short','long']):updates[r,j,arm]=features(d.iloc[i::2],r)
 keys=list(itertools.product(['UNSW','USTC'],'PF',['Extra','RF','HGB','LR','CART','LinearSVC']))
 jobs=[(*k,j,a,n) for n in [25,100,371,300,400,500] for j in range(3) for a in ['short','long'] for k in keys]
 pool=get_context('fork').Pool
 with pool(7) as p:base=dict(zip(keys,p.map(predict,[(*k,0,'short',0) for k in keys],chunksize=1)))
 print('bases',time.time()-start,flush=True)
 rows=[]
 with pool(7) as p:
  for i,v in enumerate(p.imap_unordered(calc,jobs,1),1):
   rows.extend(v)
   if i%48==0:print(i,time.time()-start,flush=True)
 cols='src rep model day arm n target y N pre post down up'.split()
 a=pd.DataFrame(rows,columns=cols).sort_values(cols[:8])
 assert (a.post-a.pre==a.up-a.down).all()
 a.to_csv('out/counts.csv',index=False)
 b=pd.read_csv('inputs/bounds.csv').query('rep=="P" and arm!="control" and target!="source"')[cols].replace({'target':{'ctu':'ctu52'}})
 d=a.merge(b,on=cols,validate='one_to_one')
 print('matched',len(d),len(b))
 assert len(d)==len(b)
