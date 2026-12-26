"""Tests of the supervisor on the artificial data of test_cell.py.   python test_run.py <work folder of test_cell.py> <empty folder>

Prepared data (complete, changed, incomplete), lock record, dry run, controlled stop, resume, a second supervisor, a killed worker,
equality with an uninterrupted reference, a damaged unit, other inputs after the first start, heartbeats inside one unit.
Version 8: failed scientific checks and invariant failures (exit code 2, not repeated, no further unit, a durable
record that every restart refuses until a dated note resolves it) against killed workers and memory errors (repeated)."""
import contextlib
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
import data as D
import run as RN                                                              # version 8: the supervisor itself, called in this process in section 5
import verify as V

WORK, HOME = Path(sys.argv[1]), Path(sys.argv[2])
RUN, DATA, CONFIG, RAMPS = HOME / "run", HOME / "data", HOME / "datasets.json", HOME / "ramps.json"
PIN, EXCL = HOME / "container.sha256", HOME / "exclusions.json"              # version 5: pinned containers and the named exclusions
CPU, GPU = "c" * 64, "9" * 64
os.environ["F06_IMAGE"] = CPU                                                 # what the job measured; every call below inherits it unless it says otherwise
bad = 0


def check(ok, text):
    global bad
    bad += not ok
    print(("PASS " if ok else "FAIL ") + text, flush=True)


def close(folder, config, role, lock=None):
    (folder / "MANIFEST.json").unlink(missing_ok=True)
    D.write_json(folder / "MANIFEST.json", dict(role=role, config_sha256=D.sha(config), files={p.relative_to(folder).as_posix(): D.sha(p) for p in sorted(folder.rglob("*")) if p.is_file()},
                                               **({} if lock is None else dict(lock_sha256=lock, prepared_at="2026-12-18T12:00:00+03:00"))))


def command(*more, run=RUN, role="development", data=DATA, config=CONFIG, pin=PIN, excl=EXCL):
    return [sys.executable, str(SRC / "run.py"), "--run", str(run), "--data", str(data), "--config", str(config), "--ramps", str(RAMPS), "--role", role, "--beat", "3", *([] if "--kinds" in more else ["--kinds", "main"]),
            *([] if pin is None else ["--image-digest", str(pin)]), *([] if excl is None else ["--exclusions", str(excl)]), *more]


def call(*more, env=None, **kw):
    p = subprocess.run(command(*more, **kw), capture_output=True, text=True, encoding="utf-8", env=None if env is None else dict(os.environ, **env))
    return p.returncode, p.stdout + p.stderr


def classified(path, data, mapping, cls="data"):
    """version 6: the dated record of the classified exclusions for the prepared folder `data`"""
    D.write_json(path, dict(classified_at="2026-12-19T01:00:00+03:00", manifest_sha256=D.sha(Path(data) / "MANIFEST.json"),
                            exclusions={k: {"reasons": v, "class": cls, "action": "excluded before the first training"} for k, v in mapping.items()}))


def lines(name):
    return [json.loads(x) for x in (RUN / name).read_text(encoding="utf-8").splitlines()]


entry = lambda i, role: dict(index=i, key="t%d" % i, name="t%d" % i, openml_id=None, role=role, related_rows=False)
for k in ("t90", "t91"):
    shutil.copytree(WORK / "data" / k, DATA / k)
D.excluded(entry(93, "development"), DATA, "a test reason")
D.write_json(CONFIG, [entry(90, "development"), entry(91, "development"), entry(92, "new"), entry(93, "development")])
D.write_json(RAMPS, {"A": {"height": 1.5, "tau": 9}, "B": {"height": 4.0, "tau": 14}, "frozen_constants": {"A": .8, "B": 2.0, "AdaDecay": .8, "AWD": .001, "SWD": .1, "CWD": .4}})
close(DATA, CONFIG, "development")
PIN.write_text("%s  f06_cpu.sif\n%s  f06_gpu.sif\n" % (CPU, GPU), encoding="ascii", newline="\n")
classified(EXCL, DATA, {"t93": ["a test reason"]})

# 1. prepared data
infos, faults = V.prepared(DATA, CONFIG, "development")
check(not faults and list(infos) == ["t90", "t91", "t93"] and infos["t93"]["problems"] == ["a test reason"] and len(V.units(infos)) == 18, "complete data folder with one recorded exclusion")
other = HOME / "data_bad"


def spoiled(text, change, want, again=True, role="development"):
    shutil.rmtree(other, ignore_errors=True)
    shutil.copytree(DATA, other)
    change()
    if again:
        close(other, CONFIG, "development")
    faults = V.prepared(other, CONFIG, role)[1]
    check(any(want in x for x in faults), "%s -> %s" % (text, faults[:1]))


def edit(key, change):
    info = V.read_json(other / key / "info.json")
    change(info)
    D.write_json(other / key / "info.json", info)


spoiled("a missing data set", lambda: shutil.rmtree(other / "t91"), "no record of data set t91")
spoiled("a missing split", lambda: edit("t91", lambda x: x.update(splits=[])), "0 splits instead of 1")
spoiled("another identity", lambda: edit("t91", lambda x: x.update(index=5)), "identity differs")
spoiled("a split file of another split", lambda: shutil.copy(other / "t90/split0_test.npz", other / "t91/split0_test.npz"), "checksum in info.json differs")
spoiled("a changed file", lambda: shutil.copy(other / "t90/split0_test.npz", other / "t91/split0_test.npz"), "changed: t91/split0_test.npz", False)
spoiled("an unknown data set", lambda: shutil.copytree(other / "t90", other / "t77"), "not in the configuration: t77")
spoiled("an additional file", lambda: (other / "t90/x.txt").write_text("x"), "not in the manifest", False)
spoiled("the other role", lambda: None, "another role", False, "new")

