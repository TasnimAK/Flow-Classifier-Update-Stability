import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import numpy as np,pandas as pd,json,sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
assert sklearn.__version__=='1.7.2'
R=pd.read_csv
local=R('../basis/local_371_corrected.csv').assign(y=0)
old=R('../src/windows.csv',float_precision='round_trip').query('source=="lab" and window=="full"')
new=R('../validation/repeat_sessions.csv')
F=list(new.columns[new.columns.get_loc('bidirectional_rate_gate'):new.columns.get_loc('A')])
assert len(F)==4 and len(new)==240 and len(old)==160
rows=[];diffs=[]
for i in range(1,15):
 sid=f'S{i:02}'
 base=R(f'../basis/{sid}/train.csv');te=R(f'../basis/{sid}/test.csv')
 aug=pd.concat([base,local],ignore_index=True)
 for mode in ['refit','fixed']:
  for nf in (1,3,4):
   cols=F[:nf]
   sc=StandardScaler().fit(base[cols])
   weights={k:len(base)/(2*sum(base.y==k)) for k in (0,1)}
   designs={'base':local.iloc[:0],'all':local,'one':local.query('bidirectional==0'),'two':local.query('bidirectional==1')}
   if nf==4 and mode=='fixed':
    for a in sorted(local.app_name.unique()):designs[a]=local[local.app_name==a]
    for k in range(20):designs['source'+str(k)]=base.query('y==0').sample(n=371,replace=True,random_state=1000*i+k)
   for name,add in designs.items():
    tr=pd.concat([base,add],ignore_index=True)
    if mode=='refit':sc=StandardScaler().fit(tr[cols])
    m=LogisticRegression(class_weight=weights if mode=='fixed' else 'balanced',random_state=42,max_iter=5000).fit(sc.transform(tr[cols]),tr.y)
    pred=lambda d:m.decision_function(sc.transform(d[cols]))>0
    p=pred(te); q=pred(new); o=pred(old)
    if name=='base':p0=p;q0=q;o0=o
    if mode=='refit' and name=='all' and nf in (1,4):assert np.array_equal(q,new['A' if nf==1 else 'B'])
    ix=np.where(p!=p0)[0]
    if nf==4 and name=='all':
     for j in ix:diffs.append([sid,mode,te.combined_flow_id[j],te.y[j],int(p0[j]),int(p[j])])
    rows.append([sid,mode,nf,name,len(add),len(te),sum(p!=te.y),sum(p!=p0),sum(o),sum(q),sum(q!=q0),sum(o!=o0),m.coef_[0,-1]/sc.scale_[-1]])
df=pd.DataFrame(rows,columns='split mode nf add n test errors changed old new change_new change_old last_coef'.split())
df.to_csv('factorial.csv',index=False)
pd.DataFrame(diffs,columns='split mode id y base all'.split()).to_csv('deltas.csv',index=False)
df['add']=df['add'].str.replace('source[0-9]+','source',regex=True)
print(df.groupby(['mode','nf','add']).agg({'changed':'sum','errors':'sum','old':['min','max'],'new':['min','max'],'change_new':'min','last_coef':['min','max']}).to_string())
