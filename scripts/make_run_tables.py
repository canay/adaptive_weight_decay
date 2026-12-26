"""Tables of runs of the main experiment as CSV files, from the finished cells of protocol_code/src/run.py.

  python scripts/make_run_tables.py --cells <run folder>/cells --config protocol_code/configs/datasets.json --out results/main_experiment/runs

One cell is one data set, split, label condition, and setting. The program reads one cell after the other (selection.json, runs.jsonl,
development.jsonl, and the traces in arrays.npz), so it needs little memory. It trains nothing and computes no statistic: every value is copied
from the records, except the equivalent constant (its formula is in COLUMNS.md) and the names of paths, rules, and conditions, which are those
of the paper. Columns: results/main_experiment/COLUMNS.md. Needs NumPy only.
"""
import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

CONDITION = {"clean": "clean", "sym20": "symmetric_20", "cls20": "class_dependent_20", "sym10": "symmetric_10", "sym40": "symmetric_40"}
SETTING = {"main": "main", "lr001": "learning_rate_0.001", "wide": "hidden_256_128"}
RULE = {"none": "none", "fixed": "constant", "A": "A", "B": "B", "Bpeak": "B_release", "AdaDecay": "AdaDecay", "AWD": "AWD", "SWD": "SWD", "CWD": "CWD", "CPR": "CPR", "GCE": "constant", "path": "program"}
PATH = {                                                                      # name of an assignment in the program -> name in the tables
    "published": "preset", "rate": "rate_only", "strength": "strength_only", "joint": "joint_search", "target1": "target_level_1", "target3": "target_level_3", "positive": "joint_search_without_zero",
    "constant": "amount_matched_constant", "frozen": "frozen_constant", "other": "path_of_another_seed", "reversed": "reversed_path", "ramp": "simple_ramp", "schedule": "fixed_ramp",
    "exact1": "exact_match_level_1", "exact3": "exact_match_level_3", "transfer1": "transfer_level_1", "transfer3": "transfer_level_3", "none": "no_decay", "gce": "gce_preset", "gce3": "gce_constant_3",
    "average": "averaged_search", "early": "early_stopping", "twin": "twin_criterion"}
WINDOWS = 30
NETWORK = ("data_set openml_id split seed label_condition setting run_id paths rule strength slope cpr_start loss learning_rate hidden_units steps_per_window stopped_after_window usable finite attempts "
           "factor_not_positive smallest_factor total_decay total_decay_windows_1_to_15 equivalent_constant releases test_correct test_rows test_correct_by_class test_rows_by_class test_ece test_nll test_confidence "
           "test_logit_scale test_top_share averaged_test_correct averaged_test_correct_by_class averaged_test_ece averaged_test_nll score_from_class_shares training_rows training_correct wrong_label_rows "
           "wrong_labels_learned true_labels_on_wrong_rows marked_rows marked_rows_with_wrong_label_predicted loss_last_window weight_norm").split()
CANDIDATE = ("data_set openml_id split label_condition run_id chosen_by rule strength slope cpr_start loss learning_rate usable finite attempts factor_not_positive smallest_factor total_decay equivalent_constant "
             "validation_correct validation_rows validation_correct_clean_labels validation_correct_averaged_weights validation_correct_by_window training_rows training_correct wrong_label_rows wrong_labels_learned "
             "true_labels_on_wrong_rows loss_last_window weight_norm").split()
CHOICE = "data_set openml_id split label_condition path rule candidates not_usable chosen_run chosen_rule strength slope cpr_start learning_rate stopped_after_window validation_correct validation_rows tied strength_at_end rate_at_end run_that_clean_labels_choose".split()
TUNING = "data_set openml_id split label_condition setting rule level seed target_total_decay state trials known_runs result_run strength ratio_to_target within_10_percent more_than_25_percent_off".split()
TRIAL = "data_set openml_id split label_condition setting rule level seed trial run_id strength usable total_decay ratio_to_target is_result".split()
SUBSTITUTE = "data_set openml_id split label_condition setting path rule seed run_id reason".split()


def show(x):
    """text of one value: empty if missing, 1/0 for true and false, twelve significant digits for a decimal number"""
    if x is None:
        return ""
    if isinstance(x, bool):
        return "1" if x else "0"
    if isinstance(x, float):
        return "%d" % x if x == int(x) and abs(x) < 1e15 else "%.12g" % x
    if isinstance(x, (list, tuple)):
        return " ".join(show(v) for v in x)
    return str(x)


class Table:
    def __init__(self, folder, name, columns):
        self.path, self.columns, self.rows = folder / name, columns, 0
        self.file = open(self.path, "w", encoding="utf-8", newline="")
        self.csv = csv.writer(self.file, lineterminator="\n")
        self.csv.writerow(columns)

    def add(self, row):
        lacking = set(row) ^ set(self.columns)
        if lacking:
            raise SystemExit("columns do not match: %s" % sorted(lacking))
        self.csv.writerow([show(row[c]) for c in self.columns])
        self.rows += 1


