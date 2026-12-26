"""F06-MC-010: checks shared by the workers, the supervisor and the analysis. NumPy only.

frozen(lock, must, pinned)    the lock record is the published one, holds the locked protocol, and its files are unchanged and complete
pinned_image(file, name)      the pinned sha256 of a container (configs/container.sha256); image_faults() compares F06_IMAGE with it
prepared(data, config, role, thorough, lock_sha256)   the folder with the prepared data is complete and unchanged; thorough: every random
                              draw of protocol Section 3 is made again from its seed and compared; lock_sha256: the data were prepared
                              under this published lock record
check_cell(...)               a finished cell is complete, belongs to this unit, data, code and start of the run, and every decision and
                              score can be repeated from the stored files
unresolved(run)               version 9: the records of failed scientific checks of a run folder that no valid dated note
                              resolves (src/run.py and src/analyze.py refuse while there is one)
failure_evidence(run)         version 9.1: failure evidence that no record covers yet (interrupted records, orphan lines
                              and marks, unfinished moves); src/run.py reconciles it, src/analyze.py refuses while there is any

Each check returns a list of faults. An empty list means that the check passed.
"""
import datetime
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import re
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

import data as D
import tuning as T
from plan import DEV, FURTHER, SETTINGS, Plan, expected, parse

SRC = Path(__file__).resolve().parent
BINS = 15
SAME = 1e-9                                                                   # relative; logarithms of two computers can differ in the last digits
CALCULATED = ("target", "ratio", "height", "sse", "strength", "path")         # the only fields that may differ in the last digits
FILES = ("selection.json", "arrays.npz", "runs.jsonl", "development.jsonl", "timing.json")
WORKER = ("cell.py", "core.py", "data.py", "plan.py", "tuning.py", "verify.py")             # the files that a cell depends on
# version 8: exit code of a worker (cell.py) whose own check of a scientific invariant failed (an ArithmeticError or
# AssertionError raised by cell.py, plan.py or tuning.py); the supervisor does not repeat such a unit and starts no further unit (exit code 2)
INVARIANT = 65
TRACE_DOSE, TRACE_WINDOWS, TRACE_COLUMNS, EARLY = 2, 30, 7, 15
CHANGE_ID, PROTOCOL = "F06-MC-010", "F06_MC010_PROTOCOL.md"
IDENTITY = ("python", "numpy", "torch", "machine", "system", "cpu", "image", "instructions")
SCALAR = ("A", "B", "Bpeak", "none", "fixed", "path")
CPU_IMAGE, GPU_IMAGE = "f06_cpu.sif", "f06_gpu.sif"                           # the two containers of configs/container.sha256 (Parts A and B)
# version 8: durable records of failed scientific checks in <run>/failed_checks/; version 9:
# a finished cell that fails its check at a later start is moved, never deleted, to <run>/failed_cells/<name of its record>/
FAILED_CHECKS, FAILED_CELLS = "failed_checks", "failed_cells"
INVARIANT_MARK = "scientific invariant failed: "                              # version 9: the last line that cell.py writes before V.INVARIANT
RECORD_NAME = re.compile(r"^(?P<unit>.+?)__(?P<what>a[0-9]+|finished)(?:_[0-9]+)?$")     # version 9 (moved from run.py in 9.1): <unit>__a01, <unit>__finished_2
TEMPORARY = re.compile(r"^(?P<name>.+)\.json\.tmp-[0-9]+$")                    # version 9 (moved from run.py in 9.1): a record whose writing was interrupted


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def run_id(name):
    """name: spec, part, seed, hidden and, if the training ends early, stop"""
    return hashlib.sha256(canonical(name)).hexdigest()[:16]


