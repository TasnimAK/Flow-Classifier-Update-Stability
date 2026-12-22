import pandas as pd,numpy as np
from collections import defaultdict
from fractions import Fraction
from itertools import groupby
from operator import itemgetter
from math import isclose
from csv import DictReader
raw=defaultdict(lambda:defaultdict(lambda:[0,0,0]))
for r in DictReader(open('out/counts.csv')):
 key=tuple(r[x] for x in 'src rep model day arm n'.split()); t=r['target']
 a=raw[key][t];loss,gain=int(r['down']),int(r['up'])
 if int(r['y']):a[0]+=loss;a[1]+=gain
 else:a[2]+=gain-loss
 assert int(r['pre'])-loss+gain==int(r['post'])
assert len(raw)==864 and all(len(m)==14 for m in raw.values())
folds={(int(r['pool']),r['target'],r['src'],r['rep'],r['model'],r['rule']):r for r in DictReader(open('out/folds.csv'))}
def scores(g,n):
 for value,group in groupby(sorted(g,reverse=True),key=itemgetter(0)):
  L=list(group)
  if n<=0:return
  for row in L:yield row[1],min(Fraction(n,len(L)),Fraction(1))
  n-=len(L)
for k,group in groupby(sorted(raw),key=lambda x:x[:3]):
 group=list(group)
 for t in sorted(raw[group[0]]):
  for size in (18,36):
   A=[];B=[]
   for j in group:
    if size==18 and int(j[-1]) not in (25,100,371):continue
    data=[v for name,v in raw[j].items() if name!=t and name!='ton']
    net=sum(y-x for x,y,z in data)
    if net<=0:continue
    A.append((net,j))
    if not any(x for x,y,z in data):B.append((net,j))
   for rule,items,n in [('B',B,len(B)),('Top',A,len(B)),('Best',A,1),('Safe',B,1)]:
    r=folds[size,t,*k,rule]
    sums=[0]*6
    for j,w in scores(items,n):
     x,y,z=raw[j][t]
     for i,v in enumerate([1,x>0,y>0,x,y,z]):sums[i]+=w*v
    for val,col in zip(sums,'accepted withLoss withGain lost gain netFP'.split()):assert isclose(float(r[col]),float(val),abs_tol=1e-9)
print('PASS: direct summation and rational tie weights verified for 2688 rule/fold rows.')
