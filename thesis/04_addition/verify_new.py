import json,csv,math
m=json.load(open('models.json'))
rows=list(csv.DictReader(open('scores.csv')))
ev=list(map(json.loads,open('events.jsonl')))
assert len(rows)==len(ev)==240
for r,e in zip(rows,ev):
 a=e['events'];n=len(a);p=sum(s>0 for t,s,b in a);q=n-p
 u=sum(b for t,s,b in a if s>0);v=sum(b for t,s,b in a if s<0)
 h=1e9/(a[-1][0]-a[0][0]+1000)
 X=[1,n*h,(u+v)*h,(p+1)*(v+1)/((q+1)*(u+1+1e-6*(v+1))),v/(n+1)]
 assert r['id']==e['id']
 for k,c in m.items():
  z=math.fsum(x*b for x,b in zip(X,c))
  assert abs(z-float(r[k]))<1e-9 and (z>0)==(float(r[k])>0)
print('Verified 5280 scores.')
