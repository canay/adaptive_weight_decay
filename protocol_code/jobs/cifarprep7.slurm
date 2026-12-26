#!/bin/bash
#SBATCH -p debug
#SBATCH -C CPU_PARTITION
#SBATCH -A ACCOUNT
#SBATCH -J f06-cifarprep7
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 4
#SBATCH --time=01:00:00
#SBATCH --no-requeue
#SBATCH -o /path/to/work/logs/%x-%j.out
#SBATCH -e /path/to/work/logs/%x-%j.err
# F06-MC-010 Part B, version 7: prepare CIFAR-10 with the CIFAR-10N labels on the cluster, in the pinned CPU container, with
# cifar/cifar_data.py --freeze --lock-sha256. It is submitted only after the lock, after the fingerprints are published and after the two files
# were downloaded from the official sources by the recorded procedure of protocol Section 15 (source, time with its zone and sha256 of both
# files). The job measures the sha256 of its container and refuses a value other than the pinned line of f06_cpu.sif, checks that LOCK.json
# has the published digest, records the sha256 of both input files and the versions in the container beside the prepared folder
# (<out>.environment.json, never inside it), and keeps the log of cifar_data.py. Exit code 1 if cifar_data.py does not end with exit code 0
# or a file of the version changed; 4 if the container or the lock record is refused.
# Version 9 (Part B half): before any CIFAR input is read or hashed, the job runs the complete validation of the lock record in its
# container (cifar_data.lock_faults: verify.frozen with the published digest, the change ID, the locked protocol, every listed file unchanged and
# every program listed, the same reader as every program of the version) and refuses (exit code 4) a record that fails it; only then are the
# sha256 of the two input files measured. Version 9: the log starts with the job ID, the arguments, the
# partition, the constraint, the time limit, the script and the whole line of scontrol show job.
# Version 9.1 (the two routes extended to the preparation): main route the debug partition with -C CPU_PARTITION
# and 4 cores (the #SBATCH lines above); fallback route, if the computing center does not allow the debug partition or does not come, the normal CPU_PARTITION
# partition, which requires 56 or 112 cores per job: -p CPU_PARTITION -c 56 on the command line. The job file does not change and what it computes
# does not change (one process; OMP_NUM_THREADS=1 and MKL_NUM_THREADS=1 in the container).
#   main route:     sbatch -p debug -C CPU_PARTITION --time=01:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/cifarprep7.slurm <version folder under code/> <cifar-10-python.tar.gz> <CIFAR-10_human.pt> <new folder under data/> <LOCK.json> <published sha256 of LOCK.json>
#   fallback route: sbatch -p CPU_PARTITION -c 56 --time=01:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/cifarprep7.slurm <the same six arguments>
set -euo pipefail
umask 077
W=/path/to/work
N="${1:?version}"; IMAGES="${2:?images}"; LABELS="${3:?labels}"; OUTNAME="${4:?new folder under data/}"; L="${5:?lock record}"; H="${6:?published digest}"
C="$W/code/$N"; OUT="$W/data/$OUTNAME"
: "${SLURM_JOB_ID:?this file runs only as a Slurm job}"
# version 9: what the kept log names about the job; the job refuses to start if Slurm cannot describe it
JOBINFO=$(scontrol -d -o show job "$SLURM_JOB_ID" 2>&1) || { echo "REFUSED: scontrol show job $SLURM_JOB_ID failed: $JOBINFO"; exit 4; }
field() { local v; v=$(grep -o " $1=[^ ]*" <<< " $JOBINFO" | head -n 1 | cut -d= -f2-) || true; printf '%s' "${v:-(none)}"; }
echo "JOB ${SLURM_JOB_ID} NODE ${SLURM_JOB_NODELIST:-${SLURM_NODELIST:-(none)}} START $(date -Is)"
echo "ARGUMENTS$(printf ' %q' "$@")"
echo "PARTITION $(field Partition) CONSTRAINT $(field Features) TIMELIMIT $(field TimeLimit) SCRIPT $(field Command) ACCOUNT $(field Account)"
echo "SCONTROL $JOBINFO"
[ "$(field Partition)" != "(none)" ] || { echo "REFUSED: scontrol names no partition for job $SLURM_JOB_ID"; exit 4; }
cd "$W"
if [ -e "$OUT" ] || [ -e "$OUT.environment.json" ]; then echo "REFUSED: $OUT exists already"; exit 4; fi
( cd "$C" && sha256sum -c --quiet "../$N.sha256" ) || { echo "the version differs from its list before the job"; exit 1; }
IMG="$W/env/f06_cpu.sif"
PIN=$(awk '$2 == "f06_cpu.sif" {print $1}' "$C/configs/container.sha256")
DIG=$(sha256sum "$IMG" | cut -d' ' -f1)
[ "${#PIN}" -eq 64 ] && [ "$DIG" = "$PIN" ] || { echo "REFUSED: container $DIG, pinned $PIN"; exit 4; }
echo "container $IMG sha256 $DIG equals the pinned line"
[ "$(sha256sum "$L" | cut -d' ' -f1)" = "$H" ] || { echo "REFUSED: $L does not have the published digest $H"; exit 4; }
# version 8: SLURM_JOB_ID is passed into the container (--cleanenv drops it), as in cifar5.slurm and gpucheck7.slurm
in_box() { apptainer exec --cleanenv --no-home --bind "$W" --env F06_IMAGE="$DIG",SLURM_JOB_ID="$SLURM_JOB_ID",OMP_NUM_THREADS=1,MKL_NUM_THREADS=1,PYTHONDONTWRITEBYTECODE=1,PYTHONUTF8=1 "$IMG" python -B "$@"; }
# version 9: the complete validation of the lock record, in Python, before the CIFAR inputs are hashed or read
lk=0
in_box - "$C/cifar" "$L" "$H" <<'PY' || lk=$?
import sys
sys.path.insert(0, sys.argv[1])
import cifar_data as CD
faults = CD.lock_faults(sys.argv[2], sys.argv[3])
print("lock record %s: %s" % (sys.argv[2], "accepted (published digest, change ID, locked protocol, every listed file unchanged, every program listed)" if not faults else "REFUSED"), flush=True)
for f in faults:
    print("  " + f, flush=True)
