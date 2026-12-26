"""F06-MC-010, Part B, second analysis: results_b.md, the tables of results_b.json for people. Nothing is computed here."""
ORDER = ("fixed", "A", "B", "AdaDecay", "AWD", "SWD", "CWD")


def num(v, digits=2, scale=1):
    return "n/a" if v is None else "%.*f" % (digits, scale * v)


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(v) for v in r) + " |" for r in rows] + [""]


def seed_name(key):
    return None if key is None else "%s, seed %s" % tuple(key.split("|"))


def report(result, arms):
    out = ["# F06-MC-010, Part B: second analysis of `%s`" % result["run_folder"], "", "Date/time: %s" % result["written"], "Program: report_b.py",
           "Written from: protocol, Section 15", "Definitions: DEFINITIONS.md", ""]
    if result["status"] != "done":
        return "\n".join(out + ["## TOOL FAULT", "", "A check failed; no number is given.", ""] + ["- " + x for x in result["faults"][:200]]) + "\n"
    a = result["against_the_run_folder"]
    out += ["Role of the run folder: %s. Checks passed: %d. Descriptive only. Accuracy in points; mean ± standard deviation over three seeds (divisor n - 1)."
            % (result["role"], result["checks"]), "", "## Choices against the run folder", "",
            "Compared %d (%s), different %d." % (a["compared"], ", ".join("%s %d" % v for v in a["by_kind"].items()), a["different"]), ""]
    if a["different"]:
        out += table(["Choice", "Second analysis", "Run folder"], [[x["choice"], x["second"], x["run_folder"]] for x in a["differences"]])
    for title, v in (("Choices without a run in the folder", a["choices_without_a_run_in_the_folder"]),
                     ("Runs that the rules do not ask for", a["runs_that_the_rules_do_not_ask_for"]), ("Folders left in work/", result["folders_left_in_work"])):
        out += ["%s: %s." % (title, "; ".join(v)), ""] if v else []
    for c, x in result["conditions"].items():
        out += condition(c, x, arms)
    return "\n".join(out) + "\n"


def condition(c, x, arms):
    means, t, g = x["means"], x["tuning_summary"], x["ranges"]["accuracy"]

    def pm(arm, rule, k, digits=2, scale=100):
        v = means[arm][rule][k]
        return "n/a" if v["mean"] is None else "%s ± %s" % (num(v["mean"], digits, scale), num(v["sd"], digits, scale))
    ratio = lambda arm, rule: num(means[arm][rule]["ratio"]["mean"], 3)
    hits = lambda rule: "exact" if rule == "fixed" else "n/a" if t["hits"] is None else "%d of 3" % t["hits_by_rule"][rule]

    out = ["## Condition %s" % c, "", "Wrong training labels: %d of %d. Reference constant %s, GCE constant %s, stopping epoch %s, target total decay %s (%d steps per epoch)."
           % (x["wrong_labels"], x["images"], x["reference"], x["gce_constant"], x["early"]["epoch"], num(x["target"], 6), x["steps_per_epoch"]), ""]
    constants = sorted(x["searches"]["ce"]["table"], key=float)
    out += table(["Correct held-out images (of %d), constant" % x["held_out"]] + constants,
                 [[k] + ["n/a" if s["table"][v] is None else s["table"][v] for v in constants] for k, s in x["searches"].items()])
    out += table(["Rule", "Published", "Decay / target", "At the target", "Decay / target", "Hits", "Target minus published"],
                 [[r, pm("published", r, "accuracy"), ratio("published", r), pm("target", r, "accuracy"), ratio("target", r), hits(r),
                   num(x["change"][r]["accuracy"]["mean"], 2, 100)] for r in ORDER])

    lacking = ["Missing for the range of the seven rules, %s: %s." % (p, "; ".join(v)) for p, v in g["missing"].items() if v]
    blocks = [("Range of the seven rules", g["seven_rules"])]
    if lacking:
        out += [line for text in lacking for line in (text, "")]
        blocks.append(("Range of the rules complete on both paths (%s)" % (", ".join(g["complete_rules"]) or "none"), g["rules_complete_on_both_paths"]))
    for title, b in blocks:
        rows = [("means", b)] + [("seed " + s, y) for s, y in b["by_seed"].items()]
        out += table([title, "Published", "Target", "Shrinks by (points)", "Shrinks by (%)"],
                     [[k] + [num(y[p] and y[p]["range"], 3) for p in ("published", "target")] + [num(y["shrinks_by"], 3), num(y["shrinks_by_share"], 1, 100)] for k, y in rows])

    out += table(["Arm", "Rule", "Accuracy", "Calibration error", "Neg. log-likelihood", "Learned wrong labels (%)", "Excess over the clean network (%)", "Equivalent constant"],
                 [[arm, r, pm(arm, r, "accuracy"), pm(arm, r, "ece", 4, 1), pm(arm, r, "nll", 4, 1), pm(arm, r, "learned_share"), pm(arm, r, "excess"),
                   num(means[arm][r]["equivalent"]["mean"], 4)] for arm, of_arm in arms for r in of_arm])

    out += ["Tunings: %d, hits: %s, largest deviation from the target: %s%% (%s), trials: %d, ended: %s. More than 25%% off: %s."
            % (t["tunings"], "n/a" if t["hits"] is None else t["hits"], num(t["largest_deviation"], 1, 100), seed_name(t["of"]), t["trials"],
               ", ".join("%s %d" % v for v in t["states"].items()) or "none", "; ".join(map(seed_name, t["more_than_25_percent_off"] or [])) or "none"), ""]
    pair = lambda y: "%.6g, %s" % (y["strength"], num(y["ratio"], 4))
    tunings = sorted(x["tunings"].items(), key=lambda v: (ORDER.index(v[0].split("|")[0]), v[0]))
    rows = [[seed_name(k), pair(y["published"]), "; ".join(map(pair, y["trials"])) or "none", y["state"], "none" if y["run"] is None else pair(y), "yes" if y["hit"] else "no"]
            for k, y in tunings if y["published"]]
    out += table(["Rule and seed", "Published: strength, ratio", "Trials: strength, ratio", "Ended", "Result", "Hit"], rows) if rows else []

    n = x["trainings"]
    out += table(["Trained for", "Runs", "Attempts", "Repeated"],
                 [[k, v["runs"], v["attempts"], v["repeated"]] for k, v in n["by_purpose"].items()] + [["all", n["runs"], n["attempts"], len(n["repeated"])]])
    for title, v in (("Roles without a result", ["%s (%s)" % y for y in n["roles_without_a_result"].items()]),
                     ("Finite, but a decay factor was not positive (scored as they are)", n["finite_but_not_usable"]),
                     ("Another run stands in", ["%s (%s)" % y for y in n["roles_where_another_run_stands_in"].items()]),
                     ("Runs repeated once", ["%s, %s, %s" % (y["run"], y["purpose"], y["reason"]) for y in n["repeated"]]),
                     ("Runs whose log differs from the record", n["log_differs"])):
        out += ["%s: %s." % (title, "; ".join(v) if v else "none"), ""]
    return out
