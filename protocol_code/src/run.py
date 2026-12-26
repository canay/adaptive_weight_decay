"""F06-MC-010 supervisor: runs the units of one group of data sets with several worker processes on one machine.

  python src/run.py --run <run folder> --data <prepared data> --config <datasets.json> --ramps <ramps.json> --role development --workers 3
  python src/run.py ... --role new --freeze <LOCK.json> --lock-sha256 <published digest of LOCK.json> --image-digest configs/container.sha256
                        --exclusions <file that names the recorded exclusions>
  python src/run.py ... --dry-run            show the plan and what is already finished
  python src/run.py ... --stop-after 2       start only the first two open units, then stop with exit code 75

--image-digest names the file with the pinned sha256 of the containers. With it, the first start, every later start and the acceptance of
every cell refuse an empty F06_IMAGE and one that differs from the pinned line of f06_cpu.sif (the job measures the container it starts and
passes the value with --env). The role new needs it.
--exclusions names the dated record of the classified exclusions (version 6): {"classified_at": <time>, "manifest_sha256": <sha256 of
MANIFEST.json of the prepared folder>, "exclusions": {"<data set key>": {"reasons": ["<reason>", ...], "class": "data" | "program" |
"frozen list", "action": <text>}}} ("exclusions": {} if there is none). Its exclusions must equal those recorded by the preparation, set by
set and reason by reason; it must belong to this prepared folder; and every exclusion must be caused by the data (a fault of the program or
of the frozen list is corrected by a dated amendment and a new preparation first). Otherwise the program stops with exit code 4 before any
training. The role new needs it; the start record names the exclusions and the checksum of the record.

Run folder
  attempts/<unit>__a01/   one attempt; a broken attempt stays where it is
  cells/<unit>/           finished and checked result, moved here in one step
  units.jsonl             state changes of every unit (append only)
  heartbeat.jsonl         one line per running unit and interval (append only)
  logs/<unit>__a01.log    output of the worker
  STOP                    if this file appears, no new unit starts and the supervisor ends with exit code 75
  failed_checks/<name>.json       version 8: the durable record of a failed scientific check (state check_failed
                          of a cell whose worker ended normally, invariant_failed of a worker that ended with exit code V.INVARIANT, or a
                          finished cell in cells/ that fails its check at a later start): unit, attempt, faults, time. While a record has
                          no valid dated note, every start, every resume and every dry run ends with exit code 2 before any unit starts,
                          and src/analyze.py refuses (version 9). Version 9: the record is written before the line of
                          units.jsonl and before any other step, and every start first completes what an interruption left (reconcile()).
  failed_checks/<name>.note.json  the dated note of the operator (protocol Section 12): {"noted_at": <time with its zone, not before the
                          record and not after now>, "unit": <the unit of the record>, "faults": <the faults of the record, copied>,
                          "cause": <the cause found>}. After the note the same command goes on: the unit runs as a new attempt, and the
                          failed attempt or finished cell stays where it is kept.
  failed_cells/<name>/    version 9: a finished cell that fails its check at a later start (or dry run) is
                          moved here from cells/, never deleted; <name> is the name of its record, which names this place and the sha256
                          of every file of the cell before the move. Version 9.1: every start checks every entry of cells/,
                          also those outside the plan of the call (--units, --kinds), before any unit starts.
  start.json             code, inputs, lock record, pinned containers, named exclusions and environment of the first start; a later
                          start with anything else is refused, and so is a folder with an earlier run but without start.json. Every
                          cell stores the checksum of start.json and its own environment; a cell of another start or environment, or
                          with a container that is not the pinned one, does not pass its check.

Exit codes: 0 all units finished; 75 controlled stop; 2 a unit failed after all attempts, or a cell whose worker ended normally failed its
check (version 7: it is not repeated and no further unit starts), or (version 8) a worker ended with exit code V.INVARIANT (a failed check
of a scientific invariant inside cell.py, plan.py, core.py or tuning.py: not repeated, no further unit; version 9: also a ValueError
of an explicit invariant check, cell.VALUE_INVARIANTS), or a finished cell fails its check at a later start (version 9: the complete
check; the cell is moved to failed_cells/), or a record in failed_checks/ has no valid dated note (version 9: checked before the
freshness of the scratch files, so an unresolved record gives 2, never 3); 3 another supervisor holds the lock, or a worker of an
earlier start may still run; 4 an argument is not valid, the plan is empty, or the lock record, its digest, the prepared data,
the container, the named exclusions, the units asked for or the first start do not match, or the lock cannot be taken; 5 whole-run time
limit.
"""
import argparse
import datetime
import errno
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import data as D
import tuning as T
import verify as V

