import pandas as pd,numpy as np
from pathlib import Path
key='src rep model day arm n'.split()
fields=['lost','gain','netFP']
def build(c):
 d=c.copy()
 d['lost']=d.down*d.y;d['gain']=d.up*d.y;d['netFP']=(d.post-d.pre)*(1-d.y)
 d=d.groupby(key+['target'])[fields].sum().reset_index()
 assert (d.groupby(key).size()==14).all()
 d['netTP']=d.gain-d.lost
 for k in ['lost','netTP','netFP']:
  u=d[k].where(d.target!='ton',0)
  d['v'+k]=u.groupby([d[i] for i in key]).transform('sum')-u
 return d
def rank(valid,score,k):
 if k==0:return np.zeros(len(valid))
 assert valid.sum()>=k
 cut=np.sort(score[valid])[-k]
 above=valid&(score>cut);tie=valid&(score==cut)
 return above+tie*((k-above.sum())/tie.sum())
def calculate(d,pooled=False):
 outcomes=[];weights=[]
 for pool in [18,36]:
  sub=d[d.n.isin([25,100,371])] if pool==18 else d
  if pooled:
   if pool==36:continue
   sub=sub.query('model in ["LR","RF"] and rep=="P"')
  for ix,g in sub.groupby(['target'] if pooled else ['target']+key[:3]):
   score=g.vnetTP.values;loss=g.vlost.values
   a=score>0;b=a&(loss==0);k=b.sum()
   assert len(g)==(72 if pooled else pool)
   W={'A':a.astype(float),'B':b.astype(float),'Top':rank(a,score,k),'Random':a*(k/max(1,a.sum()))}
   for name,ok in [('Best',a),('Safe',b),('Allow1',a&(loss<=1)),('Allow5',a&(loss<=5)),('Guard',b&(g.vnetFP.values<=0))]:
    W[name]=rank(ok,score,int(ok.any()))
   change=abs(W['Top']-W['B']).sum()/2
   assert abs(W['Top'].sum()-k)<1e-8
   diff=abs(W['Safe']-W['Best']).sum()/2 if b.any() else 0.
   for name,w in W.items():
    outcomes.append([pool,*ix,name,a.sum(),k,change,diff,w.sum(),w@(g.lost.values>0),w@(g.gain.values>0),w@((g.gain.values>0)&(g.lost.values>0)),w@g.lost.values,w@g.gain.values,w@g.netTP.values,w@g.netFP.values,w@(g.netFP.values>0)])
   weights.append(g.assign(pool=pool,**W))
 cols=['pool','target']+([] if pooled else key[:3])+['rule','eligible','safe','changed','singleChanged','accepted','withLoss','withGain','both','lost','gain','netTP','netFP','fpRise']
 z=pd.DataFrame(outcomes,columns=cols);z['site']=np.where(z.target=='ton','ton','ctu')
 assert np.allclose(z.netTP,z.gain-z.lost)
 return z,pd.concat(weights)
if __name__=='__main__':
 c=pd.read_csv('out/counts.csv')
 assert len(c[key].drop_duplicates())==864
 d=build(c)
 z,w=calculate(d)
 z.to_csv('out/folds.csv',index=False);w.to_csv('out/weights.csv',index=False)
 p,v=calculate(d,True);p.to_csv('out/legacy.csv',index=False)
 m=p.query('site=="ctu"').groupby('rule')[['accepted','withLoss','withGain','lost','gain','netFP']].sum()
 assert np.allclose(m.loc['Top'],[81,21,49,1485,23390,8133]) and np.allclose(m.loc['B'],[81,8,5,215,554,12])
 co='accepted withLoss withGain both lost gain netTP netFP fpRise'.split()
 for label,k in [('summary',[]),('by_base',key[:3]),('by_source',['src']),('by_model',['model']),('by_rep',['rep']),('captures',['target'])]:
  z.groupby(['site','pool',*k,'rule'])[co].sum().to_csv('out/'+label+'.csv')
 g=z.query('rule=="B"').copy()
 g['empty']=g.safe==0;g['positive']=g.eligible>0;g['choice']=(g.eligible>g.safe)&~g['empty'];g['different']=g.changed>1e-9;g['one_diff']=g.singleChanged>1e-9
 g.groupby(['site','pool'])[['empty','positive','choice','different','one_diff']].sum().to_csv('out/coverage.csv')
 p=z.query("site=='ctu' and rule in ['Top','B']").groupby(['pool','target','rule'])[co].sum()
 (p.groupby(level=[0,2]).transform('sum')-p).to_csv('out/exclude_one.csv')
 print('Archive baseline confirmed, saved tables.')
