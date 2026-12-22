import pandas as pd,numpy as np
d=pd.read_csv("results.csv")
base=d.query("tag=='base'");loc=d.query("tag=='local'")
keys=['split','model','rep','seed','adaptive','sample']
r=loc.merge(base,on=keys,suffixes=('','0'))
assert (r.alerts0-r.alerts==r.down-r.up).all()
assert (r.changes==r.down+r.up).all()
s=r.query("sample=='source'")[keys[:-1]+['changes','BA0','BA']].rename(columns={'changes':'internal'})
r=r.query("sample!='source'").merge(s,on=keys[:-1],suffixes=('_external',''))
g=d[d.tag.str.startswith('src')].groupby(keys).changes.max().reset_index(name='control_max')
r=r.merge(g,on=keys,how='left')
r=r[keys+['internal','BA0','BA','alerts0','alerts','changes','down','up','short','medium','large','varied','control_max']]
r.to_csv('tables.csv',index=False)
print(r.query("split=='S01' and seed==42 and sample=='C'").to_string(index=False))
print(r.query("split=='S01' and seed==42 and sample=='T' and rep=='Project4'").to_string(index=False))
print(r.query("seed==42 and adaptive==0 and sample=='C' and rep=='Project4'").groupby('model').agg({'internal':['max',lambda a:sum(a==0)],'changes':['min','max']}))
print(r.query("adaptive==0 and split=='S01' and sample=='C' and rep=='Project4'").groupby('model').agg({'internal':['min','max'],'changes':['min','max']}))
v=pd.read_csv('decisions.csv.gz')
for (m,a,sa),b in v.groupby(['model','adaptive','sample']):
 u=b.pivot(index='id',columns='tag',values='decision')
 q=d.query("seed==42 and split=='S01' and model==@m and adaptive==@a and sample==@sa and rep=='Project4' and tag=='local'").iloc[0]
 assert len(u)==q.n and (u.base!=u.local).sum()==q.changes
 if m=='LR' and sa=='C':assert q.changes==234
 if m=='LR' and sa=='T':assert q.changes==230
print('Decision checks passed')
