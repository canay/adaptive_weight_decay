# Selection-Sensitive Regime Effects in Validation-Free AdamW Weight-Decay Control

Code, settings, tables of runs, and results of the study by **Ozkan Canay**.

Some weight-decay rules for AdamW read a training signal, and their accuracy relative to other rules can shift in their favor when labels are noisy. The study asks whether such a shift belongs to the rule, to its tuning, or to the amount of decay that it delivers. The main experiment trains the rules on 28 tabular data sets with clean and with noisy labels, at one preset strength per rule, after searches with validation labels, and tuned toward a common total decay. A descriptive experiment uses the human labels of CIFAR-10N and a residual network. The earlier experiments and their repeats are here as well.

## Start here

1. [ARTIFACTS.md](ARTIFACTS.md) names the file behind every table and figure of the paper, of its supplementary file, and of the additional tables.
2. [REPRODUCE.md](REPRODUCE.md) gives the commands, from a check in one minute to a complete new run, and says what cannot be repeated.
3. [DATA.md](DATA.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) give the sources and licenses of the data and of the code by others.

## Repeat the tables and figures

Run the commands from the root of the repository. They train nothing and read only files that are here.

| Result | Command | Needs |
|---|---|---|
| Tables 2 to 11 and A.1 to E.2 of the paper, Tables S2 to S18 of its supplementary file, Tables R1 to R27 of [additional_tables.md](results/paper_tables/additional_tables.md) | `python scripts/make_tables.py` | Python 3.12 |
| Figures 2 to 4 | `python scripts/plot_main_figures.py` | matplotlib |
| Interactions of the main experiment and numbers of networks, from the single runs | `python scripts/recompute_interactions.py` | Python 3.12 |
| Table 10 (CIFAR-10N), with every choice made again from the single runs | `python scripts/recompute_human_labels.py` | Python 3.12 |
| Tests of the earlier experiments | `python reproduce.py` | NumPy, pandas, SciPy (`requirements-analysis.txt`) |
| Checksums of all files | `python reproduce.py --verify-only` | NumPy, pandas |

Table 1 compares studies, Figure 1 is a drawing, and Table S1 names the place of every analysis, so these three hold no result.

## Experiments and software

| Experiment | Trained networks | Software | Code | Results |
|---|---|---|---|---|
| Main experiment | 80,314 for evaluation, 86,436 in the searches | V1 | `protocol_code/src/` | `results/main_experiment/` |
| Robustness settings | 29,892 | V1 | `protocol_code/src/` | `results/main_experiment/` |
| Human labels, CIFAR-10N with ResNet-18 | 194 for evaluation, 42 in the searches | V1 | `protocol_code/cifar/` | `results/human_labels/` |
| Repeats of the earlier experiments | 8,587 stored runs | V1 | `protocol_code/repeats/` | `results/repeats/` |
| Equal-budget factorial | 2,520 | V2 | `src/factorial/` | `results/factorial/` |
| Validation search | 540 for evaluation, 4,428 in the search | V3 | `src/tuning/` | `results/tuning/` |
| 18-task comparison, first run | 1,080 | V4 | `src/predecessor/q1_suite.py` | `results/predecessor/q1_suite/` |
| 18-task comparison, second run | 810 | V5 | `src/locked/` | `results/locked/` |
| Fashion-MNIST, first run | 48 | V4 | `src/predecessor/q1_suite.py` | `results/predecessor/q1_suite/` |
| Fashion-MNIST, second run | 48 | V5 | `src/cnn/` | `results/cnn/` |
| First six-task study | 870 | V4 | `src/predecessor/` | `results/predecessor/raw_runs.csv` |
| Data streams | 120 | V4 | `src/predecessor/run_streaming_drift.py` | `results/predecessor/streaming/` |
| Rate by strength grid | 3,564 | V2 | `src/rate_strength_grid/` | `results/rate_strength_grid/` |

| Software, as in Table 3 | Python | PyTorch | NumPy |
|---|---|---|---|
| V1 | 3.12.12 | 2.11.0 (CPU build; build for CUDA 12.6 for CIFAR-10N) | 2.3.5 |
| V2 | 3.12.3 | 2.8.0 | 1.26.4 |
| V3 | 3.12.3 | 2.12.0 | 2.4.6 |
| V4 | 3.12.12 | 2.5.1 | 2.4.6 |
| V5 | 3.12.12 | 2.11.0 | 2.5.2 (not recorded for Fashion-MNIST) |

The experiments differ in data, training length, seeds, and software. Their rows and their families of tests must not be pooled. The lists of packages of the two main environments and their container recipes are in [environment/](environment/README.md).

## Folders

```
protocol_code/     programs, settings, tests, job files, and protocol of the main experiment, the repeats, and CIFAR-10N
second_analysis/   the analyses written a second time from the protocol, with their result files
scripts/           tables and figures of the paper, checks from the single runs, tables of runs, and a lock record for your own run
results/           result files and tables of runs of every experiment; paper_tables/ holds the values and
                   the printed numbers of the tables, and additional_tables.md
src/ code/ config/ programs and settings of the earlier experiments
data/              inputs of the earlier experiments; lists and checksums for the main experiment and CIFAR-10N
preregistration/   checksums that were published before the runs
environment/       package versions and container recipes
figures/ MD/       six plots of the earlier experiments and one dated rule for their tests
```

## Data

| Data | Source and license | Here? | How the programs find them |
|---|---|---|---|
| 28 data sets of the main experiment | OpenML; identifier, version, license, and MD5 of each in `data/main_experiment/data_sets.csv` (no license is named for three) | no | `protocol_code/src/data.py` downloads them from OpenML and checks version and checksum |
| CIFAR-10 images | https://www.cs.toronto.edu/~kriz/cifar.html | no | `protocol_code/cifar/cifar_data.py --images <cifar-10-python.tar.gz>` checks the MD5 that the source publishes |
| CIFAR-10N labels | https://github.com/UCSC-REAL/cifar-10-100n, CC BY-NC 4.0 | no | `protocol_code/cifar/cifar_data.py --labels <CIFAR-10_human.pt>` checks the clean labels in the file and the published shares of wrong labels |
| Processed inputs of eight earlier data sets | CC BY 4.0, credits in [DATA.md](DATA.md) | yes | `data/` |
| Phoneme, Fashion-MNIST, Electricity stream | OpenML 1489, Zalando Research, OpenML | no | [DATA.md](DATA.md) |

Predictions for single images of CIFAR-10 are not here either, because the stored files hold the noisy labels. `results/human_labels/` has the measures of every network.

## Plan, checksums, and the files here

The plan (`protocol_code/docs/F06_MC010_PROTOCOL.md`) and the code were final before any new data were downloaded, and their SHA-256 checksums were published before the first run (`preregistration/`). One dated amendment added a software package that the repeats needed. The main experiment and CIFAR-10N ran with the files of the first list.

The files here are public copies. Internal labels, names, and paths were taken out of comments and messages, and nothing that a program computes was changed. [LOCKED_FILES.csv](LOCKED_FILES.csv) has one row for every locked file, with its checksum, the checksum of the copy here, and what was changed or why the file is not included. The preparation, the training step, the plan of the runs, the tuning (`data.py`, `core.py`, `plan.py`, `tuning.py`), and all settings are byte-identical to the locked files. [PUBLIC_EXPORT.json](PUBLIC_EXPORT.json) lists the changes of all other files, and `SHA256SUMS.txt` holds the checksums of this repository.

## License and citation

Original code and result files are covered by the [MIT License](LICENSE). Data sets and code by others keep their own licenses. Citation metadata is in [CITATION.cff](CITATION.cff).
