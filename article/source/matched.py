import pathlib,zipfile,tarfile,hashlib,json,io,sys,platform
import pandas as pd,numpy as np, sklearn,joblib,scipy
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix,accuracy_score,balanced_accuracy_score,precision_score,recall_score,f1_score,roc_auc_score
P=pathlib.Path
base=P(sys.argv[1]);out=P(sys.argv[2]);out.mkdir(exist_ok=False)
def locate(p):return next(base.rglob(p))
z=zipfile.ZipFile(locate('Tasnim_QUIC_Reproduction_v1.zip'))
c=zipfile.ZipFile(locate('Thesis_Tasnim_Methodology_Closure_20261023.zip'))
def read(n):return z.read('Tasnim_QUIC_Reproduction_v1/'+n)
def csv(n):return pd.read_csv(io.BytesIO(read(n)))
def sha(b):return hashlib.sha256(b).hexdigest()
F=json.loads(read('configuration.json'))['feature_order']
a=json.loads(read('provenance/archived_forest_assessment.json'))['input_hashes']
d={}
with tarfile.open(locate('Tasnim_Remaining_Evidence.tar.gz')) as t:
 for m in t:
  if m.isfile() and 'safe_derived_v2_pack_2026-04-13/S' in m.name and m.name.endswith(('/train.csv','/test.csv')):
   b=t.extractfile(m).read()
   assert sha(b)==next(value for key,value in a.items() if key.endswith('/'+m.name))
   d[m.name.split("/")[-2],P(m.name).stem]=b
  if m.name.endswith('/restricted_combined_flow_basis_v2_2026-04-13_leakage_pruned.csv'):
   raw=pd.read_csv(t.extractfile(m)).set_index('combined_flow_id')
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import balanced_accuracy_score,f1_score,roc_auc_score,confusion_matrix
R=['packets_fwd','packets_rev','bytes_fwd','bytes_rev','duration_seconds','bidirectional']
L=csv('data/local_counters_and_features.csv');B=csv('data/local_training_features.csv');M=csv('data/merlin_case.csv')
assert B.app_name.equals(L.app_name)
audit=[]
for f in F:
 audit.append([f,sum(~np.isclose(B[f],L[f],atol=1e-12,rtol=1e-12)),','.join(k for k in R if np.array_equal(B[f],L[k]))])
pd.DataFrame(audit,columns=['feature','changed','exact_counter_matches']).to_csv(out/'audit.csv',index=False)
print(audit,flush=True)
def derive(r):
 p,q,b,h,u,g=[r[k] for k in R];n=p+q
 return np.column_stack([g*n/(u+1e-6),g*(b+h)/(u+1e-6),((p+1)/(q+1))/((b+1)/(h+1)+1e-6),h/(n+1)])
assert raw.index.is_unique and len(raw)==31955
for r in [L,M]:np.testing.assert_allclose(derive(r),r[F],atol=1e-12,rtol=1e-12)
stats=[]
for sid in sorted(set(k[0] for k in d)):
 tr,te=[pd.read_csv(io.BytesIO(d[sid,i])) for i in ['train','test']]
 assert not set(tr.member_name)&set(te.member_name)
 for r in [tr,te]:
  v=raw.loc[r.combined_flow_id]
  assert np.array_equal(v.member_name,r.member_name)
  r[R]=v[R].values
  np.testing.assert_allclose(derive(r),r[F],rtol=1e-8,atol=1e-8)
 X=pd.concat([tr,L],ignore_index=True);y=tr.y.astype(str).tolist()+['0']*371
 pred=te[['combined_flow_id','y']].copy()
 for name,cols in [('RF4',F),('LR4',F),('RFraw',R),('LRraw',R)]:
  m=RandomForestClassifier(n_estimators=300,random_state=42,class_weight='balanced',n_jobs=4) if name.startswith('RF') else make_pipeline(StandardScaler(),LogisticRegression(class_weight='balanced',max_iter=5000,random_state=42))
  m.fit(X[cols],y)
  if sid=='S01':joblib.dump(m,out/(name+'.joblib'),compress=3)
  s=m.predict_proba(te[cols])[:,1];p=m.predict(te[cols]).astype(int)
  pred[name]=p;pred[name+'_score']=s
  if name=='RF4':
   ref=pd.read_csv(base/'Major_Revision_Step01_Model_Verification'/(sid+'.csv'))
   assert np.array_equal(p,ref.new_pred) and np.allclose(s,ref.new_score,atol=1e-12,rtol=0)
  tn,fp,fn,tp=confusion_matrix(te.y,p).ravel()
  stats.append(dict(scenario=sid,model=name,tn=tn,fp=fp,fn=fn,tp=tp,BA=balanced_accuracy_score(te.y,p),F1=f1_score(te.y,p),AUC=roc_auc_score(te.y,s)))
 pred.to_csv(out/(sid+'.csv'),index=False)
 print(sid,flush=True)
assert len(stats)==56
res=pd.DataFrame(stats);res.to_csv(out/'metrics.csv',index=False)
means=res.groupby('model')[['BA','F1','AUC']].mean();means.to_csv(out/'means.csv');print(means)
