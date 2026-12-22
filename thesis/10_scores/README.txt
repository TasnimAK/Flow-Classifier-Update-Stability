QUIC update audit, 20 December 2026
Run python verify.py from the unpacked folder with pandas and numpy.
This is a retrospective audit of stored predictions. It does not refit models.
algo = USTC S01. independent = UNSW UDP. base = original fit. local = 371 extra service records.
C and T are ordinary lab cohorts. U is a new ordinary cohort. R pairs are ordinary versus simulated.
The two source tests are different populations. Pair only within a source, model, sample and ID.
source label 1 is a dataset label, not proof of C2. truth.csv contains only IDs and binary labels from the 82,332-row UNSW test partition restricted to UDP.
thresholds.csv uses score > cut. Down and up describe crossings. mean_abs is mean absolute score movement over all rows. Only 0.5 was the original operating threshold.
changed_unsw.csv lists changed decisions at 0.5 and their source labels. audit.txt captures the verification run.
Supplementary summaries from the project include data/port53.csv, final.log, algo/tables.csv and independent/results.csv, ustc.csv, trade.csv. They are not independent replications.
