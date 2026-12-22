import os
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[k]='1'
import numpy as np,pandas as pd,sklearn,sys,scipy,warnings,hashlib
from pathlib import Path
from multiprocessing import Pool
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
warnings.simplefilter('error',ConvergenceWarning)
if not __debug__ or sklearn.__version__!='1.7.2':raise RuntimeError('Use sklearn 1.7.2 with assertions enabled')
print(sys.version,sklearn.__version__,np.__version__,pd.__version__,scipy.__version__,flush=True)
out=Path('size_results');out.mkdir(exist_ok=True)
S=['USTC','UNSW'];sizes=[300,371,400,500];cols=['f','r','t']
D=[pd.read_csv('bridge/large%d.csv'%i) for i in range(3)]
days=[pd.read_csv('bridge/day%d.csv'%i) for i in range(7)]
for i,z in enumerate(D):
 pd.testing.assert_frame_equal(z.iloc[:742],days[i],check_exact=True)
 assert len(z)==1000 and np.all(z.long==np.tile([0,1],500))
 assert np.array_equal(z.long,(z.f+z.r>=12).astype(int))
 assert (z.groupby(['cat','bin','j']).size()==2).all()
 for a in ['bin','cat','j']:assert (z[a].values[::2]==z[a].values[1::2]).all()
def load(s,test):
 if s=='USTC':a=pd.read_csv('basis/S01/'+('test' if test else 'train')+'.csv')[['packets_fwd','packets_rev','duration_seconds','y']]
 else:a=pd.read_csv('independent/'+('training' if test else 'testing')+'.csv').query("proto=='udp'")[['spkts','dpkts','dur','label']]
 a.columns=cols+['y'];return a.reset_index(drop=True)
def additions(day):
 r=D[day][cols].values
 return {c:np.c_[r[k::2,:2],r[j::2,2]] for c,k,j in [('A',0,0),('B',1,0),('C',0,1),('D',1,1)]}
extra=[additions(i) for i in range(3)]
def sig(x):return pd.MultiIndex.from_frame(x[cols])
meta=[];inputs={}
for s in S:
 tr=load(s,False);x=tr[cols].values;y=tr.y.values
 old=sig(pd.concat([tr]+days[:3],ignore_index=True))
 common=sig(pd.concat([tr]+[pd.DataFrame(z,columns=cols) for a in extra for z in a.values()],ignore_index=True))
 tests={0:load(s,True)[cols].values};masks={0:np.ones(len(tests[0]),bool)}
 for i in range(3,7):
  df=days[i];idx=sig(df)
  if i>3:
   a=~idx.isin(old);b=~idx.isin(common)
   assert not (b&~a).any()
   tests[i]=df.loc[a,cols].values;masks[i]=b[a]
   meta.append([s,i,int(a.sum()),int(b.sum()),int(a.sum()-b.sum()),hashlib.sha256(tests[i][masks[i]].tobytes()).hexdigest()])
  old=old.append(idx);common=common.append(idx)
 Z,inv=np.unique(np.vstack(list(tests.values())),axis=0,return_inverse=True)
 splits=np.cumsum([len(z) for z in tests.values()])[:-1]
 inputs[s]=(x,y,{k:len(y)/(2*sum(y==k)) for k in (0,1)},StandardScaler().fit(x),Z,inv.ravel(),splits,masks)
pd.DataFrame(meta,columns='src test prior_N common_N excluded sha256'.split()).to_csv(out/'test_masks.csv',index=False)
def pred(s,m,seed,z):
 x,y,w,sc,Z,inv,splits,masks=inputs[s]
 lr=m=='LR'
 model=LogisticRegression(max_iter=5000,class_weight=w,random_state=seed) if lr else RandomForestClassifier(n_estimators=300,n_jobs=1,random_state=seed,class_weight=w)
 tr=sc.transform if lr else lambda x:x
 model.fit(tr(np.vstack([x,z])),np.r_[y,np.zeros(len(z))])
 q=model.predict_proba(tr(Z))[:,1][inv]>.5
 return dict(zip(masks,np.split(q,splits)))
keys=[(s,m,k) for s in S for m in ['RF','LR'] for k in ([42,91,183] if m=='RF' else [42])]
def baseline(key):return pred(*key,np.empty((0,3)))
def update(job):
 key,day,n=job;s,m,seed=key
 mask=inputs[s][-1];a=base[key];rows=[];pairs=[]
 z={c:pred(*key,v[:n]) for c,v in extra[day].items()}
 for i,h in mask.items():
  info=[s,m,seed,day,n,i]
  for c,b in z.items():
   u,v=a[i][h],b[i][h];diff=int((u!=v).sum())
   rows.append(info+[c,len(u),int(u.sum()),int(v.sum()),int((u&~v).sum()),int((~u&v).sum()),diff,len(h),int((a[i]!=b[i]).sum())])
  pairs.append(info+[int((z[k][i][h]!=z[j][i][h]).sum()) for k,j in ('AB','CD','AC','BD')])
 print('finished',job,flush=True)
 return rows,pairs
if __name__=='__main__':
 workers=int(os.environ.get('WORKERS',7))
 with Pool(workers) as p:base=dict(zip(keys,p.map(baseline,keys)))
 jobs=[(k,i,n) for n in [371,300,400,500] for i in range(3) for k in keys]
 rows=[];pairs=[]
 with Pool(workers) as p:
  for rr,pp in p.imap_unordered(update,jobs):
   rows.extend(rr);pairs.extend(pp)
 ix='src model seed day n test'.split()
 pd.DataFrame(rows,columns=ix+'cell N pre post down up changed prior_N prior_changed'.split()).sort_values(ix+['cell']).to_csv(out/'cells.csv',index=False)
 pd.DataFrame(pairs,columns=ix+'AB CD AC BD'.split()).sort_values(ix).to_csv(out/'direct.csv',index=False)
