# Experiment with human labels (CIFAR-10N, ResNet-18)

The experiment is descriptive, without a test. It trained 236 networks, 194 for evaluation and 42 in the searches, in two run folders. The plan is Section 15 of the protocol (`protocol_code/docs/F06_MC010_PROTOCOL.md`), the settings are in `protocol_code/configs/cifar.json`, and [DATA.md](../../DATA.md) gives the sources of the images and labels.

`python scripts/recompute_human_labels.py` makes every choice again from the tables of runs and compares means, ranges, and hits with both analyses.

## Files

| File | Content |
|---|---|
| `clean_and_first_label/`, `worst_label/` | the two run folders: clean labels and the first human label; the worst human label |
| `*/results.json`, `*/results.md` | output of the locked program `protocol_code/cifar/cifar_analyze.py` |
| `*/scores.json` | measures of every scored network, output of `protocol_code/cifar/cifar_score.py` |
| `*/decisions.json` | every choice, written with its checksum before the test images were opened: searches, stopping epoch, tuning, and the run behind every role |
| `*/start_record.json` | record of the start: settings, checksums of programs and data, and the software environment |
| `runs/networks.csv` | one row for each stored network: 236 last networks and 9 networks of the stopping epoch |
| `runs/epochs.csv` | one row for each run and epoch, 23,600 in all |
| `runs/tuning.csv` | one row for each run that a tuning toward the target knew, the preset run (`order` 0) included |

The tables in `runs/` were made by `scripts/make_human_label_tables.py` from the records of the finished runs. The names of jobs and nodes of the cluster were taken out of the files (`PUBLIC_EXPORT.json`). The file with the logits, the predictions, and the labels of single images is not here, because it holds the labels of CIFAR-10N (CC BY-NC 4.0). All files here hold counts, means, and settings only.

## Names

| Tables in `runs/` | Locked files | Meaning |
|---|---|---|
| `clean`, `first_label`, `worst_label` | `clean`, `random1`, `worst` | labels used in training |
| `preset` | `published` | one fixed strength per rule |
| `target` | `target` | strength tuned toward the total decay of the reference constant |
| `exact_match` | `exact` | path of the tuned run of A or B, scaled so that it delivers exactly the target |
| `no_decay`, `early_stopping` | `none`, `early` | last network without decay, and its network of the stopping epoch |
| `gce_search` | `gce` | generalized cross-entropy with a searched constant |
| rule `constant`, `program` | `fixed`, `path` | constant coefficient; coefficient given in advance |

## Columns

An empty cell means that a value does not exist. True and false are 1 and 0.

| Column | Meaning |
|---|---|
| `part`, `seed` | `evaluation` with the seeds 0 to 2, `search` with the seed 9 on 90% of the training images |
| `network` | `last`, or `stopping_epoch` for the second network that a run without decay stored |
| `roles` | assignments of the network, `role:rule`, separated by semicolons. A trial of a tuning that was not its result has none |
| `strength`, `slope`, `loss`, `learning_rate` | settings; the learning rate falls along a cosine from this value |
| `usable`, `finite`, `smallest_factor` | whether all decay factors were positive, whether the training stayed finite, and the smallest factor 1 - (learning rate x coefficient) |
| `total_decay` | sum over the steps of the mean of -log(abs(factor)) over all entries of the weight matrices; an entry that a rule skips counts as zero. Biases and normalization layers have no decay |
| `held_out_correct`, `held_out_images` | correct held-out images of a search run, judged by their given labels |
| `test_*` | measures on the 10,000 test images with clean labels, as in the main experiment; the calibration error has 15 bins |
| `wrong_label_images`, `wrong_labels_learned` | training images with a wrong label, and the share of them for which the network predicts this label |
| `correct_labels_predicted`, `true_classes_predicted` | the same share for the images with a correct label, and the share of all training images for which the true class is predicted |
| `learning_rate_sum`, `coefficient`, `internal_coefficient` | per epoch: sum of the learning rates of its steps, applied coefficient, and the value that rules A and B compute before it is multiplied by the strength |
| `decayed_share` | share of the entries of the weight matrices that a rule decays, mean over the steps of the epoch |
| `ratio_to_target`, `within_10_percent`, `more_than_25_percent_off` | delivered divided by target decay, and whether the result of the tuning is a hit or far away |
| `state` | why the tuning ended: `reached` (within 5% of the target), `trial limit` (three trials), or another reason |
