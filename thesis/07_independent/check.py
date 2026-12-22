import pandas as pd, numpy as np
d=pd.read_csv('results.csv');p=pd.read_csv('decisions.csv.gz')
assert len(d)==356 and (d.down+d.up==d.changed).all() and (d.before-d.down+d.up==d.after).all()
for (n,k),g in p.groupby(['model','sample']):
 a=g.pivot(index='id',columns='tag',values='decision')
 r=d.query('model==@n and kind=="main" and tag=="local" and sample==@k').iloc[0]
 assert len(a)==r.N and a.base.sum()==r.before and a.local.sum()==r.after and sum(a.base!=a.local)==r.changed
 assert ((g.z>(0 if n=='LinearSVC' else .5))==g.decision).all()
print('All primary and secondary main decisions matched.')
print(d[d.tag.str.startswith('src')].groupby(['model','sample']).changed.agg(['min','max','count']))
for n in ['RF','LR']:
 q=d.query("model==@n and kind=='main' and tag=='local'").set_index('sample')
 u=q.loc['U'];ctrl=d[(d.model==n)&(d['sample']=='U')&d.tag.str.startswith('src')].changed
 assert len(ctrl)==20
 print(n, 'strict replication:',bool(q.loc['source','changed']==0 and u.down>=216 and min(u.short,u.medium,u.large,u.varied)>=48 and ctrl.max()<=24))
