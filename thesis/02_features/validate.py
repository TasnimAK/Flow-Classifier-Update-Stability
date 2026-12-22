import pandas as pd
import numpy as np
def get(f):return pd.read_csv(f+'.csv',dtype={'inputs':str,'a':str,'b':str},float_precision='round_trip')
p=get('pairs');a=get('models');w=get('score_ranges');s=get('sensitivity');d=get('differences');v=get('change')
assert len(p)==14*120 and len(s)==98 and len(a)==224
def pair(x,y):return p[(p.a==x)&(p.b==y)]
z=pair('1','1234')
assert z.internal_diff.sum()==4 and z.lab_diff.eq(160).all() and z.internal_n.sum()==129405
assert pair('Dgate','1').internal_diff.sum()==0
assert d.id.nunique()==2 and len(d)==4
assert a.query("inputs=='1'").lab_alerts.eq(160).all() and a.query("inputs=='1234'").lab_alerts.eq(0).all()
for c in ['1','1234']:
 x=w[(w.training=='aug')&(w.weight_source=='aug')&(w.inputs==c)]
 assert x.max_negative_score.max()<.39 and x.min_positive_score.min()>.80
 assert x.min_lab_score.min()>.80 if c=='1' else x.max_lab_score.max()<.39
for b in ('base','aug'):
 x=v[(v.weight_source==b)&(v.inputs=='1234')]
 assert x.internal_diff.sum()==4 and x.lab_diff.eq(160).sum()==11
ell=s[~s.omit.isin(['all','none'])]
assert ell.lab_diff.eq(160).all()
assert (ell.groupby('split')[['held_local_n','held_local_alerts_1','held_local_alerts_1234']].sum().values==[371,371,130]).all()
q=p.groupby(['a','b']).agg(internal_total=('internal_n','sum'),internal_diff=('internal_diff','sum'),lab_diff_min=('lab_diff','min'),lab_diff_max=('lab_diff','max')).reset_index()
q['internal_fraction']=q.internal_diff/q.internal_total
q.to_csv('all_comparisons.csv',index=False)
print(q.query('lab_diff_min==160 and internal_diff<=4').shape)
print(q[(q.a!='Dgate')&(q.b!='Dgate')].query('lab_diff_min==160 and internal_diff<=4').shape)
print('Verified',len(p),'pair rows;',len(s),'training scenarios;',len(w),'weight contrast rows')
