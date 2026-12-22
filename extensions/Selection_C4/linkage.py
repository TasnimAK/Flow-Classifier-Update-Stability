"""Historical pooled and stratified comparisons from archived counts, offline."""
from policy import *
c=pd.read_csv('inputs/bounds.csv').query('rep=="P" and arm!="control" and target!="source"').replace({'target':{'ctu':'ctu52'}})
cols='src rep model day arm n target y N pre post down up'.split()
fit=pd.read_csv('out/counts.csv')
assert len(c)==len(fit.merge(c[cols],on=cols,validate='one_to_one'))==2016
d=build(c)
p,v=calculate(d,True)
t=v[v.target!='ton']
rows=[]
for label,group in [('pooled',t),('fixed',None)]:
 if label=='fixed':
  group=calculate(build(fit.query('rep=="P" and model in ["LR","RF"]')),False)[1].query('pool==18 and target!="ton"')
 for (src,m),a in group.groupby(['src','model']):
  for rule in ['B','Top']:
   w=a[rule]
   rows.append([label,src,m,rule,w.sum(),w@(a.lost>0),w@a.lost,w@a.gain,w@a.netFP])
z=pd.DataFrame(rows,columns='design src model rule accepted withLoss lost gain netFP'.split())
z.to_csv('out/legacy_sources.csv',index=False)
assert np.allclose(z.query('design=="fixed"').groupby('rule')[['accepted','withLoss','lost']].sum(),[[81,8,215],[81,8,215]])
g=pd.read_csv('out/weights.csv').query('pool==18 and src=="UNSW" and rep=="F" and model=="LR" and target=="ctu42"').sort_values('vnetTP',ascending=False)
g.to_csv('out/example42.csv',index=False)
assert g.B.sum()==g.Top.sum()==11 and g.Top@g.lost-g.B@g.lost==103
print('PASS: 2016 archived rows, historical selection and worked example')
