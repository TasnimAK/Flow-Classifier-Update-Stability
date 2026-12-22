from test import *
lines=[]
x=pd.read_csv('../basis/S01/train.csv');t=pd.read_csv('../basis/S01/test.csv')
F=list(FEATURES); w={i:len(x)/(2*sum(x.y==i)) for i in (0,1)}
sc=StandardScaler().fit(x[F].values)
for n in ['RF','LR']:
 tr=sc.transform if n=='LR' else lambda a:a
 for tag,d in [('base',x),('local',pd.concat([x,L]))]:
  m=LogisticRegression(random_state=42,max_iter=5000,class_weight=w) if n=='LR' else RandomForestClassifier(n_estimators=300,random_state=42,n_jobs=1,class_weight=w)
  m.fit(tr(d[F].values),d.y)
  p=m.predict(tr(pd.concat([t,U,C,T])[F].values))
  if tag=='base':p0=p
  for k,a,b in zip(['source','U','C','T'],np.split(p0,[len(t),len(t)+240,len(t)+480]),np.split(p,[len(t),len(t)+240,len(t)+480])):
   if tag=='local':lines.append([n,k,len(a),sum(a),sum(b),sum(a!=b)])
r=pd.DataFrame(lines,columns='model sample N before after changed'.split());print(r);r.to_csv('ustc.csv',index=False)
