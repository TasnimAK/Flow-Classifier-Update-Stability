import random,json
seed=20261219
# sizes in bytes of HTTP bodies, including inert role markers
profiles={'small':(3,128,256,30),'read':(3,128,24576,100),'write':(3,24576,128,100),'balanced':(4,4096,4096,200),'spaced':(5,256,512,400),'mixed':(6,2048,2048,60)}
r=random.Random(seed);plan=[]
for name,(count,up,down,delay) in profiles.items():
 for rep in range(20):
  pair=name+str(rep).zfill(2)
  pat=[]
  for j in range(count):
   a,b=up,down
   if name=='mixed':a,b=(256,8192) if j%2==0 else (8192,256)
   pat.append([int(a*r.uniform(.75,1.25)),int(b*r.uniform(.75,1.25)),round(delay*r.uniform(.8,1.2)) if j else 0])
  for role in ['user','simulated']:
   plan.append(dict(pair=pair,profile=name,role=role,steps=pat))
r.shuffle(plan)
for n,v in enumerate(plan):v['id']='H%03d'%n
json.dump(plan,open('plan.json','w'),indent=1)
