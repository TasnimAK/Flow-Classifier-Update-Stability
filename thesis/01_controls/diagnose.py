from models import *
from scipy.stats import ks_2samp
from scipy.special import expit
import warnings
warnings.filterwarnings("ignore",message="Exact calculation unsuccessful.*")
def save(rows,n):pd.DataFrame(rows).to_csv('out/'+n+'.csv',index=False)
U=R('basis/basis.csv');U['label']=U.y
T=R('lab/train.csv',float_precision='round_trip');test=R('lab/final_test_features.csv',float_precision='round_trip').merge(R('lab/final_test_ground_truth.csv'),validate='one_to_one').merge(R('lab/PREDICTIONS_BEFORE_TEST_LABEL_READ.csv',float_precision='round_trip'),validate='one_to_one')
L=lab.merge(test[['session_id','label','family','direction']],left_on=['id','label'],right_on=['session_id','label'],validate='one_to_one')
assert len(L)==len(test)==160 and not set(T.session_id)&set(test.session_id) and not set(T.family)&set(test.family)
assert len(T)==240 and len(U)==31955 and L.groupby(['family','direction','label']).size().eq(10).all()
sums=[];ranks=[];ov=[]
def setup(d):
 d['N']=d.packets_fwd+d.packets_rev;d['B']=d.bytes_fwd+d.bytes_rev
 d['one_each']=((d.packets_fwd==1)&(d.packets_rev==1)).astype(int)
 d['gated_count']=d.N*d.bidirectional;d['gated_bytes']=d.B*d.bidirectional
 d['fwd_fraction']=d.bytes_fwd/d.B.replace(0,np.nan)
 d['ungated_rate']=d.N/(d.duration_seconds+1e-6)
 d['ungated_volume']=d.B/(d.duration_seconds+1e-6)
for d in [U,L,T,local]:setup(d)
names=F+['duration_seconds','N','B','one_each','bidirectional','gated_count','gated_bytes','ungated_rate','ungated_volume','fwd_fraction']
def summary(n,d):
 for f in names:
  t=d[f].dropna()
  sums.append(dict(group=n,field=f,n=len(t),minimum=t.min(),q05=t.quantile(.05),median=t.median(),q95=t.quantile(.95),maximum=t.max(),mean=t.mean()))
def compare(n,d):
 for f in names:
  x=d.dropna(subset=[f]);a=x.loc[x.label==0,f];b=x.loc[x.label==1,f]
  if not len(a) or not len(b):continue
  lo=max(a.min(),b.min());hi=min(a.max(),b.max())
  ranks.append(dict(group=n,field=f,n0=len(a),n1=len(b),auc_high=roc_auc_score(x.label,x[f]),KS=ks_2samp(a,b,method='asymp').statistic,in_shared_range0=a.between(lo,hi).sum(),in_shared_range1=b.between(lo,hi).sum()))
for n,d in [('USTC',U),('lab_test',L),('lab_train',T),('USTC_two_way',U.query('bidirectional==1')),('USTC_one_each',U.query('one_each==1'))]:
 for y,x in d.groupby('label'):summary(n+'_'+str(y),x)
 compare(n,d)
summary('local_train',local)
for n,d in U.groupby('member_name'):summary(n,d)
for n,d in L.groupby(['family','direction']):compare('/'.join(n),d)
for i in range(1,15):
 d=R(f'basis/S{i:02}/test.csv');d['label']=d.y;setup(d);compare(f'S{i:02}',d)
save(sums,'distributions');save(ranks,'separation')
# Overlap in cells. Fixed bins in powers of two with exact gate; no outcomes used to choose boundaries.
for n,d in [('USTC',U),('lab_test',L)]:
 for coarse in [1,2]:
  z=pd.DataFrame({k:np.floor(np.log2(d[k].clip(lower=1e-6))/coarse) for k in ['duration_seconds','N','B']})
  z['gate']=d.bidirectional;z['label']=d.label
  for cols in [['duration_seconds'],['N','B'],['duration_seconds','N','B','gate']]:
   c=z.groupby(cols+['label']).size().unstack(fill_value=0);shared=c[c.min(axis=1)>0]
   ov.append(dict(group=n,bin_factor=2**coarse,controls='+'.join(cols),cells=len(c),shared_cells=len(shared),n0_shared=shared[0].sum(),n1_shared=shared[1].sum(),max_pairs=shared.min(axis=1).sum()))
save(ov,'overlap')
# Matched estimates and family-cluster bootstrap for original predictions
rows=[];cond=[];boot=[]
for a in ['RF4','LR4','RFraw','LRraw','lab_RF4','lab_baseline']:
 d=(test if a.startswith('lab_') else L).copy()
 d['s']=d[{'lab_RF4':'four_score','lab_baseline':'baseline_score'}.get(a,a+'_score')]
 d['p']=d.s.ge(.5) if a.startswith('lab_') else d[a].astype(bool)
 for key,v in [('all',d)]+list(d.groupby('family'))+list(d.groupby('direction')):
  rows.append(dict(model=a,group=key,**metric(v.label,v.s,a.startswith('lab_'))))
 for key,v in d.groupby(['family','direction']):
  cond.append(dict(model=a,group='/'.join(key),**metric(v.label,v.s,a.startswith('lab_'))))
 # exact enumeration of 4^4 cluster resamples, descriptive
 rng=list(d.family.unique());b=np.array([(g.p==g.label).mean() for _,g in d.groupby('family')])
 reps=np.array([np.mean(x) for x in it.product(b,repeat=4)])
 boot.append(dict(model=a,BA=b.mean(),q025=np.quantile(reps,.025),q975=np.quantile(reps,.975),families=4))
save(rows,'lab_by_group');save(cond,'lab_by_stratum');save(boot,'family_resampling')
# Original lab training, uses its own archived precision and threshold rule
res=[]
for k in ['RF','LR']:
 for name,cols in list(sets.items())[:15]+[('lab_baseline',design['baseline'])]:
  m=model(k).fit(T[cols],T.label)
  s=m.predict_proba(test[cols])[:,1];row=dict(model=k,inputs=name,**metric(test.label,s,True))
  if k=='RF' and name in ['1234','lab_baseline']:
   old=test['four_score' if name=='1234' else 'baseline_score']
   row.update(max_delta=abs(old-s).max(),class_changes=((old>=.5)!=(s>=.5)).sum())
  res.append(row)
save(res,'lab_refits')
ces=R('src/evidence/cesnet_decisions.csv');save(ces.groupby('scope')[['RF4','LR4','RFraw','LRraw']].sum().reset_index(),'service_alerts')
print(pd.DataFrame(ov).to_string(index=False));print(pd.DataFrame(boot));print(pd.DataFrame(res).dropna())