# 2. lock record
lock, protocol = HOME / "LOCK.json", HOME / "F06_MC010_PROTOCOL.md"
protocol.write_text("protocol\n", encoding="utf-8")
files = [*SRC.glob("*.py"), CONFIG, RAMPS, protocol, PIN]                    # v5: the pinned containers are listed in the lock record
listed = {os.path.relpath(x, HOME).replace(os.sep, "/"): D.sha(x) for x in files}
record = dict(change_id="F06-MC-010", protocol_sha256=D.sha(protocol), files=listed)
D.write_json(lock, record)
check(V.frozen(lock, [CONFIG, RAMPS]) == [] and V.frozen(lock, [CONFIG, RAMPS], D.sha(lock)) == [], "a complete lock record is accepted")
check(V.frozen(lock, [CONFIG, RAMPS], "0" * 64) == ["the lock record is not the published one"], "a lock record that is not the published one is found")
D.write_json(lock, dict(record, change_id="F06-MC-009"))
check(V.frozen(lock, [CONFIG, RAMPS]) == ["the lock record belongs to another change"], "a lock record of another change is found")
D.write_json(lock, dict(record, protocol_sha256="0" * 64))
check(V.frozen(lock, [CONFIG, RAMPS]) == ["the lock record does not hold the locked protocol"], "a lock record without the locked protocol is found")
D.write_json(lock, dict(record, files={n: h for n, h in listed.items() if not n.endswith("plan.py")}))
check(V.frozen(lock, [CONFIG, RAMPS]) == ["not in the lock record: plan.py"], "a source file that is not listed is found")
D.write_json(lock, dict(record, files=dict(listed, **{next(iter(listed)): "0" * 64})))
check(len(V.frozen(lock, [CONFIG, RAMPS])) == 1 and V.frozen(HOME / "none.json") != [] and V.frozen(lock, [DATA / "MANIFEST.json"]) != [], "a changed file, a missing record and an unlisted input are found")
D.write_json(lock, record)
new = HOME / "data_new"
shutil.copytree(WORK / "data" / "t92", new / "t92")
info = V.read_json(new / "t92/info.json")
D.write_json(new / "t92/info.json", dict(info, splits=[dict(info["splits"][0], split=s) for s in range(3)]))
for s in (1, 2):
    for p in ("train", "test"):
        shutil.copy(new / ("t92/split0_%s.npz" % p), new / ("t92/split%d_%s.npz" % (s, p)))
close(new, CONFIG, "new", D.sha(lock))
none = HOME / "no_exclusions.json"
classified(none, new, {})
rc, text = call(role="new", data=new, run=HOME / "run_new", excl=none)
check(rc == 4 and "need the lock record" in text, "new data sets need the lock record")
rc, text = call("--freeze", str(lock), "--lock-sha256", D.sha(lock), role="new", data=new, run=HOME / "run_new", excl=none)
check(rc == 4 and "only 1 usable data sets" in text and "lock record" not in text, "too few usable new data sets stop the program")
rc, text = call("--freeze", str(lock), "--lock-sha256", D.sha(lock), role="new", data=new, run=HOME / "run_new", pin=None, excl=None)
check(rc == 4 and "pinned container digests (--image-digest) and the named exclusions (--exclusions)" in text, "v5: the new data sets need --image-digest and --exclusions")
close(new, CONFIG, "new")
rc, text = call("--freeze", str(lock), "--lock-sha256", D.sha(lock), role="new", data=new, run=HOME / "run_new", excl=none)
check(rc == 4 and "not prepared under the published lock record" in text, "v5: new data whose manifest does not name the published lock record are refused")
close(new, CONFIG, "new", D.sha(lock))
# v5 (decision 2): data.py opens new data only with the lock record and its published digest; the manifest names the digest and the time
# v5b: --home inside the work folder; without it get_data_home() needs a writable home (the container of the cluster has none)
digits_config, lock2 = HOME / "datasets_digits.json", HOME / "LOCK_digits.json"
D.write_json(digits_config, [dict(index=95, key="dg95", name="digits", openml_id=None, role="new", rows=1797, features=64, classes=10, related_rows=False, drop=[])])
D.write_json(lock2, dict(record, files=dict(listed, **{os.path.relpath(digits_config, HOME).replace(os.sep, "/"): D.sha(digits_config)})))
prep = lambda out, *more: subprocess.run([sys.executable, str(SRC / "data.py"), "--config", str(digits_config), "--out", str(out), "--role", "new", "--freeze", str(lock2), "--home", str(HOME / "sklearn_home"), *more], capture_output=True, text=True, encoding="utf-8")
a, b, c = prep(HOME / "digits_a"), prep(HOME / "digits_b", "--lock-sha256", "0" * 64), prep(HOME / "digits_c", "--lock-sha256", D.sha(lock2))
m = V.read_json(HOME / "digits_c/MANIFEST.json") if (HOME / "digits_c/MANIFEST.json").exists() else {}
check(a.returncode != 0 and "published digest of the lock record was not given" in a.stdout + a.stderr and not (HOME / "digits_a").exists()
      and b.returncode != 0 and "not the published one" in b.stdout + b.stderr and not (HOME / "digits_b").exists()
      and c.returncode == 0 and m.get("lock_sha256") == D.sha(lock2) and str(m.get("prepared_at", "")).startswith("20") and V.prepared(HOME / "digits_c", digits_config, "new", lock_sha256=D.sha(lock2))[1] == [],
      "v5: data.py opens new data only with the published digest of the lock record, before any file is read; the manifest names the digest and the time")

