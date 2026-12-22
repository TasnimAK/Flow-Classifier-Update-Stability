import os
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import warnings,sys,hashlib
from pathlib import Path
import pandas as pd,numpy as np,sklearn,scipy
from sklearn.exceptions import ConvergenceWarning
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
warnings.simplefilter('error',ConvergenceWarning)
assert __debug__ and sklearn.__version__=='1.7.2'
print(sys.version,sklearn.__version__,pd.__version__,np.__version__,scipy.__version__)
out=Path('outputs');out.mkdir(exist_ok=True)
d=[pd.read_csv('bridge/day%d.csv'%i) for i in range(7)]
for v in d[:3]:
 assert len(v)==742 and np.all(v.long==np.tile([0,1],371))
 assert (v.groupby(['cat','bin','j']).size()==2).all()
 assert np.array_equal((v.f+v.r>=12).astype(int),v.long)
cols=['f','r','t']
def load(src):
 if src=='USTC':a=pd.read_csv('basis/S01/train.csv')[['packets_fwd','packets_rev','duration_seconds','y']]
 else:a=pd.read_csv('independent/testing.csv').query("proto=='udp'")[['spkts','dpkts','dur','label']]
 a.columns=cols+['y'];return a.reset_index(drop=True)
orig=pd.read_csv('archive/results.csv').query('rep=="P" and model=="LR" and n==371')
rec=[];fits=[];direct=[];checks=[]
for s in ['USTC','UNSW']:
 train=load(s)
 def sig(z):return pd.MultiIndex.from_frame(z[cols])
 seen=sig(pd.concat([train]+d[:3],ignore_index=True));tests={}
 for i in range(3,7):
  v=d[i]
  if i>3:tests[i]=v[~sig(v).isin(seen)][cols].values
  seen=seen.append(sig(v))
 x=train[cols].values;y=train.y.values
 wt={k:len(y)/(2*sum(y==k)) for k in [0,1]}
 sc=StandardScaler().fit(x)
 def fit(extra,day,cell):
  m=LogisticRegression(max_iter=5000,class_weight=wt,random_state=42)
  m.fit(sc.transform(np.vstack([x,extra])),np.r_[y,np.zeros(len(extra))])
  fits.append([s,day,cell,len(x),len(extra),int(m.n_iter_[0]),m.intercept_[0],*m.coef_[0]])
  return {i:m.predict_proba(sc.transform(t))[:,1]>.5 for i,t in tests.items()}
 base=fit(x[:0],-1,'base')
 for day in range(3):
  r=d[day][cols].values; preds={}
  for c,k,j in [('A',0,0),('B',1,0),('C',0,1),('D',1,1)]:
   z=fit(np.c_[r[k::2,:2],r[j::2,2]],day,c);preds[c]=z
   for i,b in z.items():
    a=base[i];nums=[len(a),int(a.sum()),int(b.sum()),int((a&~b).sum()),int((~a&b).sum())]
    rec.append([s,day,i,c,*nums,int((a!=b).sum()),100*(a!=b).mean()])
    if c in 'AD':
     arm='short' if c=='A' else 'long'
     v=orig[(orig.src==s)&(orig.day==day)&(orig.arm==arm)&(orig.target==str(i))]
     assert len(v)==1
     old=v[['N','pre','post','down','up']].values[0].tolist()
     assert nums==old,(s,day,c,i,nums,old)
     checks.append([s,day,i,c,*old,True])
  for i in tests:
   direct.append([s,day,i]+[100*(preds[a][i]!=preds[b][i]).mean() for a,b in ['AB','CD','AC','BD']])
def save(rows,keys,file):
 df=pd.DataFrame(rows,columns=keys.split());df.to_csv(out/(file+'.csv'),index=False);return df
assert len(fits)==26 and len(checks)==36 and len(rec)==72
save(fits,'src day cell original added iterations intercept f_std r_std t_std','fits')
save(checks,'src day test cell N pre post down up match','checks')
lr=save(rec,'src day test cell N pre post down up changed q','cells')
idx=['src','day','test'];con=['B_A','D_C','C_A','D_B']
direct=save(direct,'src day test AB CD AC BD','direct')
def contrast(df,ids):
 z=df.pivot(index=ids,columns='cell',values='q')
 return pd.DataFrame({k:z[k[0]]-z[k[2]] for k in con}).reset_index()
u=contrast(lr,idx)
rf=pd.read_csv('archive/mechanism.csv')
rf['q']=100*rf.changed/rf.N
rf['cell']=['ABCD'[a+2*b] for a,b in zip(rf['count'],rf.duration)]
v=contrast(rf,['src','seed','day','test'])
old=pd.read_csv('archive/contrasts.csv').sort_values(['src','seed','day','test'])
assert np.allclose(v[con],old.iloc[:,4:8],atol=1e-10,rtol=0)
assert (rf.merge(lr,on=idx+['cell'],suffixes=('_rf','_lr'),validate='many_to_one').eval('N_rf==N_lr')).all()
v=v.groupby(idx)[con].mean().reset_index()
res=[];ranges=[]
for name,df in [('RF',v),('LR',u)]:
 df['packet_abs']=df[con[:2]].abs().mean(axis=1)
 df['duration_abs']=df[con[2:]].abs().mean(axis=1)
 df.to_csv(out/(name+'_blocks.csv'),index=False)
 for src,g in df.groupby('src'):
  assert len(g)==9
  res.append([name,src,*g[con+['packet_abs','duration_abs']].mean(),int((g.packet_abs>g.duration_abs).sum())])
  for c in con:ranges.append([name,src,c,g[c].min(),g[c].max()])
save(ranges,'model src contrast low high','ranges')
print(save(res,'model src B_A D_C C_A D_B packet_abs duration_abs count_dominant_of_9','summary').to_string(index=False))
print('Direct disagreement percent');print(direct.groupby('src')[['AB','CD','AC','BD']].mean())
print('PASS: 26 fits, 36 original LR comparisons exactly matched, 54 original RF contrasts verified.')
