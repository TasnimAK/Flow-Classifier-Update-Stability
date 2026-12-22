# Thesis analyses beyond the journal manuscript

See [stage 11 extensions](../extensions/README.md) for the subsequent LR, update-size and six-classifier experiments. The root audit checks these after the original twelve stages.

These studies document the doctoral work on model updates. They do not extend the denominator of the manuscript. Use this directory for the thesis only. For baseline results see ../BASELINE.md.

## Offline audit

Use a separate environment on Linux with Python 3.12, bash, unzip and sha256sum. Run from thesis/.

```bash
python3.12 -m venv .venv-thesis
source .venv-thesis/bin/activate
python -m pip install -r requirements.txt
bash audit.sh
```

The audit writes to a temporary copy. It checks the input archives for stages 01, 02 and 09, rebuilds the counters, and audits the other stages from stored observations or decision tables. It does not claim to regenerate external traffic or refit every study. The early validation attempt was inconclusive. Its separate technical repeat must not be pooled with it.

## Refit or reanalyze individual studies

Use a fresh copy of the selected directory. Read that directory's README and run the indicated command inside it. Locked plans and checksums belong to the individual studies. External downloads are optional for the offline audit. Check licensing, network availability and disk requirements first.

| Folder | Command and purpose |
|---|---|
| 01_controls | bash run.sh. Internal feature controls and lab refits. Installs its own two analysis stacks. The source results ZIP is reduced here to the five numerical and design inputs used by run.sh. Its input digest was updated accordingly. No raw lab captures are included |
| 02_features | bash reproduce.sh. Paired feature comparisons |
| 03_validation | python verify.py. Fixed logistic models and technical repeat. See README.md for the historical rebuild |
| 04_addition | bash replay.sh. Training composition and fitted coefficients |
| 05_representations | bash replay.sh. Alternative representations |
| 06_algorithms | bash replay.sh. Six classifiers, including sensitivity analyses |
| 07_independent | bash replay.sh. Downloads UNSW-NB15 partitions and repeats the independent source comparison |
| 08_tradeoff | python trade_check.py. For refitting use bash fetch.sh, python trade.py, then python trade_check.py |
| 09_sources | bash replay.sh. External data inventory and descriptive comparisons. Downloads large source files |
| 10_scores | python verify.py. Paired scores, threshold sensitivity and corrected vs newly introduced errors |
| 11_update | bash replay.sh. External additions and matched counter interventions. See README.txt for storage and access. For stored results use python analysis.py and python check.py inside bridge/ |
| 12_policy | python test.py then python equal.py. Leave-one-capture-out update selection and matched approval counts |

Weeks must remain distinct. Stage 11 uses Oct 31–Nov 6, 2022 from a derived service dataset, whereas the article scores Nov 7–13. CTU and ToN labels are not QUIC C2 ground truth. The same captures and records recur across configurations. Approval comparisons are retrospective. Repeated identical archives are retained to preserve relative paths and study hashes.

Do not publish new capture files or downloaded third-party files. Review each study's redistribution terms before making a public repository. Stage 10 includes derived UNSW IDs with binary labels. The code and datasets retain their respective ownership and licensing conditions.
