if not __debug__:raise RuntimeError('Use Python without -O')
import pandas as pd,numpy as np,glob
from sklearn.metrics import confusion_matrix,roc_auc_score,balanced_accuracy_score,f1_score
r=pd.read_csv('results/metrics.csv')
assert len(r)==56
for sid,g in r.groupby('scenario'):
 d=pd.read_csv('results/'+sid+'.csv',float_precision='round_trip')
 for i,v in g.iterrows():
  y=d.y;p=d[v.model]
  np.testing.assert_array_equal(confusion_matrix(y,p).ravel(),v[['tn','fp','fn','tp']].values)
  np.testing.assert_allclose([balanced_accuracy_score(y,p),f1_score(y,p),roc_auc_score(y,d[v.model+'_score'])],v[['BA','F1','AUC']].astype(float),rtol=0,atol=1e-12)
print('56 internal comparisons verified')
