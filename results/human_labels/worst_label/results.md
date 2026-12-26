# CIFAR-10N, ResNet-18 (Part B, descriptive)

Execution history of the run folder: 82 runs of the plan, 82 attempts in their records, 82 completions and 0 repeats in the log of the workers. Records, log and folders agree: yes.

## worst

Reference constant 3, its total decay 58.72. Constant for GCE 3. Epoch of early stopping: 22. Hits within 10%: 14 of 18.

Trainings of the plan, each counted once: 82 planned runs, 82 attempts, 0 runs repeated once (a repeat is not a planned run). By purpose: GCE 3 runs, 3 attempts, 0 repeated; exact 6 runs, 6 attempts, 0 repeated; none 3 runs, 3 attempts, 0 repeated; published 21 runs, 21 attempts, 0 repeated; reference 3 runs, 3 attempts, 0 repeated; search 7 runs, 7 attempts, 0 repeated; search GCE 7 runs, 7 attempts, 0 repeated; trial, not a result 14 runs, 14 attempts, 0 repeated; tuning result 18 runs, 18 attempts, 0 repeated. Repeated once: none. Scoring roles: 57, of them 57 with a run (on 54 runs) and 0 without; roles whose run was repeated: none. Runs, attempts and roles add up: yes.

Range of the seven rules (accuracy points): published 6.70, target 6.76, difference -0.06.

Finite networks scored with a decay factor that was not positive: 0 (none). Scoring roles whose run was repeated once: 0 (none).

| Path | Rule | Accuracy (%) | SD | ECE | Wrong labels learned | Total decay / target |
|---|---|---:|---:|---:|---:|---|
| published | Constant | 64.32 | 0.34 | 0.1871 | 0.899 | 0.333, 0.333, 0.333 |
| published | A | 63.64 | 0.14 | 0.2125 | 0.918 | 0.281, 0.279, 0.263 |
| published | B | 70.34 | 0.68 | 0.0290 | 0.597 | 0.724, 0.699, 0.730 |
| published | AdaDecay | 64.33 | 0.28 | 0.1940 | 0.907 | 0.272, 0.272, 0.269 |
| published | AWD | 64.45 | 0.73 | 0.2749 | 0.992 | 0.000, 0.000, 0.000 |
| published | SWD | 63.89 | 0.26 | 0.2186 | 0.930 | 0.279, 0.287, 0.271 |
| published | CWD | 65.63 | 0.43 | 0.2291 | 0.986 | 0.160, 0.160, 0.161 |
| target | Constant | 69.52 | 0.95 | 0.0363 | 0.591 | 1.000, 1.000, 1.000 |
| target | A | 69.62 | 3.95 | 0.0708 | 0.575 | 0.707, 1.056, 1.091 |
| target | B | 72.67 | 0.54 | 0.0440 | 0.504 | 0.998, 0.962, 1.008 |
| target | AdaDecay | 70.28 | 0.41 | 0.0260 | 0.557 | 1.002, 1.001, 1.002 |
| target | AWD | 65.91 | 1.36 | 0.2528 | 0.994 | 0.009, 0.067, 0.085 |
| target | SWD | 67.37 | 0.67 | 0.0705 | 0.659 | 0.985, 1.029, 0.963 |
| target | CWD | 69.21 | 0.76 | 0.0386 | 0.611 | 0.956, 0.972, 1.012 |
| exact | A | 70.67 | 3.31 | 0.0582 | 0.556 | 1.000, 1.000, 1.000 |
| exact | B | 72.54 | 0.36 | 0.0459 | 0.504 | 1.000, 1.000, 1.000 |
| none | No decay | 64.46 | 0.84 | 0.2740 | 0.992 | 0.000, 0.000, 0.000 |
| early | No decay | 78.21 | 1.46 | 0.1993 | 0.172 | 0.000, 0.000, 0.000 |
| gce | Constant | 80.42 | 0.25 | 0.1362 | 0.267 | 1.000, 1.000, 1.000 |

