"""F06-MC-010 Part B: a worker that computes the open runs of the plan, one after the other (protocol Sections 15 and 17).

  python cifar/cifar_run.py --run <run folder> --data <folder of cifar_data.py> --config <cifar.json>
                            (--freeze LOCK.json --lock-sha256 <published digest> --image-digest configs/container.sha256 | --trial)
                            [--minutes 4200] [--conditions clean,random1] [--only <run id>] [--max-runs n] [--single]

Several workers on different nodes can work in the same run folder. A worker takes a run by creating claims/<run>.json, which only one
process can do, and renews the file after every epoch. A claim that was not renewed for 20 minutes is taken over; the new worker goes on from
the last checkpoint. A worker that lost its claim stops this run and writes nothing more.
Version 9: completion is checked again under the acquired claim, a stale claim is taken over only if the file that was moved is
still the stale one, and a worker renews its claim right before it publishes a run. With --single (what jobs/cifar5.slurm passes) the worker
also holds claims/_one_worker.json for the whole run folder: a second worker on the same folder is refused (exit code 4) while the first one
renews it; one worker per run folder until a test on the cluster shows several workers safe. Version 9: the checkpoints, the kept result
and the record of every attempt are bound to the run, its settings, the start and the attempt (binding()), and checked before a continuation and
before publication. Version 9: every log line, claim, progress file and record names the Slurm job (SLURM_JOB_ID).
Version 9.3: publication also writes a digest of the record and the kept files outside the run folder (published/<run>.json).
Before the plan of any later worker or of the scoring reads a finished record, the record is reconciled with its kept attempt (training
fields, binding, Slurm jobs, exact network inventory) and with that digest (published_faults); a discrepancy ends the worker with exit
code 4 before any work.

The main run (--freeze) needs --image-digest: every worker start refuses an empty F06_IMAGE and one that differs from the pinned line of
f06_gpu.sif, and the data must have been prepared under the published lock record. start.json binds the programs, settings, the whole
data manifest (with the mean and the standard deviation of the images), the pinned containers and the environment; a filled run folder
without start.json is refused. Every checkpoint and every run record names the digest of start.json.

Folders: work/<run> (checkpoint), runs/<run> (record.json, state.pt, for the runs without decay also state_stop.pt), claims, logs, units
(one log file per worker process; read_log() merges them).
Exit codes: 0 plan finished, 75 stopped in time (start again to go on), 4 refused, every other code an error (see the log).
"""
import argparse
import datetime
import hashlib
import json
import os
import platform
import socket
import sys
import time
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import torch

import data as D
import verify as V
import cifar_plan as P
import cifar_train as R

STALE, WAIT = 20 * 60, 20
PROGRAMS = ("cifar_data.py", "cifar_train.py", "cifar_plan.py", "cifar_run.py", "cifar_score.py", "cifar_analyze.py")
ONE_WORKER, KEPT = "_one_worker", "attempt_result.json"                     # version 9: the claim of the whole run folder (--single); the kept result of an attempt


class Lost(Exception):
    pass


class Refused(Exception):
    """version 9.3: a published run that differs from its kept attempt or its publication digest; args[0] lists the faults"""


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def note(folder, name, **row):
    """one line in the log of this worker process. Every process writes its own file: two processes that append to one file can
    overwrite each other's lines (seen on Windows with two workers). Version 9: every line names the Slurm job
    (SLURM_JOB_ID, null outside Slurm) and the host, also the lines of a continuation, an interruption and a completion"""
    path = Path(folder) / name / ("%s_%d.jsonl" % (socket.gethostname(), os.getpid()))
    path.parent.mkdir(exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dict(dict(timestamp=now(), job=os.environ.get("SLURM_JOB_ID"), host=socket.gethostname()), **row), sort_keys=True) + "\n")


def read_log(folder, name="units"):
    """the lines of all workers, ordered by their time stamps"""
    rows = [json.loads(line) for p in sorted((Path(folder) / name).glob("*.jsonl")) for line in p.read_text(encoding="utf-8").splitlines()]
    return sorted(rows, key=lambda r: r["timestamp"])


