import random,json,io,csv,sys,zipfile,hashlib,collections
from pathlib import Path
src=Path(sys.argv[1])
print('Input SHA256',hashlib.sha256(src.read_bytes()).hexdigest())
checks=collections.Counter()
with zipfile.ZipFile(src) as z,open('inputs.jsonl','x') as out:
 log=json.loads(z.read('manifest.json'))
 for day in map(str,range(20221107,20221114)):
  assert log[day]==dict(rows_read=200000,rows_selected=1000)
  rng=random.Random(int(day));ids=list(range(1,1001))
  for n in range(1001,200001):
   i=rng.randrange(n)
   if i<1000:ids[i]=n
  rows=list(csv.DictReader(io.TextIOWrapper(z.open(day+'.csv'))))
  assert sorted(ids)==[int(r['row']) for r in rows]
  for r in rows:
   t,d,s=json.loads(r['PPI'])
   a,b=int(r['PACKETS']),int(r['PACKETS_REV'])
   assert len(t)==int(r['PPI_LEN'])
   checks['rows']+=1
   checks['duration_mismatch']+=int(abs(sum(t)/1000-float(r['PPI_DURATION']))>1e-8)
   checks['direction_count_exceeds_export']+=int(d.count(1)>a or d.count(-1)>b)
   checks['start_negative']+=int(d[0]==-1)
   print(json.dumps(dict(record_id=day+'_'+r['row'],day=day,APP=r['APP'],IPT_ms=t,directions=d,sizes=s,source_packet_count=a+b)),file=out)
print(checks)
