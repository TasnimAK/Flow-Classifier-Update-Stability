"""Read-only CESNET-QUIC22 sample, Python 3.10 standard library."""
import csv,gzip,random,sys,zipfile,io,json,datetime
from pathlib import Path
root=Path(sys.argv[1])
days=[(datetime.date(2022,11,7)+datetime.timedelta(days=i)).strftime('%Y%m%d') for i in range(7)]
files={p.name:p for p in root.rglob('flows-*.csv.gz')}
selected=[files.get('flows-'+d+'.csv.gz') for d in days]
if not any(selected):
 print('No Nov 7-13 input under',root,'Available files:',sorted(files)[:30]);sys.exit(1)
target=Path.cwd()/'CESNET_W45_sample.zip'
if target.exists():sys.exit('Output exists: '+str(target))
cols=['APP','PPI','PACKETS','PACKETS_REV','DURATION','PPI_LEN','PPI_DURATION','QUIC_VERSION','BYTES','BYTES_REV']
csv.field_size_limit(10000000)
log={}
with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED) as z:
 for day,f in zip(days,selected):
  if not f:log[day]='missing';continue
  rnd=random.Random(int(day));sample=[];n=0
  with gzip.open(f,'rt',encoding='utf-8-sig',newline='') as g:
   header=g.readline();sep=max([',',';','\t','|'],key=header.count)
   keys=next(csv.reader([header],delimiter=sep));keys=[x.strip().upper() for x in keys]
   if not set(cols[:5])<=set(keys):log[day]='missing columns: '+str(set(cols[:5])-set(keys));continue
   fields=[k for k in cols if k in keys];ix=[keys.index(k) for k in fields]
   for n,r in enumerate(csv.reader(g,delimiter=sep),1):
    j=n-1 if n<=1000 else rnd.randrange(n)
    if j<1000:
     if len(r)!=len(keys):raise ValueError('CSV width mismatch')
     item=[n]+[r[i] for i in ix]
     if n<=1000:sample.append(item)
     else:sample[j]=item
    if n==200000:break
  b=io.StringIO();w=csv.writer(b);w.writerow(['row']+fields);w.writerows(sorted(sample));z.writestr(day+'.csv',b.getvalue())
  log[day]=dict(rows_read=n,rows_selected=len(sample));print(day,log[day])
 z.writestr('manifest.json',json.dumps(log,indent=2))
print(log);print('Return:',target)
