# How to reproduce the results

The levels below go from a check of the stored tables to a complete new run. Run all commands from the root of the repository. They write to `reproduced/` and `work/`, which Git ignores.

| Level | What it does | Needs |
|---|---|---|
| 1 | checks the files, writes the tables of the paper again, and recomputes the main results from the tables of runs | Python 3.12, about one minute |
| 2 | repeats the analyses of the earlier experiments from their tables of runs | NumPy, pandas, SciPy |
| 3 | runs the complete program of the main experiment on the nine development sets | PyTorch, network for OpenML, about 9 minutes with 54 processes |
| 4 | runs the main experiment and its locked analysis again | as level 3, 43 minutes with 54 processes on one node with 56 cores |
| 5 | trains the CIFAR-10N experiment | one NVIDIA graphics processor, about 38 hours for all runs |

## Level 1: files, tables, and main results

```bash
python -m venv .venv                        # activate it with the command of your shell
python -m pip install -r requirements-analysis.txt
python reproduce.py --verify-only
python scripts/make_tables.py
python scripts/recompute_interactions.py
python scripts/recompute_human_labels.py
```

The three programs in `scripts/` use the standard library. `make_tables.py` writes the tables of the paper, of the supplementary file, and of `additional_tables.md` to `reproduced/tables/` and compares them with `results/paper_tables/printed/`. `recompute_interactions.py` computes the interaction of every data set on seven paths from the counts of correct test rows, compares them with the locked result files, and counts the networks and candidates that the paper names. `recompute_human_labels.py` makes the choices of the CIFAR-10N experiment again (reference constant, stopping epoch, target) and compares its means, ranges, and hits with both analyses. `python scripts/plot_main_figures.py` draws the result figures of the main experiment (needs matplotlib).

## Level 2: earlier experiments

```bash
python reproduce.py
```

The program repeats the analyses of the 18-task comparison (second run, 810 runs), the 48 runs on Fashion-MNIST, the equal-budget factorial (eight tests of the interaction, two of the feedback), the validation search (twelve tests, bootstrap intervals), and the first studies. It compares them with the stored results (absolute tolerance 1e-12, relative tolerance 1e-10), stops at the first difference, and ends with `ANALYSIS_REPRODUCTION_PASS`. It trains nothing.

The rate by strength grid has its table of runs and its result file in `results/rate_strength_grid/`; `reproduce.py` does not repeat its analysis.

The programs in `src/` that trained the earlier experiments are supplied for reading. Some of them ask for private records of the original runs, such as freeze and admission files, and for the original folder layout, so they do not run from this repository without changes.

## Level 3: trial run of the main experiment

Create the environment with `environment/requirements-main-cpu.txt` or build the container (`environment/README.md`). The role `development` needs no lock record. It downloads eight data sets from OpenML and takes Digits from scikit-learn.

```bash
cd protocol_code
python src/data.py --config configs/datasets.json --out ../work/dev --role development --home ../work/sklearn
python src/run.py  --run ../work/dev_run --data ../work/dev --config configs/datasets.json --ramps configs/ramps.json --role development --workers 3
python src/analyze.py --run ../work/dev_run --data ../work/dev --config configs/datasets.json --ramps configs/ramps.json --role development --out ../work/dev_analysis
```

For a shorter trial, add `--units qsar_s0_clean,qsar_s0_sym20` to the second command. The analysis needs all cells of the two main label conditions. An interrupted run is continued by the same command.

The tests of the programs run one by one, each with an empty work folder as its argument, for example `python tests/test_judge.py` or `python tests/test_cell.py ../work/test_cell`. The job files in `jobs/` show the arguments. `tests/test_core.py`, `tests/check_archive.py`, and the tests in `repeats/` need the folder of the earlier experiments (see below).

## Level 4: complete new run

The programs open the 28 new data sets only with a lock record, a list of the checksums of all programs and settings, and with its published checksum. The record of the study names the locked files. The public files differ from them in comments and labels, so the programs refuse that record, as they should. For your own run, make a new record for the files that you have:

```bash
python scripts/make_lock_record.py --container <64 hexadecimal digits>      # prints the sha256 of the record
export F06_IMAGE=<the same 64 digits>
```

The digits identify your environment. Use the sha256 of your container file, or, without a container, the sha256 of the output of `pip freeze`. The programs store the value and refuse to mix cells from different environments. Then, in `protocol_code/`:

```bash
python src/data.py --config configs/datasets.json --out ../work/new --role new --home ../work/sklearn --freeze LOCK.json --lock-sha256 <sha256 of the record>
```

Before the first training, write down which data sets the preparation excluded. In the study there was none. Save this file as `../work/exclusions.json`, with the time of your decision and the sha256 of `../work/new/MANIFEST.json`:

```json
{"classified_at": "<date and time with its zone, not in the future>", "manifest_sha256": "<sha256>", "exclusions": {}}
```

```bash
python src/run.py --run ../work/main_run --data ../work/new --config configs/datasets.json --ramps configs/ramps.json --role new \
  --freeze LOCK.json --lock-sha256 <sha256 of the record> --image-digest configs/container.sha256 --exclusions ../work/exclusions.json --workers 54
python src/analyze.py --run ../work/main_run --data ../work/new --config configs/datasets.json --ramps configs/ramps.json --role new \
  --freeze LOCK.json --lock-sha256 <sha256 of the record> --image-digest configs/container.sha256 --out ../work/main_analysis
cd ..
python scripts/make_run_tables.py --cells work/main_run/cells --config protocol_code/configs/datasets.json --out work/main_tables
```

