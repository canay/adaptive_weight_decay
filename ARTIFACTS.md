# Files behind the tables and figures

`results.json` is `results/main_experiment/results.json`; the words after it are its keys, and `secondary.S2` stands for the key that begins with S2. `results/main_experiment/results.md` holds the same numbers as text. The result files of the locked analyses say "published" where the paper says "preset", and "matched" for the amount-matched constants. [results/main_experiment/COLUMNS.md](results/main_experiment/COLUMNS.md), [results/human_labels/README.md](results/human_labels/README.md), and [results/repeats/COLUMNS.md](results/repeats/COLUMNS.md) explain the names.

`python scripts/make_tables.py` writes every table below again, and [results/paper_tables/printed](results/paper_tables/README.md) holds its output: the numbers with the digits of the paper, for example `table_04a.csv` for the first part of Table 4 and `table_R08.csv` for Table R8. The labels S1 to S22 in the plan, the programs, and the result files name the planned secondary analyses; they are not numbers of tables.

## Paper

| Number | Table or figure | File |
|---|---|---|
| Table 1 | Closest and recent studies and their relation to the present question | a comparison of studies, no data |
| Figure 1 | Every rule is trained on every path | a drawing without data |
| Table 2 | Signal, preset strength, and delivered decay | strengths: `protocol_code/src/tuning.py` (`PUBLISHED`); decay: `results.json`, `decay` |
| Table 3 | Data, training protocol, runs, and software of every experiment | `results/paper_tables/experiments_*.csv`; the runs are counted in the tables of runs; settings: `protocol_code/configs/`, `config/` |
| Table 4 | Interaction between rule group and label noise, and its tested differences | `results.json`: `main.tests`, `main.verdicts`, `secondary.S18`, `S19`, `frozen_constants`; from the runs: `scripts/recompute_interactions.py` |
| Figure 2 | Interaction of every data set on the main paths and with the controls | `results/main_experiment/figure_data/interaction_by_data_set.csv`; means and intervals: `results.json`, `main.tests` |
| Table 5 | Difference between the two rule groups and the change of each group | `results.json`: `secondary.S2` |
| Table 6 | Rules A and B against programs that use no training signal | `results.json`: `secondary.S11a`, `S11b`, `S4` |
| Figure 3 | Mean applied coefficient of rules A and B over the training, beside the ramps | `results/main_experiment/figure_data/coefficients.csv` |
| Figure 4 | Accuracy of A and B minus that of the published rules at four rates of symmetric noise | `results/main_experiment/s22_noise_rates.csv` |
| Table 7 | Interaction and main tests under other noise, learning rate, and network width | `results.json`: `repetitions.S10a`, `S10b`, `S10c`, `S8`, `closeness`, `closeness_other_settings` |
| Table 8 | Accuracy and calibration error of the reference methods | `results.json`: `secondary.S12`, `S14`, `S17` |
| Table 9 | Calibration and fitting of wrong labels in the repeated factorial experiment | per run: `results/repeats/calibration_runs.csv`; means: `results/paper_tables/calibration_repeated_factorial.csv` |
| Table 10 | Accuracy and calibration error on CIFAR-10N at preset strengths and a common target | `results/human_labels/*/results.json`; per network: `results/human_labels/runs/networks.csv` |
| Table 11 | Tests and mean accuracy differences of the earlier experiments | `results/paper_tables/earlier_findings.csv`; per run: `results/cnn/architecture_raw.csv`, `results/predecessor/streaming/streaming_raw.csv` |
| Table A.1 | The 28 data sets of the main experiment | `results/paper_tables/data_sets_of_the_main_experiment.csv`; more columns: `data/main_experiment/data_sets.csv` |
| Table B.1 | Candidate settings of both searches and the decay that they delivered | `results/paper_tables/candidate_lists.csv`; per candidate: `results/main_experiment/runs/search_candidates_*.csv`, `results/tuning/all_trials.csv` |
| Table C.1 | Interaction of each data set on the main paths and with the controls | `results/paper_tables/interaction_by_data_set.csv` (columns `_first`: locked analysis, `_second`: second analysis) |
| Table D.1 | Every arm in the equal-budget factorial | per run: `results/factorial/main_raw.csv`; means: `results/paper_tables/equal_budget_factorial.csv` |
| Table D.2 | Every arm after the validation search | per run: `results/tuning/all_trials.csv`; means: `results/paper_tables/validation_search.csv` |
| Table D.3 | Calibration and fitting of wrong labels on five tasks in the repeated runs | `results/paper_tables/calibration_single_tasks.csv`; per run: `results/repeats/calibration_runs.csv` |
| Table E.1 | Rows of the nine earlier data sets | `results/paper_tables/sizes_of_the_earlier_data_sets.csv` |
| Table E.2 | Accuracy on the 18 tasks | `results/paper_tables/eighteen_tasks.csv`; per run: `results/predecessor/q1_suite/q1_raw.csv` |

