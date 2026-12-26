"""Tables of runs of the repeated earlier experiments, from the finished units of protocol_code/repeats/run_repeats.py.

  python scripts/make_repeat_tables.py --cells <run folder>/cells --out results/repeats

Writes repeated_runs.csv (one row per stored run, with the values of the first execution beside those of the repeat wherever this repository
holds the first execution) and search_choices.csv (the 180 selections of the validation search, first execution and repeat). The program trains
nothing. It prints, per source, how many runs give the same accuracy again and how large the differences are. Columns:
results/repeats/COLUMNS.md. Standard library only.
"""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = {"factorial": "equal_budget_factorial", "development": "validation_search", "archived_choice": "validation_search", "own_choice": "validation_search", "table": "first_six_task_study",
              "breadth": "18_task_comparison_first_run", "strong": "18_task_comparison_second_run", "fashion": "fashion_mnist_second_run", "stream": "streams"}
PHASE = {"development": "development", "archived_choice": "evaluation, choice of the first execution", "own_choice": "evaluation, new choice"}
ARM = {"none": "none", "fixed": "constant", "fixed1": "constant", "ctrl": "A", "ctrlA": "A", "ctrlB": "B", "ctrlBpp": "B_release", "adadecay": "AdaDecay", "adadecay_default": "AdaDecay_default", "adadecay_regime": "AdaDecay",
       "awd": "AWD", "swd": "SWD", "cwd": "CWD", "cpr_native": "CPR", "cpr_all": "CPR_all_parameters", "valtuned": "validation_tuning", "adamp_proj": "AdamP_projection", "cosine_wd": "cosine_schedule", "step_early_wd": "early_step_schedule"}
COLUMNS = ("unit run_id experiment phase data_set variant label_noise arm arm_in_program control learning_rate strength slope cpr_start seed scaling status accuracy ece train_accuracy first_accuracy first_ece first_train_accuracy "
           "accuracy_difference_points").split()


