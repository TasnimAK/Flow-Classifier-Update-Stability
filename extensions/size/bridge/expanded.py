import pandas as pd,numpy as np
from multiprocessing import Pool
def read(i):
 f='../selection/ces'+('%02d'%i if i else '')+'.csv'
 keys=['packets','packets_rev','bytes','bytes_rev','duration','category']
 a=[]
 for b in pd.read_csv(f,usecols=keys,chunksize=150000):
  a.append(b[keys].sample(frac=.03,random_state=87313+int(b.index[0])+i))
 x=pd.concat(a);x.columns=['f','r','b','c','t','cat']
 x=x.query('f>0 and r>0 and t>0').dropna().drop_duplicates(['f','r','b','c','t'])
 x=x.sample(frac=1,random_state=123+i)
 if i<3:
  x['bin']=np.floor(np.log2(x.t)); x['long']=(x.f+x.r>=12).astype(int)
  x['j']=x.groupby(['cat','bin','long']).cumcount()
  g=['cat','bin','j']
  x=x[x.duplicated(g,keep=False)].sort_values(g+['long'])
  assert len(x)>=1000; print("pairs",i,len(x)//2,flush=True)
  k=np.random.default_rng(i+214).permutation(len(x)//2)[:500]
  x=x.iloc[np.column_stack([2*k,2*k+1]).ravel()]
 else:x=x.iloc[:12000]
 if i<3:x.to_csv('large%d.csv'%i,index_label='row');x=x.iloc[:742]
 print(i,len(x),flush=True);x.to_csv('day%d.csv'%i,index_label='row')
if __name__=='__main__':
 with Pool(4) as p:p.map(read,range(7))
