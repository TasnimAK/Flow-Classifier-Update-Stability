"""Locked cases only. Do not execute until all scheduled sessions in both collections close."""
import json,subprocess,numpy as np,pandas as pd
from pathlib import Path
from frozen_features import frozen_features
from explain import explain,M
for path in [Path('.'),Path('repeat')]:
 subprocess.run(['sha256sum','-c','capture.sha256','locked.sha256'],cwd=path,check=True)
 assert json.load(open(path/'frozen.json'))==M
def run(path,label):
 plan=json.load(open(path/'plan.json'));data=[json.loads(x) for x in open(path/'events.jsonl')]
 assert len(plan)==len(data)==240 and len(set(r['id'] for r in plan))==240
 rows=[]
 for r,d in zip(plan,data):
  assert d['id']==r['id']
  base={k:r[k] for k in ['id','pair','role','profile']};base['valid']=d['valid']
  if not d['valid']:
   rows.append(dict(**base,error=d.get('error','invalid')));continue
  e=np.array(d['events'],dtype='int64')
  assert d['version']==1 and d['alpn']=='h3' and d['verified']==len(r['steps']) and d['handshakes']==1
  assert e[0,1]==1 and (np.diff(e[:,0])>=0).all() and (e[:,2]>0).all()
  f=e[:,1]==1;b=e[:,1]==-1;assert f.sum()>0 and b.sum()>0 and (b|f).all()
  obs=dict(duration_seconds=(e[-1,0]-e[0,0])/1e9,packets_fwd=int(f.sum()),packets_rev=int(b.sum()),bytes_fwd=int(e[f,2].sum()),bytes_rev=int(e[b,2].sum()),bidirectional=1)
  assert obs['duration_seconds']>0
  rows.append(dict(**base,**obs,**frozen_features(obs)))
 d=pd.DataFrame(rows)
 assert d.groupby(['profile','role']).size().eq(20).all() and d.groupby('pair').size().eq(2).all()
 q=explain(d[d.valid].copy(),label)
 d=d.merge(q[['id','A','B','pA','pB','zA','zB','rest','threshold4','gap']],on='id',how='left',validate='one_to_one')
 d['directional']=(d.A==1)&(d.B==0);d['reverse']=(d.A==0)&(d.B==1)
 d['both']=(d.A==1)&(d.B==1);d['neither']=(d.A==0)&(d.B==0)
 d['band']=(d.pA>.8)&(d.pB<=.39)
 d.to_csv(label+'_sessions.csv',index=False)
 c=d.groupby(['profile','pair']).agg(good=('valid','all'),hits=('directional','sum')).reset_index()
 nvalid=int(d.valid.sum());n=int(d.directional.sum());t=int(c.groupby('profile').good.sum().min())
 passroles=int((d.groupby('role').directional.mean()>.5).sum())
 passprofiles=int((d.groupby('profile').directional.mean()>.5).sum())
 gate=nvalid>=228 and t>=18
 result='INCONCLUSIVE' if not gate else ('PASS' if passroles==2 and passprofiles>=4 else 'FAIL')
 rng=np.random.default_rng(73421);samples=[]
 for name,x in c[c.good].groupby('profile'):
  v=x.hits.to_numpy()/2
  samples.append(rng.choice(v,size=(10000,len(v)),replace=True).mean(axis=1))
 ci=np.quantile(np.mean(samples,axis=0),[.025,.975])
 rows=[]
 for name,x in [('overall',d)]+list(d.groupby('role'))+list(d.groupby('profile'))+list(d.groupby(['profile','role'])):
  rows.append(dict(group=str(name),planned=len(x),valid=int(x.valid.sum()),directional=int(x.directional.sum()),reverse=int(x.reverse.sum()),both=int(x.both.sum()),neither=int(x.neither.sum()),share=x.directional.mean(),band=int(x.band.sum()),full_pairs_if_both_roles=int(x.groupby('pair').valid.sum().eq(2).sum())))
 out=pd.DataFrame(rows);out.to_csv(label+'_counts.csv',index=False)
 summary=dict(nvalid=nvalid,invalid=len(d)-nvalid,directional=n,share=n/240,min_pairs=t,full_pairs=int(c.good.sum()),profiles_over_half=passprofiles,roles_over_half=passroles,result=result,exact_240=n==240,complete_pair_mean=float(c.loc[c.good,'hits'].mean()/2),complete_pair_bootstrap=list(ci))
 json.dump(summary,open(label+'_verdict.json','w'),indent=2)
 print(label,summary);print(out.head(9).to_string(index=False))
run(Path('.'),'first')
run(Path('repeat'),'repeat')
