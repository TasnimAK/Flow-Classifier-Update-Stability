"""Independent calculation path from event triples and standardized coefficients. Standard library only."""
from pathlib import Path
import json,csv,math,subprocess
for p,lab in [(Path('.'),'first'),(Path('repeat'),'repeat')]:
 subprocess.run(['sha256sum','-c','locked.sha256','capture.sha256'],cwd=p,check=True)
 m=json.load(open(p/'frozen.json'));events=[json.loads(x) for x in open(p/'events.jsonl')]
 design=json.load(open(p/'plan.json'))
 obs=list(csv.DictReader(open(lab+'_sessions.csv')))
 assert len(obs)==len(events)==len(design)==240
 splitrows=list(csv.DictReader(open(lab+'_splits.csv')))
 assert len(splitrows)==14
 def count(rec,key):
  return sum(1 for r in rec if r[key])
 verdict=json.load(open(lab+'_verdict.json'))
 for sr in splitrows:
  sid=sr['split'];results=[];pairs={};valid=0
  for row,e,pl in zip(obs,events,design):
   assert row['id']==e['id']==pl['id']
   pairs.setdefault(pl['pair'],[])
   if not e['valid']:continue
   valid+=1;pairs[pl['pair']].append(pl['role'])
   assert e['alpn']=='h3' and e['version']==1 and e['verified']==len(pl['steps']) and e['handshakes']==1
   a=e['events'];f=[b for t,d,b in a if d==1];r=[b for t,d,b in a if d==-1]
   n=len(f)+len(r);dt=(a[-1][0]-a[0][0])*1e-9
   x=[n/(dt+1e-6),(sum(f)+sum(r))/(dt+1e-6),(len(f)+1)/(len(r)+1)/((sum(f)+1)/(sum(r)+1)+1e-6),sum(r)/(n+1)]
   preds=[]
   for name in ['A','B']:
    c=m[sid][name]
    z=c['standard_bias']+math.fsum((v-u)/s*k for v,u,s,k in zip(x,c['mean'],c['scale'],c['standard_coeff']))
    preds.append(int(z>0))
    if sid=='S01':
     assert int(float(row[name]))==int(z>0) and abs(z-float(row['z'+name]))<1e-8
   results.append((pl['role'],pl['profile'],preds))
  assert valid==int(sr['n'])
  for key,pred in [('Aonly',[1,0]),('Bonly',[0,1]),('both',[1,1]),('neither',[0,0])]:
   assert int(sr[key])==sum(t[2]==pred for t in results)
  if sid=='S01':
   profiles=set(t['profile'] for t in design)
   roles=sum(sum(r==target and y==[1,0] for r,g,y in results)>60 for target in ['user','simulated'])
   successes=sum(sum(g==target and y==[1,0] for r,g,y in results)>20 for target in profiles)
   minpairs=min(sum(len(v)==2 and k.startswith(target) for k,v in pairs.items()) for target in profiles)
   outcome='INCONCLUSIVE' if valid<228 or minpairs<18 else ('PASS' if roles==2 and successes>=4 else 'FAIL')
   assert verdict['result']==outcome and int(sr['Aonly'])==verdict['directional']
   print(lab,outcome,'confirmed on',valid,'valid of 240 observations')
print('All decisions and criteria reproduced.')
