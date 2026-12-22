"""Independent arithmetic from archived counts. No network or third-party modules."""
import csv
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent / "thesis"
B = ROOT / "11_update/bridge"
P = ROOT / "12_policy"

def check(ok, label):
    if not ok:
        raise ValueError(label)

def rows(path):
    with path.open(encoding="utf8", newline="") as stream:
        yield from csv.DictReader(stream)

def values(row, names):
    return tuple(int(row[x]) for x in names.split())

def compare(label, observed, expected, digits=0):
    rounded = tuple(round(v, digits) for v in observed)
    check(rounded == expected, (label, rounded, expected))
    print("PASS", label, *rounded)

def key(row):
    return tuple(row[x] for x in "src rep model day arm n".split())

rates = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
positive = defaultdict(dict)
negative = defaultdict(dict)
for r in rows(B / "results.csv"):
    if r["arm"] == "control":
        continue
    k, t = key(r), r["target"]
    n, pre, post, down, up = values(r, "N pre post down up")
    check(post-pre == up-down and 0 <= down <= pre <= n and 0 <= up <= n-pre, (k,t))
    if t in ("source","3","4","5","6"):
        cell = rates[k][t]
        cell[0] += n
        cell[1] += up+down
        cell[2] += post-pre
    elif k[1]=="P" and t.startswith(("ctu","ton")):
        bucket = positive if r["y"]=="1" else negative
        check(t not in bucket[k], (k, t))
        bucket[k][t] = (n, pre, post, down, up)
errors = defaultdict(list)
example = defaultdict(list)
for k, g in rates.items():
    gross = {t:100*x[1]/x[0] for t,x in g.items()}
    estimators = (gross["source"], abs(100*g["3"][2]/g["3"][0]), gross["3"])
    actual = [gross[d] for d in "456"]
    errors[k[1]].append([mean(abs(x-y) for y in actual) for x in estimators])
    if k[:3]==("USTC","P","RF") and k[-1]=="371":
        check(gross["source"]==0, k)
        example[k[4]].extend(actual)
for rep, target in [("P",(28.887336,1.115572,1.116260)), ("F",(58.395288,0.582461,0.582461))]:
    check(len(errors[rep])==72,rep)
    compare("C1 "+rep+" MAE (source, net, paired)",map(mean,zip(*errors[rep])),target,6)
compare("C1 USTC RF short/long", [mean(example[x]) for x in ("short","long")],(14.97,87.18),2)

cells = defaultdict(dict)
for r in rows(B/"mechanism.csv"):
    ident = (r["src"],r["seed"],r["day"],r["test"])
    pos = values(r,"count duration")
    check(pos not in cells[ident],ident)
    cells[ident][pos] = 100*int(r["changed"])/int(r["N"])
for src, ref in [("USTC",(70.44,71.90,-0.04,1.41)),("UNSW",(67.90,68.78,-0.02,0.86))]:
    effects = [(q[1,0]-q[0,0],q[1,1]-q[0,1],q[0,1]-q[0,0],q[1,1]-q[1,0])
               for i,q in cells.items() if i[0]==src]
    check(len(effects)==27,src)
    compare("C2 "+src+" counts then durations",map(mean,zip(*effects)),ref,2)

check(len(positive)==72,"configuration count")
for site, ref in [("ctu",(22,16)),("ton",(3,3))]:
    improved = []
    for k, records in positive.items():
        group = [v for t,v in records.items() if t.startswith(site)]
        check(len(group)==(13 if site=="ctu" else 1),k)
        if sum(u-d for n,a,b,d,u in group)>0:
            improved.append(sum(x[3] for x in group)>0)
    compare("C3 "+site+" improved / also lost",(len(improved),sum(improved)),ref)
k = ("USTC","P","LR","2","long","371")
group = [v for t,v in positive[k].items() if t.startswith("ctu")]
compare("C3 CTU N pre post lost gained",map(sum,zip(*group)),(148437,3717,7107,442,3832))
compare("C3 loss bounds",(sum(max(a-b,0) for n,a,b,d,u in group),
                          sum(min(a,n-b) for n,a,b,d,u in group)),(161,3369))
compare("C3 CTU false positives",[sum(v[i] for t,v in negative[k].items() if t.startswith("ctu"))
                                  for i in (1,2)],(1714,2604))

# Derive selection independently from counts. No held-out result enters ranking.
saved = {(r["test"],r["rule"]):r for r in rows(P/"per_capture.csv")}
check(len(saved)==26,"fold rows")
totals = defaultdict(list)
for hold in sorted(t for t in positive[k] if t.startswith("ctu")):
    net, retained = {}, {}
    for j, records in positive.items():
        val = [v for t,v in records.items() if t.startswith("ctu") and t!=hold]
        net[j] = sum(v[2]-v[1] for v in val)
        retained[j] = int(net[j]>0 and all(v[3]==0 for v in val))
    quota = sum(retained.values())
    cut = sorted(net.values(), reverse=True)[quota-1]
    check(quota>0 and cut>0,hold)
    tie = Fraction(quota-sum(x>cut for x in net.values()),sum(x==cut for x in net.values()))
    ranked = {j:tie if v==cut else int(v>cut) for j,v in net.items()}
    for rule, weights in (("track",retained),("top",ranked)):
        result = [Fraction(0)]*6
        for j,w in weights.items():
            loss,gain = positive[j][hold][3:]
            neg = negative[j].get(hold,(0,0,0,0,0))
            result = [a+w*b for a,b in zip(result,(1,loss>0,gain>0,loss,gain,neg[2]-neg[1]))]
        old = saved[hold,rule]
        for x,name in zip(result,"accepted withloss withgain lost gain netFP".split()):
            check(abs(float(x)-float(old[name]))<1e-7,(hold,rule,name,x))
        totals[rule].append(result)
for rule,ref in [("top",(81,21,49,1485,23390,8133)),("track",(81,8,5,215,554,12))]:
    observed = tuple(map(sum,zip(*totals[rule])))
    check(observed==ref,(rule,observed))
    print("PASS C4",rule,"accepted withloss withgain lost gain netFP",*observed)
compare("C4 folds with fewer losses",[sum(a[1]<b[1] for a,b in zip(totals["track"],totals["top"]))],(4,))
with open('extensions/Selection_C4/out/folds.csv') as h:
    folds=list(csv.DictReader(h))
for size,ref in [('18',(346,411,225,40,25)),('36',(498,459,241,40,28))]:
    part=[r for r in folds if r['site']=='ctu' and r['pool']==size]
    def total(rule,field,both=False):
        return sum(float(r[field]) for r in part if r['rule']==rule and (not both or int(r['safe'])>0))
    got=(total('B','accepted'),total('Top','lost'),total('B','lost'),total('Safe','accepted'),total('Best','withLoss')-total('Safe','withLoss'))
    check(all(abs(a-b)<1e-6 for a,b in zip(got,ref)),got)
    check(sum(r['rule']=='B' and float(r['changed'])>1e-9 for r in part)=={'18':25,'36':38}[size],'changed lists')
    check(abs(total('Best','lost',True)-total('Safe','lost',True))<1e-6,'shared rounds')
    print('PASS C4 fixed bases, pool',size,got)
