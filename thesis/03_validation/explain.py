import json,itertools,math
import pandas as pd,numpy as np
from pathlib import Path
from frozen_features import FEATURES as F
M=json.load(open('frozen.json'))
def explain(d,group):
 outputs=[];summ=[]
 for sid,ms in M.items():
  A=ms['A'];B=ms['B'];X=d[list(F)].values
  t=X*np.array(B['raw_coeff'])
  z1=A['raw_bias']+A['raw_coeff'][0]*X[:,0];z4=B['raw_bias']+t.sum(axis=1)
  assert np.allclose(z4,(X-B['mean'])/B['scale']@B['standard_coeff']+B['standard_bias'],rtol=1e-11,atol=1e-10)
  # raw equation. Critical X4 value includes all three other measured features
  rest=B['raw_bias']+t[:,:3].sum(axis=1);cut=rest/(-B['raw_coeff'][3])
  theta=A['raw_bias']/(-A['raw_coeff'][0])
  assert A['raw_coeff'][0]<0 and B['raw_coeff'][3]<0 and np.array_equal(X[:,0]<theta,z1>0) and np.array_equal(X[:,3]<cut,z4>0)
  # subtract single term relative to training-mean reference, no refit
  centered=t-np.array(B['raw_coeff'])*B['mean']
  flip=(z4[:,None]-centered>0)!=(z4[:,None]>0)
  gap=X[:,3]-cut
  pos=z1>0;pos4=z4>0;diff=pos!=pos4
  summ.append(dict(split=sid,group=group,n=len(d),a_cutoff=theta,min_X1=X[:,0].min(),max_X1=X[:,0].max(),min_A=z1.min(),max_A=z1.max(),min_B=z4.min(),max_B=z4.max(),Aonly=sum(pos&~pos4),Bonly=sum(pos4&~pos),both=sum(pos4&pos),neither=sum(~pos4&~pos),min_gap=gap.min(),max_gap=gap.max(),min_rest=rest.min(),max_rest=rest.max(),X4_sign_switch=sum((rest>0)&(z4<=0)),band_directional=sum((z1>math.log(.8/.2))&(z4<=math.log(.39/.61))),**{'center_X%d_switch'%(i+1):v for i,v in enumerate(flip.sum(axis=0))}))
  if sid=='S01':
   for j,k in enumerate(d.id):
    outputs.append(dict(id=k,zA=z1[j],zB=z4[j],pA=1/(1+math.exp(-z1[j])),pB=1/(1+math.exp(-z4[j])),A=int(pos[j]),B=int(pos4[j]),threshold4=cut[j],gap=gap[j],rest=rest[j],**{'term%d'%(i+1):v for i,v in enumerate(t[j])},**{'centered%d'%(i+1):v for i,v in enumerate(centered[j])}))
 pd.DataFrame(summ).to_csv(group+'_splits.csv',index=False)
 o=pd.DataFrame(outputs);o.to_csv(group+'_terms.csv',index=False)
 print(group,summ[0]);return o
if __name__=='__main__':
 d=pd.read_csv('../src/windows.csv',float_precision='round_trip').query('source=="lab" and window=="full"').copy()
 p=explain(d,'old')
 print(pd.read_csv('old_splits.csv').agg({'X4_sign_switch':'min','min_gap':'min','max_B':'max'}))
 print(pd.concat([d.reset_index(drop=True)[['id',*F]],p.drop(columns='id')],axis=1).iloc[0].to_string())
