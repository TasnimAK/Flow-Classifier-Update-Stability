import pandas as pd
a=pd.read_csv('base_pairs.csv');b=pd.read_csv('local_pairs.csv')
assert a.id.equals(b.id) and b.role.equals(a.role) and len(b)==240 and a.alert.all()
assert b.groupby('role').alert.sum().tolist()==[58,58]
assert b.groupby('pair').alert.nunique().eq(2).sum()==4
d=pd.read_csv('decisions.csv.gz',low_memory=False).query("sample=='source' and model=='RF'").pivot(index='id',columns='tag',values='decision')
assert len(d)==29418
if __import__('pathlib').Path('training.csv').exists():
 x=pd.read_csv('training.csv').query("proto=='udp'").set_index('id')
 d.index=d.index.astype(int);x=x.join(d,validate='1:1');assert x.base.notna().all()
 print(x[x.base!=x.local].attack_cat.value_counts())
print('Matched paired outcomes')
