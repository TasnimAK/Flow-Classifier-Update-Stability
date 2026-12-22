"""Run with Python 3.12 on Linux, from the extracted package root."""
import os
for env in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[env]='1'
import numpy as np,pandas as pd,sklearn,sys,warnings,time,hashlib
from pathlib import Path
from multiprocessing import get_context
from sklearn.ensemble import RandomForestClassifier,ExtraTreesClassifier,HistGradientBoostingClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC
from sklearn.linear_model import LogisticRegression
from sklearn.exceptions import ConvergenceWarning
warnings.simplefilter('error',ConvergenceWarning)
assert __debug__ and sklearn.__version__=='1.7.2'
out=Path('outputs');out.mkdir(exist_ok=True)
parts=Path('parts');parts.mkdir(exist_ok=True)
cols=['f','r','b','c','t']
def load(s):
    if s=='USTC':
        a=pd.read_csv('basis/S01/train.csv')[['packets_fwd','packets_rev','bytes_fwd','bytes_rev','duration_seconds','y']]
    else:
        a=pd.read_csv('independent/testing.csv').query("proto=='udp'")[['spkts','dpkts','sbytes','dbytes','dur','label']]
    a.columns=cols+['y']
    assert (a.f>0).all() and (a.r>=0).all()
    return a[cols].to_numpy(float),a.y.to_numpy()
def features(a,rep):
    f,r,b,c,t=a.T
    if rep=='P':return a[:,[0,1,4]]
    gate=(r>0)/(t+1e-6)
    return np.c_[(f+r)*gate,(b+c)*gate,((f+1)/(r+1))/((b+1)/(c+1)+1e-6),c/(f+r+1)]
def cross(df):
    assert len(df)==1000
    assert np.array_equal(df.long.values,np.tile([0,1],500))
    for k in ['cat','bin','j']:assert np.array_equal(df[k].values[::2],df[k].values[1::2])
    a=df[cols].to_numpy(float)
    return {h+c:np.c_[a[p::2,:2],a[b::2,2:4],a[t::2,4]] for h,b in [('L',0),('H',1)]
            for c,p,t in [('A',0,0),('B',1,0),('C',0,1),('D',1,1)]}
def sig(x):return pd.MultiIndex.from_arrays(x.T)
def prepare():
    global data,add
    data={};masks=[];diagnostics=[]
    add=[cross(pd.read_csv('bridge/large%d.csv'%i)) for i in range(3)]
    for i,a in enumerate(add):
        for k,x in a.items():
            diagnostics.append([i,k,len(x),int((x[:,2:4]<x[:,:2]).any(axis=1).sum())])
    pd.DataFrame(diagnostics,columns=['day','cell','n','bytes_below_packets']).to_csv(out/'hybrids.csv',index=False)
    days=[pd.read_csv('bridge/day%d.csv'%i)[cols].to_numpy(float) for i in range(3,7)]
    for s in ['USTC','UNSW']:
        tr,y=load(s)
        seen={r:sig(features(np.vstack([tr]+[x for a in add for x in a.values()]),r)) for r in 'PF'}
        test=[]
        for day,x in enumerate(days,3):
            keep={}
            for r in 'PF':
                idx=sig(features(x,r));keep[r]=~idx.isin(seen[r]);seen[r]=seen[r].append(idx)
            if day>3:
                m=keep['P']&keep['F'];test.append(x[m])
                masks.append([s,day,len(x),sum(keep['P']),sum(m),hashlib.sha256(x[m].tobytes()).hexdigest()])
        for r in 'PF':
            X=features(tr,r);Z=features(np.vstack(test),r)
            assert np.isfinite(X).all() and np.isfinite(Z).all()
            data[s,r]=(X,y,{k:len(y)/(2*sum(y==k)) for k in [0,1]},StandardScaler().fit(X),Z,np.cumsum(list(map(len,test)))[:-1])
    pd.DataFrame(masks,columns='src test raw P_common common checksum'.split()).to_csv(out/'masks.csv',index=False)
def predict(key,addition):
    s,r,m,k=key
    X,y,w,sc,Z,split=data[s,r]
    if addition is not None:
        X=np.vstack([X,features(addition,r)]);y=np.r_[y,np.zeros(len(addition))]
    if m in ['LR','LinearSVC']:X=sc.transform(X);Z=sc.transform(Z)
    args=dict(random_state=k,class_weight=w)
    model=dict(RF=RandomForestClassifier(n_estimators=300,n_jobs=1,**args),
        Extra=ExtraTreesClassifier(n_estimators=300,n_jobs=1,**args),
        LR=LogisticRegression(max_iter=5000,**args),CART=DecisionTreeClassifier(**args),
        HGB=HistGradientBoostingClassifier(early_stopping=False,**args),
        LinearSVC=LinearSVC(dual=False,max_iter=20000,**args))[m]
    model.fit(X,y)
    p=model.decision_function(Z)>0 if m=='LinearSVC' else model.predict_proba(Z)[:,1]>.5
    return np.split(p,split)
def basefit(key):return predict(key,None)
def fit(job):
    key,i,n,cell=job
    path=parts/('_'.join(map(str,(*key,i,n,cell)))+'.csv')
    rows=[]
    for j,(u,v) in enumerate(zip(base[key],predict(key,add[i][cell][:n])),4):
        rows.append([*key,i,n,cell,j,len(v),u.sum(),v.sum(),(u&~v).sum(),(~u&v).sum(),(u!=v).sum()])
    tmp=path.with_suffix('.tmp');pd.DataFrame(rows,columns='src rep model seed day n cell test N pre post down up changed'.split()).to_csv(tmp,index=False)
    tmp.replace(path)
    return path.name
if __name__=='__main__':
    prepare()
    workers=int(os.getenv('WORKERS','8'))
    keys=[(s,r,m,k) for k in [42,91,183] for m in (['LR','CART','HGB','LinearSVC','Extra','RF'] if k==42 else ['RF']) for r in 'PF' for s in ['USTC','UNSW']]
    pool=get_context('fork').Pool
    with pool(workers) as p:base=dict(zip(keys,p.map(basefit,keys,chunksize=1)))
    jobs=[(key,i,n,h+c) for seed in (42,91,183) for n in [371,300,400,500] for i in range(3) for key in keys if key[3]==seed for h in ('L' if key[1]=='P' else 'LH') for c in 'ABCD']
    print('baseline',len(base),'updates',len(jobs),flush=True)
    with pool(workers) as p:
        for j,name in enumerate(p.imap_unordered(fit,jobs),1):
            if j%24==0:print(time.strftime('%H:%M:%S'),j,name,flush=True)
    assert len(list(parts.glob('*.csv')))==len(jobs)