def show_progress(path, value):
    """a small file for people, shared by all workers; if another worker holds it at this moment, this write is skipped (version 9: it
    names the Slurm job that wrote it)"""
    try:
        D.write_json(path, dict(value, job=os.environ.get("SLURM_JOB_ID")))
    except OSError:
        Path(str(path) + ".tmp-%d" % os.getpid()).unlink(missing_ok=True)


def programs():
    files = [HERE / n for n in PROGRAMS] + [HERE.parent / "src" / n for n in ("core.py", "data.py", "tuning.py", "plan.py", "verify.py")]
    return {p.name: D.sha(p) for p in files}


def record_of(run, name):
    path = Path(run) / "runs" / name / "record.json"
    return V.read_json(path) if path.exists() else None


def plan_of(run, config, manifest, conditions, cache=None, start=None):
    """cache: records that were already read by this process. start (version 9.3): the digest of start.json; if given, every
    finished record is reconciled with its kept attempt and its publication digest (published_faults) before the plan reads any value of it,
    and a discrepancy raises Refused (the worker and the scoring end with exit code 4 before any work). The workers and the scoring always
    give it; without it (tests that only inspect a plan) nothing is checked"""
    cache = {} if cache is None else cache

    def get(job):
        if job["id"] not in cache:
            r = record_of(run, job["id"])
            if r is None:
                return None
            if {k: r[k] for k in job} != job:
                raise RuntimeError("run %s was trained with other settings" % job["id"])
            if start is not None:
                faults = published_faults(run, job, start, r)
                if faults:
                    raise Refused(faults)
            cache[job["id"]] = r
        return cache[job["id"]]
    return P.Plan(get, config, {"all": manifest["train_images"]}, conditions)


# ---------------------------------------------------------------------------------------------- claims
class Claim:
    """the right to compute one run; token: proof that the file still belongs to this worker"""
    def __init__(self, run, name):
        self.path, self.token = Path(run) / "claims" / (name + ".json"), "%s-%d-%.6f" % (socket.gethostname(), os.getpid(), time.time())

    def take(self):
        """version 9: a stale claim is taken over only if the file that this worker moved away is the stale one it saw (same token,
        still not renewed for 20 minutes). A worker that saw a stale claim and then moved a claim that another worker had made or renewed in
        between puts that claim back (if its place is still free) and does not take the run; so observation and takeover cannot interleave
        into two owners"""
        try:
            if time.time() - self.path.stat().st_mtime > STALE:
                seen = token_of(self.path)
                grave = self.path.with_name("%s.stale-%s" % (self.path.stem, self.token))
                os.rename(self.path, grave)                                  # moves whatever lies there now
                if token_of(grave) != seen or time.time() - grave.stat().st_mtime <= STALE:
                    try:
                        os.link(grave, self.path)                            # back, unless another claim was made meanwhile
                        grave.unlink()
                    except OSError:
                        pass
                    return False
        except OSError:
            pass
        try:
            with open(self.path, "x", encoding="utf-8") as f:
                json.dump(dict(token=self.token, host=socket.gethostname(), job=os.environ.get("SLURM_JOB_ID"), since=now()), f)
            return True
        except OSError:
            return False

    def mine(self):
        try:
            return V.read_json(self.path)["token"] == self.token
        except (OSError, ValueError, KeyError):
            return False

    def renew(self):
        if not self.mine():
            raise Lost(self.path.stem)
        os.utime(self.path)

    def free(self):
        if self.mine():
            self.path.unlink(missing_ok=True)


def held_by(path):
    """the content of a claim file, or {} if it cannot be read"""
    try:
        d = V.read_json(path)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def token_of(path):
    """the token of a claim file, or None if it cannot be read"""
    return held_by(path).get("token")


def published(run, x):
    return (Path(run) / "runs" / x["id"] / "record.json").exists()


# ---------------------------------------------------------------------------------------------- binding of the attempts (version 9)
def binding(x, start, attempt, first=None):
    """version 9: what the checkpoints, the kept result and the record of one attempt of run x are bound to: the run, the sha256
    of its settings (the whole job of the plan), the start of the run folder (sha256 of start.json), the attempt (1 or 2) and, for the second
    attempt, the sha256 of the record of the first one. The Slurm jobs that trained an attempt are kept beside it (cifar_train.train, `jobs`),
    not in the binding, because a continuation runs in another job"""
    return dict(run=x["id"], settings=hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest(), start=start, attempt=attempt, first=first)


