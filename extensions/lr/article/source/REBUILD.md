# Rebuilding the source basis and matched models

Run from the directory containing reconstruct.py. Install requirements.txt in Python 3.10.19. Choose fresh output directories. The primary workflow needs two input directories, ustc/ and local/. No historical model, feature matrix or partition is used to fit the classifiers.

## 1. Included observations

The release includes the directory counters/ with one CSV per named group. Each CSV requires the header below. Preserve row order and write durations in seconds to six decimal places.

    packets_fwd,packets_rev,bytes_fwd,bytes_rev,duration_seconds,bidirectional

- ustc/ contains Cridex.csv, FTP.csv, Geodo.csv, MySQL.csv, Htbot.csv, Miuref.csv, Tinba.csv, Zeus.csv and Neris.csv.
- local/ contains facebook-graph.csv, google-play.csv, google-services.csv, instagram.csv and youtube.csv. The original application-specific flow exports ending in __flows.csv are also accepted. Use the five collection segments in their original order. A shared capture session does not imply that its full traffic belongs in both application groups.

Authorized capture holders can start with the same names and a .pcap or .pcapng extension under captures/ustc/ or captures/local/. Supply uncompressed capture files. For the original Scapy extraction use the first command below. To read Ethernet captures without interface access use the second command instead.

    python reconstruct.py captures extracted_counters --pcaps both
    python reconstruct.py captures extracted_counters --pcaps both --offline

Use --pcaps ustc or --pcaps local for one input source and supply the other CSV directory separately. The original Scapy utility writes endpoint fields and path metadata to the local working directory. Keep these intermediate files private. The independent offline reader writes counters only. Both group UDP/IPv4 traffic by unordered endpoint pairs, preserve the first direction, use payload bytes and span the observed time range. Unusual link layers or encapsulation can affect parsing. The counter hashes detect differences before training.

## 2. Build the basis and partitions

    python reconstruct.py counters rebuilt

The code checks ordered group hashes, field types, group sizes and bidirectionality. The outputs are basis.csv, local_371_corrected.csv, splits.csv, input_hashes.json and S01 through S14 with train.csv and test.csv. Only the study columns are reproduced. The output omits address fields, paths and unused historical predictors.

The reconstructed USTC path reproduces the intermediate decimal precision of the archived predictors. The packet and byte ratios in the third feature use twelve decimal places before division. The fourth feature multiplies reverse bytes per smoothed reverse count by the complement of the smoothed forward share, both intermediates stored to twelve places. Without intermediate rounding this is reverse bytes divided by the total packet count plus one. Every value is checked against the direct expression. Local features use the direct equations and a second 50-digit decimal check. No outcome-dependent adjustments are applied.

Each pair of scenarios holds out one malware family. Odd scenarios test FTP and even scenarios test MySQL. The other members train the model. The 371 local records enter the training matrix only at fitting. Their order and values are fixed.

## 3. Train and verify

    python refit.py rebuilt new_fits

The script trains all four classifiers per scenario and writes the four fitted S01 models, predictions, metrics and refit_audit.csv. It compares predictions against the reference only after fitting. It exits with an error if decisions differ or the maximum absolute score difference exceeds 1e-12. Use the pinned numerical environment. Low-order floating-point differences can vary across platforms.

## Validation scope

The stage from archived directional counters to all 56 fits was rerun. The basis matched the ordered identifiers, source groups and six measurements for 31,955 records. All 371 corrected local rows matched. The 28 internal partitions matched the labels, ordered identifiers and four selected features. See evidence/split_audit.csv and evidence/refit_audit.csv. The reconstructed scripts implement the recorded transformations and are distinct from the historical source copies.

The offline capture reader reproduced the documented Merlin aggregate from its PCAPNG and passed a synthetic orientation, ordering and payload test. The original nine USTC captures and private local captures were unavailable for a complete packet-level rerun. Input hashes provide an explicit check for authorized capture holders. No claim of packet-level equivalence for those unavailable files is made.

The historical local audit is available as python -m source.historical.reconstruct_local_features --archive-root PATH --output-dir NEW_DIRECTORY with the original inputs/input_manifest.json tree. It is optional.

## Historical archive workflow

The code in this folder is separate from offline verification. Use a new working directory. Do not write over the archived results. Set ROOT to the extracted package and INPUT to a separate directory with the authorized inputs listed below. Use the environment in the top-level README.

- Tasnim_QUIC_Reproduction_v1.zip supplies feature order, reference hashes, local columns, corrected counters, S01 rows, historical decisions and Merlin reference values.
- Thesis_Tasnim_Methodology_Closure_20261023.zip supplies local_371_corrected.csv.
- Tasnim_Remaining_Evidence.tar.gz supplies the 28 source split files and the combined directional counter basis. The scripts check the historical split hashes.
- tasnim_controlled_quic_results_20261023_RESULT.zip supplies dataset.csv and per-session observations in packet_observations/.
- t.zip supplies the documented Merlin PCAPNG. The source and case definition appear in Appendix A of the manuscript.

Use a writable input staging directory for the separate correction check. All output directories below must initially be absent.

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    python "$ROOT/source/step01.py" "$INPUT" "$INPUT/Major_Revision_Step01_Model_Verification"
    python "$ROOT/source/check01.py" "$INPUT" "$INPUT/Major_Revision_Step01_Model_Verification"
    python "$ROOT/source/ablation.py" "$INPUT" ablation
    python "$ROOT/source/matched.py" "$INPUT" results
    python "$ROOT/source/windows.py" "$INPUT"

step01.py fits corrected forests and compares them with historical records. check01.py isolates the local input change in S01. ablation.py contrasts training without and with corrected local data. matched.py performs the four matched fits in each scenario. windows.py reconstructs external observations. The source code uses archive filenames and relative members rather than the authors' home directory. Historical results in evidence/ establish provenance only.

The nine retained USTC groups contain UDP records. The original extraction script uses Scapy. The lab/ directory contains the original synthetic loopback experiment source and frozen equations for provenance. Its original experiment-specific fits are not the manuscript's S01 models. The manuscript uses the laboratory test observations only. The separate generation environment used Linux, Python 3.13.9, aioquic 1.7.0, NumPy 2.5.4, scikit-learn 1.9.1, joblib 1.6.0, tcpdump, tshark and OpenSSL. It requires authorized loopback capture access. No capture is started by the replay or refit commands. Fresh sessions will not reproduce archived packet timing exactly.

To repeat the archival comparison, work in a staging directory containing the archived restricted_combined_flow_basis_v2_2026-04-13_leakage_pruned.csv, local_371_corrected.csv and the 28 original feature tables named S01train.csv, S01test.csv through S14train.csv, with no other restricted* file. Run python "$ROOT/source/compare_partitions.py" /absolute/path/to/rebuilt to write split_audit.csv.
