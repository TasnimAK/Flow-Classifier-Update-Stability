import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import numpy as np,pandas as pd,sklearn,json,random
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from features import reps
assert sklearn.__version__=='1.7.2'
L=pd.read_csv('../basis/local_371_corrected.csv').assign(y=0)
models={};internal=[];diff=[]
for i in range(1,15):
 sid=f'S{i:02}'
 x=pd.read_csv('../basis/'+sid+'/train.csv');t=pd.read_csv('../basis/'+sid+'/test.csv')
 w={k:len(x)/(2*sum(x.y==k)) for k in (0,1)}
 bx=reps(x);tx=reps(t);lx=reps(L)
 controls=[x.query('y==0').sample(371,replace=True,random_state=1000+j).index for j in range(20)] if i==1 else []
 models[sid]={}
 for key,a in bx.items():
  sc=StandardScaler().fit(a)
  mset=models[sid][key]={}
  for tag,extra in [('base',a[:0]),('local',lx[key])]+[('src%02d'%j,a[idx]) for j,idx in enumerate(controls)]:
   d=np.vstack([a,extra]);y=np.r_[x.y,np.zeros(len(extra),dtype=int)]
   m=LogisticRegression(class_weight=w,random_state=42,max_iter=5000).fit(sc.transform(d),y)
   coef=m.coef_[0]/sc.scale_;bias=m.intercept_[0]-coef@sc.mean_
   z=m.decision_function(sc.transform(tx[key]));p=z>0
   assert np.array_equal(p,tx[key]@coef+bias>0)
   if tag=='base':p0=p
   mset[tag]=dict(a=[bias,*coef],mean=list(sc.mean_),scale=list(sc.scale_),std=[m.intercept_[0],*m.coef_[0]])
   internal.append([sid,key,tag,len(p),sum(p!=p0),sum(t.y!=p),np.mean([np.mean(p[t.y==k]==k) for k in (0,1)]),sum(p0&~p),sum(~p0&p)])
   if tag=='local':
    for j in np.flatnonzero(p!=p0):diff.append([sid,key,t.combined_flow_id[j],int(p0[j]),int(p[j])])
json.dump(models,open('models.json','w'))
pd.DataFrame(internal,columns='split rep tag n changed errors balanced_accuracy down up'.split()).to_csv('internal.csv',index=False)
pd.DataFrame(diff,columns='split rep id before after'.split()).to_csv('diff.csv',index=False)
