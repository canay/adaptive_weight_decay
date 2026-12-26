"""Supervisor of the repeats of archived experiments (F06-MC-010 protocol, Section 16). One worker process per unit.

  python repeats/run_repeats.py --run <run folder> --project <project folder> --freeze <LOCK.json> --lock-sha256 <published digest> \
      --image-digest configs/container.sha256 --workers 3
  python repeats/run_repeats.py ... --dry-run          show the plan and what is already finished
  python repeats/run_repeats.py ... --stop-after 2     start only the first two open units, then stop with exit code 75
  python repeats/run_repeats.py ... --trial --limit 2  short units for tests; such a folder is marked and can never become a result

D4 runs first. Before any unit of D5 or D6 starts, the complete D4 is compared with the archive (compare.py --stage d4, in a trial with
--partial); its report stays in <run>.comparisons/d4_comparison_<nn> beside the run folder (version 9.2; before: d4_comparison/<nn> inside it). If the comparison stops the work (STOP, the mean interaction differs by more than 0.5
points) or fails, no unit of D5 or D6 starts and the supervisor ends with exit code 6.

The run folder, the exit codes and the rules for a second start are those of src/run.py, and: 4 also for an argument that is not valid or an
empty plan; 6 the comparison of D4 did not pass. The project folder is only read.

Version 6: with the lock record, --image-digest names the file with the pinned sha256 of the containers (configs/container.sha256, listed in
the lock record). The first start and every later start refuse an empty F06_IMAGE or one that differs from the pinned digest of the CPU
container (exit code 4), as src/run.py does for Part A; the start record names the measured digest and the checksum of the pinned file.

Version 9: the comparison of D4 of a run with the lock record gets --freeze, --lock-sha256 and --image-digest, so that compare.py
checks the actual lock record, its published digest, the container, the programs, the archived inputs and the environment against this start
record before it compares anything (a trial keeps --partial and is never a verification).
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import data as D
import repeat as RP
import run as R
import verify as V

KINDS = ("factorial", "search", "table", "fashion", "adult", "stream")
D4 = ("factorial", "search")


def programs():
    """the programs of this folder and the archived inputs that decide which runs are made"""
    return {p.name: D.sha(p) for p in sorted(HERE.glob("*.py")) if not p.name.startswith(("test_", "patch", "dbg_"))}


def archived(project):
    names = [RP.FACTORIAL + "/freeze.json", RP.SEARCH + "/freeze.json", RP.SEARCH + "/outputs/main/SELECTION.json", "code/common6.py", "code/run_experiments_audit.py", "code/q1_suite.py", "code/run_streaming_drift.py",
             RP.STRONG + "/src/run_confirmatory.py", RP.FIDELITY + "/src/strong_baseline_fidelity.py", RP.FASHION + "/src/run_fashion.py"]
    return {n: D.sha(project / n) for n in names}


def comparisons(run):
    """version 9.2: the folder of the reports of every comparison of a run folder: its sibling <run>.comparisons, never inside the
    run folder, so that a run folder that holds a STOP stays unchanged byte for byte when a later comparison trips again"""
    run = Path(run).resolve()
    return run.parent / (run.name + ".comparisons")


COMPARISON_NAMES = dict(d4="d4_comparison_", all="comparison_all_")             # version 9.2: d4 by this supervisor, all by jobs/partcrun6.slurm


def next_comparison(run, stage):
    """version 9.2: the next free report folder <run>.comparisons/d4_comparison_<nn> (stage d4) or comparison_all_<nn> (stage all, the name of
    jobs/partcrun6.slurm), numbered from 01 as before"""
    folder, name = comparisons(run), COMPARISON_NAMES[stage]
    used = [int(p.name[-2:]) for p in folder.glob(name + "[0-9][0-9]") if p.is_dir()] if folder.is_dir() else []
    return folder / ("%s%02d" % (name, 1 + max(used + [0])))


def make_plan(a):
    """(plan, faults): the units asked for, D4 first, then by cost or in the order of --units; kinds, units, shard and worker counts are
    checked and an empty plan is refused"""
    faults, kinds = [], a.kinds.split(",")
    if not set(kinds) <= set(KINDS) or len(set(kinds)) != len(kinds):
        faults.append("--kinds must name some of %s, each once: %r" % (", ".join(KINDS), a.kinds))
    if a.workers < 1 or a.attempts < 1 or a.stop_after < 0:
        faults.append("--workers and --attempts must be at least 1 and --stop-after at least 0")
    shard = None
    if a.shard:
        try:
            shard = tuple(map(int, a.shard.split("/")))
            assert len(shard) == 2 and 0 <= shard[0] < shard[1]
        except (ValueError, AssertionError):
            faults.append("--shard must be i/n with 0 <= i < n: %r" % a.shard)
            shard = None
    # A step of the small image network takes about twenty times as long as a step of the tabular network.
    plan = sorted((dict(unit=u, kind=u.split("__")[0], cost=cost * (20 if u.startswith("fashion") else 1)) for u, (_, cost) in RP.all_units().items() if u.split("__")[0] in kinds),
                  key=lambda x: (x["kind"] not in D4, -x["cost"], x["unit"]))
    if a.units:
        wanted = a.units.split(",")
        faults += ["unknown unit: " + u for u in wanted if u not in {x["unit"] for x in plan}][:5]
        plan = sorted((x for x in plan if x["unit"] in wanted), key=lambda x: (x["kind"] not in D4, wanted.index(x["unit"])))
    if shard:
        plan = [x for j, x in enumerate(plan) if j % shard[1] == shard[0]]
    if not plan and not faults:
        faults.append("the plan is empty")
    return plan, faults


class Repeats(R.Supervisor):
    def __init__(self, a, plan):
        self.a, self.run = a, Path(a.run)
        for d in ("attempts", "cells", "logs", "scratch"):
            (self.run / d).mkdir(parents=True, exist_ok=True)
        self.code, self.plan = programs(), plan
        self.start_digest = D.sha(self.run / "start.json")                    # version 6: every unit names it, and a resume checks it
        self.live, self.tries, self.finished, self.failed, self.began = {}, {}, set(), set(), time.time()
        self.invalid = set()                                                   # version 7: units that failed their check after a normal end (src/run.py)
        self.faults = {}                                                       # version 8b: the faults of the last failed check of every unit (src/run.py, version 8)
        self.worked, self.beat, self.last = 0, 0.0, None                       # the heartbeat of src/run.py reads all three

    def check(self, unit, folder=None):
        """the check of a finished unit as src/run.py (version 9) calls it: its faults, [] if it passes. Version 9 (fix after a failed
        job): src/run.py renamed valid(unit, folder, thorough) to check(unit, folder); this supervisor overrode only valid, so the check of
        Part A (data, ramps) ran on a repeat unit and the supervisor ended with a traceback (exit code 1). As in src/run.py:
        the complete check (thorough, also at a resume, as when the unit was accepted), and nothing is written here: the caller writes the
        durable record first and the line of units.jsonl after it"""
        faults = RP.check_unit(folder or self.run / "cells" / unit, unit, self.a.limit, True, self.code["repeat.py"], start=self.start_digest)
        if faults:
            self.faults[unit] = faults[:5]                                     # version 8b: kept for the durable record, as src/run.py does
        return faults

    def start(self, x):
        unit = x["unit"]
        n = 1 + max([int(p.name[-2:]) for p in (self.run / "attempts").glob(unit + "__a[0-9][0-9]")] + [int(p.stem[-2:]) for p in (self.run / "logs").glob(unit + "__a[0-9][0-9].log")] + [0])
        name = "%s__a%02d" % (unit, n)
        cmd = [sys.executable, str(HERE / "repeat.py"), "--project", str(Path(self.a.project).resolve()), "--unit", unit, "--out", str(self.run / "attempts" / name), "--progress", str(self.run / "scratch" / (unit + ".json")),
               "--start-digest", self.start_digest]
        if self.a.limit:
            cmd += ["--limit", str(self.a.limit)]
        env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
        flags = subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW if R.WINDOWS_OS else 0
        log = open(self.run / "logs" / (name + ".log"), "wb")
        p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, creationflags=flags)
        self.live[unit] = dict(p=p, log=log, name=name, began=time.time(), x=x)
        self.tries[unit] = self.tries.get(unit, 0) + 1
        self.log("units.jsonl", unit_id=unit, attempt_id=name, state="running", pid=p.pid, command=cmd)

    def compare_d4(self):
        """compare.py --stage d4 on the cells of this run folder (with --partial in a trial); its exit code. Version 9: a run with the
        lock record passes the lock record, its published digest and the file of pinned container digests, which compare.py checks against the
        start record before it compares anything. Version 9.2: the report and the log of the comparison are written outside the run
        folder, into <run>.comparisons/d4_comparison_<nn> and d4_comparison_<nn>.log (next_comparison())"""
        out = next_comparison(self.run, "d4")
        out.parent.mkdir(parents=True, exist_ok=True)
        cmd = [sys.executable, str(HERE / "compare.py"), "--project", str(Path(self.a.project).resolve()), "--cells", str(self.run / "cells"), "--out", str(out), "--stage", "d4"] + (
            ["--partial"] if self.a.trial else ["--freeze", str(Path(self.a.freeze).resolve()), "--lock-sha256", self.a.lock_sha256, "--image-digest", str(Path(self.a.image_digest).resolve())])
        with open(out.parent / (out.name + ".log"), "wb") as log:
            code = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")).returncode
        self.log("units.jsonl", unit_id=None, attempt_id=None, state="d4_compared", exit_code=code, out=str(out))
        print("comparison of D4 with the archive: exit code %d (%s)" % (code, out), flush=True)
        return code

    def main(self):
        """D4 first; the complete D4 is compared with the archive before any unit of D5 or D6 starts"""
        whole = self.plan
        later = [x for x in whole if x["kind"] not in D4]
        if self.a.dry_run or not later:
            return R.Supervisor.main(self)
        self.plan = [x for x in whole if x["kind"] in D4]
        if self.plan:
            result = R.Supervisor.main(self)
            if result:
                return result
        if self.a.stop_after:                                                # --stop-after counts the units started in both parts
            self.a.stop_after -= len(self.tries)
            if self.a.stop_after <= 0:
                self.log("units.jsonl", unit_id=None, attempt_id=None, state="CONTROLLED_STOP", finished=len(self.finished), planned=len(whole))
                return 75
        code = self.compare_d4()
        if code:
            self.log("units.jsonl", unit_id=None, attempt_id=None, state="D4_NOT_PASSED", exit_code=code)
            print("D4 did not pass its comparison with the archive (exit code %d); no unit of D5 or D6 starts" % code, flush=True)
            return 6
        self.plan, self.finished, self.failed = later, set(), set()
        return R.Supervisor.main(self)


def first_start(run, a):
    """the record of the first start: programs, archived inputs, lock record and the environment with processor and container"""
    env = V.environment()
    here = dict(role="trial" if a.trial else "repeats", limit=a.limit, code=dict(programs(), **{"run.py": D.sha(R.SRC / "run.py")}), archived=archived(Path(a.project)), lock=D.sha(a.freeze) if a.freeze else None,
                lock_published=a.lock_sha256 if a.freeze else None, image_digest_file=D.sha(a.image_digest) if a.image_digest else None, environment={n: env[n] for n in V.IDENTITY})
    path = run / "start.json"
    if not path.exists():
        if (run / "units.jsonl").exists() or any(any((run / d).iterdir()) for d in ("attempts", "cells", "logs") if (run / d).is_dir()):
            return ["the folder holds an earlier run but no start.json"]           # version 6, as src/run.py
        D.write_json(path, dict(here, first_started_at=R.now()))
        return []
    old = V.read_json(path)
    return ["%s differs from the first start" % n for n in here if old.get(n) != here[n]]


def main():
    a = argparse.ArgumentParser(description="repeat the archived experiments of F06-MC-010")
    a.add_argument("--run", required=True)
    a.add_argument("--project", required=True)
    a.add_argument("--freeze", help="lock record of the protocol")
    a.add_argument("--lock-sha256", help="published digest of the lock record; needed with --freeze")
    a.add_argument("--image-digest", help="file with the pinned sha256 of the containers (configs/container.sha256); needed with --freeze")
    a.add_argument("--trial", action="store_true", help="without a lock record; only together with --limit")
    a.add_argument("--limit", type=int, default=0)
    a.add_argument("--kinds", default=",".join(KINDS))
    a.add_argument("--units")
    a.add_argument("--shard", help="i/n: every n-th unit, starting with unit i")
    a.add_argument("--workers", type=int, default=3)
    a.add_argument("--attempts", type=int, default=2)
    a.add_argument("--stop-after", type=int, default=0)
    a.add_argument("--unit-timeout", type=float, default=4 * 3600)
    a.add_argument("--watchdog", type=float, default=24 * 3600)
    a.add_argument("--beat", type=float, default=60)
    a.add_argument("--dry-run", action="store_true")
    a = a.parse_args()
    if bool(a.freeze) == a.trial or a.trial != bool(a.limit) or bool(a.freeze) != bool(a.lock_sha256):
        print("Give the lock record (--freeze) with its published digest (--lock-sha256), or --trial together with --limit.")
        return 4
    if a.freeze and not a.image_digest:
        print("A run with the lock record needs the file with the pinned container digests (--image-digest).")
        return 4
    plan, faults = make_plan(a)
    if faults:
        print("The arguments are not valid:\n  " + "\n  ".join(faults))
        return 4
    if a.image_digest:                                                       # the container that this process runs in
        try:
            faults = V.image_faults(os.environ.get("F06_IMAGE"), V.pinned_image(a.image_digest, V.CPU_IMAGE))
        except (OSError, ValueError) as x:
            faults = ["the file with the pinned container digests is not valid: %s" % x]
        if faults:
            print("The container is refused:\n  " + "\n  ".join(faults))
            return 4
    faults = V.frozen(a.freeze, [p for p in HERE.glob("*.py") if p.name in programs()] + [a.image_digest], a.lock_sha256) if a.freeze else []
    if faults:
        print("The lock record does not match:\n  " + "\n  ".join(faults[:20]))
        return 4
    Path(a.run).mkdir(parents=True, exist_ok=True)
    held = R.lock(Path(a.run) / "supervisor.lock")
    if held is None:
        print("another supervisor works in this folder")
        return 3
    faults = first_start(Path(a.run), a)
    if faults:
        print("This folder was started with other inputs:\n  " + "\n  ".join(faults))
        return 4
    R.stay_awake(True)
    try:
        return Repeats(a, plan).main()
    finally:
        R.stay_awake(False)
        held.close()


if __name__ == "__main__":
    sys.exit(main())
