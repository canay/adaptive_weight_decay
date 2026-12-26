#!/bin/bash
#SBATCH -p debug
#SBATCH -C CPU_PARTITION
#SBATCH -A ACCOUNT
#SBATCH -J f06-tests6
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 56
#SBATCH --time=02:00:00
#SBATCH --no-requeue
#SBATCH -o /path/to/work/logs/%x-%j.out
#SBATCH -e /path/to/work/logs/%x-%j.err
# F06-MC-010: all tests of one code version that run on the cluster (Parts A and B); written in version 5, part of the version from version 6 on.
# The job measures the sha256 of the container it starts, refuses to start if it differs from the line of f06_cpu.sif in
# configs/container.sha256, and passes the measured value into the container with --env F06_IMAGE (apptainer exec --cleanenv drops exported
# variables). It ends with exit code 1 if a test log is missing, has a FAIL line or a last line other than "rc=0" (version 7: the line that the
# job itself appends with the exit code of the test), or if a file of the version changed
# during the tests. It also runs tests/canary_fail.py, a test that is made to fail: the summary must mark it as failed with a non-zero exit
# code, otherwise the job fails, because its failure path would not work. The canary is left out of the result; the exit code of the job
# follows the real tests. The lock test (code/<version>/jobs/lock6.slurm) and the tests of Part C (code/<version>/jobs/partc6.slurm) run
# on the cluster as separate jobs. From version 6 on every job file is part of the version and is checked with its list.
#   sbatch --time=02:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/tests6.slurm <version folder under code/>
set -euo pipefail
umask 077
W=/path/to/work
N="${1:?version}"; C="$W/code/$N"; O="$W/out/tests_${N}_${SLURM_JOB_ID}"
echo "JOB ${SLURM_JOB_ID} NODE ${SLURM_NODELIST} START $(date -Is)"
cd "$W"; mkdir -p "$O/cell" "$O/run" "$O/analyze" "$O/design"
( cd "$C" && sha256sum -c --quiet "../$N.sha256" ) || { echo "the version differs from its list before the tests"; exit 1; }
echo "code unchanged"
IMG="$W/env/f06_cpu.sif"
PIN=$(awk '$2 == "f06_cpu.sif" {print $1}' "$C/configs/container.sha256")
[ "${#PIN}" -eq 64 ] || { echo "REFUSED: no pinned sha256 of f06_cpu.sif in $C/configs/container.sha256"; exit 4; }
DIG=$(sha256sum "$IMG" | cut -d' ' -f1)
[ "$DIG" = "$PIN" ] || { echo "REFUSED: $IMG has sha256 $DIG, pinned $PIN"; exit 4; }
echo "container $IMG sha256 $DIG equals the pinned line"
in_box() { apptainer exec --cleanenv --no-home --bind "$W" --env F06_IMAGE="$DIG",OMP_NUM_THREADS=1,MKL_NUM_THREADS=1,PYTHONDONTWRITEBYTECODE=1,PYTHONUTF8=1,TEST_WORKERS=44 "$IMG" python -B "$@"; }
go() { log="$1"; shift; local rc=0; in_box "$@" > "$O/$log" 2>&1 || rc=$?; echo "rc=$rc" >> "$O/$log"; echo "$(date '+%H:%M:%S') $log $(grep -c '^PASS' "$O/$log" || true) passed, $(grep -c '^FAIL' "$O/$log" || true) failed, $(tail -n 1 "$O/$log")" >> "$O/SUMMARY.txt"; }
( go test_cifar.log "$C/cifar/test_cifar.py" "$O/cifar" ) &
( go test_core.log "$C/tests/test_core.py" "$W/code/tests_root" ) &
( go test_design.log "$C/tests/test_design.py" "$O/design" ) &
( go test_judge.log "$C/tests/test_judge.py" ) &
( go test_cell.log "$C/tests/test_cell.py" "$O/cell"; go test_run.log "$C/tests/test_run.py" "$O/cell" "$O/run" ) &
( go test_analyze.log "$C/tests/test_analyze.py" "$O/analyze" ) &
( go test_canary.log "$C/tests/canary_fail.py" ) &
wait
faults() {                                          # why a log does not count as passed; nothing if it passed
  local f="$O/$1.log"
  if [ ! -f "$f" ]; then echo "MISSING: $1.log"; return 0; fi
  [ "$(tail -n 1 "$f")" = "rc=0" ] || echo "NOT PASSED (exit code): $1.log"
  if grep -q '^FAIL' "$f"; then echo "FAIL LINES: $1.log"; fi
  return 0
}
bad=0
for t in test_cifar test_core test_design test_judge test_cell test_run test_analyze; do
  r=$(faults "$t")
  if [ -n "$r" ]; then echo "$r" >> "$O/SUMMARY.txt"; bad=1; fi
done
c=$(faults test_canary)
if printf '%s\n' "$c" | grep -q '^NOT PASSED' && printf '%s\n' "$c" | grep -q '^FAIL LINES' && grep -Eq ' test_canary\.log [0-9]+ passed, [1-9][0-9]* failed, rc=[1-9][0-9]*$' "$O/SUMMARY.txt"; then
  echo "CANARY: the test that is made to fail is marked as failed with a non-zero exit code; it is left out of the result" >> "$O/SUMMARY.txt"
else
  echo "CANARY NOT MARKED AS FAILED: the failure path of this job does not work" >> "$O/SUMMARY.txt"; bad=1
fi
if ( cd "$C" && sha256sum -c --quiet "../$N.sha256" ); then echo "files unchanged during the tests" >> "$O/SUMMARY.txt"; else echo "FILES CHANGED DURING THE TESTS" >> "$O/SUMMARY.txt"; bad=1; fi
if [ "$bad" -eq 0 ]; then echo "ALL DONE $(date '+%H:%M:%S') result=PASSED" >> "$O/SUMMARY.txt"; else echo "ALL DONE $(date '+%H:%M:%S') result=FAILED" >> "$O/SUMMARY.txt"; fi
cat "$O/SUMMARY.txt"
exit "$bad"
