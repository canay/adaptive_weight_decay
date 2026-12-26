"""Tests of repeats/run_repeats.py with short units.   python repeats/test_run_repeats.py <project folder> <empty work folder>

The programs are copied into the work folder, so that a lock record and a failing worker can be tried without touching the originals."""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE, P, WORK = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
WORK.mkdir(parents=True)
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import data as D
import verify as V

good = bad = 0


def check(name, ok, note=""):
    global good, bad
    good, bad = good + bool(ok), bad + (not ok)
    print("%s  %s%s" % ("PASS" if ok else "FAIL", name, "  (%s)" % (note,) if note != "" else ""), flush=True)


def tree(name):
    """a copy of the programs"""
    for d in ("src", "repeats", "configs"):
        shutil.copytree(HERE.parent / d, WORK / name / d, ignore=shutil.ignore_patterns("__pycache__", "patch*", "dbg_*"))
    return WORK / name


def command(root, run, *more):
    return [sys.executable, str(root / "repeats/run_repeats.py"), "--run", str(WORK / run), "--project", str(P), "--beat", "3", *map(str, more)]


def call(*args, image=None):
    """image: the value of F06_IMAGE for this call (None: the environment as it is)"""
    import os
    env = None if image is None else dict(os.environ, F06_IMAGE=image)
    p = subprocess.run(command(*args), capture_output=True, text=True, encoding="utf-8", env=env)
    return p.returncode, p.stdout + p.stderr


def states(run, unit=None):
    rows = [json.loads(x) for x in (WORK / run / "units.jsonl").read_text(encoding="utf-8").splitlines()]
    return [x["state"] for x in rows if unit is None or x["unit_id"] == unit]