def near(a, b, key=None):
    """equal, with equal types; only the calculated fields may differ by a relative 1e-9"""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(near(a[n], b[n], n if n in CALCULATED else key) for n in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(near(x, y, key) for x, y in zip(a, b))
    if type(a) is not type(b):
        return False
    if isinstance(a, float) and key in CALCULATED:
        return math.isclose(a, b, rel_tol=SAME, abs_tol=0.0)
    return a == b


def number(x):
    """JSON has no infinity"""
    return None if x is None or not math.isfinite(x) else float(x)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def note_fault(record, path):
    """version 8 (moved here from run.py in version 9, so that the analysis applies the same rule): why the dated note `path`
    does not resolve `record` (None if it does): it names the unit and the faults of the record and a cause, and it is dated with its zone,
    not before the record and not after now"""
    if not path.is_file():
        return "no dated note %s" % path.name
    try:
        note = read_json(path)
    except (OSError, ValueError) as x:
        return "the note cannot be read: %r" % x
    if not isinstance(note, dict) or not (isinstance(note.get("cause"), str) and note["cause"].strip()):
        return "the note names no cause"
    if note.get("unit") != record.get("unit"):
        return "the note names another unit than the record (%r)" % record.get("unit")
    if note.get("faults") != record.get("faults"):
        return "the note does not name the faults of the record"
    try:
        when = datetime.datetime.fromisoformat(note.get("noted_at"))
        dated = when.tzinfo is not None and datetime.datetime.fromisoformat(record["recorded_at"]) <= when <= datetime.datetime.now(datetime.timezone.utc)
    except (TypeError, ValueError, KeyError):
        dated = False
    return None if dated else "the note is not dated with a time and its zone between the record and now"


def unresolved(run):
    """version 8 (moved here in version 9): {record name: reason} for every record in <run>/failed_checks/
    without a valid dated note. Read by every start of src/run.py and by src/analyze.py."""
    folder, out = Path(run) / FAILED_CHECKS, {}
    for p in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        if p.name.endswith(".note.json"):
            continue
        try:
            record = read_json(p)
        except (OSError, ValueError) as x:
            out[p.name] = "the record cannot be read: %r" % x
            continue
        why = note_fault(record if isinstance(record, dict) else {}, p.with_name(p.name[:-len(".json")] + ".note.json"))
        if why:
            out[p.name] = why
    return out


def files_of(folder):
    """version 9: {path relative to the folder: sha256} of every file of a cell folder (moved here from run.py in version 9.1); a file
    that stands in cells/ in place of a folder gives {its name: sha256}"""
    folder = Path(folder)
    if folder.is_file():
        return {folder.name: D.sha(folder)}
    return {p.relative_to(folder).as_posix(): D.sha(p) for p in sorted(folder.rglob("*")) if p.is_file()}


def last_lines(path, n=5, size=8192):
    """version 9: the last non-empty lines of a worker log, read from its end (moved here from run.py in version 9.1)"""
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - size))
            return [x for x in f.read().decode("utf-8", "replace").splitlines() if x.strip()][-n:]
    except OSError:
        return []


def failure_evidence(run):
    """version 9.1: the failure evidence of a run folder that no durable record covers yet, found without writing anything.
    src/run.py (reconcile) turns every entry into a record or completes it at its next start, also in a dry run; src/analyze.py refuses
    while the list is not empty. In this order, each entry a dict with "kind":
      "interrupted record"  failed_checks/<name>.json.tmp-<process>: a record whose writing was interrupted (path, unit, attempt, state,
                            faults, code, kept);
      "orphan line"         a line of units.jsonl with the state check_failed or invariant_failed of an attempt without a record (for
                            finished cells: more such lines of a unit than records of it), as the order of version 8 could leave it;
      "orphan mark"         a worker log whose last lines hold the mark of cell.py (INVARIANT_MARK) of an attempt without a record;
      "unfinished move"     a finished cell that its record keeps apart (kept_at, cell_files) but that still stands in cells/ with
                            exactly the recorded files (unit, record, kept_at)."""
    run, out, records = Path(run), [], []
    folder = run / FAILED_CHECKS
    for p in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        if not p.name.endswith(".note.json"):
            try:
                r = read_json(p)
            except (OSError, ValueError):
                r = None                                                     # unresolved() holds an unreadable record
            records.append((p.name, r if isinstance(r, dict) else {}))
    for tmp in sorted(p for p in folder.iterdir() if p.is_file() and TEMPORARY.match(p.name)) if folder.is_dir() else []:
        stem = TEMPORARY.match(tmp.name).group("name")
        try:
            r = read_json(tmp)
        except (OSError, ValueError):
            r = None
        if isinstance(r, dict) and isinstance(r.get("unit"), str) and isinstance(r.get("faults"), list):
            e = dict(unit=r["unit"], attempt=r.get("attempt_id"), state=r.get("state") or "record_interrupted", faults=r["faults"], code=r.get("exit_code"),
                     kept={k: r[k] for k in ("kept_at", "cell_files") if k in r})
        else:
            m = RECORD_NAME.match(stem)
            e = dict(unit=m.group("unit") if m else stem, attempt=m.group("unit") + "__" + m.group("what") if m and m.group("what") != "finished" else None,
                     state="record_interrupted", faults=["the record of a failed scientific check was interrupted while it was written (%s)" % tmp.name], code=None, kept={})
        out.append(dict(e, kind="interrupted record", path=tmp.name))
        records.append((None, dict(e["kept"], unit=e["unit"], attempt_id=e["attempt"])))
    attempts = {r.get("attempt_id") for _, r in records if r.get("attempt_id")}
    finished = {}
    for _, r in records:
        if r and r.get("attempt_id") is None:
            finished[r.get("unit")] = finished.get(r.get("unit"), 0) + 1
    try:
        text = (run / "units.jsonl").read_text(encoding="utf-8") if (run / "units.jsonl").is_file() else ""
    except OSError:
        text = ""
    seen = {}
    for line in text.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue                                                         # a line cut by an interruption; its record was written first
        if not (isinstance(row, dict) and row.get("state") in ("check_failed", "invariant_failed") and isinstance(row.get("unit_id"), str)):
            continue
        unit, attempt = row["unit_id"], row.get("attempt_id")
        e = dict(kind="orphan line", source="units.jsonl", unit=unit, attempt=attempt or None, state=row["state"], faults=row.get("faults") or [], code=row.get("exit_code"))
        if attempt:
            if attempt not in attempts:
                out.append(e)
                attempts.add(attempt)
        else:
            seen[unit] = seen.get(unit, 0) + 1
            if seen[unit] > finished.get(unit, 0):
                out.append(e)
                finished[unit] = finished.get(unit, 0) + 1
    for log in sorted((run / "logs").glob("*__a[0-9]*.log")) if (run / "logs").is_dir() else []:
        attempt = log.name[:-len(".log")]
        tail = last_lines(log)
        if attempt not in attempts and any(x.startswith(INVARIANT_MARK) for x in tail):
            out.append(dict(kind="orphan mark", source="logs/" + log.name, unit=attempt.rsplit("__a", 1)[0], attempt=attempt, state="invariant_failed", faults=tail, code=INVARIANT))
            attempts.add(attempt)
    for name, r in records:
        if isinstance(r.get("kept_at"), str) and isinstance(r.get("cell_files"), dict) and isinstance(r.get("unit"), str):
            src = run / "cells" / r["unit"]
            if not (run / r["kept_at"]).exists() and src.exists() and files_of(src) == r["cell_files"]:
                out.append(dict(kind="unfinished move", unit=r["unit"], attempt=None, record=name, kept_at=r["kept_at"]))
    return out


