import dpkt,zipfile,glob,io,socket,pandas as pd,numpy as np,joblib,json,sys
from pathlib import Path
base=Path(sys.argv[1])
def get(f):return next(base.rglob(f))
z=zipfile.ZipFile(get('Tasnim_QUIC_Reproduction_v1.zip'))
m=pd.read_csv(io.BytesIO(z.read('Tasnim_QUIC_Reproduction_v1/data/merlin_case.csv'))).iloc[0]
a=socket.inet_aton(m.initiator_ip),m.initiator_port
b=socket.inet_aton(m.responder_ip),m.responder_port
z=zipfile.ZipFile(get('t.zip'))
pack=[]
for ts,data in dpkt.pcapng.Reader(z.open(next(n for n in z.namelist() if n.endswith('.pcapng')))):
 ip=dpkt.ethernet.Ethernet(data).data
 if not isinstance(ip,dpkt.ip.IP) or not isinstance(ip.data,dpkt.udp.UDP):continue
 udp=ip.data;key=((ip.src,udp.sport),(ip.dst,udp.dport))
 if key in [(a,b),(b,a)]:
  if not pack:t0=ts
  pack.append((int(key[0]==b),udp.ulen-8,round(ts-t0,6)))
print(len(pack),pack[:1],pack[-1:],flush=True)
def features(obs):
 first=obs[0][0];p=q=b=h=0
 for d,size,t in obs:
  if d==first:p+=1;b+=size
  else:q+=1;h+=size
 u=round(obs[-1][2]-obs[0][2],6);g=int(q>0);n=p+q
 return [p,q,b,h,u,g,g*n/(u+1e-6),g*(b+h)/(u+1e-6),((p+1)/(q+1))/((b+1)/(h+1)+1e-6),h/(n+1)]
models={k:joblib.load('results/'+k+'.joblib') for k in ['RF4','LR4','RFraw','LRraw']}
cols=list(models['RFraw'].feature_names_in_)+list(models['RF4'].feature_names_in_)
print(features(pack),flush=True)
np.testing.assert_allclose(features(pack),m[cols].astype(float),atol=1e-8,rtol=1e-10)
rows=[]
def add(src,uid,label,obs,limits):
 assert all(x[2]<=y[2] for x,y in zip(obs,obs[1:]))
 for cutoff in limits:
  sel=obs if cutoff=='full' else [x for x in obs if x[2]<=cutoff]
  rows.append([src,uid,label,str(cutoff),*features(sel)])
add('Merlin','case',1,pack,[.25,.5,1,2,5,10,30,60,300,900,3600,21600,43200,'full'])
for delay in [1,60,300,3600]:
 add('Merlin','late_'+str(delay),1,[x for x in pack if x[2]>=delay],['full'])
z=zipfile.ZipFile(get('tasnim_controlled_quic_results_20261023_RESULT.zip'))
lab=pd.read_csv(io.BytesIO(z.read('dataset.csv'))).query('split=="test"')
for _,r in lab.iterrows():
 obs=json.loads(z.read('packet_observations/'+r.session_id+'.json'))
 np.testing.assert_allclose(features(obs)[:6],r[cols[:6]].astype(float),rtol=0,atol=1.01e-6)
 add('lab',r.session_id,r.label,obs,[.25,.5,1,2,'full'])
df=pd.DataFrame(rows,columns=['source','id','label','window',*cols])
from sklearn.metrics import confusion_matrix
metrics=[]
for name,clf in models.items():
 clf.n_jobs=1
 x=df[clf.feature_names_in_]
 df[name]=clf.predict(x).astype(int);df[name+'_score']=clf.predict_proba(x)[:,1]
 for cutoff,g in df[df.source=='lab'].groupby('window',sort=False):
  metrics.append([name,cutoff,*confusion_matrix(g.label,g[name]).ravel()])
df.to_csv('windows.csv',index=False)
pd.DataFrame(metrics,columns=['model','seconds','tn','fp','fn','tp']).to_csv('lab.csv',index=False)
