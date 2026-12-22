import pandas as pd,numpy as np,json,itertools
from features import reps
M=json.load(open("models.json"));df=pd.read_csv('internal.csv');o=pd.read_csv('scores.csv');E=pd.read_csv('external.csv').query("cohort=='fresh' and tag=='local'")
rows=[];pairs=[]
for sid,grp in M.items():
 t=pd.read_csv('../basis/'+sid+'/test.csv');X=reps(t);pr={}
 for k,ms in grp.items():
  for tag,m in ms.items():
   a,*b=m['a'];p=(a+X[k]@b)>0
   if tag in ('base','local'):pr[k,tag]=p
   s=df.query('split==@sid and rep==@k and tag==@tag').iloc[0]
   assert (p!=t.y).sum()==s.errors and (p!=pr[k,'base']).sum()==s.changed
   if tag not in ('base','local'):continue
   rows.append([sid,k,tag,sum(p),sum(p&(t.y==1)),sum(p&(t.y==0)),sum(t.y),len(t)-sum(t.y)])
 for a,b in itertools.combinations(grp,2):
  for tag in ['base','local']:pairs.append([sid,a,b,tag,sum(pr[a,tag]!=pr[b,tag])])
pd.DataFrame(pairs,columns='split rep1 rep2 tag different'.split()).to_csv('across.csv',index=False)
pd.DataFrame(rows,columns='split rep tag pos tp fp npos nneg'.split()).to_csv('counts.csv',index=False)
print(pd.read_csv('counts.csv').head(12))
print(pd.read_csv('across.csv').head(10))
d=df.query("tag=='local'").merge(E,on=['split','rep','tag'])
print(d.pivot(index='split',columns='rep',values='down_y'))
print(d.query('changed_x==0 and balanced_accuracy>=0.9')[['split','rep','balanced_accuracy','down_y']].to_string(index=False))
