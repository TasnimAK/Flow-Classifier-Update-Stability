import pandas as pd
d=pd.read_csv('bounds.csv').query('rep=="P" and arm!="control" and y==1')
d=d[d.target.str.startswith('ctu')].copy()
d['net']=d.post-d.pre
k=['src','model','day','arm','n']
x=pd.read_csv('decisions.csv')
out=[]
for t in sorted(d.target.unique()):
 q=x[x.test==t];s=q[q.rule=='B'].approve.sum()
 a=q.query('rule=="A" and approve==1').merge(d[d.target!=t].groupby(k).net.sum().reset_index(),on=k)
 assert (a.net>0).all()
 cut=a.net.nlargest(s).min()
 w=(a.net>cut).astype(float);w[a.net==cut]=(s-w.sum())/sum(a.net==cut)
 assert abs(w.sum()-s)<1e-6
 for m,g,wt in [('top',a,w),('track',q[q.rule=='B'],q[q.rule=='B'].approve)]:
  out.append([t,m,s,wt.dot(g.lost>0),wt.dot(g.gain>0),wt.dot(g.lost),wt.dot(g.gain),wt.dot(g.netFP)])
z=pd.DataFrame(out,columns='test rule accepted withloss withgain lost gain netFP'.split())
print(z.groupby('rule').sum(numeric_only=True).T)
print(z.pivot(index='test',columns='rule',values='withloss'))
z.to_csv('per_capture.csv',index=False)
