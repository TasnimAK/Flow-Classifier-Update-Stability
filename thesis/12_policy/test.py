import pandas as pd
d=pd.read_csv('bounds.csv')
d=d[(d.arm!='control') & (d.target.str.startswith(('ctu','ton')))].copy()
k=['src','model','day','arm','n']
r=[]
for key,g in d.groupby(k):
 for c in sorted(d.target.unique()):
  v=g[(g.target!=c)&(g.target!='ton')&(g.y==1)]
  t=g[g.target==c]
  h=t[t.y==1];b=t[t.y==0]
  a=v.post.sum()>v.pre.sum()
  for rule,ok in [('A',a),('B',a and v.down.sum()==0)]:
   r.append([*key,c,rule,int(ok),h.down.sum()*ok,h.up.sum()*ok,(h.post-h.pre).sum()*ok,(b.post-b.pre).sum()*ok])
x=pd.DataFrame(r,columns=k+['test','rule','approve','lost','gain','netTP','netFP'])
assert (x.gain-x.lost==x.netTP).all() and len(x)==72*14*2
x.to_csv('decisions.csv',index=False)
print(x.groupby([x.test=='ton','rule'])[['approve','lost','gain','netTP','netFP']].sum())
print(x[x.test!='ton'].groupby(['test','rule'])[['approve','lost','gain','netTP','netFP']].sum())
g=x.groupby(['test','rule'])[['approve','lost','gain','netTP','netFP']].sum()
u=g.xs('A',level=1);v=g.xs('B',level=1)
e=u.mul(v.approve/u.approve,axis=0)
print('Matched count random expectation',e.drop('ton').sum())
print('CTU decisions with losses or gains', x.query('test!="ton" and approve==1').groupby('rule')[['lost','gain']].agg(lambda x:(x>0).sum()))
