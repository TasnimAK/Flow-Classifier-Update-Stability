import pandas as pd,numpy as np,hashlib,os,time,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
def prep(t):
 f,h,url=t
 path=Path('raw',f)
 while not path.exists():
  if 'wait' not in sys.argv:raise FileNotFoundError(f)
  time.sleep(3)
 with path.open('rb') as fp:assert hashlib.file_digest(fp,'sha256').hexdigest()==h
 ctu=f.startswith('ctu')
 keys=['SrcPkts','DstPkts','SrcBytes','DstBytes','Dur','Label','Proto'] if ctu else ['src_pkts','dst_pkts','src_bytes','dst_bytes','duration','label','proto']
 parts=[]
 for x in pd.read_csv(path,encoding='latin1',usecols=keys,chunksize=150000):
  x=x[keys].copy();x.columns='f r b c t y proto'.split()
  x=x[x.proto=='udp'].copy()
  if ctu:
   x=x[x.y.str.contains('Normal|Botnet',na=False)].copy();x['y']=x.y.str.contains('Botnet').astype(int)
  parts.append(x.query('t>=0 and f+r>0 and f>=0 and r>=0').drop(columns='proto'))
 x=pd.concat(parts,ignore_index=True)
 assert (x[['b','c']]>=0).all().all() and np.isfinite(x.values).all() and set(x.y)<={0,1}
 name='ctu52' if f=='ctu.csv' else f[:-4]
 print(name,len(x),x.y.sum(),flush=True)
 x.to_pickle('raw/'+name+'.pkl')
with ThreadPoolExecutor(5) as ex:list(ex.map(prep,[s.strip().split('\t') for s in open('manifest.tsv') if s.startswith(('ctu','ton'))]))