SRC = Path(__file__).resolve().parent
WINDOWS_OS = os.name == "nt"
RUNS = {"main": 490, "noise": 330, "lr001": 80, "wide": 120}                  # rough number of trainings per unit, used for the order and the forecast only
FEWEST = 20                                                                   # with fewer usable new data sets the scope is decided again (protocol Section 3.3)
THREADS = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")
FRESH = 60                                                                    # seconds; a progress file written more recently belongs to a worker that may still run
HELD = {errno.EACCES, errno.EAGAIN, getattr(errno, "EDEADLK", 36), getattr(errno, "EDEADLOCK", 36)}
PROGRAM = [str(SRC / "cell.py")]                                              # version 8: the worker program (a test may name a stand-in that ends like cell.py)
FAILED_CHECKS, FAILED_CELLS = V.FAILED_CHECKS, V.FAILED_CELLS                 # version 8 and version 9: see the run folder above
SCIENTIFIC = ("check_failed", "invariant_failed")                             # version 8: states that are not repeated and stop all further dispatch
RECORD_NAME, TEMPORARY = V.RECORD_NAME, V.TEMPORARY                         # version 9; in verify.py since version 9.1


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def lock(path):
    """a lock of the operating system; it disappears with the process. None if another process holds it; any other error is raised"""
    f = open(path, "a+b")
    try:
        if WINDOWS_OS:
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as x:
        f.close()
        if x.errno in HELD:
            return None
        raise
    return f


def stay_awake(on):
    """ask Windows not to sleep while this process works; no setting is changed"""
    if WINDOWS_OS:
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x00000001 if on else 0))


def units(infos, kinds):
    """all units of a group with their expected cost, the most expensive first"""
    out = [dict(unit=u, kind=k, cost=RUNS[k] * n * T.WINDOWS) for u, k, n in V.units(infos) if k in kinds]
    return sorted(out, key=lambda x: (-x["cost"], x["unit"]))


def plan_of(infos, a):
    """the units of this start: the kinds asked for, and with --units only these, in their order"""
    plan = units(infos, set(a.kinds.split(",")))
    if a.units:
        wanted = a.units.split(",")
        plan = sorted((x for x in plan if x["unit"] in wanted), key=lambda x: wanted.index(x["unit"]))
    return plan


def tail(path, n=5):
    """version 8: the last non-empty lines of a worker log (the faults of a failed invariant)"""
    try:
        return [x for x in Path(path).read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()][-n:]
    except OSError as x:
        return ["the log cannot be read: %r" % x]


files_of, last_lines = V.files_of, V.last_lines                             # version 9; in verify.py since version 9.1, shared with failure_evidence()


def record_failure(run, unit, attempt, state, faults, code=None, cell=None, source=None, kept=None):
    """version 8 (protocol Section 12): the durable record of a failed scientific check. It is never
    overwritten: a further failure of the same attempt or finished cell gets the next free name. Returns its path.
    Version 9: cell, the folder of a finished cell that failed its check at a later start: the record names the place where the cell is
    kept (kept_at = failed_cells/<name of the record>) and the sha256 of every file of the cell, before keep_apart() moves it;
    source, what reconcile() rebuilt the record from; kept, kept_at and cell_files of an interrupted record."""
    folder = Path(run) / FAILED_CHECKS
    folder.mkdir(exist_ok=True)
    base = attempt or unit + "__finished"
    name, k = base, 1
    while (folder / (name + ".json")).exists():
        k += 1
        name = "%s_%d" % (base, k)
    record = dict(unit=unit, attempt_id=attempt, state=state, faults=list(faults), exit_code=code, recorded_at=now())
    if cell is not None:
        record.update(kept_at="%s/%s" % (FAILED_CELLS, name), cell_files=files_of(cell))
    record.update(kept or {})
    if source is not None:
        record["reconciled_from"] = source
    D.write_json(folder / (name + ".json"), record)
    return folder / (name + ".json")