def equivalent(decay, lr, steps):
    """the constant coefficient with the same total decay in the same number of steps"""
    return None if decay is None else -math.expm1(-decay / steps) / lr


def setting_of(spec):
    return dict(rule=RULE[spec["rule"]], strength=spec.get("strength"), slope=spec.get("alpha"), cpr_start=spec.get("warm"), learning_rate=spec["lr"], loss=spec.get("loss", "cross_entropy"))


def lines(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for n in ("cells", "config", "out"):
        a.add_argument("--" + n, required=True)
    a = a.parse_args()
    cells, out = Path(a.cells), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    entry = {e["key"]: e for e in json.loads(Path(a.config).read_text(encoding="utf-8"))}
    where = {"%s_s%d_%s%s" % (k, s, c, "" if t == "main" else "_" + t): (e["index"], k, s, c, t) for k, e in entry.items() for s in range(3) for c in CONDITION for t in SETTING}
    found = sorted((p for p in cells.iterdir() if p.is_dir()), key=lambda p: (where[p.name][0], where[p.name][2], list(CONDITION).index(where[p.name][3]), list(SETTING).index(where[p.name][4])))
    tables, counts, not_scored = {}, Counter(), 0
    fixed = {n: Table(out, n + ".csv", c) for n, c in (("search_choices", CHOICE), ("tuning_results", TUNING), ("tuning_trials", TRIAL), ("substitutes", SUBSTITUTE),
                                                       ("program_paths", ["data_set", "openml_id", "split", "label_condition", "seed", "run_id"] + ["window_%d" % w for w in range(1, WINDOWS + 1)]))}
    for i, folder in enumerate(found, 1):
        _, key, split, condition, setting = where[folder.name]
        here = dict(data_set=entry[key]["name"], openml_id=entry[key]["openml_id"], split=split, label_condition=CONDITION[condition])
        choice = json.loads((folder / "selection.json").read_text(encoding="utf-8"))
        steps = choice["steps"] * WINDOWS
        used, shares = {}, []
        for role, run in choice["roles"].items():
            arm, rule, seed = role.split("|")
            if run == "shares":
                shares.append(role)
            else:
                used.setdefault(run, []).append((arm, rule, int(seed)))
        records = {}
        name = "evaluation_networks_%s%s.csv" % (CONDITION[condition], "" if setting == "main" else "_" + SETTING[setting])
        if name not in tables:
            tables[name] = Table(out, name, NETWORK)
        for r in lines(folder / "runs.jsonl"):
            if "spec" not in r or r["spec"].get("rule") not in RULE:             # the record of the class shares is no network
                counts["records of class shares"] += 1
                continue
            records[r["id"]] = r
            roles = used.get(r["id"], [])
            if any(s != r["seed"] for _, _, s in roles):
                raise SystemExit("an assignment has another seed than its network: %s %s" % (folder.name, r["id"]))
            t, m, usable = r.get("test") or {}, r.get("test_average") or {}, r["usable"]
            tables[name].add(dict(here, seed=r["seed"], setting=SETTING[setting], run_id=r["id"], paths=";".join("%s:%s" % (PATH[p], "constant" if x == "GCE" else RULE[x]) if (p, x) != ("joint", "GCE") else "gce_search:constant" for p, x, _ in roles),
                                  **setting_of(r["spec"]), hidden_units=r["hidden"], steps_per_window=choice["steps"], stopped_after_window=r.get("stop"),
                                  usable=usable, finite=r["finite"], attempts=r["attempts"], factor_not_positive=r["nonpositive"], smallest_factor=r["factor_min"], total_decay=r["dose"] if usable else None, total_decay_windows_1_to_15=r["dose_early"] if usable else None,
                                  equivalent_constant=equivalent(r["dose"], r["spec"]["lr"], r["steps"]) if usable else None, releases=r["releases"], test_correct=t.get("correct"), test_rows=t.get("n"),
                                  test_correct_by_class=t.get("class_correct"), test_rows_by_class=t.get("class_n"), test_ece=t.get("ece"), test_nll=t.get("nll"), test_confidence=t.get("confidence"), test_logit_scale=t.get("logit_scale"),
                                  test_top_share=t.get("top_share"), averaged_test_correct=m.get("correct"), averaged_test_correct_by_class=m.get("class_correct"), averaged_test_ece=m.get("ece"), averaged_test_nll=m.get("nll"),
                                  score_from_class_shares=r["replaced"], training_rows=r.get("train_n"), training_correct=r.get("train_correct"), wrong_label_rows=r.get("wrong_n"), wrong_labels_learned=r.get("wrong_reproduced"),
                                  true_labels_on_wrong_rows=r.get("wrong_repaired"), marked_rows=r.get("marked_n"), marked_rows_with_wrong_label_predicted=r.get("marked_predicted"), loss_last_window=r.get("last_loss"), weight_norm=r["norm"]))
            group = "main" if setting == "main" else "robustness"
            counts[group + ": evaluation networks"] += 1
            counts[group + ": training attempts"] += r["attempts"]
            counts[group + ": networks that are not finite"] += not r["finite"]
            counts[group + ": networks with a factor that is not positive"] += bool(r["nonpositive"]) and r["finite"]
            counts[group + ": not finite and in use"] += (not r["finite"]) and bool(roles)
            not_scored += not roles
            if r["spec"]["rule"] == "path":
                fixed["program_paths"].add(dict(here, seed=r["seed"], run_id=r["id"], **{"window_%d" % (w + 1): v for w, v in enumerate(r["spec"]["path"])}))
        winners = {}
        for role, c in choice["choices"].items():
            path, rule = role.split("|")
            shown = "gce_search" if rule == "GCE" else PATH[path]
            winners.setdefault(c["run"], []).append("%s:%s" % (shown, RULE[rule]))
            spec = setting_of(c["spec"]) if c.get("spec") else dict.fromkeys(("rule", "strength", "slope", "cpr_start", "learning_rate"))
            fixed["search_choices"].add(dict(here, path=shown, rule=RULE[rule], candidates=c.get("candidates"), not_usable=c.get("not_usable"), chosen_run=c["run"], chosen_rule=spec["rule"] or ("none" if path == "early" else None),
                                             strength=spec["strength"], slope=spec["slope"], cpr_start=spec["cpr_start"], learning_rate=spec["learning_rate"] if spec["learning_rate"] is not None else c.get("rate"),
                                             stopped_after_window=c.get("window"), validation_correct=c.get("correct"), validation_rows=c.get("validation_rows"), tied=c.get("ties"), strength_at_end=c.get("strength_end"),
                                             rate_at_end=c.get("rate_end"), run_that_clean_labels_choose=c.get("clean_labels_choose")))
        candidates = lines(folder / "development.jsonl")
        if candidates:
            name = "search_candidates_%s.csv" % CONDITION[condition]
            if name not in tables:
                tables[name] = Table(out, name, CANDIDATE)
        for r in candidates:
            tables[name].add(dict(here, run_id=r["id"], chosen_by=";".join(winners.get(r["id"], [])), **setting_of(r["spec"]), usable=r["usable"], finite=r["finite"], attempts=r["attempts"], factor_not_positive=r["nonpositive"],
                                  smallest_factor=r["factor_min"], total_decay=r["dose"] if r["usable"] else None, equivalent_constant=equivalent(r["dose"], r["spec"]["lr"], r["steps"]) if r["usable"] else None, validation_correct=r.get("val_correct"),
                                  validation_rows=r.get("val_n"), validation_correct_clean_labels=r.get("val_correct_true"), validation_correct_averaged_weights=r.get("val_correct_average"), validation_correct_by_window=r.get("val_by_window"),
                                  training_rows=r.get("train_n"), training_correct=r.get("train_correct"), wrong_label_rows=r.get("wrong_n"), wrong_labels_learned=r.get("wrong_reproduced"), true_labels_on_wrong_rows=r.get("wrong_repaired"),
                                  loss_last_window=r.get("last_loss"), weight_norm=r["norm"]))
            counts["search candidates"] += 1
        for role, n in choice["tuning"].items():
            path, rule, seed = role.split("|")
            level = int(path.replace("target", ""))
            both = dict(here, setting=SETTING[setting], rule=RULE[rule], level=level, seed=int(seed))
            fixed["tuning_results"].add(dict(both, target_total_decay=n["target"], state=n["state"], trials=n["trials"], known_runs=n["known_runs"], result_run=n["run"], strength=n["strength"], ratio_to_target=n["ratio"],
                                             within_10_percent=n["hit"], more_than_25_percent_off=n["far"]))
            for j, run in enumerate(n["trial_runs"], 1):
                r = records[run]
                fixed["tuning_trials"].add(dict(both, trial=j, run_id=run, strength=r["spec"].get("strength", 0.0), usable=r["usable"], total_decay=r["dose"] if r["usable"] else None, ratio_to_target=r["dose"] / n["target"] if r["usable"] else None, is_result=run == n["run"]))
        for role, reason in choice["substitutes"].items():
            arm, rule, seed = role.split("|")
            run = choice["roles"][role]
            fixed["substitutes"].add(dict(here, setting=SETTING[setting], path=PATH[arm], rule=RULE[rule], seed=int(seed), run_id="class_shares" if run == "shares" else run, reason=reason))
        counts["cells"] += 1
        counts["assignments scored by class shares"] += len(shares)
        counts["assignments"] += len(choice["roles"])
        if i % 84 == 0:
            print("%d of %d cells" % (i, len(found)), flush=True)
    for t in [*tables.values(), *fixed.values()]:
        t.file.close()
        print("%-62s %7d rows %9d bytes" % (t.path.name, t.rows, t.path.stat().st_size))
    counts["evaluation networks without an assignment"] = not_scored
    print(json.dumps(dict(sorted(counts.items())), indent=1))


if __name__ == "__main__":
    main()
