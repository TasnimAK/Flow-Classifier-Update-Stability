import pandas as pd,numpy as np
a=pd.read_csv('verified/cells.csv')
e=a.query('test>0')
idx=['src','model','n','seed','day','test']
q=e.assign(rate=100*e.changed/e.N).pivot(index=idx,columns='cell',values='rate')
p=((q.B-q.A).abs()+(q.D-q.C).abs())/2
t=((q.C-q.A).abs()+(q.D-q.B).abs())/2
print('before averaging seeds',sum(p>t),len(t))
print('directions increasing counts',sum(q.B>q.A),sum(q.D>q.C))
print('external q > internal A and D',end=' ')
h=a.query('cell in ["A","D"]').copy()
h['q']=100*h.changed/h.N
v=h.pivot(index=idx[:-1]+['cell'],columns='test',values='q')
print((v[[4,5,6]].min(axis=1)>v[0]).sum(),len(v))
print('min max external and internal',v[0].max(),v[[4,5,6]].min().min())
r=pd.read_csv('verified/summary.csv')
print(r.groupby('n')[['packets','duration','internal_A','internal_D']].agg(['min','max']))