note_fault, unresolved = V.note_fault, V.unresolved                         # version 9: in verify.py, shared with src/analyze.py


def keep_apart(run, record):
    """version 9: move the finished cell of a durable record (unit, kept_at) out of cells/ to the place that
    the record names; never over an existing folder, never deleted. Returns None, or why the cell was not moved (it then stays in cells/,
    the record holds every later start, and reconcile() moves it at the next start)."""
    run = Path(run)
    src, dst = run / "cells" / record["unit"], run / record["kept_at"]
    if dst.exists():
        return "%s exists already" % record["kept_at"]
    dst.parent.mkdir(exist_ok=True)
    last = None
    for _ in range(40):                                                      # a virus scanner can hold a file for a moment
        try:
            os.replace(src, dst)
            return None
        except OSError as x:
            last = x
            time.sleep(.5)
    return "the cell could not be moved: %r" % last


def reconcile(run):
    """version 9: before anything else at every start (also of a dry run), complete the durable records from what an
    interruption can leave behind, so that unresolved() holds every scientific failure that was observed. Version 9.1: what
    is to be done is found by verify.failure_evidence(), which src/analyze.py reads as well (it refuses while the list is not empty):
      interrupted record  the record is written from the temporary file (or from its name, state record_interrupted); the temporary file
                          is kept as <...>.interrupted;
      orphan line         a line of units.jsonl with check_failed or invariant_failed without its record: the record is written from it;
      orphan mark         a worker log with the mark of cell.py (V.INVARIANT_MARK) without a record: the record is written from it;
      unfinished move     a finished cell that its record keeps apart still stands in cells/ with the recorded files: it is moved.
    Returns one entry per action (unit, attempt, record, action); the caller writes them to units.jsonl after the records exist."""
    run, done = Path(run), []
    for e in V.failure_evidence(run):
        if e["kind"] == "unfinished move":
            why = keep_apart(run, e)
            done.append(dict(unit=e["unit"], attempt=None, record=e["record"], action="%s: %s" % (e["unit"], why or "the cell was moved to " + e["kept_at"])))
            continue
        source = "the interrupted record " + e["path"] if e["kind"] == "interrupted record" else e["source"]
        p = record_failure(run, e["unit"], e["attempt"], e["state"], e["faults"], e["code"], source=source, kept=e.get("kept"))
        if e["kind"] == "interrupted record":
            tmp = run / FAILED_CHECKS / e["path"]
            tmp.rename(tmp.with_name(tmp.name + ".interrupted"))
        done.append(dict(unit=e["unit"], attempt=e["attempt"], record=p.name, action="%s: record %s/%s written from %s" % (e["unit"], FAILED_CHECKS, p.name, source)))
    return done


