# Logistic regression replication of the packet count versus duration experiment

Standalone supplement to Thesis Tasnim, stage 11. 21 December 2026. Extract separately. The parent archive named Thesis_Tasnim_Reproducibility.zip has SHA-256 5efa0b901e83e78950e58c9c4811fb8c13265b6a466de84663ce61a38a90988c. This supplement preserves the earlier findings and does not modify them. No new traffic capture. See plan.txt for what was known before the new fits. The hash is local, not a public timestamp.

## Reproduction
On Linux x86-64 with CPython 3.12, bash, curl, cmp, sha256sum, and 10 GB free on the temporary volume, run from the extracted root. Review data terms before fetching third-party data. The seven trimmed CESNET-QUIC22 files and UNSW partitions are downloaded and hash-checked. Source rights and attribution are described in article/counters/PROVENANCE.md and the USTC notice. The original USTC counters and reconstruction code come from the baseline release https://doi.org/10.6084/m9.figshare.35375074. No third-party raw downloads are redistributed. The subset of article/ is for counter reconstruction only. The historical baseline guide refers to files in the parent distribution.

    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    bash replay.sh

Exact comparisons may depend on numerical libraries and CPU. Do not use optimized Python. Inspect any mismatch. The script retains its temporary workspace for inspection. Do not upload downloaded files. Offline arithmetic: run python audit.py from this directory. It consumes only the stored count tables.

## Evidence map
* archive/ holds unchanged results.csv (primary analysis), mechanism.csv and contrasts.csv (RF isolation) from thesis/11_update/bridge. RF is recomputed from aggregate counts, not refit. reference_results/ contains new LR outputs and matched comparisons.
* Day 0/1/2 refers to Oct 31, Nov 1/2, 2022. Day 3 (Nov 3) enters exclusion sets only. Test 4/5/6 corresponds to Nov 4/5/6. Exact shared count-duration vectors are excluded as in the RF analysis. Day files are pinned by day.sha256.
* Each addition day provides 371 matched pairs by service category and floor(log2 duration in seconds). A and D use full records with fewer than 12 and at least 12 packets respectively. B uses D counts with A duration. C uses A counts with D duration. Each fit adds 371 provisionally negative observations. B and C are synthetic diagnostics. P uses only forward and reverse packet counts and duration.
* USTC S01 and the UNSW UDP source use the same partitions as the parent archive. The upstream UNSW mirror names are reversed. testing.csv supplies training. Source-fitted scaling and class weights remain fixed. The default deterministic lbfgs solver uses a single seed and max_iter 5000. Decision 1 requires probability strictly greater than 0.5.
* cells.csv gives baseline versus updated disagreement q in percent. checks.csv compares archived LR short and long rows by N, positives before and after, losses of alerts and new alerts. fits.csv records standardized coefficients and solver iterations. Each *_blocks.csv contains nine date pairs per source. RF uses the mean of three seeds within each pair. Summary columns B_A and D_C represent signed packet contrasts in percentage points. C_A and D_B are signed duration contrasts. packet_abs and duration_abs average absolute contrasts, retaining paired dates. ranges.csv reports minima and maxima. direct.csv gives actual percentages of changed LR decisions between two updates, a separate metric.
* A change in decision is not a measure of error or security benefit. Shared dates, samples and models preclude treating all rows as independent observations. This analysis does not establish protocol causality, field C2 sensitivity or universal behavior.
