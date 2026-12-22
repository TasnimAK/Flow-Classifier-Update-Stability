import numpy as np
from frozen_features import FEATURES
def reps(d):
 f,r,u,v,t,g=[d[c].to_numpy(float) for c in ['packets_fwd','packets_rev','bytes_fwd','bytes_rev','duration_seconds','bidirectional']]
 n=f+r;b=u+v
 assert min(f)>0 and min(t)>=0
 def vol(h):return np.column_stack([b/h,n/h,f/h,r/h,f,r,b/n,r/f])
 return dict(Project4=d[list(FEATURES)].to_numpy(float),Raw6=np.column_stack([f,r,u,v,t,g]),Total3=np.column_stack([n,b,t]),QUIC5=np.column_stack([f,r,u,v,t]),Volume8=vol(np.where(t>0,t,np.inf)),Volume8floor=vol(np.maximum(t,1e-6)))
