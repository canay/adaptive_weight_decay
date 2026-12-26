# Programs of the main experiment, the repeats, and CIFAR-10N

One folder holds the three parts, because their programs import each other and check one common list of checksums.

| Folder | Content |
|---|---|
| `src/` | main experiment: data preparation (`data.py`), training step and rules (`core.py`), search and tuning (`tuning.py`), plan of a cell (`plan.py`), one cell (`cell.py`), supervisor (`run.py`), checks (`verify.py`), tests (`judge.py`), analysis (`analyze.py`) |
| `repeats/` | repeats of the earlier experiments and their comparison with the first execution |
| `cifar/` | CIFAR-10N with ResNet-18 |
| `configs/` | data sets, fixed ramps and constants, settings of CIFAR-10N, checksums of the containers |
| `docs/` | protocol, and the lists of the three OpenML suites |
| `tests/` | tests with invented data |
| `tools/` | fixed ramps, simulation of the power, comparison of prepared data |
| `jobs/` | job files for a cluster with Slurm and Apptainer |
| `vendor/` | the package adamp 0.3.0, which the earlier experiments used |
| `locked_lists/` | the two lists with the checksums of all locked code files, whose own checksums were published before the runs, and `replacements.csv`, every string and name that differs in the public files |

`F06-MC-010` is the identifier of the protocol, and the programs ask for a protocol file with the name `F06_MC010_PROTOCOL.md`. The table at the beginning of the protocol connects its names with those of the paper.

**Comments.** Remarks such as "version 9" name development versions of the programs before the lock. They say when a check was added and have no effect. The version that ran is the one in the locked lists. Remarks on the two routes of a job concern the queues of the cluster.

**Two locks.** The main experiment ran with the files of the first list. The second list adds the folder `vendor/` and changes the job file of the repeats; every program is the same.

**Files that were left out.** Twenty files of the two lists are not here: small tools of the working folder, for example for progress messages and working notes, and the tool that wrote the lock record, with its test and its job file, because it calls a program of the working folder. `LOCKED_FILES.csv` names them. Use `scripts/make_lock_record.py` for your own run.
