import numpy as np, pandas as pd,json,subprocess
from features import reps
from frozen_features import frozen_features
from pathlib import Path
M=json.load(open('models.json'));S=pd.read_csv('internal.csv')
allrows=[];outputs=[];summary=[]
for cohort,folder in [('fresh',Path('.')),('prior',Path('prior'))]:
 for name in ['locked','capture'] if cohort=='fresh' else ['capture']:subprocess.run(['sha256sum','-c',name+'.sha256'],cwd=folder,check=True)
 plan=json.load(open(folder/'plan.json'));ev=list(map(json.loads,open(folder/'events.jsonl')))
 assert len(ev)==len(plan)==240
 rows=[]
 for p,e in zip(plan,ev):
  assert e['id']==p['id']
  if not e['valid']:continue
  a=e['events'];assert e['verified']==len(p['steps']) and e['handshakes']==e['version']==1 and e['alpn']=='h3' and a[0][1]==1
  f=[v for _,s,v in a if s==1];r=[v for _,s,v in a if s==-1];assert f and r and len(a)==len(f)+len(r)
  d=(a[-1][0]-a[0][0])/1e9;assert d>0
  x=dict(id=e['id'],profile=p['profile'],packets_fwd=len(f),packets_rev=len(r),bytes_fwd=sum(f),bytes_rev=sum(r),duration_seconds=d,bidirectional=1)
  rows.append(dict(**x,**frozen_features(x)))
 D=pd.DataFrame(rows);X=reps(D);profiles=sorted(set(p['profile'] for p in plan));assert len(profiles)==4
 valid=min(sum(D.profile==k) for k in profiles)>=57
 for sid,sets in M.items():
  for key,ms in sets.items():
   preds={}
   for tag,m in ms.items():
    b,*a=m['a'];c,*beta=m['std']
    z=b+X[key]@a;z2=c+((X[key]-m['mean'])/m['scale'])@beta
    assert np.allclose(z,z2,rtol=1e-10,atol=1e-9) and np.array_equal(z>0,z2>0)
    preds[tag]=z>0
    if sid=='S01':outputs.append(pd.DataFrame(dict(cohort=cohort,id=D.id,profile=D.profile,rep=key,model=tag,z=z)))
   h=preds['base'];j=preds['local']
   for tag,v in preds.items():allrows.append([cohort,sid,key,tag,sum(v),sum(h!=v),sum(h&~v),sum(~h&v)])
   if sid!='S01':continue
   ctrl=max(sum(h!=v) for k,v in preds.items() if k.startswith('src'))
   down=[sum((D.profile==k)&h&~j) for k in profiles]
   ss=S.query('split=="S01" and rep==@key');before,after=[ss[ss.tag==q].iloc[0] for q in ('base','local')]
   ok=after.changed==0 and sum(down)>=216 and min(down)>=48 and ctrl<=len(h)*.1
   summary.append([cohort,key,after.changed,before.balanced_accuracy,after.balanced_accuracy,sum(h),sum(j),sum(h&~j),sum(~h&j),*down,ctrl,'inconclusive' if not valid else 'pass' if ok else 'fail'])
pd.DataFrame(allrows,columns='cohort split rep tag alerts changed down up'.split()).to_csv('external.csv',index=False)
pd.concat(outputs).to_csv('scores.csv',index=False)
out=pd.DataFrame(summary,columns=['cohort','rep','internal_changes','BA0','BA1','base','local','down','up',*profiles,'ctrl_max','criterion'])
out.to_csv('summary.csv',index=False);print(out.to_string(index=False))
