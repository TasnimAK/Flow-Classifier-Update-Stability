import json,subprocess,csv
from frozen_features import frozen_features
for f in ['locked','capture']:subprocess.run(['sha256sum','-c',f+'.sha256'],check=True)
models=json.load(open('models.json'));plan=json.load(open('plan.json'));events=list(map(json.loads,open('events.jsonl')))
assert len(events)==len(plan)==240 and len(models)==22
rows=[]
for p,e in zip(plan,events):
 assert p['id']==e['id']
 if not e['valid']:continue
 a=e['events'];assert e['verified']==len(p['steps']) and e['handshakes']==e['version']==1 and e['alpn']=='h3' and a[0][1]==1
 f=[v for _,s,v in a if s==1];r=[v for _,s,v in a if s==-1];assert f and r and len(a)==len(f)+len(r)
 d=(a[-1][0]-a[0][0])/1e9;assert d>0
 X=list(frozen_features(dict(packets_fwd=len(f),packets_rev=len(r),bytes_fwd=sum(f),bytes_rev=sum(r),duration_seconds=d,bidirectional=1)).values())
 z={k:b+sum(x*y for x,y in zip(X,c)) for k,(b,*c) in models.items()}
 rows.append(dict(id=p['id'],profile=p['profile'],X1=X[0],X2=X[1],X3=X[2],X4=X[3],**z))
with open('scores.csv','w') as g:
 w=csv.DictWriter(g,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def stats(r):
 return [len(r),sum(x['base']>0 for x in r),sum(x['local']>0 for x in r),sum(x['base']>0>=x['local'] for x in r),sum(x['local']>0>=x['base'] for x in r)]
by={k:stats([x for x in rows if x['profile']==k]) for k in sorted(set(p['profile'] for p in plan))}
control={k:sum((x[k]>0)!=(x['base']>0) for x in rows) for k in models if k.startswith('source')}
yes=stats(rows)[3]
print(by,stats(rows),control)
print('eligible',min(v[0] for v in by.values())>=57,'primary',yes>=216 and min(v[3] for v in by.values())>=48,'secondary',max(control.values())<=len(rows)*.1,'exact',yes==240)
print('base_min',min(x['base'] for x in rows),'local_max',max(x['local'] for x in rows),'rest_positive',sum(x['local']-models['local'][4]*x['X4']>0 for x in rows))
