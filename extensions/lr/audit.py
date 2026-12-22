"""Independent standard-library reconstruction of signed and absolute effects."""
import csv,statistics as st,math
from collections import defaultdict
from pathlib import Path
assert __debug__
def rows(f):
 with open(f,newline='') as s:return list(csv.DictReader(s))
p='reference_results/'
summary=rows(p+'summary.csv')
assert len(summary)==4
for m,path in [('LR',p+'cells.csv'),('RF','archive/mechanism.csv')]:
 data=defaultdict(list)
 for r in rows(path):
  c=r.get('cell') or 'ABCD'[int(r['count'])+2*int(r['duration'])]
  if m=='LR':
   assert int(r['changed'])==int(r['down'])+int(r['up'])
   assert int(r['pre'])-int(r['post'])==int(r['down'])-int(r['up'])
  data[r['src'],r['day'],r['test'],c].append(100*int(r['changed'])/int(r['N']))
 assert len(data)==72 and all(len(l)==(1 if m=='LR' else 3) for l in data.values())
 for s in ['USTC','UNSW']:
  def delta(i,j):
   a,b,c,d=[st.mean(data[s,str(i),str(j),z]) for z in 'ABCD']
   return b-a,d-c,c-a,d-b
  diffs=[delta(i,j) for i in range(3) for j in range(4,7)]
  counts=[(abs(a)+abs(b))/2 for a,b,c,d in diffs]
  times=[(abs(c)+abs(d))/2 for a,b,c,d in diffs]
  vals=[st.mean(t) for t in zip(*diffs)]+[st.mean(counts),st.mean(times),sum(a>b for a,b in zip(counts,times))]
  ref,=[x for x in summary if x['src']==s and x['model']==m]
  for k,v in zip('B_A D_C C_A D_B packet_abs duration_abs count_dominant_of_9'.split(),vals):
   assert math.isclose(v,float(ref[k]),abs_tol=1e-10)
  print('PASS',m,s,*vals)
cells=rows(p+'cells.csv')
assert len(cells)==72 and all(int(r['up'])==0 for r in cells)
print('PASS: no upward flips relative to the LR baseline in any of the 72 cells.')
