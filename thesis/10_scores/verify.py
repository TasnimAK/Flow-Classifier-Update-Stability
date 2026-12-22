import pandas as pd,numpy as np
rows=[]
for file in ['algo','independent']:
 d=pd.read_csv('data/'+file+'/decisions.csv.gz',low_memory=False)
 if file=='algo':d=d.query("adaptive==0")
 for (n,k),q in d[d.model.isin(['RF','LR'])].groupby(['model','sample']):
  r=q.pivot(index='id',columns='tag',values='z')
  assert r.notna().all().all()
  for cut in [.4,.5,.6]:
   a=r.base>cut;b=r.local>cut
   rows.append([file,n,k,cut,len(a),a.sum(),b.sum(),sum(a!=b),sum(a&~b),sum(~a&b),sum(abs(r.base-r.local)>.01),abs(r.base-r.local).mean()])
df=pd.DataFrame(rows,columns='source model cohort cut N base local change down up abs_gt_001 mean_abs'.split())
print(df.query('cohort in ["C","source"]').to_string(index=False));df.to_csv('thresholds.csv',index=False)
t=pd.read_csv('data/algo/tables.csv').query('seed==42 and adaptive==0 and rep=="Project4" and sample=="C"')
print('n etc',len(t),sum(t.internal==0),sum((t.changes>120)&(t.internal==0)),sum(t.changes>120))
q=pd.read_csv('data/independent/local_pairs.csv').pivot(index='pair',columns='role',values='alert')
print(pd.crosstab(q.user,q.simulated))
r=pd.read_csv('data/algo/decisions.csv.gz',low_memory=False).query("model=='RF' and adaptive==0 and sample=='source'").pivot(index='id',columns='tag',values='z')
print(r.value_counts().head(6))
print(df.query("cohort=='U' and model=='RF'"))
d=pd.read_csv('data/independent/decisions.csv.gz',low_memory=False).query("sample=='source'")
y=pd.read_csv('data/independent/truth.csv').set_index('id').label
out=[]
for model in ['LR','RF']:
 m=d[d.model==model].pivot(index='id',columns='tag',values='decision').astype(int)
 m.index=m.index.astype(int)
 assert len(m)==len(y) and not len(m.index.difference(y.index))
 m['y']=y
 k=m[m.base!=m.local].copy()
 print(model, k.groupby(['base','local','y']).size(), 'fixed',sum(k.local==k.y),'lost',sum(k.base==k.y))
 k['model']=model
 out.append(k)
pd.concat(out).to_csv('changed_unsw.csv')
assert not set(out[0].index)&set(out[1].index)
assert [(int((x.local==x.y).sum()),int((x.base==x.y).sum())) for x in out]==[(23,1),(6,18)]
assert r.value_counts().max()==6147
assert len(t)==84 and sum((t.changes>120)&(t.internal==0))==40
import json
m=json.load(open('data/models.json'))['local']
w=pd.read_csv('data/scores.csv')
R=m[0]+w[['X1','X2','X3']].values@np.array(m[1:4])
assert np.allclose(R+w.X4*m[4],w.local)
c=(w.base>0)&(w.local<=0)
assert sum(c)==230 and min(R[c])>0
for tag,n in [('base',120),('local',58)]:
 y=pd.read_csv('data/independent/'+tag+'_pairs.csv')
 assert list(y.groupby('role').alert.sum())==[n,n]
assert df.query('source=="independent" and model=="RF" and cohort=="U" and cut==0.5').change.item()==185
print('All checks passed. No overlap between the two sets of 24 flipped UNSW IDs.')
