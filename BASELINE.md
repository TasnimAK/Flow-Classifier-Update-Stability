# Non-Decrypting Flow-Level Classification and the Limits of C2 Detection in QUIC Traffic

Reproduction guide for the manuscript by Tasnim Alasali and Ömer Dakkak.

The article asks whether four transformations of passive counters improve classification of traffic sources and how fixed classifiers respond to external QUIC observations. Service annotations do not certify benign traffic. A case and simulated roles cannot establish field C2 sensitivity.

[Archived article package](https://doi.org/10.6084/m9.figshare.35375074) · [Download version 1.2.0](https://ndownloader.figshare.com/files/72723214)

Original ZIP SHA-256: `2d72dc4e2c4e99221c29e23c156eae22de2dce16b95e0e60f8d238dbde6c5f5b`.

The article/ directory preserves the original ZIP contents. This distribution adds readable checks, test summaries, and a script to run the pipeline. Its outer ZIP has a different checksum. Only load joblib files from a trusted source. Do not use Python optimization flags.

## Run the article checks

Start in the directory containing check.sh on Linux x86-64. Use CPython 3.10.19. Installation requires package access. Subsequent checks run offline without packet capture, root access or private data.

```bash
sha256sum -c MANIFEST.sha256
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r article/requirements.txt
bash check.sh
bash check.sh --refit
```

The second invocation includes the first. It creates an isolated temporary directory, prints its path and leaves the new fits there for inspection. The audit of the superseded training columns is a control. It never replaces the corrected models.

| Article result | Reproduction path |
|---|---|
| Equations and Tables 2–3 | article/reconstruct.py and article/counters reconstruct 31,955 source records and 371 training additions |
| Tables 4–5 | article/check_internal.py checks stored metrics. article/refit.py retrains 56 fits and checks 517,620 assignments |
| Table 6 | article/replay.py checks 18 windows for one Merlin endpoint pair and 800 laboratory windows per classifier. Corrected RF4 returns class 0, score 0.016667 at completion |
| Historical correction | checks/correction.py reconstructs the old column mapping. Expected 102 changed decisions across scenarios and zero in S01. Historical Merlin score 0.956667 |
| Table 7 and Section 5.3 | checks/paired.py cross-tabulates stored decisions. The two forests share 1,456 alerts. RF4 alone flags 332 and RFraw alone flags 1,924 |
| Table 8 and Section 5.5 | checks/lab.py rebuilds 800 windows from anonymized direction, size and relative-time triples. checks/paired.py counts unique sessions. At completion RF4 has TP 2, FP 1. Any checkpoint has TP 2, FP 3 |
| Table 9 | article/README.md gives separate host timing and RSS commands. Runtimes depend on the machine |

See expected/ for the observed refit differences and summary outputs. The strict test retains the original 1e-12 absolute score tolerance. A separate Python 3.12 run with different numerical libraries reproduced all class decisions but exceeded that tolerance (maximum difference about 4.04e-10). Use the pinned stack for score checks. Do not silently relax the threshold.

## External inputs

The archived decisions support verification without downloading CESNET. Fresh scoring requires the original Nov 7–13, 2022 files under the [CESNET-QUIC22 access terms](https://doi.org/10.5281/zenodo.7409924). Follow article/README.md. The archive does not include raw endpoint captures. Appendix A identifies the external case. The historical provenance scripts in article/source/REBUILD.md can require private archives. They are unnecessary for the main offline checks.

## Scope and reuse

Read article/counters/PROVENANCE.md and the included MPL 2.0 notice for USTC-derived data. The Figshare record identifies the deposited software license as MIT. Do not apply that license wholesale to data, study artifacts, or additions. Respect the original terms of all external datasets. No personal packet captures or credentials are required.

If this checkout includes thesis/, its separate studies use their own environments. They are outside the manuscript results and are never invoked by check.sh.
