# Sensitivity of classifier updates to addition size

Thesis Tasnim, 21 December 2026. Standalone post hoc extension of stage 11 and QUIC_LR_Reproduction.zip. No change to the parent archive. The 371 outcomes were already known. The locally hashed plan is not a public preregistration.

## Verification

Run from this folder on Linux with Python 3.12, bash, coreutils and cmp. No network or model training is needed to check the stored effects.

    bash size_replay.sh

To fetch the exact source files and refit, use curl and a temporary volume with at least 10 GB available. Review dataset access conditions before downloading. Limit parallelism using WORKERS if necessary.

    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    WORKERS=4 bash size_replay.sh --refit

The replay retains an isolated temporary workspace and compares every CSV to the frozen output. Do not commit downloads. Different binaries, hardware, or numerical libraries can cause mismatches. Preserve discrepancies and diagnose them. Do not disable assertions.

## Evidence map

* selection/manifest.tsv lists seven SHA-256 pinned trimmed CESNET-QUIC22 service files. independent/fetch.sh and unsw.sha256 identify the UNSW-NB15 mirror. Its testing.csv is the 175,341-row training split before UDP filtering. USTC S01 is reconstructed from article/counters. The historical local 371 records are not used in any fit. Baseline provenance and reuse conditions remain in article/counters/PROVENANCE.md. Historical baseline DOI 10.6084/m9.figshare.35375074 covers earlier code only. Raw external datasets are excluded.
* bridge/expanded.py preserves the original sampling order through 371 and extends it to 500. Each day matches by service category and floor(log2 duration) using fewer than 12 versus at least 12 total packets. The four prefixes 300, 371, 400, 500 are nested. Within a size, each update adds one provisional negative per pair, never both records. A uses low counts and their duration. D uses high counts and their duration. B uses high counts and A duration, C uses low counts and D duration. B and C are synthetic sensitivity checks. The cutoff and sizes are design choices, not estimated optima.
* Additions are separate for Oct 31, Nov 1, Nov 2 (day 0,1,2). Day 3 only excludes overlaps. Days 4,5,6 (Nov 4–6, 2022) are later evaluation dates. Test code 0 denotes internal held-out data. sensitivity.py uses counts and duration only. Each source has one common external mask across all sizes, seeds, cells and models. The mask excludes exact input matches to source training, all three days of additions through 500 including hybrids, and earlier evaluation days. It does not establish host separation.
* verified/test_masks.csv reports original and common sizes. verified/reference_match.csv compares original N and disagreement counts at 371 under the prior mask to archive/mechanism.csv (RF) and reference_results/cells.csv (LR). These are inherited archived inputs. No refitting on outcomes. Threshold is strictly greater than 0.5, fixed source weights, source-only LR scaling. RF uses 300 trees and seeds 42,91,183. LR uses deterministic lbfgs and seed 42. The original 100-tree exploration and this 300-tree isolation study are distinct.
* verified/cells.csv counts alert transitions per condition. The response q is changed decisions versus the original model as percent of the same records. Average RF over seeds within a date pair first. verified/effects.csv records the four q values, two signed packet and two signed duration contrasts. packets = (abs(B-A)+abs(D-C))/2, duration = (abs(C-A)+abs(D-B))/2, gap = D-A. verified/summary.csv averages over nine date pairs, giving each the same weight. dominant counts pairs where packets exceeded duration. min_packet and max_duration refer to paired magnitudes. internal_A and internal_D summarize source holdout movement. A and D are external movement. Effects are in percentage points. verified/direct.csv counts direct disagreement between updated models. pair_count and pair_time in summary are the corresponding percentages.
* Repeated dates and nested prefixes are dependent. These are descriptive results. No field detection rate, universal ordering, equivalent performance, true service benignness or optimal size is inferred. Evidence from one nested ordering does not test arbitrary resampling or larger updates.
Run python secondary.py after installing the requirements for pre-averaging diagnostics. For unmodified A and D, all 192 within-source model/seed/day/size/arm combinations show a larger change externally on each test day than on the internal test. These are descriptive, overlapping comparisons.
