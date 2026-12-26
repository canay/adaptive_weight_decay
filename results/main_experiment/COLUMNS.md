# Files and columns of the main experiment

## Files

| File | Content |
|---|---|
| `results.json`, `results.md` | output of the locked analysis (`protocol_code/src/analyze.py`), all tests and secondary analyses |
| `data_set_values.csv` | output of the locked analysis: mean over nine runs for every data set, label condition, setting, path, and rule |
| `s22_noise_rates.csv` | output of the locked analysis: values by the rate of symmetric noise |
| `start_record.json` | record of the run: checksums of programs, settings, and data, and the software environment |
| `figure_data/` | values behind two figures |
| `runs/evaluation_networks_*.csv` | one row for each evaluation network, 80,314 in the main setting and 29,892 in the two robustness settings |
| `runs/search_candidates_*.csv` | one row for each network that was trained in the searches, 86,436 in all |
| `runs/search_choices.csv` | one row for each search: the candidate that won |
| `runs/tuning_results.csv` | one row for each tuning toward a target decay |
| `runs/tuning_trials.csv` | one row for each trial of a tuning |
| `runs/program_paths.csv` | coefficients of the runs whose coefficient was given in advance, 30 windows |
| `runs/substitutes.csv` | assignments that got another network than the planned one; there was none, so the file holds only its header |

The tables in `runs/` were made by `scripts/make_run_tables.py` from the records of the finished run.

## Names

| Tables in `runs/` | Locked result files | Meaning |
|---|---|---|
| `preset` | `published` | one fixed strength per rule at the learning rate 0.003 |
| `rate_only`, `strength_only`, `joint_search` | `rate`, `strength`, `joint` | searches with validation labels over three rates, nine strengths, or all 27 pairs |
| `joint_search_without_zero` | `positive` | joint search without the candidate that has no decay |
| `target_level_1`, `target_level_3` | `target1`, `target3`; `level1`, `level3` | strength tuned toward the total decay of the constant 1 or 3 |
| `amount_matched_constant` | `constant`; `matched` | constant with the total decay of the preset run of the rule, same data and seed |
| `frozen_constant` | `frozen` | one constant per rule, fixed on the development sets |
| `path_of_another_seed`, `reversed_path` | `other`, `reversed` | coefficient path of another seed, forward or reversed, scaled to the total decay of the preset run |
| `simple_ramp`, `fixed_ramp` | `ramp`, `schedule` | linear rise and flat end, fitted to two other seeds, or fixed on the development sets |
| `exact_match_level_1`, `_3` | `exact1`, `exact3` | path of the tuned run of A or B, scaled so that it delivers exactly the target |
| `transfer_level_1`, `_3` | `transfer1`, `transfer3` | strength found for seed 0, used with seeds 1 and 2 |
| `gce_preset`, `gce_constant_3`, `gce_search` | `gce`, `gce3`, `joint` with rule `GCE` | generalized cross-entropy with every rule at its preset strength, with the constant 3, with a searched constant |
| `no_decay` | `none` | no decay |
| `early_stopping`, `twin_criterion`, `averaged_search` | `early`, `twin`, `average` | reference methods |
| rule `constant` | `fixed` | constant coefficient, AdamW |
| rule `B_release` | `Bpeak` | rule B with a release condition |
| rule `program` | `path` | coefficient given in advance (`program_paths.csv`) |
| `symmetric_20`, `symmetric_10`, `symmetric_40`, `class_dependent_20` | `sym20` ("noisy"), `sym10`, `sym40`, `cls20` | label conditions |
| `learning_rate_0.001`, `hidden_256_128` | `lr001`, `wide` | robustness settings |
| `data_set` and `openml_id` | `d` with the OpenML identifier, for example `d3` | data set |

## Columns of the tables in `runs/`

An empty cell means that a value does not exist. True and false are 1 and 0. Decimal numbers have twelve significant digits.

**Identity:** `split` 0 to 2, `seed` 0 to 2 (the searches use one seed of their own), `label_condition`, `setting`. `run_id` is the identifier in the original records. It depends only on the settings, the seed, and the part of the training rows, so it is unique only together with data set, split, label condition, and setting.

