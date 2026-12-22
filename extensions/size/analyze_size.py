from pathlib import Path
import pandas as pd,numpy as np
path=Path('size_results')
c=pd.read_csv(path/'cells.csv')
ic='src model seed day n test'.split()
assert not c.duplicated(ic+['cell']).any() and len(c)==1536
assert (c.changed==c.down+c.up).all() and (c.post-c.pre==c.up-c.down).all()
assert (c.groupby(['src','test']).N.nunique()==1).all()
b=c[(c.n==371)&(c.test>0)].copy()
lr=pd.read_csv('reference_results/cells.csv')
rf=pd.read_csv('archive/mechanism.csv')
rf['cell']=['ABCD'[a+2*b] for a,b in zip(rf['count'],rf.duration)]
lr['seed']=42;lr['model']='LR';rf['model']='RF'
keys=['model','src','seed','day','test','cell']
old=pd.concat([lr,rf])[keys+['N','changed']].rename(columns={'N':'archived_N','changed':'archived_changed'})
r=b.merge(old,on=keys,validate='one_to_one')
assert len(r)==288 and (r.prior_N==r.archived_N).all() and (r.prior_changed==r.archived_changed).all()
r.to_csv(path/'reference_match.csv',index=False)
c['q']=100*c.changed/c.N
ix=['src','model','n','day','test']
v=c.pivot_table(index=ix,columns='cell',values='q').reset_index()
v['B_A']=v.B-v.A;v['D_C']=v.D-v.C;v['C_A']=v.C-v.A;v['D_B']=v.D-v.B
v['packets']=(abs(v.B_A)+abs(v.D_C))/2;v['duration']=(abs(v.C_A)+abs(v.D_B))/2
v['dominant']=v.packets>v.duration
v['gap']=v.D-v.A
v.to_csv(path/'effects.csv',index=False)
g=ix[:3];ext=v[v.test>0]
internal=v[v.test==0].groupby(g)[['A','D']].mean().add_prefix('internal_')
agg=ext.groupby(g)
tab=agg[['A','D','B_A','D_C','C_A','D_B','packets','duration','gap']].mean().join(agg.dominant.sum()).join(agg.packets.min().rename('min_packet')).join(agg.duration.max().rename('max_duration')).join(internal)
dr=pd.read_csv(path/'direct.csv').merge(c[c.cell=='A'][ic+['N']],on=ic,validate='one_to_one')
dr['pair_count']=50*(dr.AB+dr.CD)/dr.N;dr['pair_time']=50*(dr.AC+dr.BD)/dr.N
tab=tab.join(dr[dr.test>0].groupby(g)[['pair_count','pair_time']].mean())
tab.to_csv(path/'summary.csv')
print(tab.round(4).to_string())
print('Checks:',len(r),'archived matches;',len(ext),'blocks;',int(ext.dominant.sum()),'dominant.')