Numbers in the text on single subjects: counts of networks, trainings, and candidates: `scripts/recompute_interactions.py`; selections of the searches: `results/main_experiment/runs/search_choices.csv`; tuning toward the target: `tuning_results.csv` and `tuning_trials.csv` in the same folder; highest coefficients of rules A and B in the earlier experiments: `results/paper_tables/highest_coefficient.csv`; rows of the first 18-task run: `results/paper_tables/rows_of_the_first_18_task_run.csv`; repeated selections of the validation search: `results/repeats/search_choices.csv`; tuning on CIFAR-10N: `results/human_labels/runs/tuning.csv`; other sensitivity analyses: `results.json`, `repetitions`.

## Supplementary file

File names without a folder are in `results/paper_tables/`. `results/paper_tables/supplement_numbers.csv` names the place of every single number of the S and R tables.

| Number | Table | File |
|---|---|---|
| Table S1 | Planned secondary analyses and the place of their results | the list of the planned analyses, no result |
| Table S2 | Main and further tests with balanced accuracy and with the calibration error | `results.json`: `repetitions` (S7a, S7b) |
| Table S3 | Main and further tests without groups of data sets, accuracy in points | `results.json`: `repetitions` (S9a, main tests) |
| Table S4 | Main and further tests with other kinds of label noise, accuracy in points | `results.json`: `repetitions` (S10a, S10b, S10c) |
| Table S5 | Preset settings against the common target with a lower learning rate and a wider network, accuracy in points | `results.json`: `repetitions` (S8) |
| Table S6 | Interaction of every pair of a controller and a published rule, in points | `results.json`: `secondary` (S1) |
| Table S7 | Cost of the common target and range of the rules, accuracy in points | `results.json`: `secondary` (S3, S5) |
| Table S8 | Rule B with the release condition against rule B, and rules A and B against CPR | `results.json`: `secondary` (S13, S15) |
| Table S9 | Accuracy by data set in the equal-budget factorial, in percent | `equal_budget_factorial_by_data_set.csv`; per run: `results/factorial/main_raw.csv` |
| Table S10 | Calibration error by data set in the equal-budget factorial | `equal_budget_factorial_by_data_set.csv`; per run: `results/factorial/main_raw.csv` |
| Table S11 | Accuracy and calibration error by data set after the validation search | `validation_search_by_data_set.csv`; per run: `results/tuning/all_trials.csv` |
| Table S12 | Archived and repeated comparisons of the factorial and the validation search, in points | `results/repeats/results.json` |
| Table S13 | Accuracy on Fashion-MNIST and on the three data streams, in percent | `results/cnn/architecture_raw.csv`; `results/predecessor/streaming/streaming_raw.csv`; `results/repeats/results.json` |
| Table S14 | Accuracy on the 18 tasks in the second run of the 18-task comparison, in percent | `results/locked/confirmatory_raw.csv`; `results/repeats/results.json`; `results/locked/primary_comparisons.csv`, `results/predecessor/stats_audit.json` |
| Table S15 | Results of the first six-task study for constants, rule A, and five other methods | `results/predecessor/raw_runs.csv`; `results/repeats/results.json` (`small_task`); `results/locked/primary_comparisons.csv`, `results/predecessor/stats_audit.json` |
| Table S16 | Data sets left after each step of the selection | `screening_of_the_data_sets.csv` |
| Table S17 | Correctly predicted held-out images in the searches, judged by their given labels | `results/human_labels/*/results.json` |
| Table S18 | Accuracy, calibration error, fitted wrong labels, and decay in the experiment with human labels | `results/human_labels/*/results.json` |

## Additional tables

These tables are in [results/paper_tables/additional_tables.md](results/paper_tables/additional_tables.md). They show the planned secondary analyses that the supplementary file leaves out.

