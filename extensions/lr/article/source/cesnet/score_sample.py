"""Recreate Table 7 from the independently obtained W45 sample."""
from pathlib import Path
import sys, json
import pandas as pd
import numpy as np
import joblib
base = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'source'/'lab'))
rows=[]
with open(sys.argv[1]) as handle:
    for line in handle:
        r=json.loads(line)
        d,s,t = r['directions'],r['sizes'],r['IPT_ms']
        assert 0<len(d)==len(t)==len(s)<=r['source_packet_count']
        assert t[0]==0 and min(t)>=0 and min(s)>=0 and set(d)<={1,-1}
        p=d.count(d[0]); q=len(d)-p
        b=sum(size for size,di in zip(s,d) if di==d[0])
        scope='complete' if len(d)==r['source_packet_count'] else 'prefix'
        rows.append([r['record_id'],scope,p,q,b,sum(s)-b,sum(t)/1000,int(q>0)])
df=pd.DataFrame(rows)
assert len(df)==7000 and df[0].is_unique
out=pd.DataFrame({'record':df[0],'scope':df[1]})
raw=df.iloc[:,2:].to_numpy()
def features(row):
    p,q,b,h,u,g=row
    return [g*(p+q)/(u+1e-6),g*(b+h)/(u+1e-6),((p+1)/(q+1))/((b+1)/(h+1)+1e-6),h/(p+q+1)]
for name in ['RF4','LR4','RFraw','LRraw','A']:
    path=base/'evidence/S01_A.joblib' if name=='A' else base/'results'/(name+'.joblib')
    model=joblib.load(path)
    x=[features(row) for row in raw] if name in ('RF4','LR4','A') else raw
    out[name]=model.predict(pd.DataFrame(x,columns=model.feature_names_in_)).astype(int)
ref=pd.read_csv(base/'evidence/cesnet_decisions.csv')
pd.testing.assert_frame_equal(out[ref.columns],ref)
assert out.A.sum()==7000
print(out.groupby('scope').sum(numeric_only=True))
