import joblib,pandas as pd,numpy as np,time,os,sys,json,platform
from pathlib import Path
df=pd.read_csv('windows.csv',float_precision='round_trip')
def transform(r):
 p,q,b,h,u,g=r
 return [g*(p+q)/(u+1e-6),g*(b+h)/(u+1e-6),((p+1)/(q+1))/((b+1)/(h+1)+1e-6),h/(p+q+1)]
def run():
 if not __debug__:raise RuntimeError('Use Python without -O')
 assert len(df)==818
 stats=[]
 for name in ['RF4','LR4','RFraw','LRraw']:
  path=Path('results/'+name+'.joblib');clf=joblib.load(path)
  if name.startswith('RF'):clf.n_jobs=1
  raw=df.iloc[:,4:10].to_numpy()
  cols=clf.feature_names_in_
  def predict(x):
   a=[transform(r) for r in x] if name.endswith('4') else x
   return clf.predict(pd.DataFrame(a,columns=cols)).astype(int)
  assert np.array_equal(predict(raw),df[name])
  if name.endswith('4'):
   np.testing.assert_allclose([transform(row) for row in raw],df[cols],atol=1e-12,rtol=1e-12)
  np.testing.assert_allclose(clf.predict_proba(df[cols])[:,1],df[name+'_score'],atol=1e-12,rtol=0)
  print(name,'verified',len(raw))
  if '--bench' not in sys.argv:continue
  for n in [1,160]:
   block=raw[(df.source=='lab')&(df.window=='1')]
   assert len(block)==160
   times=[]
   for i in range(165):
    x=block[i%160:i%160+1] if n==1 else block
    start=time.perf_counter_ns();predict(x);dt=(time.perf_counter_ns()-start)/1e6
    if i>=5:times.append(dt)
   stats.append([name,path.stat().st_size,n,np.median(times),np.percentile(times,95),n*1000/np.mean(times)])
 if stats:pd.DataFrame(stats,columns=['model','compressed_bytes','batch','median_ms_batch','p95_ms_batch','rows_s']).to_csv('new_cost.csv',index=False)
if __name__=='__main__':run()