def same_json(a, b):
    return json.loads(json.dumps(a, sort_keys=True)) == json.loads(json.dumps(b, sort_keys=True))


def first_bound(x, first, start):
    """version 9: the sha256 of record.json of the kept first attempt of run x in the folder `first`, after checking that the
    attempt belongs to this run, its settings and this start (its kept result and its record name binding(x, start, 1)), that it ended not
    finite (the only reason for a second attempt), that its record equals its kept result and that the folder holds exactly the networks of
    that kept result; otherwise RuntimeError. Called before a second attempt starts or goes on and again before its record is returned"""
    one = binding(x, start, 1)
    try:
        entry = R.kept_entry(Path(first) / KEPT, x, first, start, one)
        rec = V.read_json(Path(first) / "record.json")
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise RuntimeError("the first attempt in %s does not belong to run %s of this start: %s" % (first, x["id"], e))
    if (not isinstance(rec, dict) or rec.get("bind") != one or rec.get("start") != start or rec.get("attempt") != 1 or rec.get("finite") is not False
            or rec.get("states") != entry["states"] or not same_json({k: rec.get(k) for k in entry["record"]}, entry["record"])):
        raise RuntimeError("the first attempt in %s does not belong to run %s of this start, or it ended finite" % (first, x["id"]))
    return D.sha(Path(first) / "record.json")


def second(x, folder, inside, start, out):
    """version 9: the record of a run trained twice (record_attempt2.json), checked before it is returned: the kept first attempt
    in `inside` passes first_bound() and is the one that the record names (record and states by sha256), and the kept result of the second
    attempt passes cifar_train.kept_entry with binding(x, start, 2, <sha256 of the first record>) and equals the record; so the branch that
    finds record_attempt2.json never bypasses the kept result. Returns the record with its binding, Slurm jobs and network checksums"""
    sha = first_bound(x, inside, start)
    one = out.get("first_attempt") or {}
    if one.get("record_sha256") != sha or one.get("states") != V.read_json(Path(inside) / "record.json").get("states"):
        raise RuntimeError("the first attempt in %s does not belong to the record of the run" % inside)
    two = binding(x, start, 2, sha)
    entry = R.kept_entry(Path(folder) / KEPT, x, folder, start, two)
    if not same_json({k: out.get(k) for k in entry["record"]}, entry["record"]):
        raise RuntimeError("record_attempt2.json in %s differs from the kept result of the second attempt" % folder)
    return dict(out, bind=two, jobs=entry["jobs"], states=entry["states"])


# ---------------------------------------------------------------------------------------------- published runs (version 9.3)
PUBLICATION_FIELDS = ("finished", "host", "job", "torch", "start")      # what one() adds to the record of the kept attempt when it publishes


def digest_path(run, name):
    """version 9.3: the publication digest of run `name`, kept outside its folder runs/<name>"""
    return Path(run) / "published" / (name + ".json")


def kept_files(folder):
    """the files of a published run whose sha256 the publication digest keeps: the record, the kept result of the last attempt and, for a run
    trained twice, record_attempt2.json and the record and kept result of the first attempt"""
    folder = Path(folder)
    names = ["record.json", KEPT, "record_attempt2.json", "first_attempt/record.json", "first_attempt/" + KEPT]
    return {n: D.sha(folder / n) for n in names if (folder / n).is_file()}


