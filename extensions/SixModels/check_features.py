"""Compare vectorized Project4 to the project's scalar reference after rebuilding data."""
import experiment as e
import pandas as pd, numpy as np
from article.source.lab.frozen_features import frozen_features, COUNTERS
def check(a):
    ref=[]
    for row in a:
        r=dict(zip(COUNTERS,row[:4]))
        r.update(duration_seconds=row[4], bidirectional=int(row[0]>0 and row[1]>0))
        ref.append(list(frozen_features(r).values()))
    np.testing.assert_allclose(e.features(a,'F'),ref,rtol=1e-12,atol=1e-14)
    return len(a)
s=pd.read_csv('basis/S01/train.csv')
assert ((s.packets_rev>0)==(s.bidirectional>0)).all()
n=sum(check(e.load(src)[0]) for src in ['USTC','UNSW'])
for i in range(3):
    n+=sum(check(v) for v in e.cross(pd.read_csv(f'bridge/large{i}.csv')).values())
for i in range(3,7):
    n+=check(pd.read_csv(f'bridge/day{i}.csv')[e.cols].to_numpy(float))
print('Project4 numerical check passed for',n,'rows including repeated and constructed profiles')
