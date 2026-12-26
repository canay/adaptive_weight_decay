# CIFAR-10N, ResNet-18 (Part B, descriptive)

Execution history of the run folder: 154 runs of the plan, 154 attempts in their records, 154 completions and 0 repeats in the log of the workers. Records, log and folders agree: yes.

## clean

Reference constant 1, its total decay 19.56. Constant for GCE 1. Epoch of early stopping: 94. Hits within 10%: 15 of 18.

Trainings of the plan, each counted once: 76 planned runs, 76 attempts, 0 runs repeated once (a repeat is not a planned run). By purpose: GCE 3 runs, 3 attempts, 0 repeated; exact 6 runs, 6 attempts, 0 repeated; none 3 runs, 3 attempts, 0 repeated; published 18 runs, 18 attempts, 0 repeated; published+reference 3 runs, 3 attempts, 0 repeated; search 7 runs, 7 attempts, 0 repeated; search GCE 7 runs, 7 attempts, 0 repeated; trial, not a result 11 runs, 11 attempts, 0 repeated; tuning result 18 runs, 18 attempts, 0 repeated. Repeated once: none. Scoring roles: 57, of them 57 with a run (on 51 runs) and 0 without; roles whose run was repeated: none. Runs, attempts and roles add up: yes.

Range of the seven rules (accuracy points): published 1.22, target 0.44, difference 0.78.

Finite networks scored with a decay factor that was not positive: 0 (none). Scoring roles whose run was repeated once: 0 (none).

| Path | Rule | Accuracy (%) | SD | ECE | Wrong labels learned | Total decay / target |
|---|---|---:|---:|---:|---:|---|
| published | Constant | 94.55 | 0.09 | 0.0367 | – | 1.000, 1.000, 1.000 |
| published | A | 94.62 | 0.09 | 0.0393 | – | 0.808, 0.820, 0.827 |
| published | B | 94.11 | 0.15 | 0.0246 | – | 4.185, 3.950, 4.300 |
| published | AdaDecay | 94.17 | 0.28 | 0.0401 | – | 0.811, 0.812, 0.810 |
| published | AWD | 93.40 | 0.22 | 0.0534 | – | 0.000, 0.000, 0.000 |
| published | SWD | 94.58 | 0.09 | 0.0370 | – | 0.571, 0.585, 0.570 |
| published | CWD | 94.56 | 0.20 | 0.0388 | – | 0.482, 0.482, 0.482 |
| target | Constant | 94.55 | 0.09 | 0.0367 | – | 1.000, 1.000, 1.000 |
| target | A | 94.51 | 0.11 | 0.0401 | – | 0.992, 1.010, 1.023 |
| target | B | 94.65 | 0.04 | 0.0331 | – | 0.956, 1.000, 0.963 |
| target | AdaDecay | 94.40 | 0.04 | 0.0378 | – | 1.001, 1.003, 1.001 |
| target | AWD | 94.22 | 0.25 | 0.0446 | – | 0.329, 0.266, 0.303 |
| target | SWD | 94.52 | 0.16 | 0.0370 | – | 1.002, 1.026, 1.024 |
| target | CWD | 94.66 | 0.17 | 0.0358 | – | 0.986, 0.986, 0.986 |
| exact | A | 94.51 | 0.21 | 0.0396 | – | 1.000, 1.000, 1.000 |
| exact | B | 94.54 | 0.17 | 0.0342 | – | 1.000, 1.000, 1.000 |
| none | No decay | 93.61 | 0.18 | 0.0508 | – | 0.000, 0.000, 0.000 |
| early | No decay | 93.52 | 0.12 | 0.0516 | – | 0.000, 0.000, 0.000 |
| gce | Constant | 93.48 | 0.13 | 0.0518 | – | 1.000, 1.000, 1.000 |

## random1

Reference constant 0.3, its total decay 5.866. Constant for GCE 1. Epoch of early stopping: 22. Hits within 10%: 15 of 18.

Trainings of the plan, each counted once: 78 planned runs, 78 attempts, 0 runs repeated once (a repeat is not a planned run). By purpose: GCE 3 runs, 3 attempts, 0 repeated; exact 6 runs, 6 attempts, 0 repeated; none 3 runs, 3 attempts, 0 repeated; published 21 runs, 21 attempts, 0 repeated; reference 3 runs, 3 attempts, 0 repeated; search 7 runs, 7 attempts, 0 repeated; search GCE 7 runs, 7 attempts, 0 repeated; trial, not a result 10 runs, 10 attempts, 0 repeated; tuning result 18 runs, 18 attempts, 0 repeated. Repeated once: none. Scoring roles: 57, of them 57 with a run (on 54 runs) and 0 without; roles whose run was repeated: none. Runs, attempts and roles add up: yes.

Range of the seven rules (accuracy points): published 2.47, target 0.60, difference 1.87.

Finite networks scored with a decay factor that was not positive: 0 (none). Scoring roles whose run was repeated once: 0 (none).

| Path | Rule | Accuracy (%) | SD | ECE | Wrong labels learned | Total decay / target |
|---|---|---:|---:|---:|---:|---|
| published | Constant | 83.05 | 0.34 | 0.0939 | 0.948 | 3.334, 3.334, 3.334 |
| published | A | 82.86 | 0.36 | 0.1083 | 0.969 | 2.836, 2.818, 2.829 |
| published | B | 85.33 | 0.44 | 0.0102 | 0.598 | 9.978, 9.603, 10.421 |
| published | AdaDecay | 83.14 | 0.23 | 0.0975 | 0.953 | 2.731, 2.734, 2.719 |
| published | AWD | 83.05 | 0.22 | 0.1322 | 0.998 | 0.001, 0.001, 0.001 |
| published | SWD | 83.10 | 0.46 | 0.1116 | 0.985 | 2.353, 2.404, 2.232 |
| published | CWD | 83.60 | 0.23 | 0.1113 | 0.993 | 1.606, 1.606, 1.607 |
| target | Constant | 84.27 | 0.28 | 0.1108 | 0.997 | 1.000, 1.000, 1.000 |
| target | A | 83.80 | 0.27 | 0.1159 | 0.996 | 1.009, 1.005, 1.015 |
| target | B | 84.09 | 0.19 | 0.1030 | 0.996 | 1.023, 1.009, 1.038 |
| target | AdaDecay | 83.70 | 0.19 | 0.1159 | 0.995 | 0.990, 0.993, 0.986 |
| target | AWD | 83.76 | 0.22 | 0.1237 | 0.998 | 0.197, 0.588, 0.624 |
| target | SWD | 83.66 | 0.32 | 0.1165 | 0.996 | 0.987, 1.029, 0.972 |
| target | CWD | 83.98 | 0.28 | 0.1145 | 0.997 | 1.007, 1.007, 1.007 |
| exact | A | 83.70 | 0.33 | 0.1169 | 0.996 | 1.000, 1.000, 1.000 |
| exact | B | 84.24 | 0.25 | 0.1033 | 0.996 | 1.000, 1.000, 1.000 |
| none | No decay | 82.99 | 0.20 | 0.1334 | 0.998 | 0.000, 0.000, 0.000 |
| early | No decay | 85.44 | 0.29 | 0.0673 | 0.218 | 0.000, 0.000, 0.000 |
| gce | Constant | 89.73 | 0.18 | 0.0790 | 0.281 | 3.334, 3.334, 3.334 |

