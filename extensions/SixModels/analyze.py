"""No training here. Recheck every count, derive integer contrasts, summarize."""
import sys
from pathlib import Path
import pandas as pd
import numpy as np
out=Path('outputs')
idcols='src rep model seed day n test'.split()
block='src rep model day n test'.split()
if '--collect' in sys.argv:
    pieces=sorted(Path('parts').glob('*.csv'))
    assert len(pieces)==2304,len(pieces)
    c=pd.concat([pd.read_csv(file) for file in pieces],ignore_index=True).sort_values(idcols+['cell'])
    c.to_csv(out/'cells.csv',index=False)
d=pd.read_csv(out/'cells.csv')
assert len(d)==6912 and not d.duplicated(idcols+['cell']).any()
assert (d.changed==d.up+d.down).all() and (d.post-d.pre==d.up-d.down).all()
assert (d.groupby(['src','test']).N.nunique()==1).all()
assert (d.groupby('src rep model seed test'.split()).pre.nunique()==1).all()
assert (d.changed<=d.N).all() and (d[['down','up']]>=0).all().all()
p=d.query('rep=="P" and model in ["LR","RF"]').copy()
p.cell=p.cell.str[1]
old=pd.read_csv('verified/cells.csv').query('test!=0')
joint=p.merge(old,on=[k for k in idcols if k!='rep']+['cell'],suffixes=['','_prior'],validate='1:1')
assert len(joint)==1152
joint['identical']=(joint.N==joint.N_prior)&(joint.changed==joint.changed_prior)&(joint.pre==joint.pre_prior)&(joint.post==joint.post_prior)
joint.to_csv(out/'replication.csv',index=False)
print('Historical counts replicated',joint.identical.sum(),'/',len(joint))
def compute(df,index):
    # All seed runs in a block share one N. Integer sums avoid floating-point false ties.
    z=df.groupby(index+['N','cell']).changed.sum().unstack('cell').reset_index()
    levels=[]
    for r,level in [('P','L'),('F','L'),('F','H')]:
        a=z[z.rep==r].copy()
        names=[level+t for t in 'ABCD']
        assert a[names].notna().all().all()
        seeds=1 if 'seed' in index else a.model.map(df.groupby('model').seed.nunique())
        unit=100/(a.N*seeds)
        v=a[index+['N']].copy();v['bytes']='NA_P' if r=='P' else level
        A,B,C,D=[a[k].astype(int) for k in names]
        for k,x in zip('ABCD',[A,B,C,D]):v[k]=x*unit
        for k,x in zip(['BA','DC','CA','DB'],[B-A,D-C,C-A,D-B]):v[k]=x*unit
        v['pk_int']=abs(B-A)+abs(D-C);v['tm_int']=abs(C-A)+abs(D-B)
        v['packet']=v.pk_int*unit/2;v['duration']=v.tm_int*unit/2
        levels.append(v)
    lev=pd.concat(levels,ignore_index=True)
    main=lev.groupby(index+['N'],as_index=False)[['pk_int','tm_int','packet','duration']].mean()
    for v in [lev,main]:
        v['gap']=v.packet-v.duration
        v['winner']=np.select([v.pk_int>v.tm_int,v.pk_int<v.tm_int],['packet','duration'],default='tie')
        v.drop(columns=['pk_int','tm_int'],inplace=True)
    return lev,main
def summary(v,g):
    return v.groupby(g).agg(comparisons=('gap','size'),packet_mean=('packet','mean'),duration_mean=('duration','mean'),packet_wins=('winner',lambda a:(a=='packet').sum()),duration_wins=('winner',lambda a:(a=='duration').sum()),ties=('winner',lambda a:(a=='tie').sum()),min_gap=('gap','min'),max_gap=('gap','max')).reset_index()
for tag,data,keys in [('primary',d.query('seed==42'),block),('historical_seeds',d,block),('by_seed',d,idcols)]:
    lv,v=compute(data,keys)
    assert len(v)==(1152 if tag=='by_seed' else 864)
    lv.to_csv(out/(tag+'_levels.csv'),index=False)
    v.to_csv(out/(tag+'_effects.csv'),index=False)
    if tag=='by_seed':continue
    for suffix,g in [('totals',['rep']),('models',['rep','model']),('sources',['rep','model','src']),('sizes',['rep','n']),('detail',['rep','model','src','n'])]:
        summary(v,g).to_csv(out/(tag+'_'+suffix+'.csv'),index=False)
    summary(lv,['rep','bytes','model']).to_csv(out/(tag+'_bytes.csv'),index=False)
    v[v.winner!='packet'].to_csv(out/(tag+'_exceptions.csv'),index=False)
    print(tag,summary(v,['rep','model']).round(4).to_string(index=False))