def published_faults(run, x, start, record=None):
    """version 9.3: a finished run of the plan (x: its job), checked before any later use (the next job's plan, the scoring):
    its record names this start; its record and kept files have exactly the sha256 of the digest kept at publication (digest_path); and its
    record equals, field by field, what its kept attempt gives (the training fields of the kept result, the binding computed from x and the
    start, the Slurm jobs and the network checksums), with only the fields of the publication added (PUBLICATION_FIELDS). The kept result is
    read through cifar_train.kept_entry, so the exact network inventory and the early network are checked as well; a run trained twice is
    checked through second() (both attempts). Returns the faults; [] if the run is sound"""
    name, folder = x["id"], Path(run) / "runs" / x["id"]
    try:
        rec = V.read_json(folder / "record.json") if record is None else record
        if rec.get("start") != start:
            return ["run %s belongs to another start of the run folder" % name]
        faults = []
        kept = V.read_json(digest_path(run, name))
        if kept.get("files") != kept_files(folder):
            faults.append("run %s: record.json or a kept file differs from the digest kept at publication (%s)" % (name, digest_path(run, name)))
        n = rec.get("attempts")
        if n == 1:
            one = binding(x, start, 1)
            entry = R.kept_entry(folder / KEPT, x, folder, start, one)
            want = dict(entry["record"], attempts=1, first_attempt=None, bind=one, jobs=entry["jobs"], states=entry["states"])
        elif n == 2:
            want = second(x, folder, folder / "first_attempt", start, V.read_json(folder / "record_attempt2.json"))
        else:
            return faults + ["run %s: its record names %r attempts" % (name, n)]
        changed = sorted(k for k in want if k not in rec or not same_json(rec[k], want[k]))
        extra = sorted(set(rec) - set(want) - set(PUBLICATION_FIELDS))
        if changed or extra:
            faults.append("run %s: the published record differs from its kept attempt (fields %s)" % (name, ", ".join(changed + extra)))
        return faults
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError) as e:
        return ["run %s: the published run cannot be reconciled with its kept attempt (%s: %s)" % (name, type(e).__name__, e)]


def take_open(run, x):
    """version 9: the claim of an open run, or None. Completion is checked again under the acquired claim: a worker that published
    the run and released its claim between the first check and the claim is not repeated"""
    claim = Claim(run, x["id"])
    if published(run, x) or not claim.take():
        return None
    if published(run, x):
        claim.free()
        return None
    return claim


# ---------------------------------------------------------------------------------------------- start
def start_record(a, config, manifest):
    """programs, settings, the whole data manifest, versions, processor, container, graphics processor, pinned containers and lock record"""
    return dict(role="trial" if a.trial else "main", programs=programs(), config=config, data=manifest, lock=D.sha(a.freeze) if a.freeze else None,
                lock_published=a.lock_sha256 if a.freeze else None, conditions=list(a.conditions), image_digest_file=D.sha(a.image_digest) if a.image_digest else None,
                environment=dict(V.environment(), cuda=torch.version.cuda, cudnn=torch.backends.cudnn.version() if torch.version.cuda else None, device=a.device_name))


def differences(x, old):
    return ["%s differs from the first start" % k for k in x if json.loads(json.dumps(x[k])) != old.get(k)]


def image_check(a):
    """the container that the job measured (F06_IMAGE) against the pinned line of the graphics container; needed for the main run"""
    if not a.image_digest:
        return [] if a.trial else ["the main run needs the file with the pinned container digests (--image-digest)"]
    try:
        return V.image_faults(os.environ.get("F06_IMAGE"), V.pinned_image(a.image_digest, V.GPU_IMAGE))
    except (OSError, ValueError) as x:
        return ["the pinned container digests cannot be read: %s" % x]


def filled(run):
    """does the run folder hold anything of an earlier start?"""
    return any(p.is_file() for d in ("runs", "work", "claims", "units", "logs") if (Path(run) / d).is_dir() for p in (Path(run) / d).rglob("*"))


def first_start(a, config, manifest):
    """the first worker writes start.json; every later one, and the scoring program, must find the same record. A filled folder without
    start.json is refused."""
    x = start_record(a, config, manifest)
    path = Path(a.run) / "start.json"
    if not path.exists():
        if filled(a.run) and not path.exists():                              # a worker that started at the same moment writes start.json before any other file
            return ["the folder holds an earlier run but no start.json"]
    if not path.exists():
        tmp = path.with_name("start.%s.%d" % (socket.gethostname(), os.getpid()))
        # version 9: the record names the job and node of the first start; differences() compares only the keys of start_record()
        D.write_json(tmp, dict(x, first_job=os.environ.get("SLURM_JOB_ID"), first_host=socket.gethostname()))
        try:
            os.link(tmp, path)                                               # fails if another worker was faster
        except OSError:
            if not path.exists():
                os.replace(tmp, path)
        tmp.unlink(missing_ok=True)
    return differences(x, V.read_json(path))


