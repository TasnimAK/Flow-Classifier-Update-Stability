import pandas as pd,glob,os,json,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
Path('clean').mkdir(exist_ok=True)
def process(f):
 out='clean/'+f+'.gz'
 if os.path.exists(out):return
 if f.startswith('ces'):
  d='20221031' if f=='ces.csv' else '202211'+f[3:5]
  info=next(z for z in json.load(open('ceslist')) if d in z['path'])
  with open(f,'rb') as file:assert hashlib.file_digest(file,'sha256').hexdigest()==info['lfs']['oid']
  x=pd.read_csv(f,usecols=['packets','packets_rev','duration'])[['packets','packets_rev','duration']]
  print(f,len(x),flush=True)
  x=x.sample(50000,random_state=int(d));x.columns=['f','r','t'];x['y']=-1
 else:
  if f.startswith('ctu'):fields=['SrcPkts','DstPkts','Dur','Label','Proto']
  elif f=='ton.csv':fields=['src_pkts','dst_pkts','duration','label','proto']
  else:fields=['Total Fwd Packet','Total Bwd packets','Flow Duration','Label','Protocol']
  blocks=[]
  for x in pd.read_csv(f,usecols=fields,chunksize=150000,encoding='latin1'):
   x=x[fields].copy();x.columns=['f','r','t','y','proto']
   if fields[-1]=='Protocol':
    x=x[x.proto==17].copy();x['y']=x.y.ne('BENIGN').astype(int);x['t']=x.t/1e6
   else:
    x=x[x.proto=='udp'].copy()
    if f.startswith('ctu'):
     x=x[x.y.str.contains('Normal|Botnet',na=False)].copy();x['y']=x.y.str.contains('Botnet').astype(int)
   blocks.append(x[['f','r','t','y']])
  x=pd.concat(blocks)
 x.to_csv(out,index=False,compression='gzip')
 print('done',f,len(x),flush=True)
with ThreadPoolExecutor(3) as p:list(p.map(process,sorted(glob.glob('ces*.csv')+glob.glob('ctu*.csv'))+['ton.csv','mon.csv','tuesday.csv','wednesday.csv','thursday.csv','fri.csv']))
