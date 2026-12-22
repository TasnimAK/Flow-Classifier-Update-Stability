# Decision stability after flow classifier updates

## Controlled update selection, stage 12 extension

[Study design and replay](extensions/Selection_C4/README.md) · [Counts](extensions/Selection_C4/out/summary.csv) · [Single-choice decomposition](extensions/Selection_C4/out/single_split.csv)

After installing thesis/requirements.txt, run `bash reproduce.sh c4` offline or `bash reproduce.sh c4 --refit` for data download and training. The audit and extensions commands include offline C4. The 81 acceptances below concern pooled historical candidates. Within fixed bases the historical loss counts tie at 215 each. With six classifiers and two representations, losses were 411 vs 225 at 346 approvals and 459 vs 241 at 498. In single-choice CTU rounds where both could update, lost counts tied. Outcomes repeat records. See the study before interpreting totals.

Doctoral reproducibility archive · Thesis Tasnim · 22 December 2026

This repository evaluates how added training records affect decisions on external traffic, and how preserving earlier detections affects update selection. It contains 12 stages, three stage 11 extensions, one stage 12 extension, source counters, laboratory observations, frozen plans, scripts and reference outputs. Start with the thesis checks below.

[Experiment index](thesis/README.md) · [Data and reuse](DATA.md) · [Expected numbers](expected/thesis.txt) · [Original baseline](BASELINE.md) · [Arabic guide](START_AR.md)

## Updated stage 11 evidence

[Replication, size sensitivity and six classifiers](extensions/README.md) · [Six-model code](extensions/SixModels/experiment.py) · [Results](extensions/SixModels/outputs/primary_models.csv). After setup in section 2, run `bash reproduce.sh extensions`. The full audit includes all three. The quick claims below retain the original four analyses.

## 1. Check the four findings without installing packages

On Linux with Bash, GNU coreutils and Python 3.12, run from the repository root.

```bash
bash reproduce.sh claims
```

The launcher checks SHA-256 digests. The standard-library checker independently recalculates the results below from stored counts. It never reads model binaries, downloads data, or trains models. On Windows use WSL, or run `python verify_claims.py` for arithmetic alone.

| Claim | Evidence and computation | Reference result |
|---|---|---|
| C1. Estimating later decision change | [Counts](thesis/11_update/bridge/results.csv) and [analysis](thesis/11_update/bridge/analysis.py). Average absolute errors over three later days and 72 noncontrol configurations per representation | Counts and duration. Source 28.887336 pp, target net 1.115572 pp, target paired 1.116260 pp |
| C2. Counts versus duration | [Factorial cells](thesis/11_update/bridge/mechanism.csv) and [contrasts](thesis/11_update/bridge/check.py). Three seeds, three addition days and three test days per source | Joint count replacement at fixed duration 67.90 to 71.90 pp across four means. Duration replacement −0.04 to 1.41 pp |
| C3. Retention despite net gain | [Positive records by stratum](thesis/11_update/bridge/retention.csv). USTC, P, LR, day 2, long, 371 | CTU-13 gained 3,832 detections and lost 442. Net +3,390. Losses occurred in 16 of 22 net improvements |
| C4. Selection at equal volume | [Policy](thesis/12_policy/test.py), [matched ranking](thesis/12_policy/equal.py) and [fold results](thesis/12_policy/per_capture.csv). An independent implementation in verify_claims.py uses rational tie weights | At 81 acceptances per rule, retention vs ranking yielded 8 vs 21 opportunities with losses and 5 vs 49 with gains |

The CESNET service sample supports decision comparisons. Only the separately labeled datasets support loss accounting. None of these comparisons measures field QUIC C2 sensitivity. C2 and the matched policy analysis are retrospective. Repeated configurations and folds share observations.

## 2. Audit all 12 stages offline after setup

Use a clean Linux environment with Bash, unzip, cmp and sha256sum. Do not enable Python optimization.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r thesis/requirements.txt
bash reproduce.sh audit
```

Expected stage check: `PASS: thesis offline checks`. The audit checks inputs for 01, 02 and 09, reconstructs counters, verifies stored observations and summaries for 03–08 and 10, rebuilds update tables from counts in 11, and recomputes both policy comparisons in 12. It compares the policy input to the rebuilt stage 11 output. Temporary audit copies are removed on exit. The stage 11 check prints `PASS: stage 11 extensions` followed by the three result counts. GitHub Actions runs this route on push and pull requests when enabled.

## 3. Replay individual stages

Use the same activated environment. Choose one command per stage. Run in a fresh checkout. The launcher isolates writes and prints the retained workspace. Delete that workspace after inspection. Stage 01 installs two numerical stacks. Stages 07, 08, 09 and 11 download external data only with the explicit flag. See [requirements and sources](DATA.md). Stage 11 includes large downloads and model fits.

```bash
bash reproduce.sh 01
bash reproduce.sh 02
bash reproduce.sh 03
bash reproduce.sh 04
bash reproduce.sh 05
bash reproduce.sh 06
bash reproduce.sh 07 --download
bash reproduce.sh 08 --download
bash reproduce.sh 09 --download
bash reproduce.sh 10
bash reproduce.sh 11 --download
bash reproduce.sh 12
```

Stage 12 uses the frozen stage 11 table. Stage 11 verifies regenerated tables against the archived digests. An exact comparison can fail on a different numerical stack. Preserve the mismatch for review. The separate historical baseline uses Python 3.10.19 and [its own guide](BASELINE.md). Study-specific READMEs describe their original archive layouts. Prefer the root launcher for this combined edition.

## Traceability

[Package changes](provenance/README.md) · [Integrity manifest](MANIFEST.sha256). Each manifest covers its listed files only. Checksums detect changes, not authorship. Archive a copy of the exact commit used for a publication. Do not attribute the doctoral extensions to the earlier baseline DOI.
