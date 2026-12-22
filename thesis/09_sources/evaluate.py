import pandas as pd,numpy as np,json,glob
from scipy.stats import mannwhitneyu
def readown(path):
 d=pd.read_csv(path);x=d[['packets_fwd','packets_rev','duration_seconds']].copy();x.columns=['f','r','t'];x['y']=d.y if 'y' in d else -1;return x
U=pd.DataFrame([(sum(s>0 for _,s,_ in z),sum(s<0 for _,s,_ in z),(z[-1][0]-z[0][0])/1e9,-1) for z in (json.loads(l)['events'] for l in open('../independent/events.jsonl'))],columns=['f','r','t','y'])
X={'S01':readown('../basis/S01/train.csv'),'USTC9':readown('../basis/basis.csv'),'local':readown('../independent/local_371_corrected.csv'),'U':U}
a=pd.read_csv('../independent/testing.csv').query("proto=='udp'")[['spkts','dpkts','dur','label']];a.columns=U.columns;X['UNSW']=a
for name,files in [('CTU',sorted(glob.glob('clean/ctu*.gz'))),('CIC17',['clean/'+s+'.csv.gz' for s in ['mon','tuesday','wednesday','thursday','fri']]),('TON',['clean/ton.csv.gz']),('CES',sorted(glob.glob('clean/ces*.gz')))]:
 x=[]
 for f in files:
  d=pd.read_csv(f);x.append(d)
  if name=='CTU':X[f[6:-7]]=d
 X[name]=pd.concat(x,ignore_index=True)
assert len(X['CES'])==350000
def bins(x,offset):
 return np.floor(np.log2(x.f+x.r)+offset)*10000+np.floor(np.log2(x.t.clip(lower=1e-6))+offset)*10+((x.f>0)&(x.r>0))
def match(a,b,offset=0):
 p=bins(a,offset).value_counts(normalize=True);q=bins(b,offset).value_counts(normalize=True)
 return round(100*pd.concat([p,q],axis=1).fillna(0).min(axis=1).sum(),3)
stats=[];pairs=[]
for k,d in X.items():
 good=d[(d.f>=0)&(d.r>=0)&(d.t>=0)&(d.f+d.r>0)].dropna().copy()
 for y,x in good.groupby('y'):
  n=x.f+x.r;bi=(x.f>0)&(x.r>0);t=x.t*1e6;ref=X['S01'].query('y==@y') if y!=-1 else X['S01'].query('y==0')
  stats.append([k,y,sum(d.y==y),len(x),sum(x.f==0),n.median(),round(100*bi.mean(),3),round(t.median(),3),sum(n>=12),round(100*(n>=12).mean(),3),match(x,ref),match(x,ref,.5),match(x,U),match(x,U,.5),match(x,X['CES']),match(x,X['CES'],.5),sum(bi),sum(bi&(t>461.00000326987356))])
 for subset,z in [('one_each',good[(good.f==1)&(good.r==1)]),('both',good[(good.f>0)&(good.r>0)])]:
  a=z[z.y==0].t*1e6;b=z[z.y==1].t*1e6
  if len(a) and len(b):
   pairs.append([k,subset,len(a),len(b),a.median(),b.median(),a.max(),b.min(),mannwhitneyu(b,a,method='asymptotic').statistic/(len(a)*len(b)),(a>461.00000326987356).mean(),(b>461.00000326987356).mean()])
h=pd.DataFrame(stats,columns='name y raw valid zero_f medianN bidirPct medianUS n12 pct12 S01overlap shiftedS01 Uoverlap shiftedU CESoverlap shiftedCES nBi over461Bi'.split());h.to_csv('compare.csv',index=False)
r=pd.DataFrame(pairs,columns='name subset normal pos normalMedUs posMedUs normalMaxUs posMinUs AUC normalAbove posAbove'.split());r.to_csv('duration.csv',index=False)
print(h[~h.name.str.startswith('ctu')].to_string(index=False));print(r.query("subset=='one_each'").to_string(index=False))