sys.exit(4 if faults else 0)
PY
[ "$lk" -eq 0 ] || { echo "REFUSED: the lock record failed its complete validation (rc=$lk); no CIFAR input was read or hashed"; exit 4; }
in_box - "$DIG" "${SLURM_JOB_ID}" "${SLURM_NODELIST}" "$(sha256sum "$IMAGES" | cut -d' ' -f1)" "$(sha256sum "$LABELS" | cut -d' ' -f1)" > "$OUT.environment.json" <<'PY'
import datetime, json, platform, sys
import numpy, torch
print(json.dumps(dict(container_sha256=sys.argv[1], job=sys.argv[2], node=sys.argv[3], time=datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                      images_sha256=sys.argv[4], labels_sha256=sys.argv[5], python=platform.python_version(), numpy=numpy.__version__, torch=torch.__version__,
                      machine=platform.machine(), system=platform.system()), indent=1))
PY
cat "$OUT.environment.json"
rc=0
in_box "$C/cifar/cifar_data.py" --images "$IMAGES" --labels "$LABELS" --out "$OUT" --freeze "$L" --lock-sha256 "$H" > "$OUT.cifar_data.log" 2>&1 || rc=$?
echo "rc=$rc" >> "$OUT.cifar_data.log"
cat "$OUT.cifar_data.log"
bad=0
[ "$rc" -eq 0 ] || bad=1
( cd "$C" && sha256sum -c --quiet "../$N.sha256" ) && echo "files of the version unchanged" || { echo "FILES OF THE VERSION CHANGED"; bad=1; }
if [ "$bad" -eq 0 ]; then echo "ALL DONE $(date -Is) result=PASSED"; else echo "ALL DONE $(date -Is) result=FAILED"; fi
exit "$bad"
