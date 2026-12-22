import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import pandas as pd,numpy as np,json,glob
from multiprocessing import Pool
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
K=['f','r','b','c','t']
def src(s,test):
 if s=='USTC':
  d=pd.read_csv('../basis/S01/'+('test' if test else 'train')+'.csv')
  d=d[['packets_fwd','packets_rev','bytes_fwd','bytes_rev','duration_seconds','y']]
 else:
  d=pd.read_csv('../independent/'+('training' if test else 'testing')+'.csv').query('proto=="udp"')[['spkts','dpkts','sbytes','dbytes','dur','label']]
 d.columns=K+['y'];return d.reset_index(drop=True)
def features(d,rep):
 f,r,t=d.f.values,d.r.values,d.t.values
 if rep=='P':return np.c_[f,r,t]
 b,c=d.b.values,d.c.values;g=(r>0)/(t+1e-6)
 return np.c_[(f+r)*g,(b+c)*g,((f+1)/(r+1))/((b+1)/(c+1)+1e-6),c/(f+r+1)]
U=[]
for l in open('../independent/events.jsonl'):
 a=json.loads(l)['events'];f=[v for _,s,v in a if s==1];r=[v for _,s,v in a if s==-1]
 U.append([len(f),len(r),sum(f),sum(r),(a[-1][0]-a[0][0])/1e9])
D=[pd.read_csv('day%d.csv'%i) for i in range(7)]
for x in D[:3]:
 assert len(x)==742 and np.all(x.long.values==np.tile([0,1],371))
 assert (x.groupby(['cat','bin','j']).size()==2).all()
groups={}
for f in sorted(glob.glob('../selection/clean/ctu*.gz')+['../selection/clean/ton.csv.gz']):
 d=pd.read_csv(f).query('t>=0 and f+r>0 and f>=0 and r>=0')
 groups[os.path.basename(f).split('.')[0]]=d
def prepare(s,rep):
 train=src(s,False);v={'source':src(s,True),'U':pd.DataFrame(U,columns=K)}
 cols=['f','r','t'] if rep=='P' else K
 sig=lambda d:pd.MultiIndex.from_frame(d[cols])
 seen=sig(pd.concat([train]+D[:3],ignore_index=True))
 for i in range(3,7):
  d=D[i];v[str(i)]=d[~sig(d).isin(seen)];seen=seen.append(sig(d))
 if rep=='P':v.update(groups)
 z=np.vstack([features(d,rep) for d in v.values()])
 z,idx=np.unique(z,axis=0,return_inverse=True)
 return train,v,z,idx.ravel()
A={(s,r):prepare(s,r) for s in ['USTC','UNSW'] for r in ['P','F']}
def work(job):
 s,rep,m,day=job
 train,v,z,idx=A[s,rep];x=features(train,rep);y=train.y.values
 sc=StandardScaler().fit(x);tr=sc.transform if m=='LR' else lambda x:x
 wt={k:len(y)/(2*sum(y==k)) for k in [0,1]}
 def fit(d):
  model=(RandomForestClassifier(n_estimators=100,n_jobs=1,random_state=42,class_weight=wt) if m=='RF' else LogisticRegression(max_iter=5000,random_state=42,class_weight=wt))
  model.fit(tr(np.vstack([x,features(d,rep)])),np.r_[y,np.zeros(len(d))])
  return model.predict_proba(tr(z))[:,1][idx]
 base=fit(train.iloc[:0]);rows=[]
 for arm,d in [('short',D[day].iloc[::2]),('long',D[day].iloc[1::2]),('control',train[train.y==0].sample(371,random_state=104+day))]:
  for n in [25,100,371]:
   p=fit(d.iloc[:n]);i=0
   for name,t in v.items():
    sl=slice(i,i+len(t));i+=len(t);a=base[sl]>.5;b=p[sl]>.5
    for label in ([0,1] if 'y' in t else [-1]):
     h=t.y.values==label if label>=0 else np.ones(len(t),bool)
     if h.sum():rows.append([s,rep,m,day,arm,n,name,label,h.sum(),a[h].sum(),b[h].sum(),(a&~b&h).sum(),(~a&b&h).sum(),np.abs(base[sl][h]-p[sl][h]).mean()])
 assert i==len(idx)
 print(job,flush=True)
 return rows
if __name__=='__main__':
 with Pool(6) as pool:
  out=list(pool.imap_unordered(work,[(s,r,m,i) for s,r in A for m in ['LR','RF'] for i in range(3)]))
 df=pd.DataFrame(sum(out,[]),columns='src rep model day arm n target y N pre post down up mad'.split())
 df.sort_values(list(df.columns[:8])).to_csv('results.csv',index=False)
