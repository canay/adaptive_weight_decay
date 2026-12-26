#!/bin/bash
#SBATCH -p debug
#SBATCH -C CPU_PARTITION
#SBATCH -A ACCOUNT
#SBATCH -J f06-partc6
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 56
#SBATCH --time=02:00:00
#SBATCH --no-requeue
#SBATCH -o /path/to/work/logs/%x-%j.out
#SBATCH -e /path/to/work/logs/%x-%j.err
# F06-MC-010: the Part C suites of one code version on the cluster (repeats/test_compare.py, repeats/test_run_repeats.py, repeats/test_repeats.py),
# with the archived inputs in partc/ (partc/P is the project folder of the tests, read only; list partc/FILES.sha256).
# First six test units are made with repeats/repeat.py: factorial__digits__half__n20 complete, five more with --limit 2.
# The container check is the one of jobs/tests6.slurm. SCIKIT_LEARN_DATA points at the copied OpenML cache (Electricity stream).
# The job ends with exit code 1 if a unit or a test does not end with rc=0 (version 7: the last line of its log, which the job appends), a
# test log has a FAIL line, or a file of the version or of the
# archive changed during the job.
# Version 8: the job also runs check 3 of protocol Section 14 (row 3) with the version under test: tests/check_archive.py on
# the archived MC007 inputs and records of partc/P (experiments/2026-09-04_equal_update_budget_factorial/verified_main, listed in
# partc/FILES.sha256), seeds 10 and 11 (252 runs), writing check_archive.json and check_archive.log. The summary accepts it only if the
# script ended with rc=0 (features, labels and mini-batches identical), it made 252 runs with seeds 10 and 11, the mean accuracy differs by
# at most .1 points and the interaction by at most .5 points; otherwise the job fails.
#   sbatch --time=02:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/partc6.slurm <version folder under code/>
set -euo pipefail
umask 077
W=/path/to/work
N="${1:?version}"; C="$W/code/$N"; P="$W/partc/P"; O="$W/out/partc_${N}_${SLURM_JOB_ID}"; U="$O/units"
echo "JOB ${SLURM_JOB_ID} NODE ${SLURM_NODELIST} START $(date -Is)"
cd "$W"; mkdir -p "$O"
( cd "$C" && sha256sum -c --quiet "../$N.sha256" ) || { echo "the version differs from its list before the tests"; exit 1; }
( cd "$W/partc" && sha256sum -c --quiet FILES.sha256 ) || { echo "the archive differs from its list before the tests"; exit 1; }
echo "code and archive unchanged"
IMG="$W/env/f06_cpu.sif"
PIN=$(awk '$2 == "f06_cpu.sif" {print $1}' "$C/configs/container.sha256")
[ "${#PIN}" -eq 64 ] || { echo "REFUSED: no pinned sha256 of f06_cpu.sif in $C/configs/container.sha256"; exit 4; }
DIG=$(sha256sum "$IMG" | cut -d' ' -f1)
[ "$DIG" = "$PIN" ] || { echo "REFUSED: $IMG has sha256 $DIG, pinned $PIN"; exit 4; }
echo "container $IMG sha256 $DIG equals the pinned line"
in_box() { apptainer exec --cleanenv --no-home --bind "$W" --env F06_IMAGE="$DIG",OMP_NUM_THREADS=1,MKL_NUM_THREADS=1,PYTHONDONTWRITEBYTECODE=1,PYTHONUTF8=1,SCIKIT_LEARN_DATA="$W/partc/sklearn_data" "$IMG" python -B "$@"; }
go() { log="$1"; shift; local rc=0; in_box "$@" > "$O/$log" 2>&1 || rc=$?; echo "rc=$rc" >> "$O/$log"; echo "$(date '+%H:%M:%S') $log $(grep -c '^PASS' "$O/$log" || true) passed, $(grep -c '^FAIL' "$O/$log" || true) failed, $(tail -n 1 "$O/$log")" >> "$O/SUMMARY.txt"; }
mkunit() { u="$1"; shift; local rc=0; in_box "$C/repeats/repeat.py" --project "$P" --unit "$u" --out "$U/$u" --progress "$O/progress_$u.txt" "$@" > "$O/unit_$u.log" 2>&1 || rc=$?; echo "rc=$rc" >> "$O/unit_$u.log"; echo "$(date '+%H:%M:%S') unit $u $* rc=$rc: $(tail -n 2 "$O/unit_$u.log" | head -n 1 | cut -c1-160)" >> "$O/SUMMARY.txt"; }
UNITS="factorial__digits__half__n20 search__digits__n20 table__digits_full adult__old adult__safe stream__old"
mkdir -p "$U"
( mkunit factorial__digits__half__n20 ) &
( mkunit search__digits__n20 --limit 2 ) &
( mkunit table__digits_full --limit 2 ) &
( mkunit adult__old --limit 2 ) &
( mkunit adult__safe --limit 2 ) &
( mkunit stream__old --limit 2 ) &
( go test_compare.log "$C/repeats/test_compare.py" "$P" "$O/compare_work" ) &
( go test_run_repeats.log "$C/repeats/test_run_repeats.py" "$P" "$O/run_repeats_work" ) &
( go check_archive.log "$C/tests/check_archive.py" "$P" "$O/check_archive.json" 10,11 ) &         # version 8: check 3, 252 runs
wait
bad=0
units_ok=1
for u in $UNITS; do [ "$(tail -n 1 "$O/unit_$u.log")" = "rc=0" ] || { units_ok=0; echo "UNIT NOT MADE: $u" >> "$O/SUMMARY.txt"; }; done
if [ "$units_ok" -eq 1 ]; then go test_repeats.log "$C/repeats/test_repeats.py" "$P" "$U" "$O/repeats_work"; else bad=1; echo "test_repeats not run: a unit is missing" >> "$O/SUMMARY.txt"; fi
for t in test_compare test_run_repeats test_repeats; do
  f="$O/$t.log"
  if [ ! -f "$f" ]; then echo "MISSING: $t.log" >> "$O/SUMMARY.txt"; bad=1; continue; fi
  [ "$(tail -n 1 "$f")" = "rc=0" ] || { echo "NOT PASSED (exit code): $t.log" >> "$O/SUMMARY.txt"; bad=1; }
  if grep -q '^FAIL' "$f"; then echo "FAIL LINES: $t.log" >> "$O/SUMMARY.txt"; bad=1; fi