def code_hashes():
    return {n: D.sha(SRC / n) for n in WORKER}


def cpu_model():
    """processor model; platform.processor() is empty inside a Linux container"""
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor()


def environment():
    """what decides whether two runs give the same numbers; the instruction set is known only where torch is loaded"""
    version = lambda n: importlib.metadata.version(n)
    torch = sys.modules.get("torch")
    return dict(python=platform.python_version(), numpy=version("numpy"), torch=version("torch"), machine=platform.machine(), system=platform.system(), cpu=cpu_model(),
                image=os.environ.get("F06_IMAGE"), instructions=torch.backends.cpu.get_cpu_capability() if torch else None)


# ---------------------------------------------------------------------------------------------- scores
def full(saved):
    """logits of all classes in double precision"""
    s = np.asarray(saved, np.float64)
    return np.stack([np.zeros(len(s)), s], 1) if s.ndim == 1 else s


def metrics(saved, y, k):
    """all test measures, computed from the saved single-precision logits"""
    z = full(saved)
    n, pred = len(y), z.argmax(1)
    logp = z - z.max(1, keepdims=True)
    logp -= np.log(np.exp(logp).sum(1, keepdims=True))
    conf, ok = np.exp(logp[np.arange(n), pred]), pred == y
    b = np.clip(np.ceil(conf * BINS) - 1, 0, BINS - 1).astype(int)
    size = np.bincount(b, minlength=BINS)
    gap = np.abs(np.bincount(b, ok, BINS) - np.bincount(b, conf, BINS))
    centred = z - z.mean(1, keepdims=True)
    return dict(n=int(n), correct=int(ok.sum()), class_correct=np.bincount(y[ok], minlength=k).tolist(), class_n=np.bincount(y, minlength=k).tolist(), ece=float(gap.sum() / n),
                nll=float(-logp[np.arange(n), y].mean()), confidence=float(conf.mean()), logit_scale=float(np.sqrt((centred ** 2).mean())),
                top_share=float(np.bincount(pred, minlength=k).max() / n), filled_bins=int((size > 0).sum()))


def same(a, b, tolerance=SAME):
    """equal structure, types and counts; real numbers equal up to a relative tolerance"""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[n], b[n], tolerance) for n in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(same(x, y, tolerance) for x, y in zip(a, b))
    if type(a) is not type(b):
        return False
    if isinstance(a, float):
        return math.isclose(a, b, rel_tol=tolerance, abs_tol=1e-15)
    return a == b


