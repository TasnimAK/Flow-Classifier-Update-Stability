"""Paired summaries from the deposited decisions. No new threshold or fit."""
import pandas as pd
from pathlib import Path
a=Path(__file__).resolve().parents[1]/'article'
d=pd.read_csv(a/'evidence/cesnet_decisions.csv')
assert d.record.is_unique and len(d)==7000
d['day']=d.record.str[:8]
assert d.groupby('day').size().tolist()==[1000]*7
print('CESNET daily alert counts')
print(d.groupby('day')[['RF4','RFraw','LR4','LRraw']].sum().to_string())
for x,y in [('RF4','RFraw'),('RF4','LR4'),('LR4','LRraw')]:
 print(x,y,'rows first model, columns second model')
 print(pd.crosstab(d[x],d[y]).to_string())
w=pd.read_csv(a/'windows.csv')
w=w[w.source=='lab'].merge(pd.read_csv(a/'evidence/lab_groups.csv'),on='id',validate='many_to_one')
assert len(w)==800 and not w.duplicated(['id','window']).any()
for model in ['RF4','LR4','RFraw','LRraw']:
 p=w.pivot(index=['family','label','id'],columns='window',values=model)
 p['any_check']=p.max(axis=1)
 print(model,'sessions with alerts, by assigned role')
 print(p.groupby(level=[0,1])[['full','any_check']].sum().to_string())
 if model=='RF4':
  assert p.groupby(level=1)[['full','any_check']].sum().values.tolist()==[[1,3],[2,2]]
print('PASS: paired summaries')
