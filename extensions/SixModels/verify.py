"""Second implementation: recompute directly from count vectors in an independent loop."""
from pathlib import Path
import pandas as pd, numpy as np
out=Path('outputs')
d=pd.read_csv(out/'cells.csv')
keys='src rep model day n test'.split()
for mode in ['primary','historical_seeds']:
    x=d[d.seed==42] if mode=='primary' else d
    results=pd.read_csv(out/(mode+'_effects.csv')).set_index(keys)
    for key,g in x.groupby(keys):
        s,r,m,i,n,j=key
        expected={42,91,183} if mode=='historical_seeds' and m=='RF' else {42}
        assert set(g.seed)==expected
        values=[]
        for h in ('L' if r=='P' else 'LH'):
            diffs=[]
            for pair in ('AB','CD','AC','BD'):
                per=[]
                for k in expected:
                    # reconstruct from transitions, not the stored changed column
                    left,right=[g.loc[(g.seed==k)&(g.cell==h+c)].iloc[0] for c in pair]
                    per.append(int(left.down+left.up-right.down-right.up))
                diffs.append(abs(sum(per)))
            values.append((sum(diffs[:2]),sum(diffs[2:])))
        p,t=np.sum(values,axis=0)
        computed=np.array([p,t])*50/(len(expected)*len(values)*g.N.iloc[0])
        row=results.loc[key]
        assert np.allclose(computed,[row.packet,row.duration],atol=1e-11,rtol=0)
        assert row.winner==('packet' if p>t else 'duration' if t>p else 'tie')
    assert len(results)==864
    print(mode,len(results),'verified')