def checks(a):
    faults = []
    if bool(a.freeze) == bool(a.trial):
        return ["give either --freeze or --trial"], None, None
    config = V.read_json(a.config)
    try:
        manifest = V.read_json(Path(a.data) / "MANIFEST.json")
    except OSError:
        return ["the data folder has no MANIFEST.json"], None, None
    faults += ["%s is missing or changed" % n for n, h in manifest["files"].items() if n != "test.npz" and (not (Path(a.data) / n).is_file() or D.sha(Path(a.data) / n) != h)]
    faults += image_check(a)
    if a.freeze:
        faults += [] if a.lock_sha256 else ["the lock record needs its published digest (--lock-sha256)"]
        faults += V.frozen(a.freeze, [a.config] + [HERE / n for n in PROGRAMS] + ([a.image_digest] if a.image_digest else []), a.lock_sha256)
        faults += [] if manifest.get("lock_sha256") == a.lock_sha256 else ["the data were not prepared under the published lock record"]
    return faults, config, manifest


def work(a, config, manifest):
    run, device = Path(a.run), torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cpu" and not a.cpu:
        print("no graphics processor (use --cpu for tests)")
        return 4
    a.device_name = torch.cuda.get_device_name(device) if device.type == "cuda" else "cpu"
    torch.use_deterministic_algorithms(bool(config["deterministic"]))
    torch.backends.cudnn.benchmark = not config["deterministic"]
    for d in ("claims", "runs", "work", "logs", "published"):               # version 9.3: published/ holds the publication digests
        (run / d).mkdir(parents=True, exist_ok=True)
    faults = first_start(a, config, manifest)
    if faults:
        print("refused:\n  " + "\n  ".join(faults))
        return 4
    a.start = D.sha(run / "start.json")                                     # every checkpoint and record names it
    a.held = None
    if a.single:                                                             # version 9: one worker per run folder
        a.held = Claim(run, ONE_WORKER)
        if not a.held.take():
            other = held_by(a.held.path)
            print("refused: another worker holds this run folder (%s: job %s on %s since %s); one worker per run folder (--single). A claim that "
                  "was not renewed for 20 minutes is taken over" % (a.held.path, other.get("job"), other.get("host"), other.get("since")), flush=True)
            note(run, "units", state="refused: the run folder has a worker", holder=other.get("job"))
            return 4
        note(run, "units", state="worker holds the run folder")
    try:
        return loop(a, config, manifest, run, device)
    except Refused as x:                                                     # version 9.3: before any work of this worker
        print("refused: a published run differs from its kept attempt or its publication digest:\n  " + "\n  ".join(x.args[0]), flush=True)
        note(run, "units", state="refused: a published run differs from its kept attempt", faults=x.args[0])
        return 4
    except Lost as x:
        if a.held is None or str(x) != ONE_WORKER:
            raise
        print("stopped: another worker took this run folder over", flush=True)
        note(run, "units", state="run folder lost")
        return 4
    finally:
        if a.held is not None:
            a.held.free()


def loop(a, config, manifest, run, device):
    stop_at, images, count, cache = time.time() + 60 * a.minutes, None, 0, {}
    print("%s  %s  %s  torch %s" % (now(), socket.gethostname(), a.device_name, torch.__version__), flush=True)
    while True:
        if a.held is not None:
            a.held.renew()                                                   # Lost if another worker took the folder over
        plan = plan_of(run, config, manifest, a.conditions, cache, a.start)  # version 9.3: only reconciled records
        jobs = plan.open_runs()
        if a.only:
            jobs = [x for x in jobs if x["id"] in a.only]
        finished = len(list((run / "runs").glob("*/record.json")))
        show_progress(run / "progress.json", dict(timestamp=now(), finished=finished, largest=plan.largest(), open_now=len(jobs), percent=round(100 * finished / plan.largest(), 1)))
        if not jobs:
            print("nothing is open" if a.only else "every run of the plan is finished", flush=True)
            return 0
        if a.max_runs and count >= a.max_runs:
            return 75
        if time.time() > stop_at:
            return 75
        for x in jobs:
            claim = take_open(run, x)                                        # version 9: completion checked again under the claim
            if claim is None:
                continue
            try:
                if images is None:
                    images = R.Images(a.data, manifest, device)
                if not one(a, config, run, x, claim, images, stop_at):
                    return 75
                count += 1
            except Lost as e:
                if str(e) == ONE_WORKER:                                     # the run folder itself was taken over: work() stops
                    raise
                note(run, "units", run=x["id"], state="claim lost", host=socket.gethostname())
            finally:
                claim.free()
            break
        else:
            time.sleep(min(WAIT, max(1, stop_at - time.time())))


