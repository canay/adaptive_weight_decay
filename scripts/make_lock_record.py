"""Write a lock record for your own run of the programs in protocol_code/.

  python scripts/make_lock_record.py [--container <sha256 that identifies your environment>]

The programs open the 28 new data sets, CIFAR-10N, and the complete repeats only with a lock record: a list of the checksums of all programs,
settings, and the protocol. The record of the study names the files that were locked, and the files here differ from them in comments, labels, and
paths (LOCKED_FILES.csv), so it cannot be used with them. This program writes protocol_code/LOCK.json for the files as they are now and prints
its checksum, which you pass to the programs with --lock-sha256. A record made here fixes your copy for your run. It is not the record that was
published before the runs of the study.

--container replaces both digests in protocol_code/configs/container.sha256 before the record is written. Use the sha256 of your container
file, or, without a container, the sha256 of the output of `pip freeze`; the variable F06_IMAGE must hold the same value when the programs run.
An existing record is never replaced. Standard library only.
"""
import argparse
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "protocol_code"
PROTOCOL = "docs/F06_MC010_PROTOCOL.md"


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--container")
    a = a.parse_args()
    record = ROOT / "LOCK.json"
    if record.exists():
        print("%s exists; remove it first if you want a new record for a new run" % record)
        return 4
    if a.container:
        if not re.fullmatch("[0-9a-f]{64}", a.container):
            print("--container needs 64 hexadecimal digits")
            return 4
        (ROOT / "configs/container.sha256").write_bytes(("%s  f06_cpu.sif\n%s  f06_gpu.sif\n" % (a.container, a.container)).encode("ascii"))
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    files = sorted(p for d in ("src", "cifar", "repeats", "configs", "tools", "jobs", "docs", "vendor") for p in (ROOT / d).rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    listed = {p.relative_to(ROOT).as_posix(): sha(p) for p in files}
    body = dict(change_id="F06-MC-010", created_at=datetime.datetime.now().astimezone().isoformat(timespec="seconds"), protocol_sha256=listed[PROTOCOL], files=listed)
    record.write_bytes((json.dumps(body, indent=1, sort_keys=True) + "\n").encode("utf-8"))
    print("%d files listed in %s\nsha256 of the record: %s" % (len(files), record, sha(record)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
