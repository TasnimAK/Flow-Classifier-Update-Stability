"""Exploratory paired diagnostics, separate from eligibility and endpoint calculation."""
import pandas as pd,numpy as np
for file in ['first','repeat']:
 d=pd.read_csv(file+'_sessions.csv')
 t=d[d.valid].copy()
 t['zB_without4_positive']=t.rest.gt(0)
 t['X4_raw_flip']=t.rest.gt(0)&t.zB.le(0)
 t['X1_alert']=t.A.eq(1)
 t['X4_below_boundary']=t.gap.lt(0)
 h=t.groupby('profile').agg(valid=('id','size'),min_x1=('bidirectional_rate_gate','min'),max_x1=('bidirectional_rate_gate','max'),median_X4=('granularity_asymmetry_rev','median'),min_gap=('gap','min'),max_gap=('gap','max'),A_alerts=('X1_alert','sum'),B_alerts=('X4_below_boundary','sum'),positive_without4=('zB_without4_positive','sum'),zero_reference_switches=('X4_raw_flip','sum'))
 print(file,h.to_string());h.to_csv(file+'_profiles.csv')
 pairs=t.pivot(index='pair',columns='role',values=['A','B','directional']).dropna()
 v=[]
 for model in ['A','B','directional']:
  u=pairs[model]['user'].astype(int);s=pairs[model]['simulated'].astype(int)
  for group in ['all']+sorted(d.profile.unique()):
   sub=np.ones(len(u),bool) if group=='all' else u.index.str.startswith(group)
   a,b=u[sub],s[sub]
   v.append(dict(model=model,profile=group,pairs=len(a),user_only=sum(a>b),simulation_only=sum(b>a),both_one=sum((a==1)&(b==1)),both_zero=sum((a==0)&(b==0))))
 pd.DataFrame(v).to_csv(file+'_within_pairs.csv',index=False)
 print(pd.DataFrame(v).query('profile=="all"'))
