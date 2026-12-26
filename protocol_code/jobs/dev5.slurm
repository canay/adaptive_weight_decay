#!/bin/bash
#SBATCH -p debug
#SBATCH -C CPU_PARTITION
#SBATCH -A ACCOUNT
#SBATCH -J f06-dev5
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 56
#SBATCH --time=01:00:00
#SBATCH --no-requeue
#SBATCH -o /path/to/work/logs/%x-%j.out
#SBATCH -e /path/to/work/logs/%x-%j.err
# F06-MC-010: a development run on the nine old data sets, every condition and setting (81 units), then the analysis (the fifth run was
# made with version 5, the sixth with version 6).
# It uses the container check, --image-digest and --exclusions exactly as the main run (jobs/main5.slurm); only the role, the data and the
# lock record differ. The job measures the sha256 of the container it starts, refuses to start if it differs from the line of f06_cpu.sif in
# configs/container.sha256, and passes the measured value with --env F06_IMAGE. The fourth run (81 units) took 9.4 minutes on one CPU node.
#   sbatch --time=01:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/dev5.slurm <version folder under code/> <prepared data under data/> <run folder under out/>
#          <exclusions file under data/> [extra arguments of run.py]
# The exclusions file is the dated record of the classified exclusions of the prepared data (version 6: classified_at, manifest_sha256 of the
# prepared folder, exclusions {} if there is none). The same command continues an interrupted run.
set -euo pipefail
umask 077
W=/path/to/work
N="${1:?version}"; D="${2:?data}"; R="${3:?run}"; X="${4:?exclusions}"; shift 4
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
bash "$C/jobs/progress.sh" "$RUN" 81 & P=$!
trap 'kill $P 2>/dev/null || true' EXIT
in_box() { apptainer exec --cleanenv --no-home --bind "$W" --env F06_IMAGE="$DIG",OMP_NUM_THREADS=1,MKL_NUM_THREADS=1,PYTHONDONTWRITEBYTECODE=1,PYTHONUTF8=1 "$IMG" python -B "$@"; }
set +e
in_box "$C/src/run.py" --run "$RUN" --data "$W/data/$D" --config "$C/configs/datasets.json" --ramps "$C/configs/ramps.json" --role development \
  --image-digest "$C/configs/container.sha256" --exclusions "$W/data/$X" --workers 54 --beat 60 --unit-timeout 3000 --watchdog 3300 "$@"
rc=$?
echo "RUN END $(date -Is) rc=$rc"
if [ "$rc" -eq 0 ]; then
  in_box "$C/src/analyze.py" --run "$RUN" --data "$W/data/$D" --config "$C/configs/datasets.json" --ramps "$C/configs/ramps.json" --role development \
    --image-digest "$C/configs/container.sha256" --out "$W/out/${R}_analysis"
  rc=$?
  echo "ANALYSIS END $(date -Is) rc=$rc"
fi
exit $rc