def one(a, config, run, x, claim, images, stop_at):
    """train one run; False if the time limit came first"""
    folder, began = run / "work" / x["id"], time.time()
    folder.mkdir(exist_ok=True)
    note(run, "units", run=x["id"], state="running", host=socket.gethostname(), job=os.environ.get("SLURM_JOB_ID"), settings=x)

    def beat(**row):
        claim.renew()
        if getattr(a, "held", None) is not None:                             # version 9: the claim of the run folder (--single) is renewed as well
            a.held.renew()
        D.write_json(folder / "progress.json", dict(timestamp=now(), run=x["id"], host=socket.gethostname(), job=os.environ.get("SLURM_JOB_ID"), **row))
        if row["epoch"] % 10 == 0 or row["epoch"] in (1, row["epochs"]):
            print("%s  %s  epoch %d of %d  loss %s" % (now(), x["id"], row["epoch"], row["epochs"], row["loss"]), flush=True)
    r = train_with_repeat(x, images, config, folder, beat, stop_at, a.start, lambda **row: note(run, "units", run=x["id"], host=socket.gethostname(), **row))
    if r is None:
        note(run, "units", run=x["id"], state="interrupted", host=socket.gethostname())
        return False
    claim.renew()
    # version 9: right before publication the kept result of the last attempt is checked again against its binding and the
    # stored networks; the record carries the original checksums of the networks, never fresh ones of changed files
    entry = R.kept_entry(folder / KEPT, x, folder, a.start, r["bind"])
    if entry["states"] != r["states"]:
        raise RuntimeError("the networks of run %s differ from the kept result of its last attempt" % x["id"])
    r.update(finished=now(), host=socket.gethostname(), job=os.environ.get("SLURM_JOB_ID"), torch=torch.__version__, states=entry["states"], start=a.start)
    (folder / "progress.json").unlink(missing_ok=True)
    D.write_json(folder / "record.json", r)
    # version 9.3: the publication digest, kept outside the run folder, names the sha256 of the record and the kept files;
    # every later use checks the published run against it and against its kept attempt (published_faults)
    digest_path(run, x["id"]).parent.mkdir(exist_ok=True)
    D.write_json(digest_path(run, x["id"]), dict(run=x["id"], files=kept_files(folder), job=os.environ.get("SLURM_JOB_ID"), host=socket.gethostname(), written=now()))
    claim.renew()                                                            # version 9: ownership right before publication
    if published(run, x):
        raise RuntimeError("run %s is published already; the training of this worker stays in %s" % (x["id"], folder))
    os.rename(folder, run / "runs" / x["id"])                                # fails if the run already exists
    note(run, "units", run=x["id"], state="completed", usable=r["usable"], attempts=r["attempts"], seconds=round(time.time() - began, 1))
    return True


