# What was checked in this state of the repository

Date: 26 December 2026. No network was trained for these checks.

- **Checksums.** Every entry of `SHA256SUMS.txt` matches its file. Every checksum in `preregistration/` is in `LOCKED_FILES.csv`.
- **Programs.** Every Python file compiles. The public programs were compared with the locked ones and with the earlier public files: both syntax trees were walked together, without comments and docstrings. They differ only in listed strings and names (`protocol_code/locked_lists/replacements.csv` for the locked files). Job files were compared line by line without their comments. No number, setting of a run, operator, or order of statements differs. The job files and some programs in `protocol_code/repeats/` and `protocol_code/tests/` name neutral folders and settings of the cluster instead of the original ones.
- **Tables.** `scripts/make_tables.py` ended without a difference. Its numbers were compared with the printed tables of the paper and of the supplementary file and with the additional tables: 1,952 numbers in Tables 2 to 11 and A.1 to E.2, 3,201 in Tables S2 to S18, and 4,591 in Tables R1 to R27, all equal at the printed digits. `additional_tables.md` holds the same 4,591 values as the 27 files `printed/table_R*.csv`.
- **Main experiment.** `scripts/recompute_interactions.py` computes the interactions of all 28 data sets on seven paths from the tables of runs. They agree with the locked result files within 2e-10. The tables hold 80,314 and 29,892 evaluation networks and 86,436 candidates.
- **CIFAR-10N.** `scripts/recompute_human_labels.py` makes every choice again from the tables of runs. All of its 708 comparisons with the locked and the second analysis agree within a relative 1e-9.
- **Repeats.** `scripts/make_repeat_tables.py` counts the runs with equal accuracy and the differences between both executions for every experiment. All of them agree with the table in `results/repeats/results.md` at the printed precision.
- **Earlier experiments.** `python reproduce.py` ended with `ANALYSIS_REPRODUCTION_PASS` on 26 December 2026 (Python 3.12.12, NumPy 2.3.5, pandas 2.3.3, SciPy 1.18.0).
- **Figures and self-tests.** `scripts/plot_main_figures.py`, `protocol_code/tests/test_judge.py`, and the self-tests of the second analysis ended without a fault.

**Not checked:** a complete new run from this repository, the commands with a graphics processor, and equality of a new run on another processor.

`results/locked/analysis_summary.json` holds the checksums of the analysis rule and of the program `src/locked/analyze_confirmatory.py` as they were at the time of that analysis. The files here differ from them in names and in the header of a report.
