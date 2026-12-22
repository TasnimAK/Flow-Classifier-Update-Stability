from test import *
from sklearn.metrics import roc_auc_score
F=list(FEATURES)
R=pd.read_csv('repeat_sessions.csv',float_precision='round_trip')
W=pd.read_csv('windows.csv',float_precision='round_trip').query("window=='full'")
M=W.query("source=='Merlin' and id=='case'")
O=W.query("source=='lab'")
short=L[L.packets_fwd+L.packets_rev<=8]
assert len(short)==19 and not short.bidirectional.any()
def matched(b,j):
 return pd.concat([L[(L.app_name==name)&(L.bidirectional==b)&(L.packets_fwd+L.packets_rev>8)].sample(len(group),random_state=j) for name,group in short.groupby('app_name')])
def run(task):
 tag,j=task
 if tag=='base':z=L.iloc[:0]
 if tag=='local':z=L
 if tag=='short':z=short
 if tag=='one':z=L[L.bidirectional==0]
 if tag=='two':z=L[L.bidirectional==1]
 if tag in ['long_one','long_two']:z=matched(int(tag=='long_two'),j)
 d=pd.concat([A,z]);w={k:len(A)/(2*sum(A.y==k)) for k in (0,1)}
 m=RandomForestClassifier(n_estimators=300,n_jobs=1,class_weight=w,random_state=42).fit(d[F],d.y)
 s=m.predict_proba(pd.concat([U,R,O,M,B])[F])[:,1]
 u,r,o,h,b=np.split(s,[240,480,640,641])
 if tag in ['base','local']:
  assert sum(u>.5)==(240 if tag=='base' else 55)
  pd.DataFrame(dict(id=R.id,pair=R.pair,role=R.role,score=r,alert=r>.5)).to_csv(tag+'_pairs.csv',index=False)
 q=R.assign(pred=r>.5).pivot(index='pair',columns='role',values='pred')
 def stats(y,sc):
  y=np.asarray(y).astype(bool);p=sc>.5
  return [sum(p[~y]),sum(p[y]),balanced_accuracy_score(y,p),roc_auc_score(y,sc)]
 return [tag,j,len(z),sum(u>.5),*stats(R.role=='simulated',r),sum(q.user!=q.simulated),*stats(O.label,o),h[0],*stats(B.y,b)]
if __name__=='__main__':
 jobs=[(k,0) for k in ['base','local','short','one','two']]+[(k,j) for j in range(5) for k in ['long_one','long_two']]
 with Pool(6) as pool:
  x=pd.DataFrame(pool.map(run,jobs),columns='tag draw n U_alerts R_fp R_tp R_BA R_auc different_pairs O_fp O_tp O_BA O_auc Merlin_score source_fp source_tp source_BA source_auc'.split())
 print(x.to_string(index=False));x.to_csv('trade.csv',index=False)
