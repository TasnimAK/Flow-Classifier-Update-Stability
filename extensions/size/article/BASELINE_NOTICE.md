# Non-Decrypting Flow-Level Classification and the Limits of C2 Detection in QUIC Traffic

Revision code and computational replay, version 1.2.0

This package accompanies the revised manuscript by Tasnim Alasali and Ömer Dakkak. It uses corrected local training features. It is a research artifact for retrospective evaluation. The classifiers do not establish operational detection of C2 traffic.

## Quick start

Extract the ZIP and work in the directory containing this file. Use a clean Python 3.10.19 environment, tested on Linux x86-64. Install the pinned dependencies once. No packet capture, network access, administrative privileges, or raw datasets are required for the subsequent verification.

    python -m venv .venv
    . .venv/bin/activate
    python -m pip install -r requirements.txt
    python verify.py

Use only trusted joblib files. Loading a serialized Python model can execute code. Check the ZIP against the repository record before loading models. The bundled checksums detect accidental file changes and do not authenticate authorship. Do not use Python optimization flags.

The final line should read "PASS: frozen replay and stored-result checks". The commands in Appendix A also run separately.

    python replay.py
    python check_internal.py

## What the checks establish

* Results/paths are case sensitive. The four primary S01 models are in the lowercase directory results/. RF4 and LR4 use four calculated features. RFraw and LRraw receive six direct measurements. LR models include their fitted scalers. Each model uses its native class decision. The S01_A model in evidence/ is solely the training ablation without local rows. It is not the superseded manuscript fit.
* Tables 4 and 5. check_internal.py recomputes confusion counts, balanced accuracy, F1 and ROC-AUC from the supplied 14 row-level prediction files. Each of 56 fits is checked. There are 129,405 test assignments across scenarios per configuration. Repeated identifiers indicate reuse across scenarios. The y labels denote source categories.
* Table 6. replay.py recalculates features from six numerical fields, loads the four fitted S01 models and checks classes and scores for 818 observations per model. windows.csv includes 18 overlapping measurements of one Merlin pair and five measurements of 160 lab sessions. The full Merlin observation under the corrected RF4 has class 0 and score 0.016666666666666666. Its stored case label indicates provenance, not independent ground truth for every prefix.
* Table 7. verify.py sums stored CESNET decisions. Instructions below cover fresh scoring. Service labels do not establish security ground truth.
* Table 8. The lab uses experimental roles over loopback QUIC. The complete RF4 confusion counts are TN 79, FP 1, FN 78 and TP 2. Multiple checkpoints reuse sessions. No original laboratory classifier is substituted for the four S01 models.
* Table 9. evidence/cost.csv contains the original host timings. Columns in evidence/memory.txt are model, RSS before loading, RSS after loading and a batch prediction, and the difference in bytes. Timings vary. To repeat the host measurements in a working copy, run the following commands. The benchmark writes new_cost.csv.

    export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
    python replay.py --bench
    for name in RF4 LR4 RFraw LRraw; do python memory.py "$name"; done

## Separate CESNET scoring

Obtain CESNET-QUIC22 under its data access terms from https://doi.org/10.5281/zenodo.7409924 (Luxemburk et al., Data in Brief, 2023, https://doi.org/10.1016/j.dib.2023.108888). Use the seven original flows-YYYYMMDD.csv.gz files for November 7 to 13, 2022. Run in a fresh working directory with absolute paths. ROOT is the extracted package directory. Replace both example paths.

    ROOT=/absolute/path/to/package
    python "$ROOT/source/cesnet/CESNET_sample.py" /absolute/path/to/CESNET-QUIC22
    python "$ROOT/source/cesnet/prepare.py" CESNET_W45_sample.zip
    python "$ROOT/source/cesnet/score_sample.py" inputs.jsonl

Sampling uses 1,000 rows from the first 200,000 per day with the date seed. The scoring script checks all 7,000 records against the supplied decisions and verifies the USTC-only ablation. Full exports and prefixes refer to packet counts, not complete connections.

## Refit from the included measurements

Run these commands from the extracted directory. Use fresh output directories for each run.

    python reconstruct.py counters rebuilt
    python refit.py rebuilt new_fits

The package contains the six measurement fields for all 31,955 USTC rows and 371 local training observations. See counters/PROVENANCE.md for sources, transformations and the USTC license. The main workflow reconstructs the 14 train/test pairs and fits four models per scenario. It checks 517,620 decisions against archived outputs after fitting. The expected last line is "All 56 fits verified". The comparison file is new_fits/refit_audit.csv.

These steps require no additional input archives. Packet-level extraction from the original captures and fresh scoring of the separate CESNET corpus require the respective source data. Run python test_extraction.py for an offline packet-reader test. The optional historical workflows and capture instructions are in source/REBUILD.md.

## Numerical conventions

Forward means the direction of the first retained datagram. The six direct fields are forward and reverse packet counts, forward and reverse bytes, duration in seconds and a bidirectionality indicator. UDP measurements use payload bytes. See replay.py for the four ordered transformations. Day indices and record identifiers support alignment only. Each score is the model output for class 1. Results refer to the reported checkpoints and host.