def class_shares(y_observed, k, n):
    """the stored logits of the class shares of a training part, exactly as cell.py writes them"""
    share = np.log(np.bincount(y_observed, minlength=k) / len(y_observed)).astype(np.float32)
    return np.full(n, share[1] - share[0], np.float32) if k == 2 else np.tile(share, (n, 1))


# ---------------------------------------------------------------------------------------------- lock record and prepared data
def frozen(lock, must=(), pinned=None):
    """`must`: further files that the program reads (configuration, ramps); `pinned`: the published digest of the lock record"""
    path = Path(lock).resolve()
    try:
        record = read_json(path)
        listed = {(path.parent / n).resolve(): h for n, h in record["files"].items()}
    except (OSError, ValueError, KeyError, AttributeError, TypeError) as x:
        return ["the lock record cannot be read: %r" % x]
    faults = [] if pinned is None or D.sha(path) == pinned else ["the lock record is not the published one"]
    if record.get("change_id") != CHANGE_ID:
        faults.append("the lock record belongs to another change")
    protocol = [p for p in listed if p.name == PROTOCOL]
    if len(protocol) != 1 or listed[protocol[0]] != record.get("protocol_sha256"):
        faults.append("the lock record does not hold the locked protocol")
    faults += ["changed or missing: %s" % p.name for p, h in listed.items() if not p.is_file() or D.sha(p) != h]
    return faults + ["not in the lock record: %s" % p.name for p in sorted(SRC.glob("*.py")) + [Path(x).resolve() for x in must] if p not in listed]


def pinned_image(path, name):
    """the pinned sha256 of one container from the file configs/container.sha256: exactly two lines "<sha256>  <file name>", one for
    f06_cpu.sif (Part A) and one for f06_gpu.sif (Part B). Raises ValueError if the file has another form."""
    raw = Path(path).read_bytes()
    rows = raw.decode("ascii").split("\n")
    if b"\r" in raw or rows[-1] != "" or len(rows) != 3:
        raise ValueError("%s must hold exactly two lines with line feeds" % Path(path).name)
    pins = {}
    for row in rows[:2]:
        digest, sep, file = row.partition("  ")
        if not sep or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest) or file in pins:
            raise ValueError("%s: a line is not \"<sha256>  <file name>\"" % Path(path).name)
        pins[file] = digest
    if set(pins) != {CPU_IMAGE, GPU_IMAGE}:
        raise ValueError("%s names %s instead of %s and %s" % (Path(path).name, sorted(pins), CPU_IMAGE, GPU_IMAGE))
    return pins[name]


def image_faults(value, pinned):
    """faults of the container digest that a job measured and passed in F06_IMAGE"""
    if not value:
        return ["the container is not named: F06_IMAGE is empty"]
    return [] if value == pinned else ["the container is not the pinned one: F06_IMAGE is %s, pinned %s" % (value, pinned)]


def redraw(folder, info):
    """draw the sample, every outer split, noise mask and inner split of Section 3 again from its seed and compare"""
    i, k, faults, whole, rows = info["index"], len(info["classes"]), [], None, []
    for s in info["splits"]:
        n = s["split"]
        with np.load(folder / ("split%d_train.npz" % n), allow_pickle=False) as z:
            tr = {x: z[x] for x in z.files}
        with np.load(folder / ("split%d_test.npz" % n), allow_pickle=False) as z:
            te = {x: z[x] for x in z.files}
        row = np.concatenate([tr["row"], te["row"]])
        order = np.argsort(row, kind="stable")
        here = {x: np.concatenate([tr[x], te[x]])[order] for x in ("row", "num", "cat", "y")}
        if whole is None:
            whole, n_all = here, info["rows_source"]
            keep = np.arange(n_all) if n_all <= D.ROW_LIMIT else np.sort(np.random.default_rng(D.seed("sample", i)).choice(n_all, D.ROW_LIMIT, replace=False))
            if not np.array_equal(here["row"], keep):
                faults.append("the rows are not the recorded sample")
            group = D.row_groups(here["num"], here["cat"])
        elif not all(np.array_equal(here[x], whole[x]) for x in here):
            faults.append("split %d holds other rows than the first split" % n)
            continue
        first = D.grouped_split(group, whole["y"], k, Fraction(7, 10), np.random.default_rng(D.seed("outer", i, n)))
        if not (np.array_equal(whole["row"][first], tr["row"]) and np.array_equal(whole["row"][~first], te["row"])):
            faults.append("split %d is not the split of its seed" % n)
            continue
        rows.append(tr["row"])
        ytr, gtr = whole["y"][first], np.unique(group[first], return_inverse=True)[1].reshape(-1)
        if not (np.array_equal(tr["y"], ytr) and np.array_equal(tr["group"], group[first])):
            faults.append("split %d: labels or groups differ" % n)
        symmetric = D.symmetric_noise(ytr, k, np.random.default_rng(D.seed("noise", i, n)))
        for c in D.CONDITIONS:
            yo = ytr if c == "clean" else symmetric[c][0] if c in symmetric else D.class_noise(ytr, k, np.random.default_rng(D.seed("noise", i, n, cls=True)))[0]
            inner = D.grouped_split(gtr, yo, k, Fraction(4, 5), np.random.default_rng(D.seed("inner", i, n)))
            if not (np.array_equal(tr["y_" + c], yo) and np.array_equal(tr["inner_" + c], inner)):
                faults.append("split %d %s: labels or inner split are not those of their seeds" % (n, c))
    if any(np.array_equal(a, b) for j, a in enumerate(rows) for b in rows[j + 1:]):
        faults.append("two splits are identical")
    return faults