class Supervisor:
    def __init__(self, a, infos, start, pinned=None):
        """pinned: the pinned digest of the container that every cell must name (None without --image-digest)"""
        self.a, self.run, self.data = a, Path(a.run), Path(a.data)
        for d in ("attempts", "cells", "logs", "scratch"):
            (self.run / d).mkdir(parents=True, exist_ok=True)
        self.code, self.ramps = V.code_hashes(), V.read_json(a.ramps)
        self.expect = dict(start=D.sha(self.run / "start.json"), environment=start["environment"], image=pinned)
        self.plan = plan_of(infos, a)
        self.number = {}                                                      # highest attempt number of every unit, read once
        for p in list((self.run / "attempts").glob("*__a[0-9][0-9]")) + list((self.run / "logs").glob("*__a[0-9][0-9].log")):
            unit, n = (p.name[:-4] if p.name.endswith(".log") else p.name).rsplit("__a", 1)
            self.number[unit] = max(self.number.get(unit, 0), int(n))
        self.live, self.tries, self.finished, self.failed, self.began = {}, {}, set(), set(), time.time()
        self.invalid = set()                                                 # version 7: cells that failed their check after a normal end
        self.faults = {}                                                     # version 8: the faults of the last failed check of every unit
        self.worked, self.beat, self.last = 0, 0.0, None

    def log(self, name, **row):
        self.log_many(name, [row])

    def log_many(self, name, rows):
        """all lines in one append and one sync"""
        if rows:
            with open(self.run / name, "a", encoding="utf-8", newline="\n") as f:
                f.write("".join(json.dumps(dict(timestamp=now(), run_id=self.run.name, **row), sort_keys=True) + "\n" for row in rows))
                f.flush()
                os.fsync(f.fileno())

    def check(self, unit, folder=None):
        """the complete acceptance check of a cell of this unit, data, code, start and environment, every decision and score repeated: its
        faults, [] if it passes. Version 9: also at a resume and a dry run (thorough, as when the cell was accepted), and it
        writes nothing: the caller writes the durable record first and the line of units.jsonl after it"""
        faults = V.check_cell(folder or self.run / "cells" / unit, unit, self.data, self.ramps, True, self.expect)
        if faults:
            self.faults[unit] = faults[:5]                                   # version 8: kept for the durable record
        return faults

    def start(self, x):
        unit = x["unit"]
        self.number[unit] = n = self.number.get(unit, 0) + 1
        name = "%s__a%02d" % (unit, n)
        cmd = [sys.executable, *PROGRAM, "--data",str(self.data), "--unit", unit, "--out", str(self.run / "attempts" / name), "--progress", str(self.run / "scratch" / (unit + ".json")),
               "--start", self.expect["start"]]
        if x["kind"] == "main":
            cmd += ["--ramps", str(self.a.ramps)]
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", **{t: "1" for t in THREADS})
        flags = subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW if WINDOWS_OS else 0
        log = open(self.run / "logs" / (name + ".log"), "wb")
        p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, creationflags=flags)
        self.live[unit] = dict(p=p, log=log, name=name, began=time.time(), x=x)
        self.tries[unit] = self.tries.get(unit, 0) + 1
        self.log("units.jsonl", unit_id=unit, attempt_id=name, state="running", pid=p.pid, command=cmd)

    def end(self, unit, code, state=None):
        j = self.live.pop(unit)
        j["log"].close()
        try:
            (self.run / "scratch" / (unit + ".json")).unlink()                # the worker has ended; only a worker that still runs leaves a fresh file
        except OSError:
            pass
        folder, took = self.run / "attempts" / j["name"], time.time() - j["began"]
        faults = self.check(unit, folder) if state is None and code == 0 else None
        ok = faults == []
        if faults:
            # version 7 (protocol Section 12): a cell whose worker ended normally but that fails its check is not a system error;
            # it is not repeated, and no further unit starts (exit code 2)
            state = "check_failed"
        elif state is None and code == V.INVARIANT:
            # version 8: the worker's own check of a scientific invariant failed (cell.py ends with V.INVARIANT after an
            # ArithmeticError or AssertionError of cell.py, plan.py or tuning.py; version 9: also the ValueError of an explicit
            # invariant check of plan.py, core.py or tuning.py, cell.VALUE_INVARIANTS); like check_failed, not the retry path of system errors.
            # A killed worker, a memory or file error ends with a signal or exit code 1 and is still repeated below.
            state = "invariant_failed"
            self.faults[unit] = tail(self.run / "logs" / (j["name"] + ".log"))
        if state in SCIENTIFIC:
            # version 8: the failure is recorded on disk, so that a restart neither loses it nor starts this or
            # any further unit before a dated note resolves it; the attempt folder stays where it is. Version 9: the record is
            # the first thing written after the check; the line of units.jsonl follows it (an interruption between them leaves the record)
            record_failure(self.run, unit, j["name"], state, self.faults.get(unit, []), code)
            self.invalid.add(unit)
            self.failed.add(unit)
        if ok:
            for k in range(40):                                              # a virus scanner can hold a new file for a moment
                try:
                    os.replace(folder, self.run / "cells" / unit)
                    break
                except OSError:
                    time.sleep(.5)
            else:
                ok, state = False, "failed"
        state = "completed" if ok else state or "failed"
        self.log("units.jsonl", unit_id=unit, attempt_id=j["name"], state=state, exit_code=code, seconds=round(took, 1), **({"faults": self.faults.get(unit, [])} if state in SCIENTIFIC else {}))
        if ok:
            self.finished.add(unit)
            self.worked += j["x"]["cost"]
            if hasattr(self, "verified"):                                    # version 9.1: accepted by the complete check above
                self.verified.add(unit)
        elif self.tries[unit] >= self.a.attempts:
            self.failed.add(unit)
        print("%s  %-28s %-10s %6.0f s  (%d of %d)" % (time.strftime("%H:%M:%S"), unit, state, took, len(self.finished), len(self.plan)), flush=True)

    def stop_all(self, state):
        """end every worker that still runs"""
        for u in list(self.live):
            p = self.live[u]["p"]
            if p.poll() is None:
                p.kill()
            self.end(u, p.wait(), state)

    def heartbeat(self):
        rows = []
        for unit, j in self.live.items():
            try:
                s = json.loads((self.run / "scratch" / (unit + ".json")).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                s = {}
            if s.get("pid") != j["p"].pid:
                s = {}
            t = s.get("phase_started_at")
            rows.append(dict(unit_id=unit, attempt_id=j["name"], pid=j["p"].pid, phase=s.get("phase", "starting"), runs_done=s.get("runs_done", 0), process_cpu_seconds=s.get("cpu_seconds"),
                             phase_started_at=None if t is None else datetime.datetime.fromtimestamp(t).astimezone().isoformat(timespec="seconds"), unit_elapsed_seconds=round(time.time() - j["began"]),
                             completed_atomic_units=len(self.finished), planned_atomic_units=len(self.plan), last_durable_checkpoint_at=self.last))
        self.log_many("heartbeat.jsonl", rows)
        self.beat = time.time()

    def forecast(self):
        left = sum(x["cost"] for x in self.plan if x["unit"] not in self.finished)
        return None if not self.worked else left / self.worked * (time.time() - self.began)

    def main(self):
        a = self.a
        # version 9: first the records that an interruption left unfinished are completed (also in a dry run, which writes
        # records as in version 8); each action is logged after its record exists
        fixed = reconcile(self.run)
        for x in fixed:
            print("reconciled %s" % x["action"], flush=True)
        self.log_many("units.jsonl", [dict(unit_id=x["unit"], attempt_id=x["attempt"], state="reconciled", record=x["record"], action=x["action"]) for x in fixed])
        held = unresolved(self.run)                                          # version 8 (protocol Section 12)
        if held:                                                             # version 9: before the freshness check (2 before 3)
            print("a failed scientific check is not resolved; no unit starts before a dated note in %s/ names unit, faults and cause "
                  "(protocol Section 12):\n  %s" % (FAILED_CHECKS, "\n  ".join("%s: %s" % x for x in sorted(held.items())[:20])), flush=True)
            if not a.dry_run:
                self.log("units.jsonl", unit_id=None, attempt_id=None, state="REFUSED_UNRESOLVED", records=sorted(held))
            return 2
        fresh = sorted(p.name for p in (self.run / "scratch").glob("*.json") if time.time() - p.stat().st_mtime < FRESH)
        if fresh and not a.dry_run:
            print("a worker of an earlier start may still run (%s); end it or wait %d s, then start again" % (", ".join(fresh[:5]), FRESH))
            return 3
        # version 9.1: every finished cell in cells/ is checked before any dispatch, also the cells outside the plan of this
        # call (--units, --kinds), so that a restricted call cannot leave a failed cell unchecked. verified: the cells that passed earlier in
        # this process (repeats/run_repeats.py calls main() twice and does not call __init__, hence getattr)
        self.verified = verified = getattr(self, "verified", set())
        planned, bad, outside = {x["unit"] for x in self.plan}, [], 0
        for name in sorted(p.name for p in (self.run / "cells").iterdir()):
            if name not in verified:
                faults = self.check(name)                                    # version 9: the complete check, not thorough=False
                if faults:
                    bad.append(name)                                         # version 8: exit code 2, not SystemExit (exit code 1)
                    continue
                verified.add(name)
                outside += name not in planned
            if name in planned:
                self.finished.add(name)
        if outside:
            print("%d finished cells outside the plan of this call passed their check" % outside, flush=True)
        if bad:
            for u in bad:
                # version 9: the record first (it names where the cell is kept and the sha256 of its
                # files), then the cell is moved out of cells/ (never deleted), then the line of units.jsonl. After a dated note the same
                # command goes on, and the unit runs as a new attempt. An interruption between the steps leaves the record (exit code 2 at
                # every later start), and reconcile() completes the move
                path = record_failure(self.run, u, None, "check_failed", self.faults.get(u, []), cell=self.run / "cells" / u)
                record = V.read_json(path)
                why = keep_apart(self.run, record)
                self.log("units.jsonl", unit_id=u, attempt_id=None, state="check_failed", faults=self.faults.get(u, []), record=path.name, kept_at=None if why else record["kept_at"], not_moved=why)
                print("finished unit %s does not pass its check; %s; record %s/%s. Look at it, then write the dated note; the same command then "
                      "runs the unit as a new attempt" % (u, why or "it was moved to " + record["kept_at"], FAILED_CHECKS, path.name), flush=True)
            if not a.dry_run:
                self.log("units.jsonl", unit_id=None, attempt_id=None, state="FAILED", finished=len(self.finished), planned=len(self.plan), failed=bad, seconds=0)
            return 2
        waiting = [x for x in self.plan if x["unit"] not in self.finished]
        print("%d units, %d already finished, %d open, %.1f million steps open" % (len(self.plan), len(self.finished), len(waiting), sum(x["cost"] for x in waiting) / 1e6), flush=True)
        if a.dry_run:
            for x in self.plan:
                print("  %-28s %-6s %s" % (x["unit"], x["kind"], "skipped_validated" if x["unit"] in self.finished else "pending"))
            return 0
        self.log_many("units.jsonl", [dict(unit_id=u, attempt_id=None, state="skipped_validated") for u in sorted(self.finished)])
        stop, result = False, 0
        if a.stop_after:
            waiting, stop = waiting[:a.stop_after], True
        self.log("units.jsonl", unit_id=None, attempt_id=None, state="supervisor_started", pid=os.getpid(), workers=a.workers, open_units=len(waiting), code=self.code)
        try:
            while waiting or self.live:
                stop = stop or (self.run / "STOP").exists()
                if (self.run / "STOP").exists() or self.invalid:                # version 7: a failed check starts no further unit
                    waiting = []
                if time.time() - self.began > a.watchdog:
                    self.stop_all("cancelled")
                    result = 5
                    break
                while len(self.live) < a.workers and waiting:
                    self.start(waiting.pop(0))
                time.sleep(.5)
                for u in list(self.live):
                    j = self.live[u]
                    code = j["p"].poll()
                    if code is None and time.time() - j["began"] > a.unit_timeout:
                        j["p"].kill()
                        self.end(u, j["p"].wait(), "timed_out")
                    elif code is not None:
                        self.end(u, code)
                    else:
                        continue
                    self.last = now()
                    if u not in self.finished and u not in self.failed and not (self.run / "STOP").exists():
                        waiting.insert(0, j["x"])
                    f = self.forecast()
                    if f:
                        print("          about %.0f min left" % (f / 60), flush=True)
                if time.time() - self.beat >= a.beat:
                    self.heartbeat()
        finally:
            self.stop_all("cancelled")                                       # no worker outlives its supervisor
        if not result:
            result = 2 if self.failed else 75 if stop and len(self.finished) < len(self.plan) else 0
        state = {0: "COMPLETED", 75: "CONTROLLED_STOP", 2: "FAILED", 5: "WATCHDOG"}[result]
        self.log("units.jsonl", unit_id=None, attempt_id=None, state=state, finished=len(self.finished), planned=len(self.plan), failed=sorted(self.failed), seconds=round(time.time() - self.began))
        print("%s: %d of %d units finished, %d failed, %.1f min" % (state, len(self.finished), len(self.plan), len(self.failed), (time.time() - self.began) / 60), flush=True)
        return result


CLASSES = ("data", "program", "frozen list")                                 # protocol Section 3.3, item 9: what caused an exclusion


def exclusion_faults(record, recorded, manifest):
    """version 6: the dated record of the classified exclusions (protocol Section 3.3, item 9), written after the preparation and before the
    first training: {"classified_at": <time>, "manifest_sha256": <sha256 of MANIFEST.json of the prepared folder>, "exclusions": {<data set
    key>: {"reasons": [<reason>, ...], "class": "data" | "program" | "frozen list", "action": <text>}}} ({} if there is none). Returns
    (the named exclusions {key: reasons}, faults). An exclusion caused by the program or by the frozen list is corrected by a dated amendment
    and a new preparation before the first training, so it is refused here."""
    form = "the record of the classified exclusions is not of the form {classified_at, manifest_sha256, exclusions: {data set key: {reasons, class, action}}}"
    if not (isinstance(record, dict) and set(record) == {"classified_at", "manifest_sha256", "exclusions"} and isinstance(record["classified_at"], str) and record["classified_at"]
            and isinstance(record["exclusions"], dict) and all(isinstance(v, dict) and set(v) == {"reasons", "class", "action"} and isinstance(v["reasons"], list) and v["reasons"]
                                                               and all(isinstance(r, str) and r.strip() for r in v["reasons"]) and isinstance(v["action"], str) and v["action"].strip()
                                                               for v in record["exclusions"].values())):
        return None, [form]
    try:                                                                      # version 7: a time with its zone, not after now
        when = datetime.datetime.fromisoformat(record["classified_at"])
        dated = when.tzinfo is not None and when <= datetime.datetime.now(datetime.timezone.utc)
    except ValueError:
        dated = False
    if not dated:
        return None, ["the time of the classification (classified_at) is not a date and time with its zone that has already passed: %r" % record["classified_at"]]
    named, faults = {k: v["reasons"] for k, v in record["exclusions"].items()}, []
    if record["manifest_sha256"] != manifest:
        faults.append("the record of the classified exclusions belongs to another prepared folder: its manifest %s, prepared folder %s" % (record["manifest_sha256"], manifest))
    faults += ["%s: the class %r is not one of %s" % (k, v["class"], ", ".join(CLASSES)) for k, v in record["exclusions"].items() if v["class"] not in CLASSES]
    faults += ["%s: an exclusion caused by the %s must be corrected by a dated amendment and a new preparation before the first training" % (k, v["class"])
               for k, v in record["exclusions"].items() if v["class"] in CLASSES[1:]]
    if named != recorded:
        faults.append("the named exclusions differ from the recorded ones: named %s, recorded %s" % (json.dumps(named, sort_keys=True), json.dumps(recorded, sort_keys=True)))
    return named, faults


def first_start(run, a, named=None):
    """write the record of the first start, or compare with it; returns (record, differences). named: the exclusions named by --exclusions"""
    import torch  # noqa: F401  the instruction set of the workers is known only where torch is loaded
    env = V.environment()
    sha = lambda p: None if p is None else D.sha(p)
    here = dict(role=a.role, code=dict(V.code_hashes(), **{"run.py": D.sha(SRC / "run.py")}), config=sha(a.config), ramps=sha(a.ramps), lock=sha(a.freeze), lock_published=a.lock_sha256,
                data=sha(Path(a.data) / "MANIFEST.json"), image_digest_file=sha(a.image_digest), exclusions=named, exclusion_record=sha(a.exclusions), environment={n: env[n] for n in V.IDENTITY})
    path = run / "start.json"
    if not path.exists():
        if (run / "units.jsonl").exists() or any(any((run / d).iterdir()) for d in ("attempts", "cells", "logs") if (run / d).is_dir()):
            return None, ["the folder holds an earlier run but no start.json"]
        D.write_json(path, dict(here, first_started_at=now()))
    old = V.read_json(path)
    return old, ["%s differs from the first start" % n for n in here if old.get(n) != here[n]]


def main():
    a = argparse.ArgumentParser(description="run the cells of F06-MC-010")
    a.add_argument("--run", required=True)
    a.add_argument("--data", required=True)
    a.add_argument("--role", choices=("development", "new"), required=True)
    a.add_argument("--config", required=True, help="list of the data sets")
    a.add_argument("--ramps", required=True, help="JSON file with the two numbers of program 5 for each controller and the frozen constants")
    a.add_argument("--freeze", help="lock record of the protocol; needed for the new data sets")
    a.add_argument("--lock-sha256", help="published digest of the lock record; needed for the new data sets")
    a.add_argument("--image-digest", help="file with the pinned sha256 of the containers (configs/container.sha256); needed for the new data sets")
    a.add_argument("--exclusions", help="the dated record of the classified exclusions, {classified_at, manifest_sha256, exclusions: {data set key: {reasons, class, action}}}; "
                                        "needed for the new data sets")
    a.add_argument("--kinds", default="main,noise,lr001,wide")
    a.add_argument("--units")
    a.add_argument("--workers", type=int, default=3)
    a.add_argument("--attempts", type=int, default=2)
    a.add_argument("--stop-after", type=int, default=0)
    a.add_argument("--unit-timeout", type=float, default=7200)
    a.add_argument("--watchdog", type=float, default=12 * 3600)
    a.add_argument("--beat", type=float, default=60)
    a.add_argument("--dry-run", action="store_true")
    a = a.parse_args()
    kinds, wrong = a.kinds.split(","), []
    if any(k not in RUNS for k in kinds) or len(set(kinds)) != len(kinds):
        wrong.append("--kinds must name some of %s, each once: %r" % (", ".join(RUNS), a.kinds))
    if a.workers < 1 or a.attempts < 1 or a.stop_after < 0:
        wrong.append("--workers and --attempts must be at least 1 and --stop-after at least 0")
    if a.units is not None and not all(a.units.split(",")):
        wrong.append("--units names an empty unit")
    if wrong:
        print("The arguments are not valid:\n  " + "\n  ".join(wrong))
        return 4
    if a.role == "new" and not (a.freeze and a.lock_sha256):
        print("The new data sets need the lock record of the protocol and its published digest.")
        return 4
    if a.role == "new" and not (a.image_digest and a.exclusions):
        print("The new data sets need the file with the pinned container digests (--image-digest) and the named exclusions (--exclusions).")
        return 4
    faults, pinned = [], None
    if a.image_digest:
        try:
            pinned = V.pinned_image(a.image_digest, V.CPU_IMAGE)
        except (OSError, ValueError) as x:
            faults.append("the pinned container digests cannot be read: %s" % x)
        else:
            faults += V.image_faults(os.environ.get("F06_IMAGE"), pinned)
    infos, more = V.prepared(a.data, a.config, a.role, thorough=True, lock_sha256=a.lock_sha256 if a.role == "new" else None)
    faults = (V.frozen(a.freeze, [a.config, a.ramps] + ([a.image_digest] if a.image_digest else []), a.lock_sha256) if a.freeze else []) + faults + more
    left = [k for k, x in infos.items() if not x["problems"]]
    for k in sorted(set(infos) - set(left)):
        print("%s is excluded: %s" % (k, "; ".join(infos[k]["problems"])))
    named = None
    if a.exclusions:                                                         # the exclusions were classified before the first training
        recorded = {k: x["problems"] for k, x in infos.items() if x["problems"]}
        manifest = Path(a.data) / "MANIFEST.json"
        try:
            record = V.read_json(a.exclusions)
        except (OSError, ValueError) as x:
            faults.append("the named exclusions cannot be read: %r" % x)
        else:
            named, wrong = exclusion_faults(record, recorded, D.sha(manifest) if manifest.is_file() else None)
            faults += wrong
    if a.role == "new" and len(left) < FEWEST:
        faults.append("only %d usable data sets; the scope must be decided again" % len(left))
    if a.units:
        known = {x["unit"] for x in units(infos, set(kinds))}
        faults += ["unknown unit: " + u for u in a.units.split(",") if u not in known][:5]
    if not plan_of(infos, a):
        faults.append("the plan is empty: no unit of the kinds %s" % a.kinds)
    if faults:
        print("The inputs do not match:\n  " + "\n  ".join(faults[:20]))
        return 4
    Path(a.run).mkdir(parents=True, exist_ok=True)
    try:
        held = lock(Path(a.run) / "supervisor.lock")
    except OSError as x:
        print("the lock cannot be taken: %r" % x)
        return 4
    if held is None:
        print("another supervisor works in this folder")
        return 3
    start, faults = first_start(Path(a.run), a, named)
    if faults:
        print("This folder was started with other inputs:\n  " + "\n  ".join(faults))
        return 4
    stay_awake(True)
    try:
        return Supervisor(a, infos, start, pinned).main()
    finally:
        stay_awake(False)
        held.close()


if __name__ == "__main__":
    sys.exit(main())
