# Second analysis

The programs here compute the results again from the records of the runs. Those in `code/`, `code_s/`, `code_c/`, and `code_b/` were written from the protocol, without access to the locked analysis; `code_s/` uses the statistics of `code/`. `coefficients/` and `code_r/` read the records once more for one figure and for numbers of the supplementary file. `code_r/` was written with knowledge of the first results.

| Folder | Subject | Result file |
|---|---|---|
| `code/` | main tests of the main experiment | `results/main_tests.json` |
| `code_s/` | its secondary analyses | `results/secondary_analyses.json` |
| `coefficients/` | mean coefficients of rules A and B (Figure 3), read twice | `results/coefficients.json` |
| `code_r/` | counts of candidates, agreement of predictions, decay of each tensor, and further outcomes | `results/second_reading.json` |
| `code_c/` | repeats of the earlier experiments | `results/repeats.json` |
| `code_b/` | CIFAR-10N; definitions in [DEFINITIONS.md](code_b/DEFINITIONS.md) | `results/human_labels_*.json`; comparison with the locked files: [human_labels_comparison.md](results/human_labels_comparison.md) |

The programs read run folders with the records of single networks, which are not in this repository, so they run after a new run ([REPRODUCE.md](../REPRODUCE.md)). Their self-tests need no data, for example `python second_analysis/code/analyze2.py --selftest` and `python second_analysis/code_b/analyze_b.py --selftest`.