def prepared(data, config, role, thorough=False, lock_sha256=None):
    """returns ({key: info}, faults); a set with a recorded exclusion is in the dictionary with its reasons in info["problems"].
    lock_sha256: the published digest of the lock record, which the manifest must name (data.py stores it before the new data are opened)"""
    data, infos, faults = Path(data), {}, []
    try:
        manifest = read_json(data / "MANIFEST.json")
        files, want = manifest["files"], [e for e in read_json(config) if e["role"] == role]
    except (OSError, ValueError, KeyError) as x:
        return {}, ["the data folder cannot be read: %r" % x]
    if manifest.get("role") != role or manifest.get("config_sha256") != D.sha(config):
        faults.append("the data folder belongs to another role or configuration")
    if lock_sha256 is not None and manifest.get("lock_sha256") != lock_sha256:
        faults.append("the data were not prepared under the published lock record")
    there = {p.relative_to(data).as_posix() for p in data.rglob("*") if p.is_file()} - {"MANIFEST.json"}
    faults += ["not in the manifest: " + n for n in sorted(there - set(files))] + ["missing: " + n for n in sorted(set(files) - there)]
    faults += ["changed: " + n for n in sorted(there & set(files)) if D.sha(data / n) != files[n]]
    keys = [e["key"] for e in want]
    faults += ["data set that is not in the configuration: " + n for n in sorted({n.split("/")[0] for n in there} - set(keys))]
    splits = 3 if role == "new" else 1
    for e in want:
        try:
            info = read_json(data / e["key"] / "info.json")
        except (OSError, ValueError):
            faults.append("no record of data set " + e["key"])
            continue
        if any(info.get(n) != e[n] for n in ("index", "key", "openml_id", "role", "related_rows")):
            faults.append("%s: identity differs from the configuration" % e["key"])
        if not all(isinstance(x, str) and x.strip() for x in info["problems"]):
            faults.append("%s: an exclusion without a reason" % e["key"])
        if not info["problems"]:
            if [s["split"] for s in info["splits"]] != list(range(splits)):
                faults.append("%s: %d splits instead of %d" % (e["key"], len(info["splits"]), splits))
            for s in info["splits"]:
                if any(files.get("%s/split%d_%s.npz" % (e["key"], s["split"], p)) != s[p + "_sha256"] for p in ("train", "test")):
                    faults.append("%s split %s: checksum in info.json differs from the manifest" % (e["key"], s["split"]))
            if thorough and not faults:
                try:
                    faults += ["%s: %s" % (e["key"], x) for x in redraw(data / e["key"], info)]
                except (OSError, KeyError, ValueError, IndexError) as x:
                    faults.append("%s: the random draws cannot be repeated: %r" % (e["key"], x))
        infos[e["key"]] = info
    return infos, faults


def units(infos):
    """every unit of a group of data sets: list of (unit, kind, steps per window)"""
    out = []
    for key, info in infos.items():
        for s in [] if info["problems"] else info["splits"]:
            base = "%s_s%d_" % (key, s["split"])
            for c in D.CONDITIONS:
                out.append((base + c, "main" if c in FURTHER else "noise", s["steps"]))
                if c in FURTHER:
                    out += [(base + c + "_" + x, x, s["steps"]) for x in SETTINGS if x != "main"]
    return out


