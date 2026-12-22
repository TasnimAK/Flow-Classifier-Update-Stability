import json,random
r=random.Random(202612208);plan=[]
for name,lo,hi in [('short',64,512),('medium',1024,4096),('large',8192,32768),('varied',64,32768)]:
 for i in range(60):
  steps=[[r.randint(lo,hi),r.randint(lo,hi),r.randint(5,95) if j else 0] for j in range(r.randint(2,7))]
  plan.append(dict(profile=name,steps=steps,role='user'))
r.shuffle(plan)
for j,p in enumerate(plan):p['id']='U%03d'%j
json.dump(plan,open('plan.json','w'),indent=1)