done
# version 8: the acceptance of protocol Section 14, row 3, read from the JSON of check_archive.py
if [ -f "$O/check_archive.json" ] && [ -f "$O/check_archive.log" ] && [ "$(tail -n 1 "$O/check_archive.log")" = "rc=0" ]; then
  arc=0
  in_box -c 'import json, sys
r = json.load(open(sys.argv[1], encoding="utf-8"))
mean_gap, gap = abs(r["mean_gap_points"]), abs(r["interaction_new"] - r["interaction_archive"])
ok = r["runs"] == 252 and r["seeds"] == [10, 11] and r["features_labels_minibatches_identical"] is True and mean_gap <= .1 and gap <= .5
print("check 3 (Section 14, row 3): %d runs, seeds %s; mean accuracy difference %.4f points (accepted up to .1); interaction %.4f against %.4f in the archive, difference %.4f points (accepted up to .5): %s"
      % (r["runs"], r["seeds"], r["mean_gap_points"], r["interaction_new"], r["interaction_archive"], gap, "ACCEPTED" if ok else "NOT ACCEPTED"))
sys.exit(0 if ok else 1)' "$O/check_archive.json" >> "$O/SUMMARY.txt" 2>&1 || arc=$?
  [ "$arc" -eq 0 ] || { echo "CHECK 3 NOT ACCEPTED (exit code $arc)" >> "$O/SUMMARY.txt"; bad=1; }
else
  echo "CHECK 3 NOT PASSED: check_archive.json or check_archive.log missing, or the script did not end with rc=0" >> "$O/SUMMARY.txt"; bad=1
fi
if ( cd "$C" && sha256sum -c --quiet "../$N.sha256" ); then echo "files of the version unchanged during the job" >> "$O/SUMMARY.txt"; else echo "FILES OF THE VERSION CHANGED" >> "$O/SUMMARY.txt"; bad=1; fi
if ( cd "$W/partc" && sha256sum -c --quiet FILES.sha256 ); then echo "archive unchanged during the job" >> "$O/SUMMARY.txt"; else echo "ARCHIVE CHANGED" >> "$O/SUMMARY.txt"; bad=1; fi
if [ "$bad" -eq 0 ]; then echo "ALL DONE $(date '+%H:%M:%S') result=PASSED" >> "$O/SUMMARY.txt"; else echo "ALL DONE $(date '+%H:%M:%S') result=FAILED" >> "$O/SUMMARY.txt"; fi
cat "$O/SUMMARY.txt"
exit "$bad"