# 3. the run
rc, text = call("--dry-run")
check(rc == 0 and "4 units, 0 already finished, 4 open" in text and "t93 is excluded: a test reason" in text, "dry run shows the plan and the exclusion")
check("18 units, 0 already finished, 18 open" in call("--dry-run", "--kinds", "main,noise,lr001,wide")[1] and "6 units, 0 already finished, 6 open" in call("--dry-run", "--kinds", "noise")[1], "every condition and setting is planned")
rc, text = call("--stop-after", "2", "--workers", "2", "--units", "t91_s0_sym20,t90_s0_sym20,t90_s0_clean")
done = sorted(p.name for p in (RUN / "cells").iterdir())
check(rc == 75 and done == ["t90_s0_sym20", "t91_s0_sym20"] and lines("units.jsonl")[-1]["state"] == "CONTROLLED_STOP", "controlled stop after two units, exit code 75")
beats = [x for x in lines("heartbeat.jsonl") if x["unit_id"] == "t91_s0_sym20" and x["process_cpu_seconds"]]
states = [(x["process_cpu_seconds"], x["runs_done"]) for x in beats]        # the worker writes its state at most every 5 s, so two samples can show the same one
check(len(set(states)) >= 2 and states == sorted(states), "%d heartbeats show %d different states inside one unit, never an older one" % (len(beats), len(set(states))))
check(V.check_cell(RUN / "cells/t91_s0_sym20", "t91_s0_sym20", DATA, V.read_json(RAMPS)) == [] and
      all(D.sha(RUN / "cells/t91_s0_sym20" / f) == D.sha(WORK / "cells/t91_s0_sym20" / f) for f in ("selection.json", "runs.jsonl", "development.jsonl")), "results equal the reference that ran without a supervisor")