# ---------------------------------------------------------------------------------------------- one finished cell
def check_cell(folder, unit, data, ramps=None, thorough=True, expect=None):
    """thorough=False: files, checksums, code, data and start only (enough to resume). expect: digest of start.json and environment, and
    with "image" the pinned container, which the cell must name"""
    folder, data = Path(folder), Path(data)
    try:
        key, s, condition, setting = parse(unit)
        info = read_json(data / key / "info.json")
        meta, done = info["splits"][s], read_json(folder / "done.json")
        there = {p.name for p in folder.iterdir()}
        if there != set(FILES) | {"done.json"} or set(done["files"]) != set(FILES):
            return ["wrong set of files: %s" % sorted(there)]
        faults = ["checksum of " + n for n in FILES if D.sha(folder / n) != done["files"][n]]
        faults += [] if done["unit"] == unit else ["the cell belongs to unit %s" % done["unit"]]
        faults += [] if done["data"] == {p: meta[p + "_sha256"] for p in ("train", "test")} else ["other data files"]
        faults += [] if done["code"] == code_hashes() else ["other code"]
        if expect is not None:
            faults += [] if done.get("start") == expect["start"] else ["the cell belongs to another start of the run"]
            mine = done.get("environment") or {}
            faults += [] if all(mine.get(n) == expect["environment"].get(n) for n in IDENTITY) else ["the cell was computed in another environment"]
            if expect.get("image") is not None:
                faults += ["the cell: " + x for x in image_faults(mine.get("image"), expect["image"])]
        if faults or not thorough:
            return faults
        return repeat(folder, unit, info, data, ramps)
    except (OSError, KeyError, ValueError, IndexError, TypeError, ArithmeticError, AttributeError) as x:
        return ["cannot be checked: %s: %s" % (type(x).__name__, x)]


def load_cell(folder):
    """(decisions, records by id, arrays) of a finished cell; every evaluation record gets its trace"""
    folder = Path(folder)
    sel, runs = read_json(folder / "selection.json"), {}
    for name in ("runs.jsonl", "development.jsonl"):
        for line in (folder / name).read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            if rec["id"] in runs:
                raise ValueError("run %s is stored twice" % rec["id"])
            runs[rec["id"]] = rec
    with np.load(folder / "arrays.npz", allow_pickle=False) as z:
        arrays = {n: z[n] for n in z.files}
    ids = [str(x) for x in arrays["ids"]]
    if len(set(ids)) != len(ids) or set(ids) != {x for x, r in runs.items() if r["part"] == "outer"} or len(arrays["traces"]) != len(ids):
        raise ValueError("the arrays belong to other runs")
    for i, x in enumerate(ids):
        runs[x]["trace"] = arrays["traces"][i]
    return sel, runs, dict(arrays, ids=ids, average_ids=[str(x) for x in arrays["average_ids"]])


def layer_sizes(d, hidden, k):
    """number of parameters of every tensor, in the order of the network"""
    out, prev = [], d
    for h in list(hidden) + [k]:
        out += [prev * h, h]
        prev = h
    return np.array(out, np.float64)


def closed_dose(spec, steps, windows):
    """total decay of a run without feedback, from its setting alone; None for the other rules"""
    lr = spec["lr"]
    if spec["rule"] == "none":
        return 0.0
    if spec["rule"] == "fixed":
        return -math.log1p(-lr * spec["strength"]) * steps * windows
    if spec["rule"] == "path":
        return steps * math.fsum(-math.log1p(-lr * c) for c in spec["path"][:windows])
    return None


def close(a, b):
    return a is not None and b is not None and math.isclose(a, b, rel_tol=SAME, abs_tol=1e-12)


