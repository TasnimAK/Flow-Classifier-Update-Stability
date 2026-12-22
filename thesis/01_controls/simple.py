from models import *
from sklearn.tree import DecisionTreeClassifier
# Training-only cut with both classes, optimum balanced Gini in each branch, minimum assumptions
out=[]
for i in range(1,15):
 sid=f'S{i:02}';base=R(f'basis/{sid}/train.csv');te=R(f'basis/{sid}/test.csv')
 for use in [False,True]:
  tr=pd.concat([base,local],ignore_index=True) if use else base
  for key in ['duration_seconds',F[0],F[1]]:
   for gated in [False,True] if key=='duration_seconds' else [False]:
    work=tr[tr.bidirectional==1] if gated else tr
    m=DecisionTreeClassifier(max_depth=1,class_weight='balanced',random_state=42).fit(work[[key]],work.y)
    def score(t):
     s=m.predict_proba(t[[key]])[:,1]
     if gated:s[t.bidirectional==0]=tr.loc[tr.bidirectional==0,'y'].mean()
     return s
    row=dict(scenario=sid,local=use,field=key,branch=gated,threshold=m.tree_.threshold[0],**metric(te.y,score(te)))
    if i==1:row.update({'lab_'+k:v for k,v in metric(lab.label,score(lab)).items()})
    out.append(row)
d=pd.DataFrame(out);d.to_csv('out/simple_controls.csv',index=False)
print(d.groupby(['local','field','branch']).agg({'BA':['mean','min'],'threshold':['min','max'],'lab_BA':'mean','lab_tp':'mean','lab_fp':'mean'}).to_string())
