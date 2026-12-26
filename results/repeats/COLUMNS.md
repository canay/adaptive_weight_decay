# Files and columns of the repeats

All runs of the equal-budget factorial and the validation search, and parts of the other earlier experiments, were trained again in the software environment of the main experiment. "Archive" and "archived" in the result files mean the first execution of an experiment.

| File | Content |
|---|---|
| `results.json`, `results.md` | output of the locked comparison (`protocol_code/repeats/compare.py`) |
| `calibration_runs.csv` | output of the same program: calibration measures of the 3,774 runs whose predictions were stored for this purpose |
| `repeated_runs.csv` | one row for each of the 8,587 stored runs, beside the first execution |
| `search_choices.csv` | the 180 selections of the validation search in both executions |
| `start_record.json` | record of the run: checksums of the programs and inputs, and the software environment |

The comparison ended without a stop and with one control that was not met, that of the Electricity stream. The values with the corrected scaling are therefore marked as not verified, those of Adult included, although its own control was met.

## `repeated_runs.csv`

| Column | Meaning |
|---|---|
| `unit`, `run_id` | block of the run and number in the block; `adult__old`, `adult__safe`, `stream__old`, and `stream__safe` hold the runs with the old and with the corrected scaling |
| `experiment`, `phase` | experiment of the first execution; development or evaluation run of the validation search |
| `data_set`, `variant`, `label_noise` | data set, size of the training part, rate of symmetric label noise |
| `arm`, `arm_in_program` | rule in the words of the paper and in the program |
| `control` | in the factorial: `online` for the rule itself, other words for a program that takes the path of another run |
| `learning_rate`, `strength`, `slope`, `cpr_start` | settings, as far as the run has them; `strength` multiplies the preset strength in the validation search and is the constant for the arm `constant` |
| `seed` | training seed |
| `scaling` | `safe` (the experiment never had the unsafe scaling), `old`, `corrected`, or `stored images` |
| `accuracy`, `ece`, `train_accuracy` | values of the repeat, from 0 to 1; held-out rows for development runs, accuracy before each update for the stream |
| `first_accuracy`, `first_ece`, `first_train_accuracy` | the same values in the first execution; empty for a new choice of the search, which has no counterpart |
| `accuracy_difference_points` | repeat minus first execution, in percentage points |

## `search_choices.csv`

Settings and validation accuracy of the candidate that won in the first execution (`first_`) and in the repeat (`repeat_`). `changed` is 1 if they differ, which is the case for 51 of 180 selections.

## `calibration_runs.csv`

`accuracy`, `confidence`, and `over` (confidence minus accuracy) are shares from 0 to 1. `scale` is the logit scale, `T` a temperature, `cross` a temperature from the other half of the test rows, and `held` one from the held-out rows of a development run. `train_correct_rows` is the training accuracy on correctly labeled rows, `train_memorised` the share of wrong labels that the network predicts, and `train_true_label` the share of wrongly labeled rows for which it predicts the true label. `train_gap` is training minus test accuracy, and `train_expected_gap` the gap that is expected without fitting of wrong labels.