def repeat(folder, unit, info, data, ramps):
    key, s, condition, setting = parse(unit)
    meta, k, lr_hidden = info["splits"][s], len(info["classes"]), SETTINGS[setting]
    noise, faults = meta["noise"][condition], []
    sel, runs, arrays = load_cell(folder)
    shares = runs.pop("shares", None)
    n, ids, avg = meta["test"], arrays["ids"], arrays["average_ids"]
    width = () if k == 2 else (k,)
    for name, shape, kind in (("logits", (len(ids), n) + width, np.float32), ("traces", (len(ids), TRACE_WINDOWS, TRACE_COLUMNS), np.float64), ("y", (n,), None), ("row", (n,), None),
                              ("average_logits", (len(avg), n) + width, np.float32)):
        if arrays[name].shape != shape or kind is not None and arrays[name].dtype != kind:
            faults.append("arrays.npz: %s has shape %s and type %s" % (name, arrays[name].shape, arrays[name].dtype))
    if faults:
        return faults
    if not (np.isfinite(arrays["logits"]).all() and np.isfinite(arrays["average_logits"]).all()):
        faults.append("arrays.npz: logits that are not finite")
    # identity, size and limits of every run, and its total decay from a second source
    size = dict(outer=(meta["train"], noise["changed"], meta["inputs"]), inner=(noise["inner_rows"], noise["changed_inner"], noise["inner_inputs"]))
    for x, rec in runs.items():
        name = {n_: rec[n_] for n_ in ("spec", "part", "seed", "hidden", "stop") if n_ in rec}
        windows = rec.get("stop", TRACE_WINDOWS)
        if run_id(name) != x:
            faults.append("run %s has other settings than its name says" % x)
        if rec["hidden"] != list(lr_hidden[1]) or rec["inputs"] != size[rec["part"]][2] or rec["finite"] and (rec["train_n"], rec["wrong_n"]) != size[rec["part"]][:2]:
            faults.append("run %s was trained on other rows or another network" % x)
        if rec["usable"] != (rec["finite"] and not rec["nonpositive"] and rec["dose"] is not None) or rec["attempts"] not in ((1, 2) if rec["part"] == "outer" else (1,)):
            faults.append("run %s: usability or attempts do not follow from its record" % x)
        if not all(type(rec[n_]) is int for n_ in ("attempts", "releases", "steps", "inputs")) or not 0 <= rec["releases"] <= TRACE_WINDOWS:
            faults.append("run %s: a counter is outside its limits or not an integer" % x)
        if rec["nonpositive"] != (rec["factor_min"] is None or rec["factor_min"] <= 0):
            faults.append("run %s: the mark of a factor that is not positive does not follow from the smallest factor" % x)
        if not rec["finite"]:
            continue
        if rec["steps"] != windows * meta["steps"]:
            faults.append("run %s has another length" % x)
        counts = [("train_correct", "train_n"), ("wrong_reproduced", "wrong_n"), ("wrong_repaired", "wrong_n")] + [(c, "val_n") for c in ("val_correct", "val_correct_true", "val_correct_average") if c in rec]
        counts += [("marked_predicted", "marked_n")] if "marked_n" in rec else []
        missing = [a for a, _ in counts if rec[a] is None]
        limits = all(type(rec[b]) is int for _, b in counts) and not ("marked_n" in rec and rec["marked_n"] != meta["noise"]["sym20"]["changed"])
        if missing or rec.get("counts_reason") is not None:                  # only a finite run that is not usable may lack them, all together and with the reason
            if rec["usable"] or not isinstance(rec.get("counts_reason"), str) or not rec["counts_reason"] or len(missing) != len(counts) or "val_by_window" in rec:
                faults.append("run %s: training counts are missing without a reason, or a reason stands without missing counts" % x)
        elif any(type(rec[a]) is not int or type(rec[b]) is not int or not 0 <= rec[a] <= rec[b] for a, b in counts):
            limits = False
        if not limits:
            faults.append("run %s: a count is outside its limits or not an integer" % x)
        if rec["part"] == "inner" and rec["val_n"] != meta["train"] - noise["inner_rows"]:
            faults.append("run %s has another validation part" % x)
        if rec["part"] == "inner" and rec["spec"] == T.spec("none", rec["spec"]["lr"]) and not missing:  # the runs that store their validation count after every window
            v = rec.get("val_by_window")
            if not isinstance(v, list) or len(v) != TRACE_WINDOWS or any(type(n_) is not int or not 0 <= n_ <= rec["val_n"] for n_ in v) or v[-1] != rec["val_correct"]:
                faults.append("run %s: the validation counts after every window are missing or do not end with the validation count of the run" % x)
        elif "val_by_window" in rec:
            faults.append("run %s holds validation counts after every window that it should not have" % x)
        if rec["dose"] is not None:
            sizes = layer_sizes(rec["inputs"], rec["hidden"], k)
            if len(rec["dose_layers"]) != len(sizes) or None in rec["dose_layers"] or not close(rec["dose"], float((np.array(rec["dose_layers"]) * sizes).sum() / sizes.sum())):
                faults.append("run %s: the doses of the layers do not add up to the total decay" % x)
            if rec["spec"]["rule"] != "path" or len(rec["spec"]["path"]) == TRACE_WINDOWS:
                closed = closed_dose(rec["spec"], meta["steps"], windows)
                if closed is not None and not close(rec["dose"], closed):
                    faults.append("run %s: total decay differs from its setting" % x)
        if rec["part"] == "outer":
            tr = rec["trace"][:windows]
            if rec["usable"] and not np.isfinite(tr).all():                  # every controller input and output of the windows that ran
                faults.append("run %s: a value of the trace of a usable run is not finite" % x)
            if not np.isnan(rec["trace"][windows:]).all():                   # the padding after the last window stays missing
                faults.append("run %s: the trace goes on after its last window" % x)
            if rec["dose"] is not None and not (close(rec["dose"], float(np.sum(tr[:, TRACE_DOSE]))) and close(rec["dose_early"], float(np.sum(tr[:EARLY, TRACE_DOSE])))):
                faults.append("run %s: total decay differs from its trace" % x)
            rule, strength = rec["spec"]["rule"], rec["spec"].get("strength", 0.0)
            want = {"none": np.zeros(windows), "fixed": np.full(windows, strength), "path": np.array(rec["spec"].get("path", [0.0] * TRACE_WINDOWS))[:windows]}.get(rule)
            if rule in ("A", "B", "Bpeak"):
                want = strength * tr[:, 0]
            if want is not None and not np.array_equal(tr[:, 1], want):
                faults.append("run %s: coefficient trace differs from its setting" % x)
    # every decision once more, from the stored records
    asked = set()

    def look_up(spec, part, r, stop=None):
        name = dict(spec=spec, part=part, seed=r, hidden=list(lr_hidden[1]))
        if stop is not None:
            name["stop"] = stop
        x = run_id(name)
        if x not in runs:                                                    # a setting that was computed on another computer
            hits = [m for m, rec in runs.items() if near(name, {n_: rec[n_] for n_ in ("spec", "part", "seed", "hidden", "stop") if n_ in rec})]
            if len(hits) != 1:
                raise ValueError("%d stored runs match a setting computed here" % len(hits))
            x = hits[0]
        asked.add(x)
        return runs[x]
    plan = Plan(look_up, meta["steps"], condition, setting, ramps).run()
    again = json.loads(json.dumps(plan.decisions()))
    faults += ["decision differs: " + n_ for n_ in again if not near(again[n_], sel[n_])]
    if set(sel["roles"]) != expected(condition, setting):
        faults.append("missing or unknown assignments: %s" % sorted(set(sel["roles"]) ^ expected(condition, setting))[:5])
    if asked != set(runs):
        faults.append("%d runs that no decision asks for, %d missing" % (len(set(runs) - asked), len(asked - set(runs))))
    if ("shares" in sel["roles"].values()) != (shares is not None):
        faults.append("class shares are stored without need or missing")
    plain = dict(unit=unit, steps=meta["steps"], inputs=meta["inputs"], classes=k, training_rows=meta["train"], averaged_runs=plan.averaged_runs(),
                 evaluation_runs=[x for x, r in runs.items() if r["part"] == "outer"], development_runs=[x for x, r in runs.items() if r["part"] == "inner"])
    faults += ["selection.json: " + n_ for n_, v in plain.items() if sel[n_] != v]
    if any(rec["seed"] == DEV for rec in runs.values() if rec["part"] == "outer"):
        faults.append("an evaluation run uses the development seed")
    # scores from the saved logits; a replaced score is the class shares of the training part
    with np.load(data / key / ("split%d_test.npz" % s)) as z:
        y, row = z["y"], z["row"]
    with np.load(data / key / ("split%d_train.npz" % s)) as z:
        stand_in = class_shares(z["y_" + condition], k, n)
    if not (np.array_equal(arrays["y"], y) and np.array_equal(arrays["row"], row) and len(y) == n):
        faults.append("labels or rows differ from the test file")
    if shares is not None:
        runs["shares"] = shares
    for x, z in zip(ids, arrays["logits"]):
        rec = runs[x]
        if not same(metrics(z, y, k), rec["test"]):
            faults.append("run %s: score differs from its logits" % x)
        if rec["replaced"] != (not rec["finite"] or rec.get("replace_reason") is not None) or rec["replaced"] and not np.array_equal(z, stand_in):
            faults.append("run %s: replacement of the score does not follow from its record" % x)
    if avg != plan.averaged_runs():
        faults.append("averaged weights of other runs")
    for x, z in zip(avg, arrays["average_logits"]):
        if not same(metrics(z, y, k), runs[x]["test_average"]):
            faults.append("run %s: score of the averaged weights differs from its logits" % x)
        if (runs[x]["replaced"] or runs[x].get("average_replace_reason") is not None) and not np.array_equal(z, stand_in):
            faults.append("run %s: replacement of the averaged score does not follow from its record" % x)
    return faults
