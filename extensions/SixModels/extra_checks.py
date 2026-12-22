"""Inspect the impact of the byte anchor and of averaging absolute matched contrasts."""
import pandas as pd
import numpy as np
from pathlib import Path
o=Path('outputs')
keys='src model day n test'.split()
for tag in ('primary','historical_seeds'):
    levels=pd.read_csv(o/(tag+'_levels.csv')).query('rep=="F"')
    m=levels.pivot(index=keys,columns='bytes',values='winner').reset_index()
    f=pd.read_csv(o/(tag+'_effects.csv')).query('rep=="F"')
    m=m.merge(f,on=keys,validate='1:1')
    m['both_packet']=(m.L=='packet')&(m.H=='packet')
    m['both_duration']=(m.L=='duration')&(m.H=='duration')
    m['both_tie']=(m.L=='tie')&(m.H=='tie')
    m['different']=m.L!=m.H
    m.to_csv(o/(tag+'_anchors.csv'),index=False)
    print(tag,m.groupby('model')[['both_packet','both_duration','both_tie','different']].sum())
    # Descriptive diagnostic: swapping only the directional bytes at fixed packet counts and duration
    a=levels[levels.bytes=='L'].set_index(keys);b=levels[levels.bytes=='H'].set_index(keys)
    h=pd.concat([(a[k]-b[k]).abs() for k in 'ABCD'],axis=1)
    h['byte_contrast']=h.mean(axis=1)
    h.reset_index().to_csv(o/(tag+'_byte_diagnostic.csv'),index=False)
