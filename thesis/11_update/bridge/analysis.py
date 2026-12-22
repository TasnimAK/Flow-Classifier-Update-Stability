import pandas as pd,numpy as np
d=pd.read_csv('results.csv')
key='src rep model day arm n'.split()
assert not d.duplicated(key+['target','y']).any()
assert (d.post-d.pre==d.up-d.down).all()
d['gross']=d.up+d.down
d['new']=np.where(d.y==1,d.down,d.up);d['fixed']=d.gross-d.new
d['lb']=(d.new-d.fixed).clip(lower=0)
d['ub']=np.minimum(np.where(d.y==1,d.pre,d.N-d.pre),np.where(d.y==1,d.N-d.post,d.post))
assert ((d.new>=d.lb)&(d.new<=d.ub)).all()
d[d.y>=0].to_csv('bounds.csv',index=False)
g=d.groupby(key+['target'])[['N','pre','post','gross','up','down']].sum()
g['rate']=100*g.gross/g.N
g['net']=100*(g.post-g.pre).abs()/g.N
v=g.rate.unstack()[['source','U','3','4','5','6']]
v['test']=v[['4','5','6']].mean(axis=1)
v['net']=g.net.unstack()['3']
for m in ['source','3','net']:v['err'+m]=v[['4','5','6']].sub(v[m],axis=0).abs().mean(axis=1)
v.to_csv('rates.csv')
a=v.reset_index()
print('sizes',d[d.target.isin(list('3456'))].groupby(['rep','target']).N.min())
print(a.query('n==371').groupby(['rep','src','model','arm'])[['source','test','U']].mean().round(3))
print(a.groupby(['rep','arm'])[['errsource','err3','errnet']].mean().round(5))
print(a.groupby(['rep','arm','n']).test.mean().round(3))
b=v.test.unstack('arm');b['delta']=b.long-b.short
print(b.query('n==371').round(3))
print(a.query('arm!="control"').groupby(['rep','src','model'])[['errsource','err3','errnet']].mean().round(5))
j=d[d.target.str.startswith(('ctu','ton'))].copy()
j['site']=j.target.str[:3]
h=j.groupby(key+['site'])[['new','fixed','lb','ub','N']].sum()
h['extra']=h.new-h.lb
h.to_csv('external.csv')
print(h.sort_values('extra').tail(5))
print('hidden',h.groupby('site').extra.agg(['max','median','count',lambda x:sum(x>0)]))
print(a.query('arm!="control"').groupby('rep')[['errsource','err3','errnet']].mean())
print(a.query('arm!="control"').groupby('rep').apply(lambda q: (q.err3<q.errnet-1e-10).sum()))
