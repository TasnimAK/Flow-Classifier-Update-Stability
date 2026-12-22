import pandas as pd,json,numpy as np
df=pd.DataFrame([json.loads(x) for x in open('cache/fits.jsonl')])
assert len(df)==560 and df.groupby(['model','inputs']).size().eq(14).all()
ref=df.dropna(subset=['changed'])
print(ref.n.sum(),ref.changed.sum(),ref.max_delta.max(),ref.external_delta.max(),ref.external_changes.sum())
assert len(ref)==56 and ref.n.sum()==517620 and ref.changed.sum()==0 and ref.external_changes.sum()==0 and ref.max_delta.max()<1e-9 and ref.external_delta.max()<1e-9
df.to_csv('out/fits.csv',index=False);ref.to_csv('out/reference_audit.csv',index=False)
a=df.groupby(['model','inputs'],sort=False).agg(mean_BA=('BA','mean'),min_BA=('BA','min'),max_BA=('BA','max'),mean_AUC=('AUC','mean'),mean_F1=('F1','mean')).reset_index()
a=a.merge(df.query('scenario=="S01"')[['model','inputs','lab_BA','lab_AUC','lab_tp','lab_fp','Merlin']])
a.to_csv('out/comparison.csv',index=False)
print(a[a.inputs.isin(['D','P','B','noD','1234','1','2','34','raw','12'])].round(6).to_string(index=False))
b=pd.read_csv('out/lab_refits.csv');assert b.max_delta.notna().sum()==2 and b.max_delta.max()<1e-9
print(b.query('inputs!="lab_baseline"').groupby('model')[['BA','AUC']].agg(['min','max']))
print(a[a.inputs.str.isnumeric()].groupby('model')[['lab_BA','lab_AUC']].agg(['min','max']))
c=pd.read_csv('out/separation.csv')
m=c[c.group.str.match(r'^S\d\d$')].groupby('field').auc_high.mean().rename('scenario_auc_high').to_frame()
for g in ('USTC','USTC_two_way','lab_test'):
 m=m.join(c[c.group==g].set_index('field').auc_high.rename(g+'_auc_high'))
m.to_csv('out/rank_summary.csv')
print(m.round(6))
