# Stage 11 extensions, 21 December 2026

## Stage 12

[Controlled selection](Selection_C4/README.md) is a separate extension to stage 12. The three stage 11 replications remain available below.

These three sequential analyses extend the packet count and duration experiment in [stage 11](../thesis/11_update/). They share data. Do not sum their denominators or treat them as independent replications. The original stage 11 signed contrasts and the extensions' average absolute effects answer different questions.

| Package | Question | Results |
|---|---|---|
| [lr](lr/README.md) | Does the ordering persist with logistic regression at 371 additions? | [LR and RF, 36 paired comparisons](lr/reference_results/summary.csv) |
| [size](size/README.md) | Does it persist at 300, 371, 400 and 500 additions with common filtering? | [144 comparisons](size/verified/summary.csv) |
| [SixModels](SixModels/README.md) | Does it persist over six classifiers and two representations? | [864 comparisons](SixModels/outputs/primary_effects.csv), [exceptions](SixModels/outputs/primary_exceptions.csv), [byte levels](SixModels/outputs/primary_anchors.csv) |

With seed 42, packet effects were larger in 432/432 direct comparisons and 416/432 derived comparisons after averaging within-level effects over the two sources of byte counters. Duration was larger in 8 and 8 tied. Requiring packet dominance at both byte levels separately gives 335/432. These are decision-change comparisons on duration-matched records. They do not measure detection accuracy. Hybrid profiles are controlled numerical interventions, without any guarantee of wire feasibility.

## Offline checks

From the repository root in the Python 3.12 environment in the [main guide](../README.md), run:

    bash reproduce.sh extensions

The integrated check validates manifests and dependencies, compares the three archived stage 11 tables, checks the saved LR and size inputs across packages, audits LR and size contrasts, and regenerates the six-model tables from 6,912 rows. It tests the 1,152 historical matches and both the averaged and separate byte-level conclusions. The same checks run at the end of the full audit and in the thesis CI job.

## Optional new fits

From that same root, choose the desired command. Each command fetches external files again. Read the individual package guide, source terms and storage requirements first. For the six-model study allow at least 12 GB on the temporary volume.

    bash extensions/lr/replay.sh
    WORKERS=4 bash extensions/size/size_replay.sh --refit
    WORKERS=4 bash extensions/SixModels/run.sh --refit

Only the third command is needed to refit the six-model extension. It includes a numerical feature check and compares the resulting tables to the reference CSVs. The LR supplement recomputes historical RF contrasts from counts. The six-model extension refits RF. External data mirrors and platform-specific numerical behavior may change. Keep temporary downloads and new fits outside the repository.