def train_with_repeat(x, images, config, folder, beat, stop_at, start, log=lambda **row: None):
    """version 7: a training that is not finite is repeated once, with the same settings and the
    same seed, in a fresh folder; the first attempt is kept in the folder first_attempt of the run and named in the record (attempts = 2,
    first_attempt = its finiteness, reason and epochs). If the repeat is not finite either, the run stays not finite and its result is empty
    with the reason (cifar_score.py). A repeat is not one of the at most 312 planned runs; it is counted apart. None if the time ran out (the
    next call goes on with the attempt that was running).

    Version 8: every phase leaves a durable mark, so that an interruption at any point neither trains a third time nor loses the
    count: the first attempt is kept as <folder>__first with its record until the second attempt has ended; the record of the finished second
    attempt (record_attempt2.json, with the sha256 of the record and of the states of the first attempt) is written before the first attempt is
    moved into <folder>/first_attempt; a later call that finds record_attempt2.json completes the move and returns that record.
    Every training is called with result=<folder>/attempt_result.json (cifar_train.train): an attempt that had ended before an interruption
    is read back, not trained again. The interruption points and what a later call does:
      during the first attempt                      -> goes on from its checkpoint (the same attempt)
      first attempt ended, before or after its record, before the move to __first -> its kept result, no training
      after the move, before the new folder          -> the folder is made, the second attempt starts
      during the second attempt                     -> goes on from its checkpoint
      second attempt ended, before record_attempt2.json -> its kept result, no training; then record and move
      after record_attempt2.json, before or after the move, before publication -> that record, no training
    So at most two attempts are ever trained, and the first record and states are bound to the final record by sha256.

    Version 9: every attempt is trained with bind=binding(x, start, attempt[, sha256 of the first record]), so its checkpoints
    and its kept result name the run, its settings, the start and the attempt, and cifar_train.train refuses a checkpoint or kept result of
    another one. The kept first attempt is checked by first_bound() (run, settings, start, attempt 1, not finite, exactly its networks) before
    the second attempt starts or goes on (interruption boundary "after the move, before record_attempt2.json"), and with the record of the
    second attempt by second(), also in the branch that finds record_attempt2.json (boundary "after record_attempt2.json, before publication"),
    which reads the kept result of the second attempt through cifar_train.kept_entry instead of bypassing it. A changed, missing or added
    network of either attempt, or a first attempt of another run, setting or start, is refused (RuntimeError or ValueError) and nothing is
    trained. The returned record carries `bind`, `jobs` (the Slurm jobs that trained the last attempt) and `states` (the sha256 of its
    networks, from its kept result)."""
    folder = Path(folder)
    first, inside, done, kept = folder.with_name(folder.name + "__first"), folder / "first_attempt", folder / "record_attempt2.json", KEPT
    if done.exists():                                                         # the second attempt had ended; only its publication was interrupted
        if first.exists() and not inside.exists():
            os.rename(first, inside)
        return second(x, folder, inside, start, V.read_json(done))
    if inside.exists():
        raise RuntimeError("%s holds a first attempt but no record of the second one; look at it before going on" % folder)
    if not first.exists():
        one = binding(x, start, 1)
        r = R.train(x, images, config, folder, beat, stop_at, start, result=folder / kept, bind=one)
        if r is None:
            return None
        entry = R.kept_entry(folder / kept, x, folder, start, one)
        if r["finite"]:
            return dict(r, attempts=1, first_attempt=None, bind=one, jobs=entry["jobs"], states=entry["states"])
        D.write_json(folder / "record.json", dict(r, start=start, attempt=1, states=entry["states"], bind=one, jobs=entry["jobs"]))
        os.rename(folder, first)
        log(state="repeated once", reason=r["reason"])
    sha = first_bound(x, first, start)                                        # version 9: before the second attempt starts or goes on
    folder.mkdir(exist_ok=True)                                               # version 8: also after an interruption between the move and this line
    r = R.train(x, images, config, folder, beat, stop_at, start, result=folder / kept, bind=binding(x, start, 2, sha))
    if r is None:
        return None
    one_before = V.read_json(first / "record.json")
    out = dict(r, attempts=2, first_attempt=dict(finite=one_before["finite"], reason=one_before.get("reason"), epochs=len((one_before.get("trace") or {}).get("loss", [])),
                                                 record_sha256=sha, states=one_before.get("states", {})))
    D.write_json(done, out)
    os.rename(first, inside)
    return second(x, folder, inside, start, out)


# version 9: bound() of version 8 is replaced by first_bound() and second(), which also check the binding and the kept results
def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for n in ("run", "data", "config"):
        a.add_argument("--" + n, required=True)
    a.add_argument("--freeze")
    a.add_argument("--lock-sha256", help="published digest of the lock record; needed with --freeze")
    a.add_argument("--image-digest", help="file with the pinned sha256 of the containers (configs/container.sha256); needed with --freeze")
    a.add_argument("--trial", action="store_true")
    a.add_argument("--cpu", action="store_true")
    a.add_argument("--minutes", type=float, default=4200)
    a.add_argument("--conditions", default=",".join(P.CONDITIONS))
    a.add_argument("--only", default="")
    a.add_argument("--max-runs", type=int, default=0)
    a.add_argument("--single", action="store_true", help="version 9: hold the whole run folder; a second worker on it is refused (jobs/cifar5.slurm)")
    a = a.parse_args()
    a.conditions, a.only = tuple(a.conditions.split(",")), set(filter(None, a.only.split(",")))
    faults, config, manifest = checks(a)
    if faults:
        print("refused:\n  " + "\n  ".join(faults))
        return 4
    return work(a, config, manifest)


if __name__ == "__main__":
    sys.exit(main())
