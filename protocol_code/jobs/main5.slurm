#!/bin/bash
#SBATCH -p debug
#SBATCH -C CPU_PARTITION
#SBATCH -A ACCOUNT
#SBATCH -J f06-main5
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 56
#SBATCH --time=03:30:00
#SBATCH --no-requeue
#SBATCH -o /path/to/work/logs/%x-%j.out
#SBATCH -e /path/to/work/logs/%x-%j.err
# F06-MC-010 Part A: the main run on the new data sets (role new; 28 sets x 3 splits x 9 units = 756 units), then the analysis.
# Version 6 (written in version 5; part of the locked version from version 6 on). It is submitted only after the lock. The job measures the sha256 of the container it starts,
# refuses to start if it differs from the line of f06_cpu.sif in configs/container.sha256, and passes the measured value with --env F06_IMAGE
# (apptainer exec --cleanenv drops exported variables). run.py and analyze.py then check the lock record with its published digest, the
# pinned container (--image-digest, listed in the lock record) and the named exclusions (--exclusions).
#   sbatch --time=03:30:00 --no-requeue -A ACCOUNT code/<version>/jobs/main5.slurm <version folder under code/> <prepared data under data/> <run folder under out/>
#          <exclusions file under data/> <LOCK.json> <published sha256 of LOCK.json> [extra arguments of run.py]
# The exclusions file is the dated record of the exclusions, classified before the first training (version 6: classified_at, manifest_sha256
# of the prepared folder, and for every excluded set its reasons, its class and the action; only exclusions caused by the data are accepted).
# The same command continues an interrupted run. Part A needs about 2.2 hours on this node, counted by training steps (version 8,
# protocol Section 12: a development run of 81 units took 9.4 minutes with 54 workers, and the main run has about 13.9
# times its training steps); counted by units (756 against 81) it would be about 1.5 hours. The job limit is 3.5 hours.
# Version 9: before anything else the job prints its own command line, the partition, the constraint and the
# job ID, from the Slurm variables and from `scontrol show job -o`; what it runs does not change.
set -euo pipefail
umask 077
SC=$(scontrol show job -o "${SLURM_JOB_ID:-}" 2>/dev/null || true)
echo "COMMAND $0 $*"
echo "SLURM JOB ${SLURM_JOB_ID:-none} PARTITION ${SLURM_JOB_PARTITION:-none} CONSTRAINT $(printf '%s\n' "$SC" | sed -n 's/.* Features=\([^ ]*\).*/\1/p') ACCOUNT ${SLURM_JOB_ACCOUNT:-none} NODES ${SLURM_JOB_NODELIST:-none}"
echo "SCONTROL ${SC:-scontrol show job gave no record}"
W=/path/to/work
N="${1:?version}"; D="${2:?data}"; R="${3:?run}"; X="${4:?exclusions}"; L="${5:?lock record}"; H="${6:?published digest}"; shift 6
C="$W/code/$N"; RUN="$W/out/$R"
echo "JOB ${SLURM_JOB_ID} NODE ${SLURM_NODELIST} START $(date -Is)"; lscpu | grep -E 'Model name|^CPU\(s\)|Thread'; free -g | head -2
cd "$W"; mkdir -p "$RUN"
( cd "$C" && sha256sum -c --quiet "../$N.sha256" ) || { echo "the version differs from its list"; exit 1; }
echo "code unchanged"
IMG="$W/env/f06_cpu.sif"
PIN=$(awk '$2 == "f06_cpu.sif" {print $1}' "$C/configs/container.sha256")
[ "${#PIN}" -eq 64 ] || { echo "REFUSED: no pinned sha256 of f06_cpu.sif in $C/configs/container.sha256"; exit 4; }
DIG=$(sha256sum "$IMG" | cut -d' ' -f1)
[ "$DIG" = "$PIN" ] || { echo "REFUSED: $IMG has sha256 $DIG, pinned $PIN"; exit 4; }
echo "container $IMG sha256 $DIG equals the pinned line"
test -f "$W/data/$X" || { echo "REFUSED: no exclusions file $W/data/$X"; exit 4; }
[ "$(sha256sum "$L" | cut -d' ' -f1)" = "$H" ] || { echo "REFUSED: $L does not have the published digest $H"; exit 4; }
bash "$C/jobs/progress.sh" "$RUN" 756 & P=$!
trap 'kill $P 2>/dev/null || true' EXIT
in_box() { apptainer exec --cleanenv --no-home --bind "$W" --env F06_IMAGE="$DIG",OMP_NUM_THREADS=1,MKL_NUM_THREADS=1,PYTHONDONTWRITEBYTECODE=1,PYTHONUTF8=1 "$IMG" python -B "$@"; }
set +e
in_box "$C/src/run.py" --run "$RUN" --data "$W/data/$D" --config "$C/configs/datasets.json" --ramps "$C/configs/ramps.json" --role new \
  --freeze "$L" --lock-sha256 "$H" --image-digest "$C/configs/container.sha256" --exclusions "$W/data/$X" --workers 54 --beat 60 --unit-timeout 7200 --watchdog 12000 "$@"
rc=$?
echo "RUN END $(date -Is) rc=$rc"
if [ "$rc" -eq 0 ]; then
  in_box "$C/src/analyze.py" --run "$RUN" --data "$W/data/$D" --config "$C/configs/datasets.json" --ramps "$C/configs/ramps.json" --role new \
    --freeze "$L" --lock-sha256 "$H" --image-digest "$C/configs/container.sha256" --out "$W/out/${R}_analysis"
  rc=$?
  echo "ANALYSIS END $(date -Is) rc=$rc"
fi
exit $rc