code, UNITS = tree("programs"), ("factorial__qsar__half__n0", "search__qsar__n20", "factorial__digits__half__n20", "stream__old")
trial = ("--trial", "--limit", 2, "--units", ",".join(UNITS))
check("neither a lock record nor a trial: refused", call(code, "r0")[0] == 4)
check("a trial without a limit: refused", call(code, "r0", "--trial")[0] == 4 and not (WORK / "r0").exists())
rc, out = call(code, "r1", "--trial", "--limit", 2, "--dry-run")
check("dry run: 65 units are planned, none is started", rc == 0 and out.count("pending") == 65 and not list((WORK / "r1/cells").iterdir()), out.splitlines()[0])
rc, out = call(code, "r1", *trial, "--workers", 1, "--stop-after", 1)
check("controlled stop after one unit", rc == 75 and [x.name for x in (WORK / "r1/cells").iterdir()] == [UNITS[0]], rc)
check("another limit in the same folder: refused", call(code, "r1", "--trial", "--limit", 3, "--units", ",".join(UNITS))[0] == 4)
(WORK / "r1/STOP").write_text("", encoding="utf-8")
rc, out = call(code, "r1", *trial)
check("a STOP file: nothing new starts", rc == 75 and len(list((WORK / "r1/cells").iterdir())) == 1, rc)
(WORK / "r1/STOP").unlink()
before = {p.name: D.sha(p) for p in (WORK / "r1/cells" / UNITS[0]).iterdir()}
p = subprocess.Popen(command(code, "r1", *trial, "--workers", 2), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
end = time.time() + 120
while not (WORK / "r1/units.jsonl").exists() or states("r1").count("supervisor_started") < 3 and time.time() < end:
    time.sleep(.2)
second = call(code, "r1", *trial)[0]
check("a second supervisor at the same time: refused", second == 3, second)
out = p.communicate()[0]
check("the next start finishes the other units", p.returncode == 0 and {x.name for x in (WORK / "r1/cells").iterdir()} == set(UNITS), out.strip().splitlines()[-1])
check("the finished unit was skipped and did not change", "skipped_validated" in states("r1", UNITS[0]) and before == {p.name: D.sha(p) for p in (WORK / "r1/cells" / UNITS[0]).iterdir()})
beats = [json.loads(x) for x in (WORK / "r1/heartbeat.jsonl").read_text(encoding="utf-8").splitlines()]
check("heartbeats name the unit and its phase", len(beats) > 0 and {b["unit_id"] for b in beats} <= set(UNITS), len(beats))
check("a further start has nothing to do", call(code, "r1", *trial)[0] == 0)
# version 6: every unit names the start record; a filled folder without its start record is refused
infos = [json.loads((p / "info.json").read_text(encoding="utf-8")) for p in (WORK / "r1/cells").iterdir()]
check("v6: every unit names the sha256 of the start record of its run folder", len(infos) == len(UNITS) and all(x.get("start_sha256") == D.sha(WORK / "r1/start.json") for x in infos))
shutil.copytree(WORK / "r1", WORK / "r1_without_start", ignore=shutil.ignore_patterns("start.json", "supervisor.lock"))
rc, out = call(code, "r1_without_start", *trial)
check("v6: a filled run folder without its start record is refused", rc == 4 and "earlier run but no start.json" in out and not (WORK / "r1_without_start/start.json").exists(), rc)
shutil.copytree(WORK / "r1", WORK / "r1_other_start", ignore=shutil.ignore_patterns("supervisor.lock"))
other = WORK / "r1_other_start/start.json"
D.write_json(other, dict(json.loads(other.read_text(encoding="utf-8")), first_started_at="2026-12-19T00:00:00+03:00"))
rc, out = call(code, "r1_other_start", *trial)
check("v6: units made under another start record are not accepted at a resume", rc not in (0, 75) and "does not pass its check" in out, rc)
q = WORK / "r1/cells" / UNITS[0] / "runs.jsonl"
raw = q.read_bytes()
q.write_bytes(raw[:-2] + b" }")
rc, out = call(code, "r1", *trial)
# version 9 (src/run.py): the finished unit that fails its check at a later start is moved out of cells/ to failed_cells/<record>
# (never deleted) after its durable record; the test no longer writes the old bytes back into cells/ (the folder is no longer there)
kept = sorted((WORK / "r1/failed_cells").iterdir()) if (WORK / "r1/failed_cells").is_dir() else []
records = sorted(p.name for p in (WORK / "r1/failed_checks").glob("*.json")) if (WORK / "r1/failed_checks").is_dir() else []
check("a changed result stops the supervisor; v9: the unit is kept apart in failed_cells/ with its changed file, and a durable record names it",
      rc == 2 and "does not pass its check" in out and not (WORK / "r1/cells" / UNITS[0]).exists() and len(kept) == 1 and (kept[0] / "runs.jsonl").read_bytes() == raw[:-2] + b" }"
      and records == [kept[0].name + ".json"], (rc, [p.name for p in kept], records))

# ---- a worker that fails
broken = tree("broken")
p = broken / "repeats/repeat.py"
t = p.read_text(encoding="utf-8")
anchor = "    pack, began = Pack(a.unit, a.progress, a.limit), time.time()\n"
assert t.count(anchor) == 1
p.write_text(t.replace(anchor, "    if a.unit == %r:\n        raise RuntimeError('broken on purpose')\n" % UNITS[0] + anchor), encoding="utf-8", newline="\n")
rc, out = call(broken, "r2", *trial, "--workers", 2)
# v5: D4 is not complete, so its comparison is not made and no unit of D5 or D6 (here stream__old) starts
check("a unit of D4 that fails twice: exit code 2, the other units of D4 are finished and D5 and D6 do not start", rc == 2 and states("r2", UNITS[0]).count("failed") == 2
      and {x.name for x in (WORK / "r2/cells").iterdir()} == set(UNITS[1:3]) and not list((WORK / "r2/attempts").glob("stream__old*")), rc)
check("other programs in the same folder: refused", call(code, "r2", *trial)[0] == 4)


# ---- v5 (decision 10): D4 first, then its comparison with the archive, then D5 and D6; (decision 11) the plan is checked
def d4_first():
    rc, out = call(code, "r4", "--trial", "--limit", 2, "--units", "stream__old,factorial__qsar__half__n0", "--workers", 1)
    rows = [json.loads(x) for x in (WORK / "r4/units.jsonl").read_text(encoding="utf-8").splitlines()]
    at = lambda unit, state: next(i for i, x in enumerate(rows) if x["unit_id"] == unit and x["state"] == state)
    gate = next(i for i, x in enumerate(rows) if x["state"] == "d4_compared")
    # version 9.2: the report and the log of the comparison of D4 lie beside the run folder, in r4.comparisons (it was r4/d4_comparison/01
    # and r4/logs/d4_comparison_01.log); the run folder holds no comparison folder and no comparison log
    place = WORK / "r4.comparisons" / "d4_comparison_01"
    report = json.loads((place / "results.json").read_text(encoding="utf-8"))
    return (rc == 0 and at("factorial__qsar__half__n0", "completed") < gate < at("stream__old", "running") and rows[gate]["exit_code"] == 0 and report["stage"] == "d4"
            and {x.name for x in (WORK / "r4/cells").iterdir()} == {"stream__old", "factorial__qsar__half__n0"} and rows[gate]["out"] == str(place)
            and (WORK / "r4.comparisons" / "d4_comparison_01.log").is_file() and not list((WORK / "r4").glob("*comparison*")) and not list((WORK / "r4/logs").glob("*comparison*"))), rc


def attempt(name, test):
    """an exception counts as a failure, so that every check of version 5 is reported also on older code"""
    try:
        ok, note = test()
    except Exception as e:                                                     # noqa: BLE001
        ok, note = False, "%s: %s" % (type(e).__name__, e)
    check(name, ok, note)


attempt("v5: D4 runs first, the complete D4 is compared with the archive, and only then a unit of D6 starts (also when --units names it first)", d4_first)
stopper = tree("stopper")
p = stopper / "repeats/compare.py"
t = p.read_text(encoding="utf-8")
anchor = "    a = a.parse_args()\n"
assert t.count(anchor) == 1
p.write_text(t.replace(anchor, anchor + "    (Path(a.cells).resolve().parent / 'STOP').write_text('compare.py of the test: stop\\n', encoding='utf-8')\n    return 3\n"), encoding="utf-8", newline="\n")


def d4_stops():
    rc, out = call(stopper, "r5", "--trial", "--limit", 2, "--units", "factorial__qsar__half__n0,stream__old", "--workers", 1)
    return (rc == 6 and (WORK / "r5/STOP").exists() and "D4_NOT_PASSED" in states("r5") and not list((WORK / "r5/attempts").glob("stream__old*"))
            and [x.name for x in (WORK / "r5/cells").iterdir()] == ["factorial__qsar__half__n0"]
            and (WORK / "r5.comparisons" / "d4_comparison_01.log").is_file() and not list((WORK / "r5").glob("*comparison*")) and not list((WORK / "r5/logs").glob("*comparison*"))), rc   # version 9.2


attempt("v5: a comparison of D4 that stops the work (STOP, exit code 3) leaves D5 and D6 unstarted: exit code 6", d4_stops)
for args, why in ((("--kinds", "factorial,bogus"), "an unknown kind"), (("--shard", "3/2"), "a shard outside its range"), (("--units", "factorial__qsar__half__n0,nosuch"), "an unknown unit"),
                  (("--workers", 0, "--watchdog", 5), "no worker")):
    attempt("v5: %s is refused with exit code 4" % why, lambda args=args: (lambda r: (r[0] == 4 and "not valid" in r[1] and not (WORK / "r6").exists(), r[0]))(call(code, "r6", "--trial", "--limit", 2, *args)))

# ---- lock record
protocol = code / "F06_MC010_PROTOCOL.md"
protocol.write_text("# test protocol\n", encoding="utf-8", newline="\n")
pins = code / "configs/container.sha256"
files = sorted([*code.glob("src/*.py"), *code.glob("repeats/*.py")]) + [protocol, pins]
PINNED = V.pinned_image(pins, V.CPU_IMAGE)


def write(drop=None, spoil=None):
    """LOCK.json as make_lock.py writes it; returns its digest"""
    D.write_json(code / "LOCK.json", dict(change_id="F06-MC-010", protocol_sha256=D.sha(protocol), files={f.relative_to(code).as_posix(): "0" * 64 if f.name == spoil else D.sha(f) for f in files if f.name != drop}))
    return D.sha(code / "LOCK.json")


answers = []
for drop, spoil, digest in ((None, None, None), ("compare.py", None, None), (None, "repeat.py", None), (None, None, "0" * 64), ("container.sha256", None, None)):
    published = write(drop, spoil)
    answers.append(call(code, "r3", "--freeze", code / "LOCK.json", "--lock-sha256", digest or published, "--image-digest", pins, "--dry-run", image=PINNED)[0])
answers.append(call(code, "r3", "--freeze", code / "LOCK.json", "--image-digest", pins, "--dry-run", image=PINNED)[0])
check("lock record: the published record is accepted; a missing or changed program, another digest, a record without the pinned containers and no digest are refused",
      answers == [0, 4, 4, 4, 4, 4], answers)
check("a lock record together with a limit: refused", call(code, "r3", "--freeze", code / "LOCK.json", "--lock-sha256", write(), "--image-digest", pins, "--limit", 2, image=PINNED)[0] == 4)
published = write()
rc, out = call(code, "r7", "--freeze", code / "LOCK.json", "--lock-sha256", published, "--dry-run", image=PINNED)
check("v6: a lock record without the file of pinned container digests: refused", rc == 4 and "--image-digest" in out and not (WORK / "r7").exists(), rc)
rc, out = call(code, "r7", "--freeze", code / "LOCK.json", "--lock-sha256", published, "--image-digest", pins, "--dry-run", image="")
check("v6: an empty F06_IMAGE: refused before the run folder is made", rc == 4 and "F06_IMAGE is empty" in out and not (WORK / "r7").exists(), rc)
rc, out = call(code, "r7", "--freeze", code / "LOCK.json", "--lock-sha256", published, "--image-digest", pins, "--dry-run", image="f" * 64)
check("v6: a container other than the pinned one: refused", rc == 4 and "not the pinned one" in out and not (WORK / "r7").exists(), rc)
rc, out = call(code, "r7", "--freeze", code / "LOCK.json", "--lock-sha256", published, "--image-digest", pins, "--dry-run", image=PINNED)
start = V.read_json(WORK / "r7/start.json") if (WORK / "r7/start.json").exists() else {}
check("v6: the pinned container is accepted, and the start record names it and the checksum of the pinned file",
      rc == 0 and start.get("environment", {}).get("image") == PINNED and start.get("image_digest_file") == D.sha(pins), rc)


def test_d4_call():
    """version 9: the comparison of D4 of a run with the lock record gets the lock record, its published digest and the file of pinned
    container digests (compare.py refuses a production comparison without them); a trial keeps --partial and gets none of them. The command is
    taken from the supervisor itself (subprocess.run replaced; nothing is compared)"""
    import argparse
    import run_repeats as RRS
    seen, keep = [], RRS.subprocess.run

    class Done:
        returncode = 0
    RRS.subprocess.run = lambda cmd, **kw: (seen.append([str(x) for x in cmd]), Done())[1]
    try:
        codes = []
        for name, trial in (("r8_locked", False), ("r8_trial", True)):
            (WORK / name).mkdir()
            (WORK / name / "start.json").write_text("{}\n", encoding="utf-8")
            a = argparse.Namespace(run=str(WORK / name), project=str(P), trial=trial, freeze=None if trial else str(code / "LOCK.json"), lock_sha256=None if trial else published,
                                   image_digest=None if trial else str(pins))
            codes.append(RRS.Repeats(a, []).compare_d4())
    finally:
        RRS.subprocess.run = keep
    locked, tried = seen
    after = lambda cmd, flag: cmd[cmd.index(flag) + 1] if flag in cmd else None
    return (codes == [0, 0] and after(locked, "--stage") == "d4" and "--partial" not in locked and after(locked, "--freeze") == str((code / "LOCK.json").resolve())
            and after(locked, "--lock-sha256") == published and after(locked, "--image-digest") == str(pins.resolve())
            and "--partial" in tried and not {"--freeze", "--lock-sha256", "--image-digest"} & set(tried)), (codes, locked[-8:], tried[-3:])


attempt("v9: the comparison of D4 of a run with the lock record gets the lock record, its published digest and the pinned container file; a trial keeps --partial",
        test_d4_call)


def test_supervisor_check():
    """version 9.1: at a resume, a finished unit whose info.json holds choices of another form (a list): the check of the supervisor
    (repeat.check_unit) gives the fault "not checkable", the durable record holds it, the unit is kept apart and the supervisor ends with exit
    code 2 (version 9b: AttributeError, a traceback and exit code 1). Accepted case: the unchanged copy of the same run folder has nothing to do
    (exit code 0)"""
    for name in ("r9_unchanged", "r9_malformed"):
        shutil.copytree(WORK / "r4", WORK / name, ignore=shutil.ignore_patterns("supervisor.lock"))
    unit = WORK / "r9_malformed/cells/factorial__qsar__half__n0"
    info = json.loads((unit / "info.json").read_text(encoding="utf-8"))
    info["choices"] = []
    (unit / "info.json").write_text(json.dumps(info, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    (unit / "done.json").write_text(json.dumps({n: D.sha(unit / n) for n in ("runs.jsonl", "arrays.npz", "info.json")}, indent=1) + "\n", encoding="utf-8", newline="\n")
    args = ("--trial", "--limit", 2, "--units", "stream__old,factorial__qsar__half__n0", "--workers", 1)
    rc0, out0 = call(code, "r9_unchanged", *args)
    rc, out = call(code, "r9_malformed", *args)
    records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((WORK / "r9_malformed/failed_checks").glob("*.json"))] if (WORK / "r9_malformed/failed_checks").is_dir() else []
    return (rc0 == 0 and rc == 2 and "does not pass its check" in out and "Traceback" not in out and len(records) == 1 and any("not checkable" in x for x in records[0]["faults"])
            and not (WORK / "r9_malformed/cells/factorial__qsar__half__n0").exists()), (rc0, rc, out.strip()[-300:])


attempt("v9.1: a malformed finished unit at a resume is a failed check of the supervisor (exit code 2, record), never a traceback", test_supervisor_check)
print("%d passed, %d failed" % (good, bad))
sys.exit(bad > 0)
