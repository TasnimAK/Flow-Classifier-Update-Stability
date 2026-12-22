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
lab=zipfile.ZipFile(locate('tasnim_controlled_quic_results_20261023_RESULT.zip'))
q=pd.read_csv(io.BytesIO(lab.read('dataset.csv')))
assert q.session_id.nunique()==len(q)==400
check(q)
test=q.split=='test'
assert test.sum()==160 and q.label[test].sum()==80
stats=[];external=[];local=[]
def metrics(y,p,s):
 tn,fp,fn,tp=confusion_matrix(y,p,labels=[0,1]).ravel()
 return dict(n=len(y),tn=tn,fp=fp,fn=fn,tp=tp,ba=balanced_accuracy_score(y,p),f1=f1_score(y,p),precision=precision_score(y,p,zero_division=0),recall=recall_score(y,p),auc=roc_auc_score(y,s),fpr=fp/(fp+tn))
for sid in old.index:
 tr,te=[pd.read_csv(io.BytesIO(d[sid,i])) for i in ['train','test']]
 ref=csv('predictions/'+sid+'_predictions.csv')
 assert te.combined_flow_id.equals(ref.combined_flow_id) and te.y.equals(ref.y_true)
 assert not set(tr.combined_flow_id)&set(te.combined_flow_id) and len(tr)+len(te)==31955
 assert not set(tr.member_name)&set(te.member_name)
 hist=pd.read_csv(base/'Major_Revision_Step01_Model_Verification'/(sid+'.csv'))
 assert hist.combined_flow_id.equals(te.combined_flow_id)
 paired=ref[['combined_flow_id','member_name','y_true']].copy()
 for arm in ['A','C']:
  X=tr[F] if arm=='A' else pd.concat([tr[F],L[F]],ignore_index=True)
  y=tr.y.astype(str).tolist()+['0']*(len(X)-len(tr))
  clf=RandomForestClassifier(n_estimators=300,random_state=42,class_weight='balanced',n_jobs=-1).fit(X,y)
  joblib.dump(clf,out/(sid+'_'+arm+'.joblib'),compress=3)
  def score(data):return clf.predict(data[F]).astype(int),clf.predict_proba(data[F])[:,1]
  p,s=score(te)
  if arm=='C':
   assert np.array_equal(p,hist.new_pred) and np.allclose(s,hist.new_score,rtol=0,atol=1e-12)
  paired[arm+'_label']=p;paired[arm+'_score']=s
  mp,ms=score(mer)
  stats.append(dict(scenario=sid,arm=arm,training=len(X),merlin_label=mp[0],merlin_score=ms[0],**metrics(te.y,p,s)))
  lp,ls=score(L)
  local.append(L[['app_name','row_uid']].assign(scenario=sid,arm=arm,pred=lp,score=ls))
  if sid=='S01':
   qp,qs=score(q)
   q[arm+'_label']=qp;q[arm+'_score']=qs
   for group,mask in [('original_test',test),('all',q.label>=0)]:
    external.append(dict(arm=arm,group=group,**metrics(q.label[mask],qp[mask],qs[mask])))
 paired.to_csv(out/(sid+'_paired.csv'),index=False)
 print(sid,flush=True)
pd.concat(local).to_csv(out/'local_diagnostic.csv',index=False)
q.to_csv(out/'lab_S01.csv',index=False)
for name,records in [('internal',stats),('lab_metrics',external)]:
 df=pd.DataFrame(records);df.to_csv(out/(name+'.csv'),index=False);print(df.to_string(index=False))
