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
   d[m.name.split('/')[-2],P(m.name).stem]=b
assert len(d)==28
L=pd.read_csv(io.BytesIO(c.read(next(n for n in c.namelist() if n.endswith('/local_371_corrected.csv')))))
assert len(L)==371 and np.allclose(L[F],csv('data/local_counters_and_features.csv')[F],atol=1e-12,rtol=1e-12)
def check(r):
 p,q,b,h,g,u=[r[k] for k in ['packets_fwd','packets_rev','bytes_fwd','bytes_rev','bidirectional','duration_seconds']]
 assert np.allclose(r[F],np.column_stack([g*(p+q)/(u+1e-6),g*(b+h)/(u+1e-6),((p+1)/(q+1))/((b+1)/(h+1)+1e-6),h/(p+q+1)]),atol=1e-12,rtol=1e-12)
check(L);mer=csv('data/merlin_case.csv');check(mer)
old=csv('data/scenario_metrics.csv').set_index('scenario_id')
env=dict(python=platform.python_version(),sklearn=sklearn.__version__,numpy=np.__version__,pandas=pd.__version__,joblib=joblib.__version__,scipy=scipy.__version__)
print(env,flush=True)
(out/'environment.json').write_text(json.dumps(env))
R=[]
for sid in old.index:
 tr,te=[pd.read_csv(io.BytesIO(d[sid,i])) for i in ['train','test']]
 ref=csv('predictions/'+sid+'_predictions.csv')
 assert te.combined_flow_id.equals(ref.combined_flow_id) and te.y.equals(ref.y_true)
 assert not set(tr.combined_flow_id)&set(te.combined_flow_id) and len(tr)+len(te)==31955
 X=pd.concat([tr[F],L[F]],ignore_index=True);y=tr.y.astype(str).tolist()+['0']*371
 assert X.notna().all().all() and len(X)==old.loc[sid,'train_rows_augmented']
 m=RandomForestClassifier(n_estimators=300,random_state=42,class_weight='balanced',n_jobs=-1).fit(X,y)
 joblib.dump(m,out/(sid+'.joblib'),compress=3)
 v=te.y;pred=m.predict(te[F]).astype(int);s=m.predict_proba(te[F])[:,1]
 ref['new_pred']=pred;ref['new_score']=s;ref.to_csv(out/(sid+'.csv'),index=False)
 tn,fp,fn,tp=confusion_matrix(v,pred).ravel()
 R.append(dict(scenario_id=sid,tn=tn,fp=fp,fn=fn,tp=tp,accuracy=accuracy_score(v,pred),balanced_accuracy=balanced_accuracy_score(v,pred),precision_binary=precision_score(v,pred),recall_binary=recall_score(v,pred),f1_binary=f1_score(v,pred),roc_auc=roc_auc_score(v,s),false_positive_rate=fp/(fp+tn),changed=int((pred!=ref.y_pred).sum()),score_changes_gt_1e_12=int((abs(s-ref.p_class_1)>1e-12).sum()),local_positive=int((m.predict(L[F])=='1').sum())))
 if sid=='S01':
  res=dict(original_score=float(mer.model_score_for_class_1.iloc[0]),corrected_score=float(m.predict_proba(mer[F])[0,1]),corrected_label=int(m.predict(mer[F])[0]),input='archived Merlin aggregate')
  print(res,flush=True);(out/'merlin.json').write_text(json.dumps(res))
 print(sid,R[-1]['changed'],flush=True)
new=pd.DataFrame(R).set_index('scenario_id');new.join(old.add_prefix('old_')).to_csv(out/'comparison.csv')
print(new.mean(),new.changed.sum(),new.score_changes_gt_1e_12.sum())
