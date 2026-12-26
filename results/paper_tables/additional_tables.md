# Additional tables

These tables show the planned secondary analyses of the main experiment that the supplementary file of the article leaves out. Their values are those of `printed/table_R01.csv` to `printed/table_R27.csv` in this folder. A value such as 2.4e-5 is 0.000024. Wide tables are split into parts with the same rows.

## Tables

Main and further tests in more detail:

- [Table R1](#table-r1): Main contrasts of single data sets, in points
- [Table R2](#table-r2): Main and further tests without one of the two census sets, accuracy in points
- [Table R3](#table-r3): Main tests with each data set left out once
- [Table R4](#table-r4): Main and further tests with other label noise, without the data sets with a one-class network, accuracy in points
- [Table R5](#table-r5): The four contrasts behind the test of less than half left in the repetitions of the supplementary material

Groups of rules and the common target:

- [Table R6](#table-r6): Change of the two groups of rules, accuracy in points
- [Table R7](#table-r7): Exact replays of rules A and B, and the signed error of the target
- [Table R8](#table-r8): Delivered decay as the equivalent constant, median and range over 252 runs
- [Table R9](#table-r9): Hits of the common target, in percent, and largest deviation from it, in percent
- [Table R10](#table-r10): Runs far from the target, ends of the tuning, and number of trials
- [Table R11](#table-r11): Runs of the second and third seed with the strength that was tuned for the first seed

Generalized cross-entropy at the preset settings:

- [Table R12](#table-r12): Parts of the contrast between cross-entropy and GCE
- [Table R13](#table-r13): Share of the wrong labels that the networks learned, in percent
- [Table R14](#table-r14): Calibration error of every rule with cross-entropy (CE) and with GCE

Reference methods and other searches:

- [Table R15](#table-r15): Generalized cross-entropy and early stopping minus the jointly searched constant, accuracy in points
- [Table R16](#table-r16): Reference R and averaged weights, accuracy in points
- [Table R17](#table-r17): Calibration error of the compared networks after clean and after noisy training
- [Table R18](#table-r18): Searches of one setting and the joint search without zero decay, in points

Noise rates, predictions, and further outcomes:

- [Table R19](#table-r19): Accuracy of A and B minus that of the published rules by rate of symmetric noise, in points
- [Table R20](#table-r20): Accuracy of every rule by path and rate of symmetric noise, in percent
- [Table R21](#table-r21): Predicted classes of the six tuned rules for all cells and for the thirds with the shortest and the longest training
- [Table R22](#table-r22): Further outcomes and the fit of the training labels, means over 28 data sets

Choices of the searches and records of the runs:

- [Table R23](#table-r23): Choices of the four searches, counted over 84 selections per rule
- [Table R24](#table-r24): Usable candidates of the searches and the largest decay that a usable candidate delivered
- [Table R25](#table-r25): Winners of the joint search that a stricter condition would have lost, counted over 84 searches per rule
- [Table R26](#table-r26): Trainings, decay factors, and label noise of the evaluation runs
- [Table R27](#table-r27): Decay of each tensor divided by the total decay of the run, median over the runs

## Main and further tests in more detail

These tables add to the supplementary material of the article and use its words, intervals, and tests, which its Section S1 explains; Table S1 there names the place of every planned analysis. Tables without p-values are descriptive.

How the main contrasts spread over the data sets is shown in [Table R1](#table-r1). The tests of Table 4 of the article are repeated without one of the two census sets in [Table R2](#table-r2) and without one data set at a time in [Table R3](#table-r3). With other label noise, they are repeated without the data sets in which a network predicts a single class in [Table R4](#table-r4). The four contrasts behind the test of less than half left are in [Table R5](#table-r5) for the repetitions of the supplementary material.

### Table R1

**Main contrasts of single data sets, in points.**

| Contrast | Smallest | Largest | Spread | Sets above 0.5 | Sets below -0.5 | Sign test, raw p |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Preset interaction | -0.71 | 8.32 | 9.03 | 19 | 2 | 0.004 |
| Preset minus joint search | -0.67 | 7.47 | 8.14 | 17 | 3 | 0.013 |
| Preset minus target level 1 | -0.53 | 7.22 | 7.76 | 21 | 2 | 0.00018 |
| Preset minus target level 3 | -0.46 | 7.86 | 8.32 | 22 | 0 | 2.7e-5 |
| Half of preset minus target level 1 | -0.24 | 3.19 | 3.42 | 14 | 0 |  |
| Half of preset plus target level 1 | -0.89 | 6.14 | 7.04 | 14 | 3 |  |
| Half of preset minus target level 3 | -0.45 | 4.49 | 4.95 | 20 | 0 |  |
| Half of preset plus target level 3 | -3.24 | 7.31 | 10.55 | 11 | 7 |  |
| Cross-entropy minus GCE | -0.94 | 7.25 | 8.20 | 13 | 1 | 0.004 |
| Target level 1 minus level 3 | -2.08 | 2.34 | 4.43 | 8 | 3 | 0.185 |
| Preset minus amount-matched constants | -0.43 | 0.87 | 1.31 | 7 | 0 |  |

Notes. The four halves have no test of their own, and for the last row, Appendix C of the article gives two sign tests that are shifted to the margins. The values of the single data sets stand in Table C.1 of the article for the interactions and for the last row.

### Table R2

**Main and further tests without one of the two census sets, accuracy in points.**

| Quantity | Mean | 95% interval | Positive | Raw p | Sign p | Holm p | Result |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| **Without house_16H (27 left)** | | | | | | | |
| Preset settings | 1.67 | [0.87, 2.64] | 21/27 | 2.0e-5 | 0.006 |  | established |
| Joint search | 0.17 | [-0.02, 0.39] | 17/27 | 0.110 | 0.248 |  |  |
| Target level 1 | 0.07 | [-0.15, 0.31] | 14/27 | 0.588 | 1.000 | 0.695 |  |
| Target level 3 | -0.22 | [-0.66, 0.24] | 10/27 | 0.347 | 0.248 | 0.695 |  |
| Preset settings with GCE | 0.30 | [0.08, 0.52] | 21/27 | 0.016 | 0.006 |  |  |
| Amount-matched constants | 1.44 | [0.69, 2.32] | 22/27 |  |  |  |  |
| Frozen constants, one per rule | 0.77 | [0.34, 1.24] | 19/27 |  |  |  |  |
| Preset minus joint search | 1.50 | [0.71, 2.43] | 20/27 | 0.00022 | 0.019 | 0.00022 | smaller |
| Preset minus target level 1 | 1.60 | [0.94, 2.41] | 23/27 | 2.7e-6 | 0.00031 |  |  |
| Preset minus target level 3 | 1.90 | [1.21, 2.68] | 24/27 | 1.2e-6 | 4.9e-5 |  |  |
| both target levels together |  |  |  | 2.7e-6 |  | 5.3e-6 | smaller |
| Half of preset minus target level 1 | 0.77 | [0.48, 1.11] | 23/27 |  |  |  |  |
| Half of preset plus target level 1 | 0.90 | [0.33, 1.58] | 19/27 |  |  |  |  |
| Half of preset minus target level 3 | 1.06 | [0.67, 1.50] | 23/27 |  |  |  |  |
| Half of preset plus target level 3 | 0.61 | [-0.10, 1.47] | 17/27 |  |  |  |  |
| less than half left at both levels |  |  |  | 0.156 |  | 0.188 | not shown |
| Cross-entropy minus GCE | 1.37 | [0.63, 2.28] | 21/27 | 9.9e-5 | 0.006 | 0.00040 | smaller |
| Target level 1 minus level 3 | 0.29 | [-0.04, 0.61] | 17/27 | 0.094 | 0.248 | 0.188 | not shown |
| Preset minus amount-matched constants | 0.24 | [0.11, 0.36] | 21/27 | 0.00026 |  | 0.00079 | within the margin |
| **Without california (27 left)** | | | | | | | |
| Preset settings | 1.66 | [0.87, 2.63] | 21/27 | 2.2e-5 | 0.006 |  | established |
| Joint search | 0.17 | [-0.02, 0.39] | 17/27 | 0.116 | 0.248 |  |  |
| Target level 1 | 0.08 | [-0.13, 0.32] | 15/27 | 0.499 | 0.701 | 0.816 |  |
| Target level 3 | -0.19 | [-0.63, 0.25] | 10/27 | 0.408 | 0.248 | 0.816 |  |
| Preset settings with GCE | 0.29 | [0.07, 0.52] | 21/27 | 0.018 | 0.006 |  |  |
| Amount-matched constants | 1.43 | [0.69, 2.33] | 22/27 |  |  |  |  |
| Frozen constants, one per rule | 0.78 | [0.35, 1.25] | 19/27 |  |  |  |  |
| Preset minus joint search | 1.49 | [0.70, 2.44] | 20/27 | 0.00024 | 0.019 | 0.00024 | smaller |
| Preset minus target level 1 | 1.58 | [0.91, 2.40] | 23/27 | 3.1e-6 | 0.00031 |  |  |
| Preset minus target level 3 | 1.86 | [1.17, 2.66] | 24/27 | 1.3e-6 | 4.9e-5 |  |  |
| both target levels together |  |  |  | 3.1e-6 |  | 6.2e-6 | smaller |
| Half of preset minus target level 1 | 0.75 | [0.45, 1.09] | 23/27 |  |  |  |  |
| Half of preset plus target level 1 | 0.92 | [0.35, 1.60] | 19/27 |  |  |  |  |
| Half of preset minus target level 3 | 1.03 | [0.64, 1.47] | 23/27 |  |  |  |  |
| Half of preset plus target level 3 | 0.64 | [-0.07, 1.49] | 18/27 |  |  |  |  |
| less than half left at both levels |  |  |  | 0.136 |  | 0.215 | not shown |
| Cross-entropy minus GCE | 1.37 | [0.63, 2.28] | 21/27 | 0.00010 | 0.006 | 0.00042 | smaller |
| Target level 1 minus level 3 | 0.28 | [-0.04, 0.60] | 17/27 | 0.108 | 0.248 | 0.215 | not shown |
| Preset minus amount-matched constants | 0.23 | [0.10, 0.36] | 20/27 | 0.00024 |  | 0.00072 | within the margin |

Notes. One data set is left out in each part. The tests and results are those of Table S3 of the supplementary material.

### Table R3

**Main tests with each data set left out once.**

| Contrast | Smallest mean | Largest mean | Largest raw p |
| :--- | ---: | ---: | ---: |
| Preset interaction | 1.39 | 1.72 | 2.4e-5 |
| Preset minus joint search | 1.24 | 1.54 | 0.00031 |
| Preset minus target level 1 | 1.36 | 1.65 | 3.1e-6 |
| Preset minus target level 3 | 1.63 | 1.94 | 1.3e-6 |
| both target levels together |  |  | 3.1e-6 |

Notes. Means in points over the 27 data sets that are left. Each column takes its own extreme over the 28 repetitions.

### Table R4

**Main and further tests with other label noise, without the data sets with a one-class network, accuracy in points.**

| Quantity | Mean | 95% interval | Positive | Raw p | Sign p | Holm p | Result |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| **Class-dependent noise at 20% (19 data sets)** | | | | | | | |
| Preset settings | 1.43 | [0.46, 2.57] | 14/19 | 0.009 | 0.064 |  | established |
| Joint search | 0.21 | [-0.08, 0.53] | 12/19 | 0.213 | 0.359 |  |  |
| Target level 1 | -0.18 | [-0.46, 0.09] | 9/19 | 0.259 | 1.000 | 0.287 |  |
| Target level 3 | -0.45 | [-0.99, 0.13] | 7/19 | 0.143 | 0.359 | 0.287 |  |
| Preset minus joint search | 1.22 | [0.23, 2.35] | 14/19 | 0.036 | 0.064 | 0.036 | smaller |
| Preset minus target level 1 | 1.61 | [0.72, 2.61] | 14/19 | 0.002 | 0.064 |  |  |
| Preset minus target level 3 | 1.89 | [1.19, 2.66] | 18/19 | 2.3e-5 | 7.6e-5 |  |  |
| both target levels together |  |  |  | 0.002 |  | 0.003 | smaller |
| Half of preset minus target level 1 | 0.89 | [0.46, 1.35] | 14/19 |  |  |  |  |
| Half of preset plus target level 1 | 0.54 | [-0.12, 1.31] | 11/19 |  |  |  |  |
| Half of preset minus target level 3 | 1.17 | [0.81, 1.57] | 18/19 |  |  |  |  |
| Half of preset plus target level 3 | 0.26 | [-0.68, 1.35] | 9/19 |  |  |  |  |
| less than half left at both levels |  |  |  | 0.638 |  | 0.638 | not shown |
| Target level 1 minus level 3 | 0.28 | [-0.13, 0.68] | 12/19 | 0.208 | 0.359 | 0.416 | not shown |
| **Symmetric noise at 10% (23 data sets)** | | | | | | | |
| Preset settings | 0.77 | [0.26, 1.35] | 17/23 | 0.008 | 0.035 |  | established |
| Joint search | 0.04 | [-0.08, 0.19] | 8/23 | 0.634 | 0.286 |  |  |
| Target level 1 | 0.00 | [-0.09, 0.10] | 11/23 | 0.941 | 1.000 | 0.941 |  |
| Target level 3 | 0.09 | [-0.08, 0.27] | 14/23 | 0.350 | 0.405 | 0.700 |  |
| Preset minus joint search | 0.73 | [0.25, 1.26] | 16/23 | 0.009 | 0.093 | 0.011 | smaller |
| Preset minus target level 1 | 0.76 | [0.28, 1.32] | 19/23 | 0.004 | 0.003 |  |  |
| Preset minus target level 3 | 0.68 | [0.25, 1.18] | 19/23 | 0.005 | 0.003 |  |  |
| both target levels together |  |  |  | 0.005 |  | 0.011 | smaller |
| Half of preset minus target level 1 | 0.38 | [0.14, 0.65] | 19/23 |  |  |  |  |
| Half of preset plus target level 1 | 0.39 | [0.09, 0.73] | 15/23 |  |  |  |  |
| Half of preset minus target level 3 | 0.30 | [0.09, 0.53] | 18/23 |  |  |  |  |
| Half of preset plus target level 3 | 0.47 | [0.09, 0.89] | 15/23 |  |  |  |  |
| less than half left at both levels |  |  |  | 0.030 |  | 0.061 | not shown |
| Target level 1 minus level 3 | -0.08 | [-0.23, 0.06] | 8/23 | 0.270 | 0.210 | 0.270 | not shown |
| **Symmetric noise at 40% (12 data sets)** | | | | | | | |
| Preset settings | 4.85 | [1.88, 8.32] | 10/12 | 0.003 | 0.039 |  | established |
| Joint search | 0.67 | [-0.05, 1.54] | 8/12 | 0.142 | 0.388 |  |  |
| Target level 1 | 0.39 | [-0.13, 0.92] | 7/12 | 0.198 | 0.774 | 0.396 |  |
| Target level 3 | 0.34 | [-0.91, 1.91] | 6/12 | 0.685 | 1.000 | 0.685 |  |
| Preset minus joint search | 4.18 | [1.60, 7.27] | 9/12 | 0.007 | 0.146 | 0.011 | smaller |
| Preset minus target level 1 | 4.46 | [1.86, 7.48] | 10/12 | 0.005 | 0.039 |  |  |
| Preset minus target level 3 | 4.51 | [2.33, 7.07] | 12/12 | 0.00049 | 0.00049 |  |  |
| both target levels together |  |  |  | 0.005 |  | 0.011 | smaller |
| Half of preset minus target level 1 | 2.04 | [0.88, 3.34] | 9/12 |  |  |  |  |
| Half of preset plus target level 1 | 2.81 | [0.92, 5.02] | 10/12 |  |  |  |  |
| Half of preset minus target level 3 | 2.09 | [1.17, 3.34] | 12/12 |  |  |  |  |
| Half of preset plus target level 3 | 2.76 | [0.27, 5.83] | 10/12 |  |  |  |  |
| less than half left at both levels |  |  |  | 0.079 |  | 0.158 | not shown |
| Target level 1 minus level 3 | 0.05 | [-1.18, 1.15] | 8/12 | 0.925 | 0.388 | 0.925 | not shown |

Notes. Left out in all three parts: credit-g, numerai28.6, credit, Diabetes130US, and heloc; with class-dependent noise and with 40% symmetric noise also connect-4, default-of-credit-card-clients, jannis, and albert; with 40% symmetric noise also nomao, PhishingWebsites, pol, house_16H, MagicTelescope, MiniBooNE, and california. The results decide which sets leave, so this is a sensitivity analysis.

### Table R5

**The four contrasts behind the test of less than half left in the repetitions of the supplementary material.**

| Contrast | Mean | 95% interval | Positive |
| :--- | ---: | ---: | ---: |
| **Table S2, balanced accuracy, in points (28 data sets)** | | | |
| Half of preset minus target level 1 | 1.05 | [0.49, 1.90] | 25/28 |
| Half of preset plus target level 1 | 1.18 | [0.46, 2.03] | 20/28 |
| Half of preset minus target level 3 | 1.19 | [0.67, 1.89] | 24/28 |
| Half of preset plus target level 3 | 1.05 | [0.12, 2.15] | 18/28 |
| **Table S2, calibration error (28 data sets)** | | | |
| Half of preset minus target level 1 | 0.0037 | [-0.0020, 0.0099] | 15/28 |
| Half of preset plus target level 1 | 0.0103 | [0.0026, 0.0193] | 21/28 |
| Half of preset minus target level 3 | 0.0046 | [-0.0017, 0.0110] | 17/28 |
| Half of preset plus target level 3 | 0.0094 | [-0.0025, 0.0243] | 19/28 |
| **Table S3, without the seven sets with related rows (21 left)** | | | |
| Half of preset minus target level 1 | 0.79 | [0.49, 1.13] | 19/21 |
| Half of preset plus target level 1 | 0.93 | [0.33, 1.66] | 16/21 |
| Half of preset minus target level 3 | 1.12 | [0.64, 1.65] | 17/21 |
| Half of preset plus target level 3 | 0.60 | [-0.08, 1.37] | 15/21 |
| **Table S3, without the five sets with a one-class network (23 left)** | | | |
| Half of preset minus target level 1 | 0.82 | [0.48, 1.21] | 20/23 |
| Half of preset plus target level 1 | 1.06 | [0.42, 1.83] | 18/23 |
| Half of preset minus target level 3 | 1.07 | [0.69, 1.52] | 21/23 |
| Half of preset plus target level 3 | 0.81 | [0.07, 1.72] | 16/23 |
| **Table S4, class-dependent noise at 20% (28 data sets)** | | | |
| Half of preset minus target level 1 | 0.91 | [0.48, 1.43] | 19/28 |
| Half of preset plus target level 1 | 0.22 | [-0.44, 0.87] | 14/28 |
| Half of preset minus target level 3 | 1.02 | [0.53, 1.49] | 23/28 |
| Half of preset plus target level 3 | 0.11 | [-0.68, 0.97] | 14/28 |
| **Table S4, symmetric noise at 10% (28 data sets)** | | | |
| Half of preset minus target level 1 | 0.28 | [0.07, 0.53] | 20/28 |
| Half of preset plus target level 1 | 0.35 | [0.10, 0.64] | 18/28 |
| Half of preset minus target level 3 | 0.30 | [0.11, 0.52] | 21/28 |
| Half of preset plus target level 3 | 0.33 | [0.00, 0.71] | 16/28 |
| **Table S4, symmetric noise at 40% (28 data sets)** | | | |
| Half of preset minus target level 1 | 1.44 | [0.71, 2.24] | 18/28 |
| Half of preset plus target level 1 | 1.10 | [-0.02, 2.35] | 19/28 |
| Half of preset minus target level 3 | 4.46 | [2.56, 6.50] | 25/28 |
| Half of preset plus target level 3 | -1.92 | [-4.44, 0.61] | 14/28 |

Notes. Accuracy in points, calibration error from 0 to 1. The test takes the largest p-value of the four contrasts, or 1 if one of the means is not positive.

## Groups of rules and the common target

The change of each group of rules is in [Table R6](#table-r6). The other tables describe the tuning toward the target, with exact replays and the signed error in [Table R7](#table-r7), delivered decay in [Table R8](#table-r8), hits in [Table R9](#table-r9), trials in [Table R10](#table-r10), and the transfer of a strength to other seeds in [Table R11](#table-r11).

Every value at a target level includes the runs that missed the target. In the two main conditions, all six tuned rules were within 10% of it in 92.1 to 97.2% of the blocks, and the largest deviation was 60%.

### Table R6

**Change of the two groups of rules, accuracy in points.**

| Quantity | Mean | 95% interval | Positive | Raw p | Holm p | Result |
| :--- | ---: | ---: | ---: | ---: | ---: | --- |
| **Which group moves, Holm over 18** | | | | | | |
| A and B minus the published rules, preset settings, clean | -0.82 | [-1.68, -0.10] | 9/28 | 0.040 | 0.319 | not shown |
| A and B minus the published rules, preset settings, noisy | 0.81 | [-0.05, 1.86] | 16/28 | 0.118 | 0.710 | not shown |
| A and B minus the published rules, joint search, clean | -0.07 | [-0.27, 0.07] | 15/28 | 0.726 | 1.000 | not shown |
| A and B minus the published rules, joint search, noisy | 0.10 | [-0.15, 0.36] | 18/28 | 0.439 | 1.000 | not shown |
| A and B minus the published rules, target, clean | -0.45 | [-0.73, -0.22] | 7/28 | 5.0e-5 | 0.00085 | shown |
| A and B minus the published rules, target, noisy | -0.53 | [-1.03, -0.06] | 7/28 | 0.042 | 0.319 | not shown |
| Published rules, joint search minus preset, clean | 0.41 | [0.07, 0.85] | 19/28 | 0.030 | 0.301 | not shown |
| Published rules, joint search minus preset, noisy | 1.77 | [0.83, 2.92] | 24/28 | 7.0e-6 | 0.00013 | shown |
| Published rules, target minus preset, clean | -0.83 | [-1.45, -0.23] | 8/28 | 0.012 | 0.140 | not shown |
| Published rules, target minus preset, noisy | 0.08 | [-0.79, 1.00] | 14/28 | 0.867 | 1.000 | not shown |
| A and B, joint search minus preset, clean | 1.17 | [0.38, 2.13] | 23/28 | 0.005 | 0.069 | not shown |
| A and B, joint search minus preset, noisy | 1.07 | [0.53, 1.64] | 23/28 | 0.00054 | 0.009 | shown |
| A and B, target minus preset, clean | -0.46 | [-0.99, 0.10] | 8/28 | 0.120 | 0.710 | not shown |
| A and B, target minus preset, noisy | -1.26 | [-1.99, -0.55] | 5/28 | 0.002 | 0.029 | shown |
| Interaction, only the published rules after joint search | 0.28 | [-0.44, 1.13] | 17/28 | 0.558 | 1.000 | not shown |
| Interaction, only A and B after joint search | 1.53 | [0.54, 2.74] | 22/28 | 0.003 | 0.045 | shown |
| Interaction, only the published rules at the target | 0.72 | [0.15, 1.38] | 21/28 | 0.027 | 0.296 | not shown |
| Interaction, only A and B at the target | 0.83 | [0.13, 1.60] | 19/28 | 0.033 | 0.301 | not shown |

Notes. In the last four rows, one group is searched or tuned toward the target and the other one keeps its preset settings. That an interaction of these rows was not shown is no evidence that it is zero.

### Table R7

**Exact replays of rules A and B, and the signed error of the target.**

| Quantity | Mean | 95% interval | Positive | Raw p | Result |
| :--- | ---: | ---: | ---: | ---: | --- |
| **Exact replays at target level 1, accuracy in points** | | | | | |
| Interaction with the exact replays | 0.05 | [-0.13, 0.24] | 12/28 | 0.629 |  |
| minus the interaction of the tuned runs | -0.02 | [-0.08, 0.05] | 15/28 | 0.624 | not shown |
| preset interaction minus this | 1.59 | [0.92, 2.37] | 23/28 | 3.5e-6 |  |
| half of the preset interaction minus this | 0.77 | [0.48, 1.11] | 23/28 | 2.6e-6 |  |
| half of the preset interaction plus this | 0.87 | [0.34, 1.49] | 19/28 | 0.001 |  |
| **Exact replays at target level 3, accuracy in points** | | | | | |
| Interaction with the exact replays | -0.31 | [-0.87, 0.18] | 10/28 | 0.306 |  |
| minus the interaction of the tuned runs | -0.09 | [-0.29, 0.04] | 13/28 | 0.560 | not shown |
| preset interaction minus this | 1.94 | [1.23, 2.76] | 25/28 | 6.6e-7 |  |
| half of the preset interaction minus this | 1.12 | [0.68, 1.67] | 25/28 | 1.4e-6 |  |
| half of the preset interaction plus this | 0.51 | [-0.28, 1.36] | 18/28 | 0.247 |  |
| **Signed deviation from the target in percent, A and B minus the published rules, noisy minus clean** | | | | | |
| Target level 1 | -0.27 | [-0.82, 0.30] | 12/28 | 0.363 | not shown |
| Target level 3 | -0.41 | [-1.06, 0.21] | 11/28 | 0.226 | not shown |

Notes. All 1,008 planned replays at each level were run and scored. A replay multiplies the coefficient path of a tuned run of A or B by one number, so that it meets the target exactly, and the published rules keep their tuned runs. A difference between replays and tuned runs counts as shown if it is at least 0.5 points in size with raw p below 0.05, and no p-value of this table is adjusted.

### Table R8

**Delivered decay as the equivalent constant, median and range over 252 runs.**

Part 1 of 2: Clean labels; Symmetric 20%

| Rule | Clean labels: Med. | Clean labels: Min. | Clean labels: Max. | Symmetric 20%: Med. | Symmetric 20%: Min. | Symmetric 20%: Max. |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Preset settings** | | | | | | |
| Constant | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| A | 0.61 | 0.12 | 2.75 | 0.48 | 0.12 | 3.41 |
| B | 1.57 | 0.12 | 5.72 | 0.89 | 0.08 | 4.86 |
| AdaDecay | 0.78 | 0.68 | 0.84 | 0.79 | 0.67 | 0.86 |
| AWD | 0.0009 | 0.0002 | 0.0017 | 0.0009 | 0.0004 | 0.0016 |
| SWD | 0.08 | 0.05 | 0.19 | 0.11 | 0.05 | 0.21 |
| CWD | 0.45 | 0.25 | 0.68 | 0.46 | 0.38 | 0.69 |
| **Joint search** | | | | | | |
| Constant | 0.10 | 0 | 10.0 | 1.00 | 0 | 30.0 |
| A | 0.13 | 0 | 4.86 | 0.31 | 0 | 21.6 |
| B | 0.14 | 0 | 11.8 | 0.40 | 0 | 25.4 |
| AdaDecay | 0.10 | 0 | 8.17 | 0.95 | 0 | 29.1 |
| AWD | 0.04 | 0 | 14.2 | 0.51 | 0 | 13.2 |
| SWD | 0.14 | 0 | 9.30 | 0.46 | 0 | 23.0 |
| CWD | 0.13 | 0 | 51.3 | 1.20 | 0 | 68.2 |
| CPR | 0.17 | 0 | 3.16 | 0.26 | 0 | 5.92 |
| **Target level 1** | | | | | | |
| Constant | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| A | 1.00 | 0.78 | 1.20 | 1.00 | 0.68 | 1.26 |
| B | 1.00 | 0.95 | 1.05 | 1.00 | 0.95 | 1.05 |
| AdaDecay | 1.00 | 0.96 | 1.03 | 1.00 | 0.96 | 1.04 |
| AWD | 1.00 | 0.95 | 1.05 | 1.00 | 0.95 | 1.05 |
| SWD | 1.00 | 0.95 | 1.05 | 1.00 | 0.95 | 1.05 |
| CWD | 0.99 | 0.95 | 1.05 | 0.99 | 0.95 | 1.05 |
| **Target level 3** | | | | | | |
| Constant | 3.00 | 3.00 | 3.00 | 3.00 | 3.00 | 3.00 |
| A | 3.00 | 2.15 | 3.75 | 2.99 | 1.42 | 3.63 |
| B | 2.99 | 1.70 | 3.21 | 2.98 | 1.22 | 3.15 |
| AdaDecay | 3.01 | 2.86 | 3.15 | 3.00 | 2.86 | 3.15 |
| AWD | 2.96 | 2.85 | 3.15 | 2.98 | 1.87 | 3.15 |
| SWD | 2.99 | 2.85 | 3.15 | 2.99 | 2.85 | 3.15 |
| CWD | 2.99 | 2.85 | 3.15 | 2.99 | 2.85 | 3.15 |
| **Preset settings with GCE** | | | | | | |
| Constant | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| A | 0.79 | 0.13 | 3.31 | 0.60 | 0.16 | 3.12 |
| B | 1.67 | 0.24 | 6.04 | 1.26 | 0.14 | 5.35 |
| AdaDecay | 0.78 | 0.67 | 0.84 | 0.79 | 0.67 | 0.84 |
| AWD | 0.0005 | 0.0001 | 0.0008 | 0.0005 | 0.0001 | 0.0009 |
| SWD | 0.15 | 0.08 | 0.38 | 0.17 | 0.10 | 0.40 |
| CWD | 0.44 | 0.26 | 0.66 | 0.45 | 0.35 | 0.68 |

Part 2 of 2: Class-dependent 20%; Symmetric 10%; Symmetric 40%

| Rule | Class-dependent 20%: Med. | Class-dependent 20%: Min. | Class-dependent 20%: Max. | Symmetric 10%: Med. | Symmetric 10%: Min. | Symmetric 10%: Max. | Symmetric 40%: Med. | Symmetric 40%: Min. | Symmetric 40%: Max. |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Preset settings** | | | | | | | | | |
| Constant | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| A | 0.51 | 0.11 | 3.44 | 0.49 | 0.11 | 3.24 | 0.47 | 0.11 | 3.66 |
| B | 1.02 | 0.09 | 5.12 | 1.24 | 0.12 | 5.08 | 0.41 | 0.06 | 4.42 |
| AdaDecay | 0.79 | 0.67 | 0.85 | 0.79 | 0.68 | 0.85 | 0.79 | 0.66 | 0.86 |
| AWD | 0.0009 | 0.0004 | 0.0019 | 0.0009 | 0.0004 | 0.0017 | 0.0007 | 0.0003 | 0.0017 |
| SWD | 0.10 | 0.03 | 0.21 | 0.09 | 0.05 | 0.19 | 0.15 | 0.05 | 0.35 |
| CWD | 0.46 | 0.38 | 0.69 | 0.46 | 0.37 | 0.68 | 0.47 | 0.39 | 0.71 |
| **Joint search** | | | | | | | | | |
| Constant | 0.30 | 0 | 10.0 | 0.30 | 0 | 30.0 | 1.00 | 0 | 30.0 |
| A | 0.35 | 0 | 14.8 | 0.21 | 0 | 13.0 | 0.40 | 0 | 18.6 |
| B | 0.26 | 0 | 20.8 | 0.22 | 0 | 29.8 | 0.71 | 0 | 19.1 |
| AdaDecay | 0.78 | 0 | 9.79 | 0.76 | 0 | 9.78 | 0.97 | 0 | 28.9 |
| AWD | 0.40 | 0 | 11.4 | 0.18 | 0 | 9.19 | 1.00 | 0 | 10.9 |
| SWD | 0.35 | 0 | 22.6 | 0.32 | 0 | 27.1 | 1.06 | 0 | 28.1 |
| CWD | 0.57 | 0 | 45.6 | 0.42 | 0 | 55.9 | 1.20 | 0 | 70.1 |
| CPR | 0.30 | 0 | 8.04 | 0.19 | 0 | 7.37 | 0.22 | 0 | 5.29 |
| **Target level 1** | | | | | | | | | |
| Constant | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| A | 1.00 | 0.81 | 1.18 | 1.00 | 0.71 | 1.23 | 1.00 | 0.55 | 1.29 |
| B | 1.00 | 0.95 | 1.05 | 1.00 | 0.95 | 1.05 | 1.00 | 0.95 | 1.05 |
| AdaDecay | 1.00 | 0.95 | 1.04 | 1.00 | 0.96 | 1.03 | 1.00 | 0.96 | 1.05 |
| AWD | 1.00 | 0.95 | 1.05 | 1.00 | 0.95 | 1.05 | 1.00 | 0.95 | 1.05 |
| SWD | 1.00 | 0.95 | 1.05 | 1.00 | 0.95 | 1.05 | 1.00 | 0.95 | 1.05 |
| CWD | 0.99 | 0.95 | 1.04 | 0.99 | 0.95 | 1.05 | 0.99 | 0.95 | 1.05 |
| **Target level 3** | | | | | | | | | |
| Constant | 3.00 | 3.00 | 3.00 | 3.00 | 3.00 | 3.00 | 3.00 | 3.00 | 3.00 |
| A | 3.00 | 1.45 | 3.33 | 3.01 | 2.07 | 3.46 | 3.00 | 1.79 | 3.86 |
| B | 2.99 | 2.58 | 3.14 | 2.98 | 1.13 | 3.14 | 2.95 | 0.99 | 3.14 |
| AdaDecay | 3.01 | 2.86 | 3.15 | 3.01 | 2.85 | 3.13 | 2.99 | 2.85 | 3.15 |
| AWD | 2.98 | 2.85 | 3.14 | 2.98 | 2.75 | 3.15 | 2.98 | 1.30 | 3.15 |
| SWD | 2.98 | 2.85 | 3.15 | 2.99 | 2.85 | 3.15 | 2.99 | 2.85 | 3.15 |
| CWD | 2.98 | 2.85 | 3.15 | 2.99 | 2.85 | 3.14 | 2.99 | 2.85 | 3.15 |
| **Preset settings with GCE** | | | | | | | | | |
| Constant |  |  |  |  |  |  |  |  |  |
| A |  |  |  |  |  |  |  |  |  |
| B |  |  |  |  |  |  |  |  |  |
| AdaDecay |  |  |  |  |  |  |  |  |  |
| AWD |  |  |  |  |  |  |  |  |  |
| SWD |  |  |  |  |  |  |  |  |  |
| CWD |  |  |  |  |  |  |  |  |  |

Notes. Equivalent constant: the constant coefficient with the same total decay in the same number of steps at the learning rate of the run. A run with a decay factor of zero or below has no total decay and is left out. This concerns only AWD after the joint search with symmetric noise at 20%, where 249 runs are left.

### Table R9

**Hits of the common target, in percent, and largest deviation from it, in percent.**

Part 1 of 2: Blocks with a hit; Runs with a hit

| Labels | Level | Blocks with a hit: Four | Blocks with a hit: Six | Runs with a hit: A | Runs with a hit: B | Runs with a hit: AdaD. | Runs with a hit: AWD | Runs with a hit: SWD | Runs with a hit: CWD |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Main setting** | | | | | | | | | |
| Clean labels | 1 | 100.0 | 97.2 | 97.2 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| Clean labels | 3 | 100.0 | 94.4 | 96.0 | 96.4 | 100.0 | 100.0 | 100.0 | 100.0 |
| Symmetric 20% | 1 | 100.0 | 92.5 | 92.5 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| Symmetric 20% | 3 | 97.6 | 92.1 | 94.4 | 96.4 | 100.0 | 97.6 | 100.0 | 100.0 |
| Class-dependent 20% | 1 | 100.0 | 96.4 | 96.4 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| Class-dependent 20% | 3 | 100.0 | 96.0 | 96.4 | 99.6 | 100.0 | 100.0 | 100.0 | 100.0 |
| Symmetric 10% | 1 | 100.0 | 98.4 | 98.4 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| Symmetric 10% | 3 | 100.0 | 93.3 | 95.6 | 96.4 | 100.0 | 100.0 | 100.0 | 100.0 |
| Symmetric 40% | 1 | 100.0 | 89.3 | 89.3 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| Symmetric 40% | 3 | 93.7 | 77.4 | 84.1 | 86.5 | 100.0 | 93.7 | 100.0 | 100.0 |
| **Learning rate 0.001** | | | | | | | | | |
| Clean labels | 1 | 100.0 | 99.2 | 99.2 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| Clean labels | 3 | 100.0 | 98.8 | 99.6 | 99.2 | 100.0 | 100.0 | 100.0 | 100.0 |
| Symmetric 20% | 1 | 100.0 | 98.0 | 98.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| Symmetric 20% | 3 | 100.0 | 93.7 | 96.4 | 97.2 | 100.0 | 100.0 | 100.0 | 100.0 |
| **Network [256, 128]** | | | | | | | | | |
| Clean labels | 1 | 96.4 | 92.5 | 95.6 | 100.0 | 100.0 | 96.4 | 100.0 | 100.0 |
| Clean labels | 3 | 92.9 | 89.7 | 97.6 | 96.8 | 100.0 | 92.9 | 100.0 | 100.0 |
| Symmetric 20% | 1 | 100.0 | 93.7 | 93.7 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| Symmetric 20% | 3 | 96.8 | 89.3 | 92.1 | 97.2 | 100.0 | 96.8 | 100.0 | 100.0 |

Part 2 of 2: Largest deviation

| Labels | Level | A | B | AdaD. | AWD | SWD | CWD |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Main setting** | | | | | | | |
| Clean labels | 1 | 22 | 5 | 4 | 5 | 5 | 5 |
| Clean labels | 3 | 29 | 44 | 5 | 5 | 5 | 5 |
| Symmetric 20% | 1 | 32 | 5 | 4 | 5 | 5 | 5 |
| Symmetric 20% | 3 | 53 | 60 | 5 | 38 | 5 | 5 |
| Class-dependent 20% | 1 | 19 | 5 | 5 | 5 | 5 | 5 |
| Class-dependent 20% | 3 | 52 | 14 | 5 | 5 | 5 | 5 |
| Symmetric 10% | 1 | 29 | 5 | 4 | 5 | 5 | 5 |
| Symmetric 10% | 3 | 31 | 63 | 5 | 9 | 5 | 5 |
| Symmetric 40% | 1 | 45 | 5 | 5 | 5 | 5 | 5 |
| Symmetric 40% | 3 | 40 | 67 | 5 | 57 | 5 | 5 |
| **Learning rate 0.001** | | | | | | | |
| Clean labels | 1 | 21 | 5 | 3 | 5 | 5 | 5 |
| Clean labels | 3 | 38 | 29 | 5 | 5 | 5 | 5 |
| Symmetric 20% | 1 | 17 | 5 | 4 | 5 | 5 | 5 |
| Symmetric 20% | 3 | 31 | 41 | 5 | 5 | 5 | 5 |
| **Network [256, 128]** | | | | | | | |
| Clean labels | 1 | 28 | 7 | 4 | 74 | 5 | 5 |
| Clean labels | 3 | 48 | 44 | 5 | 91 | 5 | 5 |
| Symmetric 20% | 1 | 36 | 5 | 4 | 9 | 5 | 5 |
| Symmetric 20% | 3 | 32 | 43 | 5 | 30 | 5 | 5 |

Notes. A hit is a total decay within 10% of the target; four: all four published rules hit it; six: all six tuned rules hit it. A block is one data set, split, and seed, 252 for every row. No run was left out because it missed the target; AdaD.: AdaDecay.

### Table R10

**Runs far from the target, ends of the tuning, and number of trials.**

Part 1 of 3: >25% off, %; Trial limit

| Labels | L. | >25% off, %: A | >25% off, %: B | >25% off, %: AWD | Trial limit: A | Trial limit: B | Trial limit: AWD |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Main setting** | | | | | | | |
| Clean labels | 1 | 0.0 | 0.0 | 0.0 | 16 | 0 | 0 |
| Clean labels | 3 | 0.8 | 3.2 | 0.0 | 16 | 3 | 0 |
| Symmetric 20% | 1 | 2.0 | 0.0 | 0.0 | 35 | 0 | 0 |
| Symmetric 20% | 3 | 1.6 | 3.6 | 1.6 | 24 | 0 | 6 |
| Class-dependent 20% | 1 | 0.0 | 0.0 | 0.0 | 24 | 0 | 0 |
| Class-dependent 20% | 3 | 0.8 | 0.0 | 0.0 | 23 | 0 | 0 |
| Symmetric 10% | 1 | 0.4 | 0.0 | 0.0 | 19 | 0 | 0 |
| Symmetric 10% | 3 | 0.4 | 2.4 | 0.0 | 20 | 0 | 2 |
| Symmetric 40% | 1 | 2.0 | 0.0 | 0.0 | 61 | 0 | 1 |
| Symmetric 40% | 3 | 3.2 | 9.9 | 5.2 | 70 | 0 | 16 |
| **Learning rate 0.001** | | | | | | | |
| Clean labels | 1 | 0.0 | 0.0 | 0.0 | 9 | 0 | 0 |
| Clean labels | 3 | 0.4 | 0.4 | 0.0 | 5 | 0 | 0 |
| Symmetric 20% | 1 | 0.0 | 0.0 | 0.0 | 22 | 0 | 0 |
| Symmetric 20% | 3 | 0.4 | 0.4 | 0.0 | 26 | 0 | 0 |
| **Network [256, 128]** | | | | | | | |
| Clean labels | 1 | 0.8 | 0.0 | 3.6 | 31 | 1 | 0 |
| Clean labels | 3 | 0.4 | 2.4 | 7.1 | 11 | 3 | 0 |
| Symmetric 20% | 1 | 0.8 | 0.0 | 0.0 | 35 | 0 | 1 |
| Symmetric 20% | 3 | 1.2 | 2.4 | 1.6 | 34 | 0 | 8 |

Part 2 of 3: Largest s; Mean number of trials

| Labels | L. | Largest s: A | Largest s: B | Largest s: AWD | Mean number of trials: A | Mean number of trials: B | Mean number of trials: AdaD. | Mean number of trials: AWD | Mean number of trials: SWD | Mean number of trials: CWD |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Main setting** | | | | | | | | | | |
| Clean labels | 1 | 0 | 0 | 0 | 3.07 | 1.85 | 1.00 | 2.32 | 1.66 | 1.37 |
| Clean labels | 3 | 0 | 8 | 0 | 3.21 | 1.93 | 1.10 | 1.48 | 1.53 | 1.38 |
| Symmetric 20% | 1 | 0 | 0 | 0 | 3.94 | 1.71 | 1.00 | 2.11 | 1.72 | 1.19 |
| Symmetric 20% | 3 | 0 | 10 | 0 | 3.53 | 1.65 | 1.09 | 1.52 | 1.43 | 1.39 |
| Class-dependent 20% | 1 | 0 | 0 | 0 | 3.68 | 1.65 | 1.01 | 2.13 | 1.83 | 1.25 |
| Class-dependent 20% | 3 | 0 | 2 | 0 | 3.33 | 1.68 | 1.14 | 1.38 | 1.41 | 1.35 |
| Symmetric 10% | 1 | 0 | 0 | 0 | 3.63 | 1.55 | 1.00 | 2.10 | 1.64 | 1.29 |
| Symmetric 10% | 3 | 0 | 9 | 0 | 3.02 | 1.52 | 1.10 | 1.42 | 1.43 | 1.47 |
| Symmetric 40% | 1 | 0 | 0 | 0 | 4.50 | 1.96 | 1.00 | 2.35 | 1.87 | 1.17 |
| Symmetric 40% | 3 | 0 | 41 | 0 | 4.65 | 1.66 | 1.13 | 1.87 | 1.46 | 1.38 |
| **Learning rate 0.001** | | | | | | | | | | |
| Clean labels | 1 | 0 | 0 | 0 | 3.07 | 1.67 | 1.00 | 1.98 | 1.58 | 1.27 |
| Clean labels | 3 | 0 | 3 | 0 | 2.79 | 1.44 | 1.00 | 1.54 | 1.42 | 1.37 |
| Symmetric 20% | 1 | 0 | 0 | 0 | 3.54 | 1.40 | 1.00 | 2.03 | 1.66 | 1.20 |
| Symmetric 20% | 3 | 0 | 8 | 0 | 3.56 | 1.50 | 1.02 | 1.50 | 1.43 | 1.31 |
| **Network [256, 128]** | | | | | | | | | | |
| Clean labels | 1 | 0 | 0 | 9 | 4.05 | 2.16 | 1.00 | 2.57 | 1.51 | 1.17 |
| Clean labels | 3 | 0 | 7 | 18 | 2.88 | 2.08 | 1.09 | 1.36 | 1.43 | 1.25 |
| Symmetric 20% | 1 | 0 | 0 | 0 | 4.20 | 1.69 | 1.01 | 2.46 | 1.47 | 1.06 |
| Symmetric 20% | 3 | 0 | 9 | 0 | 3.78 | 1.81 | 1.10 | 1.62 | 1.39 | 1.18 |

Part 3 of 3: Mean number of known runs

| Labels | L. | A | B | AdaD. | AWD | SWD | CWD |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Main setting** | | | | | | | |
| Clean labels | 1 | 4.07 | 2.85 | 2.00 | 3.32 | 2.66 | 2.37 |
| Clean labels | 3 | 7.28 | 4.78 | 3.10 | 4.81 | 4.19 | 3.75 |
| Symmetric 20% | 1 | 4.94 | 2.71 | 2.00 | 3.11 | 2.72 | 2.19 |
| Symmetric 20% | 3 | 8.47 | 4.36 | 3.09 | 4.62 | 4.15 | 3.58 |
| Class-dependent 20% | 1 | 4.68 | 2.65 | 2.01 | 3.13 | 2.83 | 2.25 |
| Class-dependent 20% | 3 | 8.01 | 4.33 | 3.15 | 4.51 | 4.25 | 3.60 |
| Symmetric 10% | 1 | 4.63 | 2.55 | 2.00 | 3.10 | 2.64 | 2.29 |
| Symmetric 10% | 3 | 7.64 | 4.08 | 3.10 | 4.52 | 4.07 | 3.75 |
| Symmetric 40% | 1 | 5.50 | 2.96 | 2.00 | 3.35 | 2.87 | 2.17 |
| Symmetric 40% | 3 | 10.15 | 4.62 | 3.13 | 5.23 | 4.34 | 3.56 |
| **Learning rate 0.001** | | | | | | | |
| Clean labels | 1 | 4.07 | 2.67 | 2.00 | 2.98 | 2.58 | 2.27 |
| Clean labels | 3 | 6.86 | 4.11 | 3.00 | 4.52 | 4.00 | 3.64 |
| Symmetric 20% | 1 | 4.54 | 2.40 | 2.00 | 3.03 | 2.66 | 2.20 |
| Symmetric 20% | 3 | 8.10 | 3.90 | 3.02 | 4.52 | 4.09 | 3.52 |
| **Network [256, 128]** | | | | | | | |
| Clean labels | 1 | 5.05 | 3.16 | 2.00 | 3.57 | 2.51 | 2.17 |
| Clean labels | 3 | 7.93 | 5.25 | 3.09 | 4.93 | 3.94 | 3.42 |
| Symmetric 20% | 1 | 5.20 | 2.69 | 2.01 | 3.46 | 2.47 | 2.06 |
| Symmetric 20% | 3 | 8.98 | 4.50 | 3.10 | 5.08 | 3.86 | 3.24 |

Notes. L.: target level; >25% off: share of the 252 runs that deviate by more than 25%; trial limit, largest s: tunings that ended after eight trials or at the largest strength. All other tunings ended within 5% of the target, among them all of AdaDecay (AdaD.), SWD, and CWD, which had no run more than 25% off. Known runs include the preset run and the trials at the other level.

### Table R11

**Runs of the second and third seed with the strength that was tuned for the first seed.**

Part 1 of 2: Hits, %

| Labels | Level | A | B | AdaD. | AWD | SWD | CWD |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Clean labels | 1 | 67.3 | 69.0 | 100.0 | 78.6 | 90.5 | 94.6 |
| Clean labels | 3 | 48.2 | 65.5 | 100.0 | 82.7 | 91.7 | 86.3 |
| Symmetric 20% | 1 | 53.0 | 66.1 | 100.0 | 91.1 | 92.9 | 97.0 |
| Symmetric 20% | 3 | 42.9 | 52.4 | 100.0 | 91.1 | 95.8 | 95.8 |
| Class-dependent 20% | 1 | 61.9 | 67.3 | 100.0 | 88.7 | 92.9 | 95.8 |
| Class-dependent 20% | 3 | 46.4 | 64.9 | 99.4 | 92.9 | 93.5 | 92.9 |
| Symmetric 10% | 1 | 60.7 | 67.9 | 100.0 | 91.1 | 92.9 | 97.0 |
| Symmetric 10% | 3 | 50.0 | 66.1 | 100.0 | 92.9 | 92.3 | 91.7 |
| Symmetric 40% | 1 | 50.0 | 60.7 | 100.0 | 87.5 | 93.5 | 98.8 |
| Symmetric 40% | 3 | 35.1 | 51.8 | 99.4 | 84.5 | 92.3 | 95.2 |

Part 2 of 2: Accuracy minus that of the tuned run, points

| Labels | Level | A | B | AdaD. | AWD | SWD | CWD |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Clean labels | 1 | -0.06 | 0.01 | 0.00 | -0.04 | -0.01 | -0.01 |
| Clean labels | 3 | -0.38 | 0.02 | 0.00 | 0.00 | 0.01 | -0.02 |
| Symmetric 20% | 1 | -0.09 | 0.05 | 0.00 | 0.03 | 0.03 | -0.02 |
| Symmetric 20% | 3 | -0.12 | 0.03 | -0.01 | 0.06 | -0.04 | 0.03 |
| Class-dependent 20% | 1 | 0.43 | -0.07 | 0.01 | -0.03 | 0.03 | -0.03 |
| Class-dependent 20% | 3 | -0.52 | -0.04 | -0.03 | -0.03 | -0.02 | -0.06 |
| Symmetric 10% | 1 | -0.03 | -0.02 | 0.00 | 0.02 | -0.03 | -0.01 |
| Symmetric 10% | 3 | -0.16 | 0.01 | 0.00 | 0.04 | -0.05 | 0.05 |
| Symmetric 40% | 1 | -1.36 | -0.04 | 0.00 | -0.04 | 0.02 | 0.02 |
| Symmetric 40% | 3 | 0.59 | -0.17 | -0.04 | -0.23 | -0.12 | -0.05 |

Notes. Each cell covers 168 runs (28 data sets, three splits, two seeds). These runs served no tuning and enter no test; differences are means over the data sets. AdaD.: AdaDecay.

## Generalized cross-entropy at the preset settings

The contrast between cross-entropy and generalized cross-entropy (GCE) is split into its parts on clean labels and under noise in [Table R12](#table-r12). The share of the wrong labels that each rule learned is in [Table R13](#table-r13), and the calibration error of each rule under both losses in [Table R14](#table-r14). All values are descriptive.

### Table R12

**Parts of the contrast between cross-entropy and GCE.**

| Quantity | Mean | 95% interval | Positive |
| :--- | ---: | ---: | ---: |
| **A and B minus the published rules, accuracy in points** | | | |
| Cross-entropy, clean | -0.82 | [-1.68, -0.10] | 9/28 |
| GCE, clean | -0.86 | [-1.47, -0.31] | 9/28 |
| Cross-entropy minus GCE, clean | 0.04 | [-0.35, 0.35] | 18/28 |
| Cross-entropy, noisy | 0.81 | [-0.05, 1.86] | 16/28 |
| GCE, noisy | -0.56 | [-1.24, 0.08] | 10/28 |
| Cross-entropy minus GCE, noisy | 1.37 | [0.74, 2.12] | 25/28 |
| **Loss of accuracy through noise in a network without decay, in points** | | | |
| Cross-entropy | 3.94 | [2.78, 5.28] | 28/28 |
| GCE | 1.51 | [0.91, 2.12] | 25/28 |
| **Interaction as a share of this loss, a ratio** | | | |
| Cross-entropy | 0.42 | [0.29, 0.52] |  |
| GCE | 0.20 | [0.08, 0.28] |  |
| **Total decay with GCE divided by that with cross-entropy, median of 252 pairs of runs** | | | |
| Rule A, clean | 1.10 |  |  |
| Rule A, noisy | 1.24 |  |  |
| Rule B, clean | 1.07 |  |  |
| Rule B, noisy | 1.41 |  |  |

Notes. All rules at the preset settings, 28 data sets. The last two groups of rows give a ratio of means and a median in place of a mean.

### Table R13

**Share of the wrong labels that the networks learned, in percent.**

| Rule | Cross-entropy: Noisy | Cross-entropy: Clean | Cross-entropy: Excess | GCE: Noisy | GCE: Clean | GCE: Excess |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| No decay | 33.7 | 9.0 | 24.7 | 23.8 | 10.0 | 13.7 |
| Constant | 26.0 | 12.0 | 14.0 | 19.8 | 12.4 | 7.5 |
| A | 23.0 | 11.4 | 11.5 | 20.0 | 11.9 | 8.1 |
| B | 20.1 | 12.9 | 7.1 | 18.5 | 13.3 | 5.2 |
| AdaDecay | 26.3 | 11.8 | 14.4 | 20.1 | 12.2 | 7.8 |
| AWD | 33.5 | 8.9 | 24.6 | 23.8 | 10.0 | 13.7 |
| SWD | 31.8 | 9.5 | 22.3 | 22.7 | 10.6 | 12.1 |
| CWD | 28.8 | 10.8 | 18.0 | 21.4 | 11.4 | 10.0 |

Notes. Training rows that receive a wrong label in the noisy condition: share for which the network predicts exactly this label after noisy training and after clean training; excess is the difference. Constant: the constant 1.

### Table R14

**Calibration error of every rule with cross-entropy (CE) and with GCE.**

| Rule | Clean training: CE | Clean training: GCE | Clean training: Diff. | Clean training: 95% interval | Noisy training: CE | Noisy training: GCE | Noisy training: Diff. | Noisy training: 95% interval |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| No decay | 0.058 | 0.139 | 0.081 | [0.055, 0.109] | 0.132 | 0.129 | -0.003 | [-0.048, 0.042] |
| Constant | 0.035 | 0.102 | 0.066 | [0.042, 0.092] | 0.136 | 0.081 | -0.056 | [-0.098, -0.013] |
| A | 0.043 | 0.104 | 0.062 | [0.037, 0.088] | 0.141 | 0.086 | -0.055 | [-0.099, -0.010] |
| B | 0.053 | 0.103 | 0.050 | [0.026, 0.076] | 0.156 | 0.084 | -0.072 | [-0.115, -0.028] |
| AdaDecay | 0.035 | 0.104 | 0.068 | [0.045, 0.094] | 0.134 | 0.084 | -0.050 | [-0.093, -0.008] |
| AWD | 0.058 | 0.139 | 0.081 | [0.055, 0.110] | 0.133 | 0.130 | -0.003 | [-0.048, 0.042] |
| SWD | 0.051 | 0.127 | 0.076 | [0.052, 0.103] | 0.132 | 0.115 | -0.017 | [-0.061, 0.028] |
| CWD | 0.040 | 0.116 | 0.076 | [0.052, 0.104] | 0.132 | 0.101 | -0.031 | [-0.076, 0.014] |

Notes. Preset settings, clean test labels, 15 bins, lower is better; difference: GCE minus cross-entropy, mean over 28 data sets. Constant: the constant 1.

## Reference methods and other searches

Tests on GCE and early stopping are in [Table R15](#table-r15). The reference R is examined in [Table R16](#table-r16), the calibration errors of the compared networks are in [Table R17](#table-r17), and other searches in [Table R18](#table-r18).

### Table R15

**Generalized cross-entropy and early stopping minus the jointly searched constant, accuracy in points.**

| Quantity | Mean | 95% interval | Positive | Raw p | Holm p | Result |
| :--- | ---: | ---: | ---: | ---: | ---: | --- |
| **Methods minus the jointly searched constant, accuracy in points, Holm over 8** | | | | | | |
| GCE, searched constant, clean | -0.28 | [-0.68, 0.09] | 11/28 | 0.174 | 0.570 | not shown |
| GCE, searched constant, noisy | 0.56 | [0.15, 0.98] | 20/28 | 0.012 | 0.058 | not shown |
| GCE, constant 1, clean | -1.04 | [-1.86, -0.36] | 9/28 | 0.005 | 0.028 | shown |
| GCE, constant 1, noisy | -0.33 | [-0.97, 0.25] | 13/28 | 0.312 | 0.623 | not shown |
| GCE, constant 3, clean | -2.34 | [-3.51, -1.31] | 4/28 | 2.9e-5 | 0.00023 | shown |
| GCE, constant 3, noisy | -1.50 | [-2.40, -0.65] | 9/28 | 0.002 | 0.012 | shown |
| Early stopping without decay, clean | -0.10 | [-0.23, 0.03] | 9/28 | 0.143 | 0.570 | not shown |
| Early stopping without decay, noisy | -0.03 | [-0.35, 0.32] | 14/28 | 0.851 | 0.851 | not shown |

Notes. The means and intervals are those of Table 8 of the article, here with raw p-values and numbers of data sets.

### Table R16

**Reference R and averaged weights, accuracy in points.**

| Quantity | Mean | 95% interval | Positive | 90% t interval | p | Result |
| :--- | ---: | ---: | ---: | ---: | ---: | --- |
| **Four conditions for R as a simple reference, one-sided t tests** | | | | | | |
| Above 0: R minus its own last weights, noisy | 0.63 | [0.39, 0.87] | 24/28 | [0.42, 0.85] | 1.6e-5 | met |
| Above 0: R minus the same with cross-entropy, noisy | 0.83 | [0.23, 1.59] | 22/28 | [0.23, 1.44] | 0.013 | met |
| Above -0.5: R minus averaged searched constant, clean | -1.24 | [-2.12, -0.52] | 5/28 | [-1.96, -0.52] | 0.955 | not met |
| Above -0.5: R minus averaged searched constant, noisy | -0.67 | [-1.25, -0.14] | 11/28 | [-1.16, -0.18] | 0.717 | not met |
| **R minus networks with their last weights, sign-flip tests with raw p, no claim** | | | | | | |
| Jointly searched constant, clean | -0.74 | [-1.59, -0.03] | 11/28 |  | 0.085 |  |
| Jointly searched constant, noisy | 0.30 | [-0.24, 0.81] | 18/28 |  | 0.292 |  |
| Rule A, preset settings, clean | -0.01 | [-0.45, 0.36] | 14/28 |  | 0.977 |  |
| Rule A, preset settings, noisy | 1.19 | [0.74, 1.64] | 23/28 |  | 2.3e-5 |  |
| Rule B, preset settings, clean | 1.06 | [0.55, 1.64] | 24/28 |  | 4.0e-5 |  |
| Rule B, preset settings, noisy | 1.53 | [1.11, 1.98] | 27/28 |  | 6.0e-8 |  |
| **Averaged weights minus the last weights of the same training, descriptive** | | | | | | |
| No decay, clean | 0.38 | [0.21, 0.55] | 23/28 |  |  |  |
| No decay, noisy | 0.95 | [0.70, 1.20] | 27/28 |  |  |  |
| Constant 1, clean | 0.44 | [0.28, 0.61] | 23/28 |  |  |  |
| Constant 1, noisy | 0.93 | [0.69, 1.17] | 26/28 |  |  |  |
| Rule A, preset settings, clean | 0.50 | [0.38, 0.64] | 26/28 |  |  |  |
| Rule A, preset settings, noisy | 1.02 | [0.83, 1.20] | 28/28 |  |  |  |
| Rule B, preset settings, clean | 0.47 | [0.31, 0.62] | 26/28 |  |  |  |
| Rule B, preset settings, noisy | 0.98 | [0.79, 1.17] | 28/28 |  |  |  |
| Jointly searched constant, clean | 0.36 | [0.22, 0.54] | 25/28 |  |  |  |
| Jointly searched constant, noisy | 0.85 | [0.64, 1.07] | 27/28 |  |  |  |

Notes. R combines GCE, the constant 1, the learning rate 0.003, and averaged weights; averaged searched constant: the constant that was searched and evaluated with averaged weights. R would be recommended as a simple reference only if all four conditions were met, and two were not. The calibration errors stand in [Table R17](#table-r17).

### Table R17

**Calibration error of the compared networks after clean and after noisy training.**

| Networks | Clean training: First | Clean training: Second | Clean training: Diff. | Clean training: 95% interval | Noisy training: First | Noisy training: Second | Noisy training: Diff. | Noisy training: 95% interval |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **First: method; second: jointly searched constant with cross-entropy** | | | | | | | | |
| GCE, searched constant | 0.108 | 0.034 | 0.074 | [0.050, 0.099] | 0.088 | 0.152 | -0.064 | [-0.107, -0.020] |
| GCE, constant 1 | 0.102 | 0.034 | 0.067 | [0.045, 0.091] | 0.081 | 0.152 | -0.072 | [-0.118, -0.027] |
| GCE, constant 3 | 0.090 | 0.034 | 0.056 | [0.038, 0.075] | 0.065 | 0.152 | -0.087 | [-0.126, -0.050] |
| Early stopping without decay | 0.030 | 0.034 | -0.004 | [-0.008, -0.001] | 0.133 | 0.152 | -0.019 | [-0.034, -0.007] |
| **First: R; second: the named network** | | | | | | | | |
| Its own last weights | 0.097 | 0.102 | -0.005 | [-0.008, -0.002] | 0.073 | 0.081 | -0.008 | [-0.012, -0.004] |
| The same with cross-entropy | 0.097 | 0.033 | 0.064 | [0.040, 0.089] | 0.073 | 0.143 | -0.070 | [-0.111, -0.029] |
| Searched constant, averaged weights | 0.097 | 0.029 | 0.068 | [0.045, 0.092] | 0.073 | 0.152 | -0.079 | [-0.121, -0.038] |
| Searched constant, last weights | 0.097 | 0.034 | 0.063 | [0.042, 0.085] | 0.073 | 0.152 | -0.080 | [-0.124, -0.037] |
| Constant 1, last weights | 0.097 | 0.035 | 0.061 | [0.039, 0.086] | 0.073 | 0.136 | -0.063 | [-0.104, -0.023] |
| Rule A, preset settings | 0.097 | 0.043 | 0.054 | [0.029, 0.080] | 0.073 | 0.141 | -0.068 | [-0.111, -0.025] |
| Rule B, preset settings | 0.097 | 0.053 | 0.044 | [0.013, 0.075] | 0.073 | 0.156 | -0.083 | [-0.132, -0.035] |

Notes. Error on clean test labels, 15 bins, from 0 to 1, lower is better; means over 28 data sets; difference: first minus second.

### Table R18

**Searches of one setting and the joint search without zero decay, in points.**

| Quantity | Mean | 95% interval | Positive |
| :--- | ---: | ---: | ---: |
| Interaction, search of the learning rate at the preset strength | 1.05 | [0.40, 1.82] | 18/28 |
| Interaction, search of the strength at the learning rate 0.003 | 0.00 | [-0.29, 0.27] | 12/28 |
| Interaction, joint search without the candidate zero | 0.17 | [-0.01, 0.38] | 17/28 |
| preset interaction minus this | 1.47 | [0.72, 2.34] | 22/28 |
| Accuracy of the six searched rules, without minus with the candidate zero, clean | -0.01 | [-0.05, 0.04] | 12/28 |
| The same difference, noisy | 0.02 | [-0.02, 0.07] | 10/28 |

Notes. Means over 28 data sets with 20% symmetric noise as the noisy condition. The interaction after the joint search with the candidate zero stands in Table 4 of the article.

## Noise rates, predictions, and further outcomes

The values behind Figure 4 of the article are in [Table R19](#table-r19), and the accuracy of every rule at each rate of symmetric noise is in [Table R20](#table-r20). How often strong decay leaves a network that predicts a single class is counted in [Table R21](#table-r21), and further outcomes of the plan are in [Table R22](#table-r22).

### Table R19

**Accuracy of A and B minus that of the published rules by rate of symmetric noise, in points.**

| Path | Clean labels: Mean | Clean labels: 95% interval | 10% noise: Mean | 10% noise: 95% interval | 20% noise: Mean | 20% noise: 95% interval | 40% noise: Mean | 40% noise: 95% interval |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Preset settings | -0.82 | [-1.68, -0.10] | -0.19 | [-0.96, 0.60] | 0.81 | [-0.05, 1.86] | 1.71 | [0.50, 3.36] |
| Joint search | -0.07 | [-0.27, 0.07] | 0.10 | [-0.04, 0.25] | 0.10 | [-0.15, 0.36] | -0.06 | [-0.93, 0.67] |
| Target level 1 | -0.09 | [-0.18, 0.00] | -0.06 | [-0.17, 0.06] | -0.03 | [-0.27, 0.22] | -0.26 | [-0.93, 0.33] |
| Target level 3 | -0.81 | [-1.33, -0.38] | -0.79 | [-1.40, -0.31] | -1.03 | [-1.85, -0.29] | -4.00 | [-6.17, -1.93] |

Notes. Descriptive; means over 28 data sets. A training row keeps the same wrong label at every rate at which it is corrupted.

### Table R20

**Accuracy of every rule by path and rate of symmetric noise, in percent.**

Part 1 of 2: Preset settings; Joint search

| Rule | Preset settings: 0 | Preset settings: 10 | Preset settings: 20 | Preset settings: 40 | Joint search: 0 | Joint search: 10 | Joint search: 20 | Joint search: 40 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Constant | 81.45 | 80.07 | 78.59 | 72.38 | 82.11 | 80.89 | 80.06 | 74.49 |
| A | 81.38 | 80.38 | 79.16 | 72.21 | 82.09 | 81.16 | 79.90 | 73.83 |
| B | 80.31 | 79.51 | 78.83 | 72.15 | 81.95 | 81.16 | 80.23 | 74.11 |
| AdaDecay | 81.44 | 80.10 | 78.53 | 72.31 | 82.08 | 81.16 | 80.05 | 74.79 |
| AWD | 81.64 | 79.89 | 77.71 | 68.51 | 82.13 | 81.14 | 80.08 | 74.26 |
| SWD | 81.78 | 80.22 | 78.08 | 69.90 | 82.02 | 81.17 | 80.18 | 73.61 |
| CWD | 81.82 | 80.32 | 78.42 | 71.15 | 82.10 | 80.79 | 79.52 | 73.48 |
| No decay | 81.64 | 79.90 | 77.70 | 68.44 |  |  |  |  |

Part 2 of 2: Target level 1; Target level 3

| Rule | Target level 1: 0 | Target level 1: 10 | Target level 1: 20 | Target level 1: 40 | Target level 3: 0 | Target level 3: 10 | Target level 3: 20 | Target level 3: 40 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Constant | 81.45 | 80.07 | 78.59 | 72.38 | 80.08 | 79.00 | 77.97 | 72.58 |
| A | 81.32 | 79.92 | 78.30 | 71.60 | 78.95 | 77.63 | 75.94 | 64.41 |
| B | 81.39 | 80.08 | 78.74 | 72.76 | 79.89 | 78.92 | 77.97 | 72.86 |
| AdaDecay | 81.23 | 79.92 | 78.54 | 72.64 | 79.47 | 78.54 | 77.67 | 72.74 |
| AWD | 81.39 | 80.02 | 78.62 | 72.70 | 80.05 | 78.90 | 77.91 | 72.66 |
| SWD | 81.47 | 80.09 | 78.49 | 72.31 | 80.18 | 79.16 | 78.05 | 72.41 |
| CWD | 81.71 | 80.19 | 78.54 | 72.12 | 81.20 | 79.67 | 78.28 | 72.74 |
| No decay |  |  |  |  |  |  |  |  |

Notes. Means over 28 data sets on clean test labels; 0 to 40: percent of wrong training labels. The constant is 1 at the preset settings, a searched value after the joint search, and 1 and 3 at the two target levels. Networks without decay used the learning rate 0.003.

### Table R21

**Predicted classes of the six tuned rules for all cells and for the thirds with the shortest and the longest training.**

Part 1 of 2: One class, %; Most frequent class, %

| Path | One class, %: All | One class, %: Short | One class, %: Long | Most frequent class, %: All | Most frequent class, %: Short | Most frequent class, %: Long |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Clean labels** | | | | | | |
| Preset settings | 0.0 | 0.0 | 0.0 | 50.0 | 44.8 | 57.4 |
| Search of the rate | 0.1 | 0.0 | 0.4 | 50.3 | 45.0 | 57.9 |
| Search of the strength | 0.0 | 0.0 | 0.0 | 50.2 | 44.8 | 58.2 |
| Joint search | 0.1 | 0.0 | 0.0 | 50.1 | 44.9 | 57.7 |
| Target level 1 | 0.0 | 0.0 | 0.0 | 50.9 | 44.6 | 59.5 |
| Target level 3 | 1.3 | 0.0 | 4.0 | 52.6 | 45.6 | 62.0 |
| **Symmetric 20%** | | | | | | |
| Preset settings | 0.0 | 0.0 | 0.0 | 50.2 | 43.9 | 58.2 |
| Search of the rate | 0.4 | 0.0 | 1.2 | 50.4 | 43.9 | 58.9 |
| Search of the strength | 1.1 | 1.0 | 1.6 | 51.4 | 46.6 | 58.9 |
| Joint search | 0.8 | 0.6 | 0.8 | 51.1 | 46.3 | 58.3 |
| Target level 1 | 0.0 | 0.0 | 0.0 | 51.1 | 44.0 | 60.0 |
| Target level 3 | 2.3 | 0.0 | 6.9 | 53.7 | 46.0 | 63.7 |
| **Class-dependent 20%** | | | | | | |
| Preset settings | 0.1 | 0.0 | 0.4 | 55.6 | 46.7 | 66.5 |
| Search of the rate | 2.4 | 0.0 | 7.1 | 56.7 | 47.8 | 68.9 |
| Search of the strength | 6.3 | 1.8 | 16.5 | 58.1 | 49.4 | 71.4 |
| Joint search | 4.8 | 0.6 | 11.9 | 58.3 | 49.1 | 71.7 |
| Target level 1 | 3.6 | 0.0 | 10.9 | 57.3 | 46.4 | 70.8 |
| Target level 3 | 6.3 | 0.0 | 18.1 | 60.7 | 49.3 | 75.3 |
| **Symmetric 10%** | | | | | | |
| Preset settings | 0.0 | 0.0 | 0.0 | 49.9 | 43.9 | 57.9 |
| Search of the rate | 0.0 | 0.0 | 0.0 | 50.2 | 44.4 | 58.3 |
| Search of the strength | 0.0 | 0.0 | 0.0 | 50.4 | 45.7 | 57.6 |
| Joint search | 0.5 | 1.0 | 0.4 | 50.5 | 45.9 | 57.8 |
| Target level 1 | 0.0 | 0.0 | 0.0 | 50.8 | 43.9 | 59.4 |
| Target level 3 | 1.3 | 0.0 | 3.8 | 52.6 | 45.2 | 61.8 |
| **Symmetric 40%** | | | | | | |
| Preset settings | 0.0 | 0.0 | 0.0 | 49.7 | 42.4 | 58.5 |
| Search of the rate | 0.7 | 0.0 | 2.0 | 51.3 | 43.3 | 61.1 |
| Search of the strength | 2.8 | 2.2 | 6.2 | 53.2 | 47.3 | 62.7 |
| Joint search | 2.0 | 0.2 | 4.8 | 53.1 | 45.6 | 63.5 |
| Target level 1 | 0.7 | 0.0 | 2.0 | 52.5 | 42.8 | 63.9 |
| Target level 3 | 9.5 | 0.0 | 19.2 | 58.2 | 46.6 | 71.2 |

Part 2 of 2: Gain, points; Agreement, %

| Path | Gain, points: All | Gain, points: Short | Gain, points: Long | Agreement, %: All | Agreement, %: Short | Agreement, %: Long |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Clean labels** | | | | | | |
| Preset settings | 34.4 | 42.7 | 21.1 | 92.5 | 94.7 | 88.2 |
| Search of the rate | 34.6 | 42.7 | 21.3 | 92.8 | 94.2 | 89.1 |
| Search of the strength | 35.1 | 43.3 | 22.1 | 95.7 | 97.0 | 93.4 |
| Joint search | 35.1 | 43.2 | 22.3 | 95.4 | 95.6 | 94.1 |
| Target level 1 | 34.5 | 43.1 | 20.8 | 96.2 | 97.5 | 94.0 |
| Target level 3 | 33.0 | 41.7 | 19.2 | 94.5 | 95.3 | 92.2 |
| **Symmetric 20%** | | | | | | |
| Preset settings | 31.5 | 38.0 | 18.7 | 90.2 | 91.6 | 86.1 |
| Search of the rate | 32.1 | 38.9 | 19.3 | 91.0 | 92.4 | 86.6 |
| Search of the strength | 32.8 | 39.9 | 20.3 | 92.8 | 92.9 | 90.9 |
| Joint search | 33.0 | 40.5 | 20.4 | 93.0 | 93.4 | 91.1 |
| Target level 1 | 31.6 | 38.1 | 18.7 | 94.2 | 94.6 | 91.6 |
| Target level 3 | 30.7 | 38.2 | 17.8 | 92.6 | 92.6 | 90.3 |
| **Class-dependent 20%** | | | | | | |
| Preset settings | 29.6 | 35.9 | 17.2 | 89.8 | 90.7 | 86.7 |
| Search of the rate | 29.9 | 36.6 | 17.3 | 90.8 | 91.6 | 88.6 |
| Search of the strength | 30.0 | 36.9 | 17.5 | 94.2 | 93.0 | 94.5 |
| Joint search | 30.1 | 37.4 | 17.5 | 93.4 | 92.8 | 93.7 |
| Target level 1 | 29.4 | 36.2 | 16.5 | 94.4 | 94.7 | 92.6 |
| Target level 3 | 27.9 | 35.7 | 14.6 | 93.6 | 92.4 | 93.9 |
| **Symmetric 10%** | | | | | | |
| Preset settings | 33.1 | 40.5 | 20.1 | 91.4 | 93.2 | 87.3 |
| Search of the rate | 33.5 | 41.0 | 20.4 | 92.0 | 93.5 | 87.8 |
| Search of the strength | 34.0 | 41.6 | 21.3 | 94.5 | 94.1 | 93.1 |
| Joint search | 34.1 | 41.7 | 21.6 | 94.0 | 94.1 | 92.3 |
| Target level 1 | 33.1 | 40.7 | 19.9 | 95.5 | 96.1 | 93.4 |
| Target level 3 | 31.9 | 40.0 | 18.6 | 94.0 | 94.4 | 91.7 |
| **Symmetric 40%** | | | | | | |
| Preset settings | 24.1 | 28.2 | 13.6 | 83.8 | 86.3 | 79.9 |
| Search of the rate | 25.5 | 30.3 | 14.3 | 84.2 | 87.3 | 79.4 |
| Search of the strength | 26.7 | 31.9 | 14.9 | 86.5 | 86.7 | 82.2 |
| Joint search | 27.1 | 32.7 | 15.1 | 86.3 | 88.4 | 82.1 |
| Target level 1 | 25.4 | 28.6 | 13.9 | 89.1 | 89.8 | 85.2 |
| Target level 3 | 24.4 | 29.9 | 12.8 | 86.1 | 87.4 | 84.4 |

Notes. One class: networks that predict one class for all test rows; most frequent class: mean share of the most frequent prediction; gain: accuracy minus the share of the largest class; agreement: share of test rows for which two of the six rules predict the same class. The thirds are cut by the number of training steps. Every network was scored by its own predictions.

### Table R22

**Further outcomes and the fit of the training labels, means over 28 data sets.**

Part 1 of 2: Clean training

| Rule | Bal. | ECE | NLL | Conf. | Logit | Corr. |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Preset settings** | | | | | | |
| No decay | 79.97 | 0.058 | 0.481 | 86.8 | 5.46 | 88.2 |
| Constant | 78.82 | 0.035 | 0.421 | 81.6 | 2.35 | 84.4 |
| A | 78.16 | 0.043 | 0.425 | 81.2 | 2.20 | 84.7 |
| B | 75.87 | 0.053 | 0.458 | 77.5 | 1.59 | 82.5 |
| AdaDecay | 78.95 | 0.035 | 0.421 | 81.9 | 2.66 | 84.6 |
| AWD | 79.99 | 0.058 | 0.478 | 86.8 | 5.43 | 88.2 |
| SWD | 80.09 | 0.051 | 0.451 | 86.0 | 4.43 | 87.6 |
| CWD | 79.92 | 0.040 | 0.427 | 84.3 | 3.64 | 86.1 |
| **Joint search** | | | | | | |
| Constant | 80.43 | 0.034 | 0.408 | 84.1 | 4.99 | 85.6 |
| A | 80.35 | 0.034 | 0.411 | 84.1 | 4.65 | 85.8 |
| B | 80.18 | 0.030 | 0.402 | 83.7 | 4.54 | 85.2 |
| AdaDecay | 80.33 | 0.031 | 0.404 | 83.8 | 5.01 | 85.4 |
| AWD | 80.40 | 0.034 | 0.415 | 83.8 | 5.10 | 85.6 |
| SWD | 80.26 | 0.034 | 0.412 | 84.1 | 4.63 | 85.6 |
| CWD | 80.40 | 0.035 | 0.424 | 84.1 | 4.84 | 85.5 |
| **Target level 1** | | | | | | |
| Constant | 78.82 | 0.035 | 0.421 | 81.6 | 2.35 | 84.4 |
| A | 78.59 | 0.037 | 0.420 | 80.9 | 2.23 | 84.1 |
| B | 78.68 | 0.037 | 0.421 | 81.0 | 2.17 | 84.2 |
| AdaDecay | 78.45 | 0.035 | 0.424 | 81.2 | 2.49 | 84.0 |
| AWD | 78.67 | 0.035 | 0.422 | 81.4 | 2.52 | 84.1 |
| SWD | 78.92 | 0.038 | 0.423 | 82.0 | 2.37 | 84.7 |
| CWD | 79.64 | 0.034 | 0.420 | 83.1 | 3.17 | 85.1 |
| **Target level 3** | | | | | | |
| Constant | 75.91 | 0.050 | 0.454 | 77.1 | 1.60 | 81.8 |
| A | 74.66 | 0.055 | 0.468 | 75.0 | 1.45 | 80.6 |
| B | 75.60 | 0.050 | 0.457 | 76.7 | 1.65 | 81.6 |
| AdaDecay | 75.05 | 0.055 | 0.469 | 75.8 | 1.76 | 81.0 |
| AWD | 75.98 | 0.046 | 0.450 | 77.4 | 1.71 | 81.8 |
| SWD | 76.10 | 0.050 | 0.454 | 77.4 | 1.62 | 82.0 |
| CWD | 78.65 | 0.033 | 0.423 | 81.3 | 2.74 | 83.6 |

Part 2 of 2: Noisy training

| Rule | Bal. | ECE | NLL | Conf. | Logit | Corr. | Wrong | True |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Preset settings** | | | | | | | | |
| No decay | 75.48 | 0.132 | 0.621 | 73.6 | 1.24 | 86.6 | 33.7 | 62.5 |
| Constant | 75.20 | 0.136 | 0.571 | 67.6 | 0.80 | 83.0 | 26.0 | 69.6 |
| A | 75.59 | 0.141 | 0.559 | 67.2 | 0.73 | 83.8 | 23.0 | 72.2 |
| B | 74.53 | 0.156 | 0.588 | 64.7 | 0.66 | 82.4 | 20.1 | 74.6 |
| AdaDecay | 75.13 | 0.134 | 0.571 | 68.0 | 0.82 | 83.2 | 26.3 | 69.3 |
| AWD | 75.50 | 0.133 | 0.620 | 73.6 | 1.24 | 86.6 | 33.5 | 62.6 |
| SWD | 75.78 | 0.132 | 0.602 | 72.5 | 1.15 | 86.0 | 31.8 | 64.4 |
| CWD | 75.75 | 0.132 | 0.575 | 70.5 | 0.98 | 84.6 | 28.8 | 67.1 |
| **Joint search** | | | | | | | | |
| Constant | 77.28 | 0.152 | 0.557 | 65.6 | 0.69 | 82.3 | 17.2 | 78.3 |
| A | 77.03 | 0.148 | 0.549 | 66.2 | 0.70 | 82.7 | 18.1 | 77.4 |
| B | 77.56 | 0.149 | 0.547 | 66.3 | 0.70 | 82.8 | 17.7 | 77.9 |
| AdaDecay | 77.22 | 0.151 | 0.553 | 65.7 | 0.69 | 82.3 | 17.5 | 77.9 |
| AWD | 77.59 | 0.151 | 0.552 | 66.0 | 0.70 | 82.8 | 18.3 | 77.3 |
| SWD | 77.52 | 0.148 | 0.549 | 66.3 | 0.70 | 82.6 | 17.4 | 78.1 |
| CWD | 77.05 | 0.142 | 0.553 | 67.0 | 0.74 | 82.7 | 19.9 | 75.5 |
| **Target level 1** | | | | | | | | |
| Constant | 75.20 | 0.136 | 0.571 | 67.6 | 0.80 | 83.0 | 26.0 | 69.6 |
| A | 74.83 | 0.143 | 0.577 | 66.1 | 0.74 | 82.4 | 25.7 | 69.8 |
| B | 75.22 | 0.139 | 0.568 | 66.8 | 0.75 | 82.8 | 25.1 | 70.4 |
| AdaDecay | 74.95 | 0.137 | 0.572 | 67.1 | 0.78 | 82.7 | 25.3 | 70.1 |
| AWD | 75.22 | 0.137 | 0.571 | 67.1 | 0.79 | 82.7 | 25.5 | 70.0 |
| SWD | 75.17 | 0.138 | 0.576 | 68.1 | 0.83 | 83.3 | 26.5 | 69.1 |
| CWD | 75.61 | 0.134 | 0.574 | 69.0 | 0.89 | 83.7 | 26.9 | 68.9 |
| **Target level 3** | | | | | | | | |
| Constant | 73.38 | 0.162 | 0.608 | 62.8 | 0.62 | 80.4 | 20.6 | 73.8 |
| A | 71.04 | 0.166 | 0.637 | 60.1 | 0.55 | 78.0 | 21.2 | 72.6 |
| B | 73.37 | 0.166 | 0.613 | 62.0 | 0.59 | 80.2 | 19.5 | 74.7 |
| AdaDecay | 72.86 | 0.165 | 0.617 | 62.0 | 0.61 | 79.8 | 19.8 | 74.2 |
| AWD | 73.25 | 0.163 | 0.611 | 62.3 | 0.61 | 80.2 | 20.5 | 73.8 |
| SWD | 73.52 | 0.160 | 0.605 | 63.4 | 0.64 | 80.6 | 20.9 | 73.5 |
| CWD | 74.75 | 0.141 | 0.584 | 66.4 | 0.77 | 81.9 | 24.6 | 70.7 |

Notes. Bal.: balanced accuracy, %; NLL: negative log-likelihood; Conf.: mean largest predicted probability, %; Logit: root of the mean squared logit after the mean of every row is subtracted, on clean test rows. Corr.: training rows with a correct label that are predicted correctly, %; Wrong, True: training rows with a wrong label for which the network predicts this label or the true one, %.

## Choices of the searches and records of the runs

The choices of the searches are counted in [Table R23](#table-r23), the usable candidates and the largest decay that they delivered are in [Table R24](#table-r24), and the winners that a stricter condition would have lost are in [Table R25](#table-r25). The trainings of all nine settings are described in [Table R26](#table-r26), where the decay factor of a step is one minus the learning rate times the coefficient. How three methods distribute their decay over the layers is shown in [Table R27](#table-r27).

### Table R23

**Choices of the four searches, counted over 84 selections per rule.**

Part 1 of 3: Rate only; Strength only

| Rule | Rate only: Ties | Rate only: Low | Rate only: High | Rate only: Other | Strength only: Ties | Strength only: Weak | Strength only: Strong | Strength only: Other |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Clean labels** | | | | | | | | |
| Constant | 9 | 47 | 20 | 0 | 24 | 20 | 0 | 0 |
| A | 7 | 32 | 24 | 0 | 16 | 28 | 0 | 0 |
| B | 5 | 29 | 34 | 0 | 10 | 25 | 1 | 0 |
| AdaDecay | 12 | 49 | 15 | 0 | 13 | 27 | 0 | 0 |
| AWD | 12 | 42 | 24 | 0 | 16 | 23 | 0 | 0 |
| SWD | 11 | 30 | 23 | 0 | 18 | 20 | 0 | 0 |
| CWD | 11 | 38 | 19 | 0 | 15 | 16 | 1 | 0 |
| CPR |  |  |  |  | 27 | 21 | 5 | 0 |
| Constant, GCE |  |  |  |  |  |  |  |  |
| **Symmetric 20%** | | | | | | | | |
| Constant | 3 | 41 | 19 | 10 | 16 | 14 | 1 | 28 |
| A | 6 | 28 | 33 | 18 | 8 | 10 | 1 | 24 |
| B | 7 | 34 | 21 | 18 | 9 | 12 | 1 | 35 |
| AdaDecay | 7 | 41 | 14 | 11 | 13 | 13 | 1 | 30 |
| AWD | 7 | 42 | 16 | 16 | 13 | 16 | 3 | 21 |
| SWD | 9 | 33 | 25 | 18 | 11 | 10 | 0 | 29 |
| CWD | 12 | 37 | 22 | 17 | 9 | 9 | 8 | 25 |
| CPR |  |  |  |  | 16 | 10 | 14 | 33 |
| Constant, GCE |  |  |  |  |  |  |  |  |
| **Class-dependent 20%** | | | | | | | | |
| Constant | 7 | 42 | 18 | 25 | 18 | 12 | 0 | 45 |
| A | 7 | 26 | 28 | 32 | 16 | 17 | 0 | 36 |
| B | 8 | 35 | 26 | 36 | 13 | 17 | 2 | 43 |
| AdaDecay | 3 | 39 | 24 | 34 | 13 | 18 | 1 | 41 |
| AWD | 5 | 40 | 20 | 23 | 9 | 13 | 4 | 45 |
| SWD | 5 | 35 | 28 | 33 | 14 | 15 | 0 | 38 |
| CWD | 3 | 33 | 23 | 24 | 17 | 14 | 8 | 42 |
| CPR |  |  |  |  | 18 | 11 | 9 | 53 |
| **Symmetric 10%** | | | | | | | | |
| Constant | 6 | 39 | 15 | 13 | 16 | 15 | 0 | 17 |
| A | 6 | 33 | 18 | 16 | 17 | 19 | 0 | 18 |
| B | 4 | 33 | 24 | 10 | 16 | 21 | 0 | 24 |
| AdaDecay | 5 | 42 | 13 | 8 | 12 | 25 | 0 | 18 |
| AWD | 7 | 41 | 17 | 15 | 14 | 14 | 2 | 18 |
| SWD | 4 | 39 | 17 | 17 | 12 | 14 | 0 | 15 |
| CWD | 4 | 31 | 24 | 23 | 15 | 15 | 7 | 34 |
| CPR |  |  |  |  | 20 | 14 | 7 | 24 |
| **Symmetric 40%** | | | | | | | | |
| Constant | 7 | 34 | 22 | 30 | 8 | 6 | 2 | 47 |
| A | 5 | 29 | 25 | 32 | 6 | 10 | 1 | 35 |
| B | 6 | 31 | 29 | 34 | 6 | 8 | 9 | 43 |
| AdaDecay | 6 | 39 | 24 | 24 | 7 | 12 | 2 | 47 |
| AWD | 3 | 40 | 24 | 35 | 8 | 12 | 3 | 43 |
| SWD | 3 | 30 | 31 | 37 | 9 | 7 | 0 | 40 |
| CWD | 5 | 36 | 25 | 39 | 14 | 9 | 6 | 38 |
| CPR |  |  |  |  | 14 | 7 | 10 | 58 |

Part 2 of 3: Joint search

| Rule | Ties | Weak | Strong | Low | High | Other |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Clean labels** | | | | | | |
| Constant | 22 | 22 | 0 | 29 | 28 | 0 |
| A | 19 | 24 | 0 | 31 | 32 | 0 |
| B | 16 | 27 | 2 | 28 | 32 | 0 |
| AdaDecay | 23 | 36 | 0 | 30 | 23 | 0 |
| AWD | 21 | 24 | 2 | 28 | 31 | 0 |
| SWD | 18 | 21 | 0 | 24 | 32 | 0 |
| CWD | 24 | 17 | 3 | 24 | 35 | 0 |
| CPR | 24 | 19 | 6 | 27 | 39 | 0 |
| Constant, GCE | 19 | 28 | 0 | 27 | 33 | 0 |
| **Symmetric 20%** | | | | | | |
| Constant | 15 | 10 | 3 | 38 | 22 | 34 |
| A | 16 | 13 | 2 | 34 | 24 | 42 |
| B | 13 | 16 | 1 | 35 | 24 | 34 |
| AdaDecay | 16 | 16 | 2 | 41 | 19 | 39 |
| AWD | 23 | 18 | 2 | 43 | 19 | 44 |
| SWD | 20 | 14 | 0 | 29 | 26 | 38 |
| CWD | 11 | 11 | 11 | 30 | 17 | 38 |
| CPR | 20 | 7 | 8 | 21 | 29 | 53 |
| Constant, GCE | 21 | 17 | 0 | 37 | 22 | 37 |
| **Class-dependent 20%** | | | | | | |
| Constant | 20 | 12 | 0 | 34 | 24 | 58 |
| A | 16 | 16 | 0 | 25 | 28 | 56 |
| B | 17 | 14 | 1 | 32 | 24 | 58 |
| AdaDecay | 14 | 21 | 0 | 35 | 20 | 54 |
| AWD | 14 | 13 | 1 | 33 | 19 | 61 |
| SWD | 18 | 19 | 0 | 26 | 28 | 56 |
| CWD | 16 | 12 | 5 | 22 | 27 | 57 |
| CPR | 20 | 10 | 8 | 24 | 30 | 64 |
| **Symmetric 10%** | | | | | | |
| Constant | 15 | 12 | 2 | 32 | 22 | 28 |
| A | 22 | 23 | 0 | 33 | 16 | 26 |
| B | 17 | 23 | 1 | 30 | 20 | 29 |
| AdaDecay | 10 | 27 | 0 | 34 | 18 | 34 |
| AWD | 20 | 14 | 3 | 34 | 17 | 33 |
| SWD | 19 | 15 | 0 | 32 | 23 | 33 |
| CWD | 10 | 13 | 6 | 27 | 29 | 32 |
| CPR | 26 | 14 | 10 | 25 | 31 | 39 |
| **Symmetric 40%** | | | | | | |
| Constant | 15 | 6 | 2 | 38 | 18 | 60 |
| A | 12 | 8 | 1 | 32 | 27 | 53 |
| B | 15 | 7 | 12 | 28 | 24 | 63 |
| AdaDecay | 9 | 12 | 1 | 42 | 16 | 61 |
| AWD | 18 | 8 | 0 | 38 | 21 | 59 |
| SWD | 12 | 9 | 0 | 40 | 21 | 54 |
| CWD | 17 | 8 | 7 | 35 | 22 | 66 |
| CPR | 18 | 7 | 13 | 18 | 40 | 63 |

Part 3 of 3: Joint search without zero

| Rule | Ties | Weak | Strong | Low | High | Other |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Clean labels** | | | | | | |
| Constant | 22 | 33 | 0 | 29 | 27 | 0 |
| A | 16 | 40 | 0 | 31 | 32 | 0 |
| B | 9 | 49 | 2 | 26 | 30 | 0 |
| AdaDecay | 19 | 54 | 0 | 31 | 20 | 0 |
| AWD | 17 | 34 | 2 | 30 | 32 | 0 |
| SWD | 21 | 34 | 0 | 23 | 29 | 0 |
| CWD | 24 | 27 | 3 | 26 | 32 | 0 |
| CPR | 22 | 26 | 6 | 28 | 37 | 0 |
| Constant, GCE |  |  |  |  |  |  |
| **Symmetric 20%** | | | | | | |
| Constant | 14 | 18 | 3 | 40 | 22 | 32 |
| A | 16 | 21 | 2 | 33 | 24 | 39 |
| B | 16 | 20 | 1 | 36 | 23 | 32 |
| AdaDecay | 18 | 29 | 2 | 43 | 16 | 36 |
| AWD | 23 | 20 | 2 | 43 | 19 | 44 |
| SWD | 22 | 23 | 0 | 30 | 24 | 40 |
| CWD | 10 | 16 | 11 | 31 | 17 | 38 |
| CPR | 18 | 19 | 8 | 21 | 30 | 50 |
| Constant, GCE |  |  |  |  |  |  |
| **Class-dependent 20%** | | | | | | |
| Constant |  |  |  |  |  |  |
| A |  |  |  |  |  |  |
| B |  |  |  |  |  |  |
| AdaDecay |  |  |  |  |  |  |
| AWD |  |  |  |  |  |  |
| SWD |  |  |  |  |  |  |
| CWD |  |  |  |  |  |  |
| CPR |  |  |  |  |  |  |
| **Symmetric 10%** | | | | | | |
| Constant |  |  |  |  |  |  |
| A |  |  |  |  |  |  |
| B |  |  |  |  |  |  |
| AdaDecay |  |  |  |  |  |  |
| AWD |  |  |  |  |  |  |
| SWD |  |  |  |  |  |  |
| CWD |  |  |  |  |  |  |
| CPR |  |  |  |  |  |  |
| **Symmetric 40%** | | | | | | |
| Constant |  |  |  |  |  |  |
| A |  |  |  |  |  |  |
| B |  |  |  |  |  |  |
| AdaDecay |  |  |  |  |  |  |
| AWD |  |  |  |  |  |  |
| SWD |  |  |  |  |  |  |
| CWD |  |  |  |  |  |  |
| CPR |  |  |  |  |  |  |

Notes. Ties: selections with more than one best candidate; Weak, Strong: the weakest or the strongest setting of the list was chosen, where the weakest is zero decay except in the last search; Low, High: the learning rate 0.001 or 0.009 was chosen. Other: with clean labels of the same validation rows, another candidate would have been chosen. The search with GCE and the search without zero were run with clean labels and 20% symmetric noise only.

### Table R24

**Usable candidates of the searches and the largest decay that a usable candidate delivered.**

Part 1 of 2: Clean labels; Symmetric 20%

| Rule | η | Clean labels: Us. | Clean labels: Med. | Clean labels: Min. | Symmetric 20%: Us. | Symmetric 20%: Med. | Symmetric 20%: Min. |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Constant | 0.001 | 9.0 | 30.0 | 30.0 | 9.0 | 30.0 | 30.0 |
| Constant | 0.003 | 9.0 | 30.0 | 30.0 | 9.0 | 30.0 | 30.0 |
| Constant | 0.009 | 9.0 | 30.0 | 30.0 | 9.0 | 30.0 | 30.0 |
| A | 0.001 | 9.0 | 63.9 | 5.52 | 9.0 | 40.9 | 4.82 |
| A | 0.003 | 8.3 | 62.6 | 6.22 | 8.3 | 60.3 | 7.63 |
| A | 0.009 | 7.7 | 11.1 | 0.21 | 7.4 | 14.3 | 0.20 |
| B | 0.001 | 9.0 | 27.9 | 2.54 | 9.0 | 23.0 | 2.84 |
| B | 0.003 | 9.0 | 23.0 | 1.57 | 9.0 | 17.8 | 1.59 |
| B | 0.009 | 8.9 | 15.2 | 0.88 | 9.0 | 13.1 | 1.07 |
| AdaDecay | 0.001 | 9.0 | 29.6 | 29.0 | 9.0 | 29.6 | 28.9 |
| AdaDecay | 0.003 | 9.0 | 29.9 | 29.1 | 9.0 | 29.8 | 29.0 |
| AdaDecay | 0.009 | 9.0 | 30.0 | 29.2 | 9.0 | 30.0 | 29.1 |
| AWD | 0.001 | 8.5 | 16.0 | 3.95 | 8.8 | 11.5 | 3.89 |
| AWD | 0.003 | 8.4 | 15.7 | 2.56 | 8.6 | 12.2 | 1.24 |
| AWD | 0.009 | 8.2 | 17.4 | 0.95 | 8.4 | 12.7 | 0.14 |
| SWD | 0.001 | 9.0 | 28.8 | 10.2 | 9.0 | 77.3 | 14.1 |
| SWD | 0.003 | 9.0 | 27.3 | 8.25 | 9.0 | 80.1 | 12.2 |
| SWD | 0.009 | 8.9 | 19.5 | 5.66 | 8.8 | 50.4 | 8.48 |
| CWD | 0.001 | 9.0 | 43.2 | 21.6 | 9.0 | 45.8 | 28.8 |
| CWD | 0.003 | 9.0 | 53.7 | 18.5 | 9.0 | 61.9 | 24.1 |
| CWD | 0.009 | 9.0 | 45.3 | 13.4 | 9.0 | 49.9 | 10.6 |
| CPR | 0.001 | 9.0 | 1.90 | 0.29 | 9.0 | 0.98 | 0.29 |
| CPR | 0.003 | 9.0 | 1.64 | 0.31 | 9.0 | 0.86 | 0.33 |
| CPR | 0.009 | 9.0 | 0.89 | 0.16 | 9.0 | 0.66 | 0.13 |
| Constant, GCE | 0.001 | 9.0 | 30.0 | 30.0 | 9.0 | 30.0 | 30.0 |
| Constant, GCE | 0.003 | 9.0 | 30.0 | 30.0 | 9.0 | 30.0 | 30.0 |
| Constant, GCE | 0.009 | 9.0 | 30.0 | 30.0 | 9.0 | 30.0 | 30.0 |

Part 2 of 2: Class-dependent 20%; Symmetric 10%; Symmetric 40%

| Rule | η | Class-dependent 20%: Us. | Class-dependent 20%: Med. | Class-dependent 20%: Min. | Symmetric 10%: Us. | Symmetric 10%: Med. | Symmetric 10%: Min. | Symmetric 40%: Us. | Symmetric 40%: Med. | Symmetric 40%: Min. |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Constant | 0.001 | 9.0 | 30.0 | 30.0 | 9.0 | 30.0 | 30.0 | 9.0 | 30.0 | 30.0 |
| Constant | 0.003 | 9.0 | 30.0 | 30.0 | 9.0 | 30.0 | 30.0 | 9.0 | 30.0 | 30.0 |
| Constant | 0.009 | 9.0 | 30.0 | 30.0 | 9.0 | 30.0 | 30.0 | 9.0 | 30.0 | 30.0 |
| A | 0.001 | 9.0 | 44.3 | 1.07 | 9.0 | 57.0 | 7.58 | 9.0 | 21.4 | 1.16 |
| A | 0.003 | 9.0 | 83.2 | 17.9 | 8.3 | 65.9 | 0.90 | 8.5 | 75.9 | 1.60 |
| A | 0.009 | 8.1 | 41.6 | 6.89 | 7.6 | 11.6 | 0.71 | 6.9 | 24.5 | 0.20 |
| B | 0.001 | 9.0 | 25.3 | 3.24 | 9.0 | 25.3 | 2.51 | 9.0 | 8.73 | 1.69 |
| B | 0.003 | 9.0 | 25.5 | 3.00 | 9.0 | 19.6 | 1.76 | 9.0 | 7.08 | 1.28 |
| B | 0.009 | 8.9 | 21.8 | 3.01 | 9.0 | 14.9 | 0.83 | 9.0 | 4.80 | 0.54 |
| AdaDecay | 0.001 | 9.0 | 29.6 | 29.0 | 9.0 | 29.6 | 29.0 | 9.0 | 29.6 | 28.8 |
| AdaDecay | 0.003 | 9.0 | 29.8 | 28.9 | 9.0 | 29.9 | 29.1 | 9.0 | 29.9 | 28.9 |
| AdaDecay | 0.009 | 9.0 | 30.0 | 29.5 | 9.0 | 30.0 | 29.3 | 9.0 | 30.0 | 29.2 |
| AWD | 0.001 | 8.8 | 11.8 | 7.04 | 8.6 | 12.9 | 4.00 | 8.8 | 9.99 | 1.68 |
| AWD | 0.003 | 8.5 | 12.2 | 4.72 | 8.5 | 13.7 | 2.42 | 8.3 | 9.64 | 0.94 |
| AWD | 0.009 | 8.0 | 11.7 | 0.93 | 8.2 | 13.9 | 0.15 | 7.4 | 5.71 | 0.12 |
| SWD | 0.001 | 9.0 | 37.3 | 11.5 | 9.0 | 41.4 | 12.0 | 9.0 | 82.9 | 20.4 |
| SWD | 0.003 | 9.0 | 38.0 | 8.88 | 9.0 | 59.6 | 10.4 | 9.0 | 84.1 | 17.7 |
| SWD | 0.009 | 8.9 | 37.2 | 6.81 | 8.8 | 32.6 | 8.38 | 8.7 | 63.2 | 10.9 |
| CWD | 0.001 | 9.0 | 47.8 | 20.6 | 9.0 | 43.9 | 24.6 | 9.0 | 58.3 | 28.2 |
| CWD | 0.003 | 9.0 | 61.5 | 21.3 | 9.0 | 54.1 | 25.3 | 9.0 | 83.1 | 21.6 |
| CWD | 0.009 | 9.0 | 50.5 | 14.1 | 9.0 | 48.8 | 14.5 | 9.0 | 61.0 | 10.2 |
| CPR | 0.001 | 9.0 | 1.14 | 0.28 | 9.0 | 1.26 | 0.30 | 9.0 | 0.72 | 0.21 |
| CPR | 0.003 | 9.0 | 0.93 | 0.28 | 9.0 | 1.05 | 0.30 | 9.0 | 0.78 | 0.20 |
| CPR | 0.009 | 9.0 | 0.69 | 0.11 | 9.0 | 0.75 | 0.16 | 9.0 | 0.46 | 0.10 |
| Constant, GCE | 0.001 |  |  |  |  |  |  |  |  |  |
| Constant, GCE | 0.003 |  |  |  |  |  |  |  |  |  |
| Constant, GCE | 0.009 |  |  |  |  |  |  |  |  |  |

Notes. Us.: mean number of usable candidates out of nine; a candidate is usable if its run was finite and every decay factor was above zero. Med., Min.: median and smallest value, over 84 cells of data set and split, of the largest equivalent constant that a usable candidate delivered. Every cell had at least one usable candidate; the search with GCE was run with clean labels and 20% symmetric noise only.

### Table R25

**Winners of the joint search that a stricter condition would have lost, counted over 84 searches per rule.**

| Rule | Clean labels: Lost | Clean labels: Not tried | Symmetric 20%: Lost | Symmetric 20%: Not tried | Class-dependent 20%: Lost | Class-dependent 20%: Not tried | Symmetric 10%: Lost | Symmetric 10%: Not tried | Symmetric 40%: Lost | Symmetric 40%: Not tried |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Constant | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| A | 3 | 0 | 2 | 0 | 1 | 0 | 0 | 0 | 9 | 0 |
| B | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| AdaDecay | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| AWD | 2 | 0 | 1 | 0 | 2 | 0 | 1 | 0 | 7 | 0 |
| SWD | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| CWD | 2 | 2 | 9 | 9 | 5 | 5 | 4 | 4 | 7 | 7 |
| CPR | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| All six rules chose zero decay | 8 |  | 5 |  | 2 |  | 7 |  | 2 |  |
| Different choices among the six rules, mean | 4.71 |  | 5.26 |  | 5.24 |  | 5.00 |  | 5.67 |  |

Notes. Lost: the setting of the winner was not usable at all three learning rates, so it would drop out if only settings that were usable at every rate counted. Not tried: lost only because the list of one rate does not hold the setting, which concerns only CWD, whose list holds the coefficient 200 at the rates 0.001 and 0.003 but 60 at the rate 0.009. The last two rows count data sets and splits, not searches of one rule.

### Table R26

**Trainings, decay factors, and label noise of the evaluation runs.**

| Quantity | Main setting: clean | Main setting: 20% | Main setting: class | Main setting: 10% | Main setting: 40% | Rate 0.001: clean | Rate 0.001: 20% | Wide network: clean | Wide network: 20% |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Assigned scores | 24,948 | 24,948 | 14,364 | 14,364 | 14,364 | 5,292 | 5,292 | 5,292 | 5,292 |
| Trained networks | 20,986 | 21,218 | 12,472 | 12,070 | 13,568 | 7,091 | 7,345 | 7,703 | 7,753 |
| Trainings of these networks | 20,987 | 21,221 | 12,472 | 12,072 | 13,580 | 7,091 | 7,345 | 7,703 | 7,758 |
| Networks that were not finite in two trainings | 1 | 3 | 0 | 2 | 12 | 0 | 0 | 0 | 5 |
| Networks with a decay factor of zero or below | 10 | 57 | 0 | 19 | 96 | 0 | 5 | 5 | 47 |
| Smallest decay factor of any network | -118.1 | -356.0 | 0.1 | -376.7 | -1821.8 | 0.4 | -130.9 | -44.6 | -242.9 |
| Smallest decay factor of a network, median | 0.9957 | 0.9960 | 0.9927 | 0.9927 | 0.9919 | 0.9971 | 0.9970 | 0.9910 | 0.9910 |
| Decay before window 16, smallest share, % | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 | 0.6 | 0.7 | 0.7 |
| Decay before window 16, median share, % | 49.6 | 49.5 | 46.7 | 47.2 | 45.3 | 47.6 | 47.2 | 46.6 | 45.0 |
| Decay before window 16, largest share, % | 98.0 | 85.8 | 82.2 | 83.7 | 83.1 | 85.3 | 81.5 | 99.2 | 96.3 |
| Wrong labels, inner training rows, smallest share, % | 0.0 | 18.7 | 18.6 | 9.1 | 38.5 | 0.0 | 18.7 | 0.0 | 18.7 |
| Wrong labels, inner training rows, mean share, % | 0.0 | 20.0 | 20.0 | 10.0 | 39.8 | 0.0 | 20.0 | 0.0 | 20.0 |
| Wrong labels, inner training rows, largest share, % | 0.0 | 21.1 | 20.8 | 10.8 | 40.7 | 0.0 | 21.1 | 0.0 | 21.1 |
| Wrong labels, validation rows, smallest share, % | 0.0 | 15.7 | 16.5 | 6.8 | 37.2 | 0.0 | 15.7 | 0.0 | 15.7 |
| Wrong labels, validation rows, mean share, % | 0.0 | 20.0 | 20.1 | 9.9 | 40.6 | 0.0 | 20.0 | 0.0 | 20.0 |
| Wrong labels, validation rows, largest share, % | 0.0 | 25.1 | 25.4 | 13.6 | 46.0 | 0.0 | 25.1 | 0.0 | 25.1 |

Notes. Several scores can come from one network. Every network that was not finite was trained once more and failed again; it gives no score, has no substitute, and counts among the networks with a decay factor of zero or below. The two robustness settings use the data and the wrong labels of the main setting, so their last six rows repeat it, although no search was run there.

### Table R27

**Decay of each tensor divided by the total decay of the run, median over the runs.**

Part 1 of 2: AdaDecay

| Setting | W1 | b1 | W2 | b2 | W3 | b3 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Clean labels | 1.00 | 1.07 | 0.99 | 1.14 | 1.10 | 1.24 |
| Symmetric 20% | 1.00 | 1.07 | 0.99 | 1.14 | 1.11 | 1.24 |
| Class-dependent 20% | 1.00 | 1.07 | 0.99 | 1.14 | 1.13 | 1.24 |
| Symmetric 10% | 1.00 | 1.08 | 0.99 | 1.14 | 1.13 | 1.26 |
| Symmetric 40% | 1.00 | 1.07 | 0.99 | 1.11 | 1.09 | 1.25 |
| Rate 0.001, clean labels | 1.00 | 1.08 | 0.99 | 1.14 | 1.14 | 1.26 |
| Rate 0.001, symmetric 20% | 1.00 | 1.07 | 0.99 | 1.12 | 1.13 | 1.27 |
| Wide network, clean labels | 1.01 | 1.09 | 1.00 | 1.17 | 1.14 | 1.29 |
| Wide network, symmetric 20% | 1.03 | 1.09 | 0.99 | 1.15 | 1.11 | 1.32 |

Part 2 of 2: CWD; CPR

| Setting | CWD: W1 | CWD: b1 | CWD: W2 | CWD: b2 | CWD: W3 | CWD: b3 | CPR: W1 | CPR: W2 | CPR: W3 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Clean labels | 1.03 | 1.03 | 0.99 | 1.00 | 0.74 | 1.07 | 0.77 | 1.19 | 1.87 |
| Symmetric 20% | 1.00 | 1.00 | 1.00 | 0.96 | 0.84 | 1.04 | 0.75 | 1.21 | 1.73 |
| Class-dependent 20% | 1.00 | 0.98 | 1.01 | 0.95 | 0.86 | 1.03 | 0.73 | 1.20 | 1.79 |
| Symmetric 10% | 1.01 | 1.00 | 1.00 | 0.96 | 0.83 | 1.05 | 0.76 | 1.22 | 1.86 |
| Symmetric 40% | 0.98 | 0.96 | 1.02 | 0.95 | 0.94 | 1.03 | 0.82 | 1.18 | 1.53 |
| Rate 0.001, clean labels | 1.04 | 1.05 | 0.97 | 1.04 | 0.60 | 1.12 |  |  |  |
| Rate 0.001, symmetric 20% | 1.02 | 1.04 | 0.99 | 1.02 | 0.72 | 1.10 |  |  |  |
| Wide network, clean labels | 0.99 | 0.93 | 1.00 | 0.97 | 0.82 | 0.99 |  |  |  |
| Wide network, symmetric 20% | 0.92 | 0.87 | 1.01 | 0.95 | 0.97 | 0.90 |  |  |  |

Notes. Wi, bi: weights and biases of layer i; 1 means the mean decay over all parameters. The constant, A, B, AWD, and SWD decay all tensors alike, and CPR leaves the biases out. CPR was not run in the two robustness settings.
