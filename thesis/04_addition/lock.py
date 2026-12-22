import numpy as np, pandas as pd,json,random,sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
assert sklearn.__version__=='1.7.2'
from frozen_features import FEATURES
x=pd.read_csv('../basis/S01/train.csv');t=pd.read_csv('../basis/S01/test.csv');l=pd.read_csv('../basis/local_371_corrected.csv').assign(y=0)
F=list(FEATURES);s=StandardScaler().fit(x[F]);w={k:len(x)/(2*sum(x.y==k)) for k in (0,1)}
models={};preds={}
for tag,d in [('base',x),('local',pd.concat([x,l]))]+[('source%02d'%j,pd.concat([x,x.query('y==0').sample(371,replace=True,random_state=1000+j)])) for j in range(20)]:
 m=LogisticRegression(class_weight=w,random_state=42,max_iter=5000).fit(s.transform(d[F]),d.y)
 a=m.coef_[0]/s.scale_;b=m.intercept_[0]-a@s.mean_
 models[tag]=[b,*a];preds[tag]=m.predict(s.transform(t[F]))
 assert np.array_equal(preds[tag],preds['base'])
print(models['base'],models['local'],len(t),sum(preds['base']!=t.y))
json.dump(models,open('models.json','w'),indent=1)
r=random.Random(819613);plan=[]
for name,lo,hi in [('short',64,512),('medium',1024,4096),('large',8192,32768),('varied',64,32768)]:
 for i in range(60):
  steps=[[r.randint(lo,hi),r.randint(lo,hi),r.randint(5,95) if j else 0] for j in range(r.randint(2,7))]
  plan.append(dict(profile=name,steps=steps,role='user'))
r.shuffle(plan)
for j,p in enumerate(plan):p['id']='T%03d'%j
json.dump(plan,open('plan.json','w'),indent=1)
