"""Independent check of primary conclusions from saved integer counts (standard library only)."""
import csv,statistics as st, math
from collections import defaultdict
from pathlib import Path
if not __debug__:raise RuntimeError('Disable -O')
root=Path('verified')
def read(n):
 with open(root/(n+'.csv')) as f:return list(csv.DictReader(f))
cells=read('cells')
assert len(cells)==1536
m=defaultdict(list)
for r in cells:
 if r['test']=='0':continue
 idx=tuple(r[k] for k in ['src','model','n','day','test','cell'])
 assert int(r['changed'])==int(r['up'])+int(r['down'])
 m[idx].append(100*int(r['changed'])/int(r['N']))
assert len(m)==576
summary=read('summary')
assert len(summary)==16
for s in summary:
 key=tuple(s[k] for k in ['src','model','n'])
 packets=[];duration=[];gaps=[]
 for day in '012':
  for test in '456':
   def q(c):
    a=m[key+(day,test,c)]
    assert len(a)==(1 if key[1]=='LR' else 3)
    return st.mean(a)
   a,b,c,d=map(q,'ABCD')
   packets.append((abs(b-a)+abs(d-c))/2)
   duration.append((abs(c-a)+abs(d-b))/2)
   gaps.append(d-a)
 for k,v in [('packets',st.mean(packets)),('duration',st.mean(duration)),('gap',st.mean(gaps)),('dominant',sum(x>y for x,y in zip(packets,duration)))]:
  assert math.isclose(float(s[k]),v,abs_tol=1e-10)
 print('PASS',*key,round(st.mean(packets),4),round(st.mean(duration),4),s['dominant'])