| Number | Table | File |
|---|---|---|
| Table R1 | Main contrasts of single data sets, in points | `results.json`: `per_set_contrasts`, `main` |
| Table R2 | Main and further tests without one of the two census sets, accuracy in points | `results.json`: `repetitions` (S9c) |
| Table R3 | Main tests with each data set left out once | `results.json`: `repetitions` (S9b) |
| Table R4 | Main and further tests with other label noise, without the data sets with a one-class network, accuracy in points | `results.json`: `repetitions` (S10a, S10b, S10c) |
| Table R5 | The four contrasts behind the test of less than half left in the repetitions of the supplementary material | `results.json`: `repetitions` (S7a, S7b, S9a, S10a, S10b, S10c, main tests) |
| Table R6 | Change of the two groups of rules, accuracy in points | `results.json`: `secondary` (S2) |
| Table R7 | Exact replays of rules A and B, and the signed error of the target | `results.json`: `exact_match`, `secondary` (S20) |
| Table R8 | Delivered decay as the equivalent constant, median and range over 252 runs | `results.json`: `decay` |
| Table R9 | Hits of the common target, in percent, and largest deviation from it, in percent | `results.json`: `closeness`, `closeness_other_settings` |
| Table R10 | Runs far from the target, ends of the tuning, and number of trials | `results.json`: `closeness`, `closeness_other_settings` |
| Table R11 | Runs of the second and third seed with the strength that was tuned for the first seed | `results.json`: `closeness` |
| Table R12 | Parts of the contrast between cross-entropy and GCE | `results.json`: `secondary` (S6) |
| Table R13 | Share of the wrong labels that the networks learned, in percent | `results.json`: `secondary` (S6) |
| Table R14 | Calibration error of every rule with cross-entropy (CE) and with GCE | `results.json`: `secondary` (S6) |
| Table R15 | Generalized cross-entropy and early stopping minus the jointly searched constant, accuracy in points | `results.json`: `secondary` (S12) |
| Table R16 | Reference R and averaged weights, accuracy in points | `results.json`: `secondary` (S17) |
| Table R17 | Calibration error of the compared networks after clean and after noisy training | `results.json`: `secondary` (S12, S17) |
| Table R18 | Searches of one setting and the joint search without zero decay, in points | `results.json`: `other_paths`, `secondary` (S16) |
| Table R19 | Accuracy of A and B minus that of the published rules by rate of symmetric noise, in points | `results.json`: `noise_rates` |
| Table R20 | Accuracy of every rule by path and rate of symmetric noise, in percent | `results.json`: `noise_rates` |
| Table R21 | Predicted classes of the six tuned rules for all cells and for the thirds with the shortest and the longest training | `second_analysis/results/second_reading.json` |
| Table R22 | Further outcomes and the fit of the training labels, means over 28 data sets | `results/main_experiment/data_set_values.csv` |
| Table R23 | Choices of the four searches, counted over 84 selections per rule | `results.json`: `selection` |
| Table R24 | Usable candidates of the searches and the largest decay that a usable candidate delivered | `results.json`: `selection` |
| Table R25 | Winners of the joint search that a stricter condition would have lost, counted over 84 searches per rule | `results.json`: `selection` |
| Table R26 | Trainings, decay factors, and label noise of the evaluation runs | `results.json`: `runs` |
| Table R27 | Decay of each tensor divided by the total decay of the run, median over the runs | `second_analysis/results/second_reading.json` |

The transition matrices of the class-dependent noise are in `results.json`, `class_dependent_noise`, and the main contrasts of every data set in `per_set_contrasts`.

## Two analyses

All tests and secondary analyses were computed twice. `protocol_code/src/analyze.py` and `judge.py` are the locked analysis of the main experiment, `protocol_code/repeats/compare.py` is that of the repeats, and `protocol_code/cifar/cifar_analyze.py` makes the tables of CIFAR-10N. [second_analysis/](second_analysis/README.md) holds the second one and its result files. At the printed digits, both agree in every value that both computed. The fitted temperatures of the repeats, and the values computed after them, differ by at most 2.4e-6, because the first program ends its search for the temperature earlier.

## Figures that the paper does not show

`figures/` holds six plots of the earlier experiments. Their programs are `make_figures_audit.py`, `make_q1_figures.py`, and `make_streaming_figure.py` in `src/predecessor/`, which read `results/predecessor/`. `MD/02_design/ANALYSIS_AMENDMENT_20260826.md` is the rule for the tests of the 18-task comparison, second run.

## What is not here

- **Predictions of single networks.** The logits, traces, and records of the main experiment take about 2.5 GB, and those of the repeats 0.3 GB. The tables of runs hold the counts and measures that were computed from them. The programs write these files again in a new run.
- **Predictions for single images of CIFAR-10 and the trained residual networks.** The file with the logits and predictions also holds the labels of CIFAR-10N, which are not redistributed.
- **Raw data.** [DATA.md](DATA.md) names source, version, and checksum of every file.
- **The folder that the repeats read** ([REPRODUCE.md](REPRODUCE.md)).
- **Executions without a reported result:** the execution of the equal-budget factorial that stopped after a technical fault, the one that was held back because of the unsafe scaling, and the first run of the repeats, which stopped because a software package was missing (protocol, Section 12).

## Changes of files

`LOCKED_FILES.csv` lists the locked files of the main experiment, CIFAR-10N, and the repeats. `PUBLIC_EXPORT.json` lists every other file that differs from the one that was used, with both checksums and the reason. The changes concern names, labels, identifiers, paths, and comments. One analysis was repaired: `src/predecessor/analyze_q1.py` leaves the 48 rows of Fashion-MNIST out of the comparisons over the 18 tabular tasks. `SHA256SUMS.txt` lists the files of this repository. Checksums inside result files name the original files.