before = {u: D.sha(RUN / "cells" / u / "done.json") for u in done}
p = subprocess.Popen(command("--workers", "2"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
victim = None
while victim is None and p.poll() is None:
    time.sleep(1)
    victim = next((x for x in lines("units.jsonl") if x["state"] == "running" and x["unit_id"] == "t90_s0_clean"), None)
rc2, text2 = call("--workers", "1")
check(rc2 == 3, "a second supervisor is refused")
time.sleep(6)
os.kill(victim["pid"], signal.SIGTERM)
text = p.communicate()[0]
states = [(x["unit_id"], x["attempt_id"], x["state"]) for x in lines("units.jsonl")]
check(p.returncode == 0 and len(list((RUN / "cells").iterdir())) == 4, "resume finishes all 4 units (exit code %d)" % p.returncode)
check(all((u, None, "skipped_validated") in states for u in done) and before == {u: D.sha(RUN / "cells" / u / "done.json") for u in done}, "finished units are skipped and unchanged")
check(("t90_s0_clean", "t90_s0_clean__a01", "failed") in states and ("t90_s0_clean", "t90_s0_clean__a02", "completed") in states, "a killed worker is repeated as a new attempt")
rc, text = call()
check(rc == 0 and "4 already finished, 0 open" in text, "a further start has nothing to do")
start = V.read_json(RUN / "start.json")
check(all(x["start"] == D.sha(RUN / "start.json") and x["environment"] == start["environment"] for x in map(V.read_json, (RUN / "cells").glob("*/done.json"))), "every cell names the start and its environment")
expect = dict(start="0" * 64, environment=start["environment"])
check("the cell belongs to another start of the run" in V.check_cell(RUN / "cells/t90_s0_clean", "t90_s0_clean", DATA, V.read_json(RAMPS), False, expect), "a cell of another start does not pass")
expect = dict(start=D.sha(RUN / "start.json"), environment=dict(start["environment"], cpu="another processor"))
check("the cell was computed in another environment" in V.check_cell(RUN / "cells/t90_s0_clean", "t90_s0_clean", DATA, V.read_json(RAMPS), False, expect), "a cell of another environment does not pass")
rc, text = call("--units", "t99_s0_clean")
check(rc == 4 and "unknown unit: t99_s0_clean" in text, "an unknown unit is refused")
(RUN / "scratch/t90_s0_clean.json").write_text("{}", encoding="utf-8")
rc, text = call()
check(rc == 3 and "may still run" in text, "a progress file written a moment ago stops a new start")
(RUN / "scratch/t90_s0_clean.json").unlink()
rc, text = call(run=HOME / "run_copy") if shutil.copytree(RUN, HOME / "run_copy", ignore=shutil.ignore_patterns("start.json", "supervisor.lock")) else (None, "")
check(rc == 4 and "no start.json" in text, "a folder with an earlier run but without start.json is refused")
# version 9 (replaces the test of version 8 that expected four finished units after a restoration): a finished
# cell that fails its check at a resume is moved out of cells/ to failed_cells/ (never deleted); the run stops with exit code 2 and a
# durable record; after a dated note the same command runs the unit as a new attempt. The damage is one that only the complete check finds
# (the checksum in done.json is renewed), so the resume must make the complete check (thorough=True; version 8 made the quick one).
f, cell0 = RUN / "cells/t90_s0_clean/runs.jsonl", RUN / "cells/t90_s0_clean"
raw = f.read_bytes()
f.write_bytes(raw.replace(b'"correct": ', b'"correct": 1', 1))
done0 = V.read_json(cell0 / "done.json")
done0["files"]["runs.jsonl"] = D.sha(f)
D.write_json(cell0 / "done.json", done0)
damaged, first = RN.files_of(cell0), V.read_json(RUN / "start.json")
quick = V.check_cell(cell0, "t90_s0_clean", DATA, V.read_json(RAMPS), False, dict(start=D.sha(RUN / "start.json"), environment=first["environment"], image=CPU))
attempts = sorted(p.name for p in (RUN / "attempts").iterdir())
rc, text = call()
held = sorted(p.name for p in (RUN / "failed_checks").glob("*.json")) if (RUN / "failed_checks").is_dir() else []
kept = RUN / "failed_cells/t90_s0_clean__finished"
record = V.read_json(RUN / "failed_checks/t90_s0_clean__finished.json") if held else {}
check(quick == [] and rc == 2 and "does not pass its check" in text and held == ["t90_s0_clean__finished.json"] and not cell0.exists() and kept.is_dir()
      and RN.files_of(kept) == damaged == record.get("cell_files") and record.get("kept_at") == "failed_cells/t90_s0_clean__finished" and record.get("faults")
      and sorted(p.name for p in (RUN / "attempts").iterdir()) == attempts,
      "test_resume: a damage that only the complete check finds (quick check passes: %s) stops the resume with exit code 2 (exit code %s), "
      "a durable record, the cell moved to failed_cells/ with its files unchanged, and no new attempt" % (quick == [], rc))
(RUN / "scratch/t90_s0_clean.json").write_text("{}", encoding="utf-8")       # a progress file written a moment ago
rc, text = call()
(RUN / "scratch/t90_s0_clean.json").unlink()
check(rc == 2 and "is not resolved" in text and "no dated note" in text and "may still run" not in text and sorted(p.name for p in (RUN / "attempts").iterdir()) == attempts and not cell0.exists(),
      "test_order: with the unresolved record and a fresh progress file a restart ends with exit code 2 before the freshness check (not 3) and starts nothing (exit code %s)" % rc)
D.write_json(RUN / "failed_checks/t90_s0_clean__finished.note.json", dict(noted_at=RN.now(), unit="t90_s0_clean", faults=record.get("faults"), cause=" "))
rc, text = call()
check(rc == 2 and "the note names no cause" in text, "v8: a note without a cause does not resolve the record (exit code %s)" % rc)
D.write_json(RUN / "failed_checks/t90_s0_clean__finished.note.json", dict(noted_at=RN.now(), unit="t90_s0_clean", faults=record.get("faults"),
                                                                        cause="a test changed runs.jsonl and its checksum in done.json; the cell is kept in failed_cells/"))
rc, text = call()
states = [(x["unit_id"], x["attempt_id"], x["state"]) for x in lines("units.jsonl")]
check(rc == 0 and "3 already finished, 1 open" in text and ("t90_s0_clean", "t90_s0_clean__a03", "completed") in states and f.read_bytes() == raw
      and RN.files_of(kept) == damaged and (RUN / "failed_checks/t90_s0_clean__finished.json").is_file(),
      "test_goes_on: after the dated note the same command runs the unit as a new attempt (a03), whose result equals the original bytes; "
      "the kept cell and its record stay (exit code %s)" % rc)
rc, text = call()
check(rc == 0 and "4 already finished, 0 open" in text and RN.files_of(kept) == damaged, "v9: a further start accepts the four cells after the complete check and leaves the kept cell (exit code %s)" % rc)

# 4. version 5: pinned container, named exclusions, arguments, empty plan
start = V.read_json(RUN / "start.json")
check(start["environment"]["image"] == CPU and start["image_digest_file"] == D.sha(PIN) and start["exclusions"] == {"t93": ["a test reason"]}, "v5: the start record names the pinned container and the exclusions")
rc, text = call("--dry-run", env=dict(F06_IMAGE=""))
check(rc == 4 and "F06_IMAGE is empty" in text, "v5: a start with an empty F06_IMAGE is refused")
rc, text = call("--dry-run", env=dict(F06_IMAGE=GPU))
check(rc == 4 and "not the pinned one" in text, "v5: a start in another container is refused")
other_pin = HOME / "container_other.sha256"
other_pin.write_text("%s  f06_cpu.sif\n%s  f06_gpu.sif\n" % (CPU, "8" * 64), encoding="ascii", newline="\n")
rc, text = call("--dry-run", pin=other_pin)
check(rc == 4 and "image_digest_file differs from the first start" in text, "v5: a later start with another file of pinned containers is refused")
expect = dict(start=D.sha(RUN / "start.json"), environment=start["environment"], image=GPU)
check(any("not the pinned one" in x for x in V.check_cell(RUN / "cells/t90_s0_clean", "t90_s0_clean", DATA, V.read_json(RAMPS), False, expect)), "v5: a cell is not accepted in a container that is not the pinned one")
wrong = HOME / "exclusions_wrong.json"
classified(wrong, DATA, {"t93": ["another reason"]})
attempts = sorted(p.name for p in (RUN / "attempts").iterdir())
rc, text = call(excl=wrong)
check(rc == 4 and "named exclusions differ from the recorded ones" in text and sorted(p.name for p in (RUN / "attempts").iterdir()) == attempts, "v5: exclusions that differ from the recorded ones stop the program before any training")
check(start["exclusion_record"] == D.sha(EXCL), "v6: the start record names the checksum of the record of the classified exclusions")
D.write_json(wrong, {"t93": ["a test reason"]})
rc, text = call(excl=wrong)
check(rc == 4 and "not of the form" in text and sorted(p.name for p in (RUN / "attempts").iterdir()) == attempts, "v6: the old form {key: [reasons]} without class and date is refused before any training")
for cls in ("program", "frozen list"):
    classified(wrong, DATA, {"t93": ["a test reason"]}, cls)
    rc, text = call(excl=wrong)
    check(rc == 4 and "caused by the %s must be corrected by a dated amendment" % cls in text and sorted(p.name for p in (RUN / "attempts").iterdir()) == attempts,
          "v6: an exclusion caused by the %s is refused before any training" % cls)
classified(wrong, DATA, {"t93": ["a test reason"]}, "chance")
rc, text = call(excl=wrong)
check(rc == 4 and "is not one of data, program, frozen list" in text, "v6: an unknown class is refused")
classified(wrong, new, {"t93": ["a test reason"]})
rc, text = call(excl=wrong)
check(rc == 4 and "belongs to another prepared folder" in text, "v6: a record made for another prepared folder is refused")
import run as RN                                                              # version 7: the form of the record, called directly
m = D.sha(DATA / "MANIFEST.json")
form = lambda when="2026-12-19T01:00:00+03:00", action="excluded before the first training": dict(classified_at=when, manifest_sha256=m, exclusions={"t93": {"reasons": ["a test reason"], "class": "data", "action": action}})
said = lambda record: " ".join(RN.exclusion_faults(record, {"t93": ["a test reason"]}, m)[1])
check(said(form()) == "" and all("not a date and time with its zone that has already passed" in said(form(when=w)) for w in ("x", "2026-12-19T01:00:00", "2999-01-01T00:00:00+00:00"))
      and "not of the form" in said(form(action="  ")) and "not of the form" in said(form(action="")),
      "v7: the time of the classification must be a date and time with its zone that has passed, and the action must not be empty")
rc, text = call("--dry-run", "--kinds", "main,bogus")
check(rc == 4 and "--kinds must name" in text, "v5: an unknown kind is refused (it gave an empty plan with exit code 0)")
rc, text = call("--workers", "0", "--watchdog", "5", run=HOME / "run_zero")
check(rc == 4 and "--workers and --attempts must be at least 1" in text, "v5: no worker is refused (it waited for the watchdog)")
rc, text = call("--dry-run", "--shard", "0/2")
check(rc == 2 and "unrecognized arguments: --shard" in text, "v5: run.py has no --shard any more")
empty_config, empty_data = HOME / "datasets_empty.json", HOME / "data_empty"
D.excluded(entry(93, "development"), empty_data, "a test reason")
D.write_json(empty_config, [entry(93, "development")])
close(empty_data, empty_config, "development")
rc, text = call("--dry-run", data=empty_data, config=empty_config, run=HOME / "run_empty")
check(rc == 4 and "the plan is empty" in text, "v5: an empty plan is refused (it ended with exit code 0)")

# 5. version 8: the supervisor of run.py, called in this process, with a stand-in worker: a real process that ends
# as cell.py would (normally without a valid cell; through the real main() of cell.py with a run that raises; killed). Correct results are
# copies of the reference cells of section 3, whose start.json is copied byte for byte.
STAND_IN, PAIR = HOME / "stand_in.py", ["t90_s0_sym20", "t91_s0_sym20"]
STAND_IN.write_text("""import os, shutil, signal, sys, time
sys.path.insert(0, %r)
unit, out, mode = sys.argv[sys.argv.index("--unit") + 1], sys.argv[sys.argv.index("--out") + 1], os.environ["F06_STAND_IN"]
first = out.endswith("__a01")
if mode == "ends":                                                            # ends normally, but its cell does not pass the check
    os.makedirs(out)
    open(os.path.join(out, "selection.json"), "w").write("{}")
    sys.exit(0)
VALUE = ("assigned_twice", "batch_length", "path_length", "negative_path")     # version 9: the real checks of plan.py, core.py, tuning.py
if mode in ("arithmetic", "assertion") + VALUE or (mode in ("memory", "value_other") and first):   # the real main() of cell.py; its run raises
    import cell
    def raises(*args, **kw):
        if mode == "assigned_twice":                                          # plan.py Plan.role: an assignment made twice
            import plan
            from types import SimpleNamespace
            p = SimpleNamespace(roles={}, substitutes={})
            plan.Plan.role(p, "published", "A", 0, None)
            plan.Plan.role(p, "published", "A", 0, None)
        if mode in ("batch_length", "path_length"):                          # core.py train: lengths that do not match the training
            import numpy, core
            spec = {"rule": "path", "lr": 0.01, "path": [0.0]} if mode == "path_length" else {"rule": "fixed", "lr": 0.01}
            core.train(numpy.zeros((4, 3), numpy.float32), numpy.zeros(4, numpy.int64), 2, spec, [0] * (core.WINDOWS if mode == "path_length" else 1), 0, 1)
        if mode == "negative_path":                                           # tuning.py scale_path: a negative coefficient path
            import tuning
            tuning.scale_path([-1.0, 1.0], 1.0, 0.01, 1)
        if mode == "value_other":                                             # another ValueError of plan.py: not an invariant, repeated
            import plan
            plan.parse("not_a_unit")
        raise dict(arithmetic=ArithmeticError("a replay misses its total decay: a test"), assertion=AssertionError("the decisions changed after the test file was opened: a test"),
                   memory=MemoryError("a test"))[mode]
    cell.run_cell = raises
    sys.exit(cell.main())
if mode == "killed" and first:
    os.kill(os.getpid(), getattr(signal, "SIGKILL", signal.SIGTERM))
    time.sleep(60)
shutil.copytree(os.path.join(%r, unit), out)                                  # a correct cell
""" % (str(SRC), str(RUN / "cells")), encoding="utf-8")


def supervise(name, mode, dry=False, units=PAIR):
    """version 8: the real Supervisor in this process with the stand-in worker; returns (exit code, [(unit, attempt, state)], folder, rows)"""
    folder = HOME / name
    folder.mkdir(exist_ok=True)
    if not (folder / "start.json").exists():
        shutil.copy(RUN / "start.json", folder / "start.json")
    a = SimpleNamespace(run=str(folder), data=str(DATA), ramps=str(RAMPS), kinds="main", units=",".join(units), workers=1, attempts=2, stop_after=0,
                        unit_timeout=600.0, watchdog=1800.0, beat=60.0, dry_run=dry)
    os.environ["F06_STAND_IN"] = mode
    saved, RN.PROGRAM = RN.PROGRAM, [str(STAND_IN)]
    try:
        said = io.StringIO()                                                 # version 8c: the supervisor's lines are indented, so that its
        with contextlib.redirect_stdout(said):                               # closing "FAILED: ..." is not read as a failed check by tests6.slurm
            rc = RN.Supervisor(a, infos, V.read_json(folder / "start.json")).main()
        print("".join("    | %s\n" % x for x in said.getvalue().splitlines()), end="", flush=True)
    finally:
        RN.PROGRAM = saved
    rows = [json.loads(x) for x in (folder / "units.jsonl").read_text(encoding="utf-8").splitlines()] if (folder / "units.jsonl").exists() else []
    return rc, [(x["unit_id"], x["attempt_id"], x["state"]) for x in rows], folder, rows


running = lambda states: [s for s in states if s[2] == "running"]
ONE = [("t90_s0_sym20", "t90_s0_sym20__a01", "running")]
rc, states, folder, rows = supervise("run_v8_check", "ends")
record = folder / "failed_checks/t90_s0_sym20__a01.json"
held = V.read_json(record) if record.exists() else {}
check(rc == 2 and running(states) == ONE and ("t90_s0_sym20", "t90_s0_sym20__a01", "check_failed") in states and (folder / "attempts/t90_s0_sym20__a01/selection.json").is_file()
      and not (folder / "cells/t90_s0_sym20").exists() and held.get("unit") == "t90_s0_sym20" and held.get("state") == "check_failed" and held.get("faults"),
      "v8: state check_failed: no second attempt, no new unit, exit code 2, the attempt is kept and recorded on disk (exit code %s, %d starts)" % (rc, len(running(states))))
before = len(rows)
rc, states, folder, rows = supervise("run_v8_check", "copy")
check(rc == 2 and running(states) == ONE and states[-1] == (None, None, "REFUSED_UNRESOLVED") and len(rows) == before + 1,
      "v8: a restart with the persisted record is refused with exit code 2 and starts no unit (exit code %s)" % rc)
check(supervise("run_v8_check", "copy", dry=True)[0] == 2, "v8: a dry run also shows the unresolved record and ends with exit code 2")
D.write_json(folder / "failed_checks/t90_s0_sym20__a01.note.json", dict(noted_at=RN.now(), unit="t90_s0_sym20", faults=held.get("faults"), cause="a test: the stand-in wrote no result"))
rc, states, folder, rows = supervise("run_v8_check", "copy")
check(rc == 0 and ("t90_s0_sym20", "t90_s0_sym20__a02", "completed") in states and ("t91_s0_sym20", "t91_s0_sym20__a01", "completed") in states and (folder / "attempts/t90_s0_sym20__a01").is_dir(),
      "v8: positive control: after a dated note the run goes on with a new attempt, and the failed attempt stays (exit code %s)" % rc)
past = dict(unit="u", faults=["x"], recorded_at="2026-12-01T01:00:00+03:00")
good = dict(noted_at="2026-12-02T01:00:00+03:00", unit="u", faults=["x"], cause="c")


def noted(**note):
    D.write_json(HOME / "note.json", note)
    return RN.note_fault(past, HOME / "note.json") or ""


check(noted(**good) == "" and "another unit" in noted(**dict(good, unit="v")) and "faults" in noted(**dict(good, faults=[])) and "no cause" in noted(**dict(good, cause=""))
      and all("not dated" in noted(**dict(good, noted_at=w)) for w in ("2026-11-30T01:00:00+03:00", "2999-01-01T00:00:00+00:00", "2026-12-02T01:00:00", None)),
      "v8: the note must name the unit, the faults of the record and a cause, dated with its zone between the record and now")
for mode in ("arithmetic", "assertion"):
    rc, states, folder, rows = supervise("run_v8_" + mode, mode)
    record = folder / "failed_checks/t90_s0_sym20__a01.json"
    held = V.read_json(record) if record.exists() else {}
    codes = [x.get("exit_code") for x in rows if x["state"] == "invariant_failed"]
    check(rc == 2 and running(states) == ONE and codes == [V.INVARIANT] and held.get("state") == "invariant_failed" and held.get("exit_code") == V.INVARIANT
          and any("scientific invariant failed" in x for x in held.get("faults", [])),
          "v8: an %s raised inside the worker ends it with exit code %d; not repeated, no further unit, exit code 2, recorded (exit code %s, %d starts)"
          % (mode, V.INVARIANT, rc, len(running(states))))
    rc, states, folder, rows = supervise("run_v8_" + mode, "copy")
    check(rc == 2 and running(states) == ONE, "v8: a restart after an invariant failure is refused with exit code 2 (exit code %s)" % rc)
for mode in ("killed", "memory"):                                             # positive control: system failures stay on the retry path
    rc, states, folder, rows = supervise("run_v8_" + mode, mode)
    codes = [x.get("exit_code") for x in rows if x["state"] == "failed"]
    # version 8b: the stand-in fails the first attempt of every unit in these modes (a cluster job: worker exit codes [-9, -9] and [1, 1])
    check(rc == 0 and all((u, u + "__a01", "failed") in states and (u, u + "__a02", "completed") in states for u in ("t90_s0_sym20", "t91_s0_sym20"))
          and len(codes) == 2 and all(c not in (0, V.INVARIANT) for c in codes) and not (folder / "failed_checks").exists(),
          "v8: positive control: a %s worker is still repeated as a new attempt, and the run finishes (exit code %s, worker exit codes %s)" % (mode, rc, codes))

# 6. version 9: the explicit invariant checks that raise ValueError end the worker with V.INVARIANT; any other ValueError is
# still repeated
for mode in ("assigned_twice", "batch_length", "path_length", "negative_path"):
    rc, states, folder, rows = supervise("run_v9_" + mode, mode)
    record = folder / "failed_checks/t90_s0_sym20__a01.json"
    held = V.read_json(record) if record.exists() else {}
    codes = [x.get("exit_code") for x in rows if x["state"] == "invariant_failed"]
    check(rc == 2 and running(states) == ONE and codes == [V.INVARIANT] and held.get("state") == "invariant_failed" and held.get("exit_code") == V.INVARIANT
          and any(x.startswith(V.INVARIANT_MARK + "ValueError: ") for x in held.get("faults", [])),
          "test_value_invariant (%s): the ValueError of the real check ends the worker with exit code %d; not repeated, no further unit, exit code 2, "
          "recorded (exit code %s, %d starts)" % (mode, V.INVARIANT, rc, len(running(states))))
rc, states, folder, rows = supervise("run_v9_value_other", "value_other")
codes = [x.get("exit_code") for x in rows if x["state"] == "failed"]
check(rc == 0 and all((u, u + "__a01", "failed") in states and (u, u + "__a02", "completed") in states for u in PAIR) and len(codes) == 2
      and all(c not in (0, V.INVARIANT) for c in codes) and not (folder / "failed_checks").exists(),
      "test_value_other: negative control: another ValueError (an unknown unit, plan.py parse) stays on the retry path (worker exit codes %s)" % codes)


class Cut(Exception):
    """an interruption of the supervisor right after the durable record, before the line of units.jsonl"""


real_log_many = RN.Supervisor.log_many


def cut(self, name, rows):
    if any(r.get("state") in RN.SCIENTIFIC for r in rows):
        raise Cut()
    return real_log_many(self, name, rows)


RN.Supervisor.log_many = cut
try:
    supervise("run_v9_cut", "ends")
    interrupted = False
except Cut:
    interrupted = True
finally:
    RN.Supervisor.log_many = real_log_many
folder = HOME / "run_v9_cut"
before = [json.loads(x) for x in (folder / "units.jsonl").read_text(encoding="utf-8").splitlines()]
rc, states, folder, rows = supervise("run_v9_cut", "copy")
check(interrupted and (folder / "failed_checks/t90_s0_sym20__a01.json").is_file() and not any(x["state"] in RN.SCIENTIFIC for x in before)
      and rc == 2 and running(states) == ONE and states[-1] == (None, None, "REFUSED_UNRESOLVED"),
      "test_record_first: an interruption after the check and before the line of units.jsonl leaves the durable record, and the restart "
      "is refused with exit code 2 and starts no unit (exit code %s)" % rc)

# reconcile(): what an interruption (or the order of version 8) can leave behind becomes a record before the unresolved check
folder = HOME / "run_v9_reconcile"
(folder / "logs").mkdir(parents=True)
(folder / "failed_checks").mkdir()
(folder / "units.jsonl").write_text(json.dumps(dict(timestamp=RN.now(), run_id=folder.name, unit_id="t90_s0_sym20", attempt_id="t90_s0_sym20__a01", state="check_failed",
                                                    faults=["a test fault"]), sort_keys=True) + "\n", encoding="utf-8", newline="\n")
(folder / "logs/t91_s0_sym20__a01.log").write_text("Traceback (most recent call last):\n" + V.INVARIANT_MARK + "ArithmeticError: a test\n", encoding="utf-8", newline="\n")
(folder / "failed_checks/t91_s0_sym20__a02.json.tmp-4242").write_text('{"unit": "t91', encoding="utf-8", newline="\n")
evidence = [e["kind"] for e in V.failure_evidence(folder)]                  # version 9.1: the same evidence, found without writing
rc, states, folder, rows = supervise("run_v9_reconcile", "copy")
check(evidence == ["interrupted record", "orphan line", "orphan mark"] and V.failure_evidence(folder) == [],
      "test_evidence: verify.failure_evidence finds the three pieces of evidence before the start (%s) and none after the supervisor "
      "reconciled them (the list that src/analyze.py refuses on)" % evidence)
recs = {p.name: V.read_json(p) for p in (folder / "failed_checks").glob("*.json")}
check(rc == 2 and not running(states) and states[-1] == (None, None, "REFUSED_UNRESOLVED") and set(recs) == {"t90_s0_sym20__a01.json", "t91_s0_sym20__a01.json", "t91_s0_sym20__a02.json"}
      and recs["t90_s0_sym20__a01.json"]["state"] == "check_failed" and recs["t90_s0_sym20__a01.json"]["faults"] == ["a test fault"] and recs["t90_s0_sym20__a01.json"]["reconciled_from"] == "units.jsonl"
      and recs["t91_s0_sym20__a01.json"]["state"] == "invariant_failed" and recs["t91_s0_sym20__a01.json"]["reconciled_from"] == "logs/t91_s0_sym20__a01.log"
      and recs["t91_s0_sym20__a02.json"]["state"] == "record_interrupted" and recs["t91_s0_sym20__a02.json"]["attempt_id"] == "t91_s0_sym20__a02"
      and (folder / "failed_checks/t91_s0_sym20__a02.json.tmp-4242.interrupted").is_file() and sum(s[2] == "reconciled" for s in states) == 3,
      "test_reconcile: a line of units.jsonl without its record, a worker log with the mark of cell.py and an interrupted record become "
      "records before any unit starts; the restart ends with exit code 2 (exit code %s, records %s)" % (rc, sorted(recs)))
folder = HOME / "run_v9_reconcile_none"
(folder / "logs").mkdir(parents=True)
(folder / "units.jsonl").write_text(json.dumps(dict(timestamp=RN.now(), run_id=folder.name, unit_id="t90_s0_sym20", attempt_id="t90_s0_sym20__a01", state="failed", exit_code=1),
                                               sort_keys=True) + "\n", encoding="utf-8", newline="\n")
(folder / "logs/t90_s0_sym20__a01.log").write_text("Traceback (most recent call last):\nMemoryError: a test\n", encoding="utf-8", newline="\n")
rc, states, folder, rows = supervise("run_v9_reconcile_none", "copy")
check(rc == 0 and not (folder / "failed_checks").exists() and ("t90_s0_sym20", "t90_s0_sym20__a02", "completed") in states and not any(s[2] == "reconciled" for s in states),
      "test_reconcile_none: negative control: a system failure (state failed, a memory error in the log) makes no record, and the run goes on (exit code %s)" % rc)

# version 9: a dry run that finds a finished cell that fails its check writes the record, moves the cell and
# writes a line of units.jsonl; an interrupted move is completed by the next start; after the note the unit runs as a new attempt
folder = HOME / "run_v9_move"
shutil.copytree(RUN / "cells/t90_s0_sym20", folder / "cells/t90_s0_sym20")
(folder / "cells/t90_s0_sym20/runs.jsonl").write_bytes((folder / "cells/t90_s0_sym20/runs.jsonl").read_bytes() + b"\n")
spoilt = RN.files_of(folder / "cells/t90_s0_sym20")
rc, states, folder, rows = supervise("run_v9_move", "copy", dry=True)
kept, record = folder / "failed_cells/t90_s0_sym20__finished", folder / "failed_checks/t90_s0_sym20__finished.json"
check(rc == 2 and not running(states) and record.is_file() and kept.is_dir() and not (folder / "cells/t90_s0_sym20").exists() and RN.files_of(kept) == spoilt
      and ("t90_s0_sym20", None, "check_failed") in states and not any(s[2] == "FAILED" for s in states),
      "test_dry_run: a dry run that finds a failing finished cell writes the record, moves the cell to failed_cells/ and writes a line of units.jsonl (exit code %s)" % rc)
os.replace(kept, folder / "cells/t90_s0_sym20")                              # as if the move had been interrupted after the record
rc, states, folder, rows = supervise("run_v9_move", "copy")
check(rc == 2 and not running(states) and kept.is_dir() and not (folder / "cells/t90_s0_sym20").exists() and sorted(p.name for p in (folder / "failed_checks").glob("*.json")) == [record.name]
      and any(s[2] == "reconciled" for s in states),
      "test_move: the next start completes an interrupted move (no second record) and then refuses with exit code 2 (exit code %s)" % rc)
held = V.read_json(record)
D.write_json(record.with_name(record.name[:-len(".json")] + ".note.json"), dict(noted_at=RN.now(), unit="t90_s0_sym20", faults=held["faults"], cause="a test appended a line to runs.jsonl"))
rc, states, folder, rows = supervise("run_v9_move", "copy")
rc2, states2 = supervise("run_v9_move", "copy")[:2]
check(rc == 0 and ("t90_s0_sym20", "t90_s0_sym20__a01", "completed") in states and (folder / "cells/t90_s0_sym20").is_dir() and RN.files_of(kept) == spoilt
      and rc2 == 0 and (folder / "cells/t90_s0_sym20").is_dir() and not any(s[2] == "reconciled" for s in states2[len(states):]),
      "test_new_attempt: after the note the same call runs the unit as a new attempt; the kept cell stays, and the new cell is never moved (exit codes %s, %s)" % (rc, rc2))
# 7. version 9.1: before any dispatch every finished cell in cells/ is checked, also a cell outside the plan of the call
folder = HOME / "run_v91_outside"
shutil.copytree(RUN / "cells/t91_s0_sym20", folder / "cells/t91_s0_sym20")
(folder / "cells/t91_s0_sym20/runs.jsonl").write_bytes((folder / "cells/t91_s0_sym20/runs.jsonl").read_bytes() + b"\n")
rc, states, folder, rows = supervise("run_v91_outside", "copy", units=["t90_s0_sym20"])
check(rc == 2 and not running(states) and (folder / "failed_checks/t91_s0_sym20__finished.json").is_file() and (folder / "failed_cells/t91_s0_sym20__finished").is_dir()
      and not (folder / "cells/t91_s0_sym20").exists() and not (folder / "cells/t90_s0_sym20").exists() and ("t91_s0_sym20", None, "check_failed") in states,
      "test_outside: a damaged finished cell outside the plan of the call (--units t90_s0_sym20) stops the run with exit code 2 before any "
      "unit starts; it is recorded and kept apart (exit code %s)" % rc)
folder = HOME / "run_v91_outside_ok"
shutil.copytree(RUN / "cells/t91_s0_sym20", folder / "cells/t91_s0_sym20")
rc, states, folder, rows = supervise("run_v91_outside_ok", "copy", units=["t90_s0_sym20"])
check(rc == 0 and ("t90_s0_sym20", "t90_s0_sym20__a01", "completed") in states and (folder / "cells/t91_s0_sym20").is_dir() and not (folder / "failed_checks").exists()
      and not any(s[0] == "t91_s0_sym20" for s in states),
      "test_outside_ok: negative control: an intact cell outside the plan passes the check, stays in cells/, and the restricted run goes on (exit code %s)" % rc)
D.write_json(RAMPS, {"A": {"height": 1.6, "tau": 9}, "B": {"height": 4.0, "tau": 14}, "frozen_constants": {"A": .8, "B": 2.0, "AdaDecay": .8, "AWD": .001, "SWD": .1, "CWD": .4}})
rc, text = call()
check(rc == 4 and "ramps differs from the first start" in text, "another input after the first start is refused")
print("failed:", bad)
sys.exit(bool(bad))
