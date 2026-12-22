import pandas as pd, numpy as np, zipfile,glob,joblib,io,json,sys,pathlib
from sklearn.ensemble import RandomForestClassifier
out=pathlib.Path(sys.argv[2])
z=zipfile.ZipFile(next(pathlib.Path(sys.argv[1]).rglob('Tasnim_QUIC_Reproduction_v1.zip')))
def read(s):return pd.read_csv(io.BytesIO(z.read('Tasnim_QUIC_Reproduction_v1/'+s)))
a=read('s01_reference/train.csv');b=read('s01_reference/test.csv');r=read('predictions/S01_predictions.csv');u=read('data/local_training_features.csv');f=u.columns[1:].tolist();g=read('data/merlin_case.csv')[f]
for name,x in [('archived_inputs',u),('corrected_inputs',read('data/local_counters_and_features.csv'))]:
 m=RandomForestClassifier(n_estimators=300,random_state=42,class_weight='balanced',n_jobs=-1).fit(pd.concat([a[f],x[f]],ignore_index=True),a.y.astype(str).tolist()+['0']*371)
 s=m.predict_proba(b[f])[:,1];ref=r.p_class_1 if name=='archived_inputs' else pd.read_csv(out/'S01.csv').new_score
 assert np.allclose(s,ref,rtol=0,atol=1e-12)
 print(name,'Merlin',m.predict(g)[0],m.predict_proba(g)[0,1],'test scores matched',len(s))