def table(path):
    with open(ROOT / "results" / path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def number(x):
    return None if x in (None, "") else float(x)


def first_execution():
    """key of a run -> (accuracy, ECE, training accuracy) in the result tables of the first execution"""
    out = {}
    for r in table("factorial/main_raw.csv"):
        out["factorial", r["dataset"], r["size"], number(r["noise"]), r["arm"], r["control"], int(r["seed"])] = (r["test_acc"], r["test_ece"], r["train_acc"])
    for r in table("tuning/all_trials.csv"):
        out["search", r["phase"], r["dataset"], number(r["noise"]), r["arm"], int(r["hp_index"]), int(r["seed"])] = (r["accuracy"], r["ece"], r["train_accuracy"])
    for r in table("predecessor/raw_runs.csv"):
        out["table", r["task"], r["method"], number(r["lr"]), number(r["lam0"]) or 0.0, int(r["seed"])] = (r["test_acc"], r["test_ece"], r["train_acc"])
    for r in table("predecessor/q1_suite/q1_raw.csv"):
        out["breadth", r["name"], r["method"], number(r["lam0"]) or 0.0, int(r["seed"])] = (r["test_acc"], r["test_ece"], r["train_acc"])
    for name, path in (("strong", "locked/confirmatory_raw.csv"), ("fashion", "cnn/architecture_raw.csv")):
        for r in table(path):
            out[name, r["dataset"], r["arm"], int(r["seed"])] = (r["test_acc"], r["test_ece"], r["train_acc"])
    for r in table("predecessor/streaming/streaming_raw.csv"):
        out["stream", r["stream"], r["method"], number(r["lam0"]) or 0.0, int(r["seed"])] = (r["prequential_acc"], None, None)
    return out


def describe(unit, r):
    """(columns that name the run, key in the result tables of the first execution)"""
    s, source, seed = r["setting"], r["source"], r["seed"]
    if source == "factorial":
        return dict(data_set=s["dataset"], variant=s["size"], label_noise=s["noise"], control=s["control"], learning_rate=.003, strength=None), (source, s["dataset"], s["size"], s["noise"], s["arm"], s["control"], seed)
    if source in PHASE:
        h = s["hp"]
        key = None if source == "own_choice" else ("search", s["phase"], s["dataset"], s["noise"], s["arm"], h["index"], seed)
        return dict(data_set=s["dataset"], variant="full", label_noise=s["noise"], control=None, learning_rate=h["lr"], strength=h.get("scale"), slope=h.get("alpha"), cpr_start=h.get("warm_fraction")), key
    if source == "stream":
        return dict(data_set=s["stream"], variant="stream", label_noise=None, control=None, learning_rate=None, strength=s["lam0"] if s["method"] == "fixed" else None), (source, s["stream"], s["method"], s["lam0"] or 0.0, seed)
    name, _, size = s["task"].rpartition("_")
    out = dict(data_set=name, variant="full" if size == "full" else "small", label_noise=0.0 if size == "full" else 0.2, control=None, learning_rate=s.get("lr"), strength=s.get("lam0") if s["method"] == "fixed" else None)
    if source == "table":
        return out, (source, s["task"], s["method"], s["lr"], s["lam0"] or 0.0, seed)
    if source == "breadth":
        return out, (source, s["task"], s["method"], s["lam0"] or 0.0, seed)
    return out, (source, s["task"], s["method"], seed)


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--cells", required=True)
    a.add_argument("--out", required=True)
    a = a.parse_args()
    first, gaps, rows, missing, choices = first_execution(), {}, 0, 0, []
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    show = lambda x: "" if x is None else "%.12g" % x if isinstance(x, float) else str(x)
    with open(out / "repeated_runs.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        for folder in sorted(Path(a.cells).iterdir()):
            info = json.loads((folder / "info.json").read_text(encoding="utf-8"))
            for name, c in sorted(info.get("choices", {}).items()):
                choices.append((name, c))
            for line in (folder / "runs.jsonl").read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                named, key = describe(folder.name, r)
                q = r["result"] or {}
                diverged = bool(q.get("diverged")) or not q
                value = [q.get(n) for n in (("test_acc", "test_ece", "train_acc") if "test_acc" in q else ("accuracy", "ece", "train_accuracy") if "accuracy" in q else ("prequential_acc", "", ""))]
                old = [number(x) for x in first[key]] if key in first else [None] * 3
                missing += key is not None and key not in first
                gap = 100 * (value[0] - old[0]) if value[0] is not None and old[0] is not None else None
                scaling = {"old": "old", "safe": "corrected"}.get(info.get("scaling"), "safe") if r["source"] != "fashion" and not folder.name.startswith("fashion") else "stored images"
                row = dict(dict.fromkeys(COLUMNS), unit=folder.name, run_id=r["id"], experiment=EXPERIMENT[r["source"]] if not (folder.name.startswith("fashion") and r["source"] == "breadth") else "fashion_mnist_first_run",
                           phase=PHASE.get(r["source"], "evaluation"), arm=ARM[r["arm"]], arm_in_program=r["arm"], seed=r["seed"], scaling=scaling, status="diverged" if diverged else "complete", accuracy=value[0], ece=value[1],
                           train_accuracy=value[2], first_accuracy=old[0], first_ece=old[1], first_train_accuracy=old[2], accuracy_difference_points=gap, **named)
                w.writerow([show(row[c]) for c in COLUMNS])
                rows += 1
                if gap is not None and not folder.name.endswith("__safe"):
                    gaps.setdefault((folder.name.split("__")[0], r["source"]), []).append(gap)
    with open(out / "search_choices.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        names = ("learning_rate", "strength", "slope", "cpr_start")
        w.writerow(["data_set", "label_noise", "arm", "arm_in_program", "changed"] + ["%s_%s" % (x, n) for x in ("first", "repeat") for n in names + ("validation_accuracy",)])
        for name, c in choices:
            d, noise, arm = name.split("__")
            part = lambda h: [show(h.get(n)) for n in ("lr", "scale", "alpha", "warm_fraction")]
            w.writerow([d, show(int(noise[1:]) / 100), ARM[arm], arm, "1" if c["changed"] else "0"] + part(c["archived"]) + [show(c["archived_accuracy"])] + part(c["own"]) + [show(c["own_accuracy"])])
    print("%d runs; %d without the expected run of the first execution; %d selections, %d changed" % (rows, missing, len(choices), sum(c["changed"] for _, c in choices)))
    for k, g in sorted(gaps.items()):
        print("%-10s %-16s runs %5d  same accuracy %5d  mean difference %7.3f  mean absolute difference %6.3f  largest %7.3f" % (*k, len(g), sum(x == 0 for x in g), sum(g) / len(g), sum(map(abs, g)) / len(g), max(map(abs, g))))


if __name__ == "__main__":
    main()
