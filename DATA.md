# Inputs, scope and access

| Source | Location or recovery path | Use |
|---|---|---|
| USTC-TFC2016 and local service observations | [Counters and provenance](article/counters/PROVENANCE.md), [reconstruction](article/source/REBUILD.md) | 31,955 USTC records and 371 local additions. The 371 matched additions in stage 11 come from a different source |
| Laboratory records | [Original design and numeric archive](thesis/01_controls/), [laboratory code](article/source/lab/), [technical repeat](thesis/03_validation/) | Original 160 sessions, initial 240-case attempt and separate 240-case technical repeat. Keep ordinary cohorts C, T and U distinct |
| UNSW-NB15 | [Pinned URLs](thesis/11_update/independent/fetch.sh), [hashes](thesis/11_update/independent/unsw.sha256) | Mirror filenames reversed. Training uses testing.csv with 175,341 rows before UDP filtering |
| CESNET-QUIC22 derived service records | [Stage 11 file URLs and SHA-256](thesis/11_update/selection/manifest.tsv), [parent dataset](https://doi.org/10.5281/zenodo.7409924) | Trimmed mirror. Oct 31 to Nov 2, 2022 for additions, Nov 3 validation, Nov 4–6 evaluation. Negative training labels are provisional. The separate baseline uses Nov 7–13 |
| CTU-13 and ToN-IoT | Same stage 11 manifest. [Filters](thesis/11_update/selection/prep.py) | CTU UDP Normal/Botnet, capture 52 is ctu. ToN UDP subset. The equal-count comparison covers CTU only |
| CICIDS2017 and descriptive controls | [Stage 09 manifest](thesis/09_sources/manifest.tsv) | Includes five additional weekday files and the UNSW training file for the descriptive analysis |

Use Linux x86-64. Provide curl, unzip, cmp, sha256sum and enough writable temporary storage. Reserve at least 17 GB for each large replay of 09 or 11, plus space for other retained runs. The numerical analyses start from archived observations. Raw private captures and the original external traffic files are excluded. Host timing, fresh session generation and numerical refits may vary. Check each dataset's access conditions. URLs and third-party availability can change. A digest mismatch must stop a replay.

## Reuse

The [earlier software deposit](https://doi.org/10.6084/m9.figshare.35375074) has its own scope. Preserve [USTC notices](article/counters/ustc/MPL-2.0.txt). No blanket license is granted here for new code or third-party data. The derived tables include pseudonymous row identifiers, service counts and dataset labels. Confirm redistribution permissions before making this repository public. Never add downloaded raw traffic, local captures, credentials or private keys. Only use serialized baseline models from a trusted copy.

## Controlled stage 12 replay
See extensions/Selection_C4/README.md and manifest.tsv in that directory. CTU capture 52 uses ctu.csv. The extension derives P and F from UDP records using reported directional bytes. Third-party datasets are retrieved only for full training, subject to the original terms. The archive stores transition counts, weights and replication code. No packet captures are added.
