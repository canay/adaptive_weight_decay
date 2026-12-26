"""Tables of runs of the CIFAR-10N experiment as CSV files, from the finished run folders of protocol_code/cifar/cifar_run.py.

  python scripts/make_human_label_tables.py --run <run folder> --scores <scores folder> [--run <second folder> --scores <its scores>] --out results/human_labels/runs

Writes networks.csv (one row for each stored network), epochs.csv (one row for each run and epoch), and tuning.csv (one row for each run that a
tuning toward the target knew). The program reads the record of every run (runs/*/record.json) and decisions.json and scores.json of the scores. It
trains nothing and computes no statistic: every value is copied from the records, and the names of label conditions, roles, and rules are those of
the paper. The logits, predictions, and labels (scores.npz) are not read, because the labels of CIFAR-10N are not redistributed. Columns:
results/human_labels/README.md. Standard library only.
"""
import argparse
import csv
import json
from pathlib import Path

CONDITION = {"clean": "clean", "random1": "first_label", "worst": "worst_label"}
PART = {"all": "evaluation", "inner": "search"}
ROLE = {"published": "preset", "target": "target", "exact": "exact_match", "none": "no_decay", "early": "early_stopping", "gce": "gce_search"}
RULE = {"none": "none", "fixed": "constant", "A": "A", "B": "B", "AdaDecay": "AdaDecay", "AWD": "AWD", "SWD": "SWD", "CWD": "CWD", "path": "program"}
NETWORK = ("label_condition part seed run_id network roles rule strength slope loss learning_rate epochs steps_per_epoch usable finite attempts smallest_factor total_decay initial_weight_norm weight_norm "
           "loss_last_epoch held_out_correct held_out_images test_correct test_images test_correct_by_class test_images_by_class test_ece test_nll test_confidence test_logit_scale test_top_share wrong_label_images "
           "wrong_labels_learned correct_labels_predicted true_classes_predicted training_seconds").split()
EPOCH = "label_condition part seed run_id epoch learning_rate_sum coefficient internal_coefficient decayed_share total_decay loss weight_norm held_out_correct".split()
TUNING = "label_condition rule seed order run_id strength usable total_decay ratio_to_target is_result state trials within_10_percent more_than_25_percent_off target_total_decay".split()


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


def write(path, columns, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columns)
        for r in rows:
            if set(r) - set(columns):
                raise SystemExit("columns do not match: %s" % sorted(set(r) - set(columns)))
            w.writerow([show(r.get(c)) for c in columns])
    print("%-14s %6d rows %9d bytes" % (path.name, len(rows), path.stat().st_size))


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def score_columns(s):
    """the measures of one network, from one of the roles that it serves"""
    return dict(test_correct=s["correct"], test_images=s["n"], test_correct_by_class=s["class_correct"], test_images_by_class=s["class_n"], test_ece=s["ece"], test_nll=s["nll"], test_confidence=s["confidence"],
                test_logit_scale=s["logit_scale"], test_top_share=s["top_share"], wrong_label_images=s["wrong_labels"], wrong_labels_learned=s["train_wrong_labels"], correct_labels_predicted=s["train_correct_labels"],
                true_classes_predicted=s["train_truth"])


def tables(run, scores):
    """rows of the three tables for one run folder"""
    decisions, measured = load(scores / "decisions.json"), load(scores / "scores.json")["scores"]
    served = {}
    for role, d in decisions["roles"].items():
        condition, arm, rule, seed = role.split("|")
        if d["run"]:
            served.setdefault((d["run"], "stopping_epoch" if arm == "early" else "last"), []).append((ROLE[arm], RULE[rule], role))
    networks, epochs, tuning = [], [], []
    for path in sorted((run / "runs").glob("*/record.json")):
        r = load(path)
        s, t = r["spec"], r["trace"]
        here = dict(label_condition=CONDITION[r["condition"]], part=PART[r["part"]], seed=r["seed"], run_id=r["id"])
        for network in ["last"] + (["stopping_epoch"] if r["early"] else []):
            roles = served.pop((r["id"], network), [])
            values = [score_columns(measured[role]) for _, _, role in roles]
            if any(v != values[0] for v in values):
                raise SystemExit("two roles of one network have different values: %s" % r["id"])
            stop = r["early"] if network == "stopping_epoch" else None
            ran = stop["epoch"] if stop else len(t["dose"])
            state = stop or r
            networks.append(dict(here, network=network, roles=";".join("%s:%s" % (a, b) for a, b, _ in roles), rule=RULE[s["rule"]], strength=s.get("strength"), slope=s.get("alpha"), loss=s.get("loss", "cross_entropy"), learning_rate=s["lr"],
                                 epochs=ran, steps_per_epoch=r["steps"], usable=state["usable"], finite=state["finite"], attempts=r["attempts"], smallest_factor=state["factor_min"], total_decay=state["dose"], initial_weight_norm=r["norm0"],
                                 weight_norm=t["norm"][ran - 1], loss_last_epoch=t["loss"][ran - 1], held_out_correct=r["val_by_epoch"][-1] if r["val_by_epoch"] else None, held_out_images=r["val_n"] if r["val_by_epoch"] else None,
                                 training_seconds=r["seconds"], **(values[0] if values else {})))
        for i in range(len(t["dose"])):
            epochs.append(dict(here, epoch=i + 1, learning_rate_sum=t["rate_sum"][i], coefficient=t["coefficient"][i], internal_coefficient=t["internal"][i], decayed_share=t["decayed_share"][i], total_decay=t["dose"][i], loss=t["loss"][i],
                               weight_norm=t["norm"][i], held_out_correct=r["val_by_epoch"][i] if r["val_by_epoch"] else None))
    if served:
        raise SystemExit("roles without a record: %s" % sorted(served))
    for name, d in decisions["notes"].items():
        part = name.split("|")
        if part[1] == "tuning":
            for order, (strength, decay, run_id) in enumerate(d["known"]):
                tuning.append(dict(label_condition=CONDITION[part[0]], rule=RULE[part[2]], seed=int(part[3]), order=order, run_id=run_id, strength=strength, usable=decay is not None, total_decay=decay,
                                   ratio_to_target=None if decay is None else decay / d["goal"], is_result=run_id == d["run"], state=d["state"], trials=d["trials"], within_10_percent=d["hit"], more_than_25_percent_off=d["far"],
                                   target_total_decay=d["goal"]))
    return networks, epochs, tuning


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--run", action="append", type=Path, required=True)
    a.add_argument("--scores", action="append", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a = a.parse_args()
    if len(a.run) != len(a.scores):
        raise SystemExit("every run folder needs its scores folder")
    a.out.mkdir(parents=True, exist_ok=True)
    parts = [tables(run, scores) for run, scores in zip(a.run, a.scores)]
    networks, epochs, tuning = ([row for p in parts for row in p[i]] for i in range(3))
    write(a.out / "networks.csv", NETWORK, networks)
    write(a.out / "epochs.csv", EPOCH, epochs)
    write(a.out / "tuning.csv", TUNING, tuning)
    last = [r for r in networks if r["network"] == "last"]
    print("trainings %d: %s" % (len(last), ", ".join("%s, %s %d" % (c, p, sum((r["label_condition"], r["part"]) == (c, p) for r in last)) for c in CONDITION.values() for p in PART.values())))


if __name__ == "__main__":
    main()
