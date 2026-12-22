import pandas as pd,numpy as np
z=pd.read_csv('out/folds.csv')
keys='site pool target src rep model'.split()
pairs=[]
for x,y,field in [('Top','B','changed'),('Best','Safe','singleChanged')]:
 a,b=[z[z.rule==r].set_index(keys) for r in (x,y)]
 d=a[['eligible','safe',field]].copy().rename(columns={field:'distance'})
 d['comparison']=x
 d['status']=np.select([d.eligible==0,d.safe==0,d.distance<1e-9],['no_improvement','no_safe','same'],default='different')
 for c in ['withLoss','withGain','lost','gain','netTP','netFP']:
  d[c+'_rank']=a[c];d[c+'_retain']=b[c];d[c+'_difference']=a[c]-b[c]
 pairs.append(d.reset_index())
d=pd.concat(pairs)
d.to_csv('out/paired.csv',index=False)
d.groupby(['site','pool','comparison','status']).size().to_csv('out/opportunities.csv')
for by in [['src','rep','model'],['target']]:
 u=d.query('comparison=="Top"').copy()
 u['different']=u.status=='different'
 cols=['different']+[k for k in u if k.endswith('difference')]
 u.groupby(['site','pool',*by])[cols].sum().to_csv('out/delta_'+by[0]+'.csv')
v=z[z.rule.isin(['Best','Safe'])].copy()
v['opportunity']=np.select([v.safe>0,v.eligible>0],['both','rank_only'],default='neither')
v.groupby(['site','pool','opportunity','rule'])[['accepted','withLoss','withGain','lost','gain','netTP','netFP']].sum().to_csv('out/single_split.csv')
