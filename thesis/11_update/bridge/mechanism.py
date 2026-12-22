from run import *
def fitjob(job):
 s,seed=job
 train=src(s,False);x=features(train,'P');y=train.y.values
 sig=lambda d:pd.MultiIndex.from_frame(d[['f','r','t']])
 seen=sig(pd.concat([train]+D[:3],ignore_index=True));v=[]
 for i in range(3,7):
  t=D[i]
  if i>3:v.append(features(t[~sig(t).isin(seen)],'P'))
  seen=seen.append(sig(t))
 wt={k:len(y)/(2*sum(y==k)) for k in [0,1]}
 def fit(d):
  m=RandomForestClassifier(n_estimators=300,random_state=seed,n_jobs=1,class_weight=wt)
  m.fit(np.vstack([x,d]),np.r_[y,np.zeros(len(d))])
  return m.predict_proba(np.vstack(v))[:,1]>.5
 a=fit(x[:0]);out=[]
 for day in range(3):
  r=features(D[day],'P')
  for k in range(2):
   for j in range(2):
    b=fit(np.c_[r[k::2,:2],r[j::2,2]])
    for i,t in enumerate(np.split(a!=b,np.cumsum([len(z) for z in v])[:-1])):out.append([s,seed,day,k,j,i+4,len(t),t.sum()])
  print(s,seed,day,flush=True)
 return out
if __name__=='__main__':
 with Pool(6) as pool:o=pool.map(fitjob,[(s,j) for s in ['USTC','UNSW'] for j in [42,91,183]])
 d=pd.DataFrame(sum(o,[]),columns='src seed day count duration test N changed'.split())
 d.to_csv('mechanism.csv',index=False)
