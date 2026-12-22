from scipy.stats import mannwhitneyu
import pandas as pd,glob,os
from concurrent.futures import ThreadPoolExecutor
def process(f):
 o='clean/dns_'+f+'.gz'
 if not os.path.exists(o):
  chunks=[]
  for x in pd.read_csv(f,usecols=['Proto','Label','SrcPkts','DstPkts','Sport','Dport','Dur'],chunksize=150000,dtype={'Dport':str,'Sport':str}):
   q=x[(x.Proto=='udp')&(x.SrcPkts==1)&(x.DstPkts==1)&(x.Dport=='53')&x.Label.str.contains('Normal|Botnet',na=False)]
   chunks.append(pd.DataFrame(dict(t=q.Dur,y=q.Label.str.contains('Botnet').astype(int))))
  pd.concat(chunks).to_csv(o,index=False,compression='gzip')
 return pd.read_csv(o)
out=[]
def add(name,x):
 a=x[x.y==0].t*1e6;b=x[x.y==1].t*1e6
 if len(a) and len(b):out.append([name,len(a),len(b),a.median(),b.median(),mannwhitneyu(b,a,method='asymptotic').statistic/(len(a)*len(b))])
with ThreadPoolExecutor(3) as p:
 files=sorted(glob.glob('ctu*.csv'));l=list(p.map(process,files))
for f,x in zip(files,l):add(f,x)
add('CTU_all',pd.concat(l))
x=pd.read_csv('ton.csv',usecols=['proto','src_pkts','dst_pkts','duration','dst_port','label','type']).query("proto=='udp' and src_pkts==1 and dst_pkts==1 and dst_port==53").rename(columns={'duration':'t','label':'y'})
add('TON_all',x);add('TON_without_DOS_DDOS',x[~x.type.isin(['dos','ddos'])]);add('TON_only_DOS_DDOS_vs_normal',x[x.type.isin(['dos','ddos','normal'])])
df=pd.DataFrame(out,columns='group normal positive normalMedianUs positiveMedianUs AUC'.split());df.to_csv('port53.csv',index=False);print(df)
