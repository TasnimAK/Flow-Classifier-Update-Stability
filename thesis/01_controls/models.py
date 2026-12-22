import os
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import numpy as np,pandas as pd,itertools as it,json,time,sys,sklearn
from sklearn.metrics import roc_auc_score,confusion_matrix
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
R=pd.read_csv
design=json.load(open('lab/REGISTERED_DESIGN.json'))
F=design['four_features'];raw='packets_fwd packets_rev bytes_fwd bytes_rev duration_seconds bidirectional'.split()
sets={''.join(str(i+1) for i in a):[F[i] for i in a] for k in [4,1,2,3] for a in it.combinations(range(4),k)}
sets.update(raw=raw,D=['duration_seconds'],P=raw[:2],B=raw[2:4],noD=raw[:4]+raw[-1:])
local=R('basis/local_371_corrected.csv').assign(y=0)
W=R('src/windows.csv',float_precision='round_trip'); lab=W.query('source=="lab" and window=="full"').copy()
mer=W.query('source=="Merlin" and window=="full"')
def model(kind):
 return RandomForestClassifier(n_estimators=300,random_state=42,n_jobs=1,class_weight='balanced') if kind=='RF' else make_pipeline(StandardScaler(),LogisticRegression(class_weight='balanced',max_iter=5000,random_state=42))
def metric(y,s,cut=False):
 p=(s>=.5 if cut else s>.5).astype(int);tn,fp,fn,tp=map(int,confusion_matrix(y,p,labels=[0,1]).ravel())
 return dict(n=len(y),tn=tn,fp=fp,fn=fn,tp=tp,BA=.5*(tn/(tn+fp)+tp/(tp+fn)),AUC=roc_auc_score(y,s),TPR=tp/(tp+fn),FPR=fp/(tn+fp),F1=2*tp/(2*tp+fp+fn))
def fit(job):
 i,kind,name=job;sid=f'S{i:02}';cols=sets[name]
 tr=pd.concat([R(f'basis/{sid}/train.csv'),local],ignore_index=True)
 te=R(f'basis/{sid}/test.csv')
 m=model(kind).fit(tr[cols],tr.y)
 score=m.predict_proba(te[cols])[:,1];row=dict(scenario=sid,model=kind,inputs=name,**metric(te.y,score))
 arch=kind+('4' if name=='1234' else 'raw')
 if name in ['1234','raw']:
  ref=R('src/results/'+sid+'.csv',float_precision='round_trip')
  assert ref.combined_flow_id.equals(te.combined_flow_id) and ref.y.equals(te.y)
  row.update(changed=int(((score>.5)!=ref[arch]).sum()),max_delta=abs(score-ref[arch+'_score']).max())
 if i==1:
  s=m.predict_proba(lab[cols])[:,1];u=m.predict_proba(mer[cols])[0,1]
  row.update({'lab_'+k:v for k,v in metric(lab.label,s).items()});row.update(Merlin_score=u,Merlin=int(u>.5))
  if name in ['1234','raw']:
   row['external_delta']=abs(m.predict_proba(W[cols])[:,1]-W[arch+'_score']).max()
   row['external_changes']=int(((m.predict_proba(W[cols])[:,1]>.5)!=W[arch]).sum())
 return row
if __name__=='__main__':
 print(sklearn.__version__,flush=True)
 jobs=[(i,k,n) for n in ['1234','raw']+[a for a in sets if a not in ['1234','raw']] for k in ['LR','RF'] for i in range(1,15)]
 Path('cache').mkdir(exist_ok=True)
 with ProcessPoolExecutor(int(os.getenv('WORKERS','8'))) as pool:
  with open('cache/fits.jsonl','w') as f:
   for j,row in enumerate(pool.map(fit,jobs)):
    f.write(json.dumps(row)+'\n');f.flush()
    if j%14==13:print(time.ctime(),j+1,row,flush=True)
