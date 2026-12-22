"""Rebuild the numerical laboratory windows from direction, size and elapsed time."""
from pathlib import Path
import gzip,json
import numpy as np
import pandas as pd
root=Path(__file__).resolve().parents[1]
with gzip.open(root/'checks/lab_events.json.gz','rt') as f:
 events=json.load(f)
w=pd.read_csv(root/'article/windows.csv').query("source=='lab'")
assert len(w)==800 and len(events)==160
for row in w.itertuples():
 e=events[row.id]
 assert all(t[2]<=u[2] for t,u in zip(e,e[1:]))
 cut=float('inf') if row.window=='full' else float(row.window)
 a=[v for d,v,t in e if d==e[0][0] and t<=cut]
 b=[v for d,v,t in e if d!=e[0][0] and t<=cut]
 dt=round(e[len(a)+len(b)-1][2]-e[0][2],6)
 assert (len(a),len(b),sum(a),sum(b),dt,int(bool(b)))==(row.packets_fwd,row.packets_rev,row.bytes_fwd,row.bytes_rev,row.duration_seconds,row.bidirectional)
print('PASS: 800 windows reconstructed from 160 controlled sessions')