| Column | Meaning |
|---|---|
| `paths` | assignments of the network, `path:rule`, separated by semicolons. One network can serve several paths, for example if a search chose the preset strength. Trials of a tuning that were not its result have no assignment |
| `rule`, `strength`, `slope`, `cpr_start` | rule, its strength in its own unit, slope of AdaDecay, and share of the training after which the constraint of CPR starts. Every rule at strength zero is the same run and has the rule `none` |
| `loss`, `learning_rate`, `hidden_units` | settings of the training |
| `steps_per_window` | optimizer steps in each of the 30 windows |
| `stopped_after_window` | window of early stopping |
| `usable` | all values finite and every decay factor positive in every step |
| `finite` | the training stayed finite; a training that did not was repeated once |
| `attempts` | number of trainings, 1 or 2 |
| `factor_not_positive`, `smallest_factor` | whether a decay factor 1 - (learning rate x coefficient) was zero or negative in some step, and the smallest factor |
| `total_decay` | sum over the steps of the mean over all parameters of -log(abs(factor)); empty if the run is not usable |
| `total_decay_windows_1_to_15` | the part of the first 15 windows |
| `equivalent_constant` | constant with the same total decay D in the same number of steps T at the learning rate h: (1 - exp(-D/T))/h |
| `releases` | number of releases of the coefficient (rule `B_release`) |
| `test_correct`, `test_rows` | correct and all test rows, clean labels |
| `test_correct_by_class`, `test_rows_by_class` | the same for each class, separated by spaces |
| `test_ece`, `test_nll`, `test_confidence`, `test_logit_scale`, `test_top_share` | expected calibration error (15 bins, 0 to 1), mean negative log-likelihood, mean largest probability, root mean square of the logits after the mean of each row is removed, share of the most frequent prediction |
| `averaged_test_*` | the same for the mean of the weights after the last ten windows, for the networks that need it |
| `score_from_class_shares` | the training was not finite in both attempts, and the score is that of the class shares of the training labels. No such score is part of a result |
| `training_rows`, `training_correct` | training rows, and those whose observed label is predicted |
| `wrong_label_rows`, `wrong_labels_learned`, `true_labels_on_wrong_rows` | training rows with a wrong label, those for which the network predicts this wrong label, and those for which it predicts the true label |
| `marked_rows`, `marked_rows_with_wrong_label_predicted` | rows that get a wrong label under 20% symmetric noise, counted in clean training as well |
| `loss_last_window`, `weight_norm` | mean training loss of the last window, Euclidean norm of all parameters at the end |

**`search_candidates_*.csv`:** `validation_correct` and `validation_rows` count by the observed labels, which are wrong in part under noise. `validation_correct_clean_labels` is the diagnosis with clean labels, which chose nothing. `validation_correct_averaged_weights` belongs to the averaged weights, and `validation_correct_by_window` holds 30 counts for early stopping. `chosen_by` names the searches that the candidate won. In a search, a candidate without decay counts for every rule.

**`search_choices.csv`:** `tied` is the number of candidates with the same count as the winner. `strength_at_end` and `rate_at_end` are `low` or `high` if the winner lies at an end of its list, and empty otherwise. `run_that_clean_labels_choose` is the candidate that clean validation labels would have chosen.

**`tuning_results.csv` and `tuning_trials.csv`:** `state` says why the tuning ended: `reached` (within 5% of the target), `trial limit`, `strength limit`, `interval closed`, or `stays at zero`. `known_runs` counts the runs that the procedure knew at its end, the preset run and the trials for the other level included. `ratio_to_target` is delivered divided by target decay, and `within_10_percent` is a hit in the sense of the paper.

## Columns of `data_set_values.csv`

`acc` and `bal` are accuracy and balanced accuracy in percent, `ece` to `logit_scale` are the measures of the table above, and `equivalent_constant` is the mean over the runs. The columns that begin with `train`, `wrong`, or `marked` are shares of training rows. An arm with a plus sign, such as `published+`, uses the averaged weights.
