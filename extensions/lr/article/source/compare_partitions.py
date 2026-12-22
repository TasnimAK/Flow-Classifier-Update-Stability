import pandas as pd, numpy as np, glob, sys
from lab.frozen_features import FEATURES, COUNTERS
from pathlib import Path

base = Path(sys.argv[1])
l = pd.read_csv("local_371_corrected.csv")
v = pd.read_csv(base / "local_371_corrected.csv")
cols = ["app_name", *COUNTERS, "duration_seconds", "bidirectional", *FEATURES]
pd.testing.assert_frame_equal(l[cols], v[cols], check_exact=True)
print("Local rows match")
a = pd.read_csv(glob.glob("restricted*")[0])
c = pd.read_csv(base / "basis.csv")
cols = [
    "combined_flow_id",
    "member_name",
    "split",
    *COUNTERS,
    "duration_seconds",
    "bidirectional",
]
pd.testing.assert_frame_equal(a[cols], c[cols], check_exact=True)
print("Base matches")
res = []
for n in range(1, 15):
    for role in ("train", "test"):
        sid = f"S{n:02d}"
        a = pd.read_csv(sid + role + ".csv")
        b = pd.read_csv(base / sid / (role + ".csv"))
        cols = ["combined_flow_id", "member_name", "split", "set_role", "y"]
        pd.testing.assert_frame_equal(a[cols], b[cols], check_exact=True)
        err = abs(a[list(FEATURES)] - b[list(FEATURES)])
        res.append(
            dict(
                scenario=sid,
                role=role,
                count=len(a),
                order_and_labels="match",
                max_difference=err.max().max(),
                different_cells=(err > 0).sum().sum(),
            )
        )
assert all(r["different_cells"] == 0 for r in res)
print("All 28 partitions verified")
pd.DataFrame(res).to_csv("split_audit.csv", index=False)
