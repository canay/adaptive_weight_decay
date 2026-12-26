# Values and printed numbers of the tables

| File | Content |
|---|---|
| `printed/table_*.csv` | the tables of the paper, of its supplementary file (`S`), and of `additional_tables.md` (`R`) with the printed digits; a letter at the end names a part of a table. `scripts/make_tables.py` writes the same files again and compares them |
| `additional_tables.md` | Tables R1 to R27, the planned secondary analyses that the supplementary file of the paper leaves out |
| `supplement_numbers.csv` | one row for every number of Tables S2 to S18 and R1 to R27: table, row, column, printed text, format, and the place of the value |
| other files | unrounded values behind single tables ([ARTIFACTS.md](../../ARTIFACTS.md)) |

**Places in `supplement_numbers.csv`.** The column `keys` is a list of places in JSON. A place begins with the name of a file and goes on with its keys: `main_experiment` is `results/main_experiment/results.json`, `repeats` is `results/repeats/results.json`, `human_labels` joins the two `results.json` files in `results/human_labels/`, and `second_reading` is `second_analysis/results/second_reading.json`. The other names stand for tables of runs or of values and are read by the function `find` of `scripts/make_tables.py`. Words such as `holm two`, `quotient`, or `times` name a small computation on the places after them.

`second_reading` serves the tables R21 and R27, whose values the locked result file holds with four decimals only.

In `candidate_lists.csv`, a pair in the column `settings` is a strength with its slope. Only AdaDecay uses the slope, and for CPR the first number is the share of the training after which its constraint starts.

In `interaction_by_data_set.csv`, `calibration_repeated_factorial.csv`, and `calibration_single_tasks.csv`, the values of both analyses stand side by side.
