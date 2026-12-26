#!/bin/bash
#SBATCH -p debug
#SBATCH -C CPU_PARTITION
#SBATCH -A ACCOUNT
#SBATCH -J f06-prepnew7
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 4
#SBATCH --time=02:00:00
#SBATCH --no-requeue
#SBATCH -o /path/to/work/logs/%x-%j.out
#SBATCH -e /path/to/work/logs/%x-%j.err
# F06-MC-010 Part A, version 7: prepare the 28 new data sets on the cluster, in the pinned CPU container, with src/data.py --role new.
# It is submitted only after the lock and after the fingerprints are published (protocol Sections 3.3 and 17). The job measures the sha256
# of its container and refuses a value other than the pinned line of f06_cpu.sif, checks that LOCK.json has the published digest, and runs
# data.py with --freeze, --lock-sha256 and --home in a writable folder of this job (the container has no writable home). data.py downloads
# the files named in the OpenML descriptions, compares each with the frozen list and writes the prepared folder with its manifest. Beside the
# prepared folder (never inside it) the job writes <out>.environment.json: the measured container digest, the job, node and time, and the
# versions of Python, NumPy, pandas, SciPy, scikit-learn and PyTorch in the container, because the parser of the files decides the order of
# categories and classes. The log of data.py and the list of downloaded files are kept beside it as well. Exit code 1 if data.py does not
# end with exit code 0 or a file of the version changed; 4 if the container or the lock record is refused.
# Version 9: the log starts with the job ID, the arguments, the
# partition, the constraint, the time limit, the script and the whole line of scontrol show job; what the job runs is unchanged.
# Version 9.1 (the two routes extended to the preparation): main route the debug partition with -C CPU_PARTITION
# and 4 cores (the #SBATCH lines above); fallback route, if the computing center does not allow the debug partition or does not come, the normal CPU_PARTITION
# partition, which requires 56 or 112 cores per job: -p CPU_PARTITION -c 56 on the command line. The job file does not change and what it computes
# does not change (one process; OMP_NUM_THREADS=1 and MKL_NUM_THREADS=1 in the container).
#   main route:     sbatch --time=02:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/prepnew7.slurm <version folder under code/> <new folder under data/> <LOCK.json> <published sha256 of LOCK.json>
#   fallback route: sbatch -p CPU_PARTITION -c 56 --time=02:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/prepnew7.slurm <the same four arguments>
set -euo pipefail
umask 077
W=/path/to/work
N="${1:?version}"; OUTNAME="${2:?new folder under data/}"; L="${3:?lock record}"; H="${4:?published digest}"
: "${SLURM_JOB_ID:?this file runs only as a Slurm job}"
C="$W/code/$N"; OUT="$W/data/$OUTNAME"; HOMEDIR="$W/out/prepnew_${N}_${SLURM_JOB_ID}_home"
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
mkdir -p "$HOMEDIR"
in_box() { apptainer exec --cleanenv --no-home --bind "$W" --env F06_IMAGE="$DIG",OMP_NUM_THREADS=1,MKL_NUM_THREADS=1,PYTHONDONTWRITEBYTECODE=1,PYTHONUTF8=1 "$IMG" python -B "$@"; }
in_box - "$DIG" "${SLURM_JOB_ID}" "${SLURM_NODELIST}" > "$OUT.environment.json" <<'PY'
import datetime, json, platform, sys
import numpy, pandas, scipy, sklearn, torch
print(json.dumps(dict(container_sha256=sys.argv[1], job=sys.argv[2], node=sys.argv[3], time=datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                      python=platform.python_version(), numpy=numpy.__version__, pandas=pandas.__version__, scipy=scipy.__version__, sklearn=sklearn.__version__, torch=torch.__version__,
                      machine=platform.machine(), system=platform.system()), indent=1))
PY
cat "$OUT.environment.json"
rc=0
in_box "$C/src/data.py" --config "$C/configs/datasets.json" --out "$OUT" --role new --freeze "$L" --lock-sha256 "$H" --home "$HOMEDIR" > "$OUT.data_py.log" 2>&1 || rc=$?
echo "rc=$rc" >> "$OUT.data_py.log"
cat "$OUT.data_py.log"
find "$HOMEDIR" -type f | sed "s|$HOMEDIR/||" | sort > "$OUT.downloaded_files.txt"
echo "downloaded files: $(wc -l < "$OUT.downloaded_files.txt")"
bad=0
[ "$rc" -eq 0 ] || bad=1
( cd "$C" && sha256sum -c --quiet "../$N.sha256" ) && echo "files of the version unchanged" || { echo "FILES OF THE VERSION CHANGED"; bad=1; }
if [ "$bad" -eq 0 ]; then echo "ALL DONE $(date -Is) result=PASSED"; else echo "ALL DONE $(date -Is) result=FAILED"; fi
exit "$bad"
