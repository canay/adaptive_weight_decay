#!/bin/bash
#SBATCH -p debug
#SBATCH -C CPU_PARTITION
#SBATCH -A ACCOUNT
#SBATCH -J f06-devprep6
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 4
#SBATCH --time=00:30:00
#SBATCH --no-requeue
#SBATCH -o /path/to/work/logs/%x-%j.out
#SBATCH -e /path/to/work/logs/%x-%j.err
# F06-MC-010: prepare the nine development sets once on the cluster, in the pinned CPU container, with the OpenML path of
# src/data.py (role development, --home in a writable folder of this job), and compare rows, splits, noise masks and inner splits with
# data/dev3 (prepared on the laptop). The job measures the sha256 of its container and refuses a value other than the pinned line, as
# jobs/tests6.slurm does. It downloads the nine development sets from OpenML; no new data set is touched (role development only).
# It ends with exit code 1 if data.py or the comparison does not end with exit code 0, or if a file of the version changed.
#   sbatch --time=00:30:00 --no-requeue -A ACCOUNT code/<version>/jobs/devprep6.slurm <version folder under code/>
set -euo pipefail
umask 077
W=/path/to/work
N="${1:?version}"; C="$W/code/$N"; O="$W/out/devprep_${N}_${SLURM_JOB_ID}"
echo "JOB ${SLURM_JOB_ID} NODE ${SLURM_NODELIST} START $(date -Is)"
cd "$W"; mkdir -p "$O/home"
( cd "$C" && sha256sum -c --quiet "../$N.sha256" ) || { echo "the version differs from its list before the job"; exit 1; }
IMG="$W/env/f06_cpu.sif"
PIN=$(awk '$2 == "f06_cpu.sif" {print $1}' "$C/configs/container.sha256")
DIG=$(sha256sum "$IMG" | cut -d' ' -f1)
[ "${#PIN}" -eq 64 ] && [ "$DIG" = "$PIN" ] || { echo "REFUSED: container $DIG, pinned $PIN"; exit 4; }
echo "container $IMG sha256 $DIG equals the pinned line"
in_box() { apptainer exec --cleanenv --no-home --bind "$W" --env F06_IMAGE="$DIG",OMP_NUM_THREADS=1,MKL_NUM_THREADS=1,PYTHONDONTWRITEBYTECODE=1,PYTHONUTF8=1 "$IMG" python -B "$@"; }
rc=0
in_box "$C/src/data.py" --config "$C/configs/datasets.json" --out "$O/dev_cluster" --role development --home "$O/home" > "$O/data_py.log" 2>&1 || rc=$?
echo "rc=$rc" >> "$O/data_py.log"
cat "$O/data_py.log"
crc=0
if [ "$rc" -eq 0 ]; then
  in_box "$C/tools/compare_prep.py" "$O/dev_cluster" "$W/data/dev3" "$O/compare_dev3.json" > "$O/compare.log" 2>&1 || crc=$?
  echo "rc=$crc" >> "$O/compare.log"
  cat "$O/compare.log"
fi
bad=0
[ "$rc" -eq 0 ] && [ "$crc" -eq 0 ] || bad=1
( cd "$C" && sha256sum -c --quiet "../$N.sha256" ) && echo "files of the version unchanged" || { echo "FILES OF THE VERSION CHANGED"; bad=1; }
find "$O/home" -type f | sed "s|$O/home/||" | sort > "$O/home_files.txt"
echo "downloaded files in the scikit-learn folder: $(wc -l < "$O/home_files.txt")"
if [ "$bad" -eq 0 ]; then echo "ALL DONE $(date -Is) result=PASSED"; else echo "ALL DONE $(date -Is) result=FAILED"; fi
exit "$bad"