The run writes 756 cells with about 2.5 GB. Runs on another processor or with other package versions give slightly different networks. On two computers with the same package versions, 154 of 630 selections of the searches differed in a test on the development sets, and the mean interactions differed by 0.05 to 0.39 points (protocol, Section 14). All cells of the study come from one kind of processor (Intel Xeon Platinum 8480+) and one container.

The second analysis reads the same run folder: `python second_analysis/code/analyze2.py --run work/main_run --out work/second` and `python second_analysis/code_s/analyze3.py --run work/main_run --out work/second_secondary`.

## Level 5: CIFAR-10N

Obtain `cifar-10-python.tar.gz` and `CIFAR-10_human.pt` from their official sources (DATA.md) and use the graphics environment. A trial needs no lock record:

```bash
cd protocol_code
python cifar/cifar_data.py --images <cifar-10-python.tar.gz> --labels <CIFAR-10_human.pt> --out ../work/cifar --trial
python cifar/cifar_run.py --run ../work/cifar_run --data ../work/cifar --config configs/cifar.json --trial --conditions clean,random1 --max-runs 2 --single
```

The full experiment needs a lock record (level 4) and prepares the data with `--freeze LOCK.json --lock-sha256 <sha256 of the record>` in place of `--trial`. The study used two run folders, one for clean labels and the first human label, and one for the worst label. Each one is trained, scored, and analyzed by three commands:

```bash
export CUBLAS_WORKSPACE_CONFIG=:4096:8      # for the deterministic mode, as in jobs/cifar5.slurm
python cifar/cifar_run.py --run ../work/cifar_1 --data ../work/cifar --config configs/cifar.json --conditions clean,random1 --single --freeze LOCK.json --lock-sha256 <sha256 of the record> --image-digest configs/container.sha256
python cifar/cifar_score.py --run ../work/cifar_1 --data ../work/cifar --config configs/cifar.json --conditions clean,random1 --freeze LOCK.json --lock-sha256 <sha256 of the record> --image-digest configs/container.sha256 --out ../work/cifar_1_scores
python cifar/cifar_analyze.py --scores ../work/cifar_1_scores --out ../work/cifar_1_tables
```

For the second folder, use `--conditions worst` and other names. An interrupted training is continued by the same command. A run took about ten minutes on a Tesla V100. `scripts/make_human_label_tables.py` writes the tables of runs from these folders, and `second_analysis/code_b/analyze_b.py --run <run folder> --scores <scores folder> --data <data folder> --out <new folder>` is the second analysis.

A new run gives other networks than those of the study if the graphics processor or the software differs.

## What cannot be repeated from here

- The stored predictions of the study are not here, so its measures of single networks (accuracy, calibration error) can be compared with those of a new run, but not computed again from its logits.
- The repeats of the earlier experiments cannot be started (next section), and the programs of the earlier experiments are for reading (level 2).
- The second analysis reads complete run folders, so it needs a new run.
- Two computers rarely give the same networks (level 4), so a new run gives values close to those of the study and not equal to them.

## The repeats of the earlier experiments

`protocol_code/repeats/run_repeats.py` trains the earlier experiments again with their original programs and compares them with the stored runs. It reads a project folder with the original programs, inputs, freeze records, and one file for each of the earlier runs, about 10,000 files. This folder is not part of the repository, so **the repeats cannot be started from the repository alone**. The programs show how the repeats were made. The stored runs of both executions stand side by side in `results/repeats/repeated_runs.csv`, and `scripts/make_repeat_tables.py` made this table. The programs name the folders by neutral names:

| Folder in the programs | Experiment | In this repository |
|---|---|---|
| `experiments/2026-09-04_equal_update_budget_factorial` | equal-budget factorial | `src/factorial/`, `config/factorial.json`, `results/factorial/` |
| `experiments/2026-09-04_method_specific_search` | validation search | `src/tuning/`, `config/tuning.json`, `results/tuning/` |
| `experiments/2026-08-26_locked_confirmatory_matrix` | 18-task comparison, second run | `src/locked/`, `results/locked/` |
| `experiments/2026-08-26_fashion_mnist_layer` | Fashion-MNIST, second run | `src/cnn/`, `results/cnn/` |
| `experiments/2026-08-26_strong_baseline_fidelity` | program of the four published rules | `src/locked/strong_baseline_fidelity.py` |
| `code`, `replication_package/data` | first six-task study, 18-task comparison (first run), streams | `src/predecessor/`, `data/`, `results/predecessor/` |

The complete comparison of the repeats ended with exit code 4, because the control for the Electricity stream was not met. By the rule of the protocol, the values with the corrected scaling are therefore marked as not verified (`results/repeats/results.md`).

## Job files

The files in `protocol_code/jobs/` ran on a cluster with Slurm and Apptainer. `ACCOUNT`, `CPU_PARTITION`, `GPU_PARTITION`, and `/path/to/work` stand for the settings of that cluster. The files check the code against a list of checksums beside the version folder (`../<version>.sha256`), which you have to make for your copy with `sha256sum`.
