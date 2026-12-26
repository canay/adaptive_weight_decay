#!/bin/bash
#SBATCH -p debug
#SBATCH -C CPU_PARTITION
#SBATCH -A ACCOUNT
#SBATCH -J f06-partcrun6
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 8
#SBATCH --time=04:00:00
#SBATCH --no-requeue
#SBATCH -o /path/to/work/logs/%x-%j.out
#SBATCH -e /path/to/work/logs/%x-%j.err
# F06-MC-010 Part C: the repeats of the archived experiments (D4, D5, D6; protocol Section 16), one CPU job with three worker processes, in
# the pinned CPU container, with the archived inputs in partc/ (partc/P is the project folder, read only; list partc/FILES.sha256).
# Version 6; part of the locked version. It is submitted only after the lock. The job measures the sha256 of the container it
# starts, refuses to start if it differs from the line of f06_cpu.sif in configs/container.sha256, and passes the measured value with --env
# F06_IMAGE; repeats/run_repeats.py then checks the lock record with its published digest and the pinned container (--image-digest) at the
# first start and at every later start. After the supervisor has finished every unit (exit code 0), the job compares all units with the
# archive (repeats/compare.py --stage all, without --partial); the exit code of the job is that of the comparison: 0 every control met,
# 3 stop rule, 4 a control missing or not met (protocol Section 16). An exit code of the supervisor other than 0 ends the job with that code
# and no comparison of all units is made. The same command continues an interrupted run.
# Version 9: the comparison of all units gets the lock record, its published digest and the file of pinned container digests,
# which compare.py checks against the start record of the run folder; the kept log begins with the command line of the job, its partition,
# its constraint and its job ID (read from the Slurm variables and from scontrol show job -o), without changing what it runs.
# Version 9.2: the report of the comparison of all units goes outside the run folder, into
# <run>.comparisons/comparison_all_<nn> beside it (the supervisor writes its comparisons of D4 there too, d4_comparison_<nn>), so that a run
# folder that holds a STOP stays unchanged byte for byte; if the run folder holds a STOP before the comparison of all units, the job compares
# the sha256 of every file of the run folder before and after it and fails (exit code 1) if anything changed.
# Version 9.5 (Amendment 1): in_box passes PYTHONPATH=$C/vendor; vendor/adamp (adamp 0.3.0) is checked before the supervisor (exit code 4).
#   sbatch --time=04:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/partcrun6.slurm <version folder under code/> <run folder under out/>
#          <LOCK.json> <published sha256 of LOCK.json>
set -euo pipefail
umask 077
W=/path/to/work
N="${1:?version}"; R="${2:?run}"; L="${3:?lock record}"; H="${4:?published digest}"
R="${R%/}"; [ -n "$R" ] || { echo "REFUSED: no run folder"; exit 4; }                  # version 9.2: <run>.comparisons must lie beside <run>, not in it
C="$W/code/$N"; RUN="$W/out/$R"; P="$W/partc/P"; CMP="$RUN.comparisons"
snap() { ( cd "$RUN" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum ) | sha256sum | cut -d' ' -f1; }   # file list and content
echo "JOB ${SLURM_JOB_ID} NODE ${SLURM_NODELIST} START $(date -Is)"
JOBLINE=$(scontrol show job -o "$SLURM_JOB_ID" 2>&1 || true)
field() { printf '%s\n' "$JOBLINE" | tr ' ' '\n' | sed -n "s/^$1=//p" | head -n 1; }
echo "COMMAND LINE: $(field Command) $*"
echo "JOB ID ${SLURM_JOB_ID} PARTITION ${SLURM_JOB_PARTITION:-$(field Partition)} CONSTRAINT $(field Features) ACCOUNT ${SLURM_JOB_ACCOUNT:-$(field Account)} TIME LIMIT $(field TimeLimit)"
echo "SCONTROL: $JOBLINE"
cd "$W"
( cd "$C" && sha256sum -c --quiet "../$N.sha256" ) || { echo "the version differs from its list"; exit 1; }
( cd "$W/partc" && sha256sum -c --quiet FILES.sha256 ) || { echo "the archive differs from its list"; exit 1; }
echo "code and archive unchanged"
IMG="$W/env/f06_cpu.sif"
PIN=$(awk '$2 == "f06_cpu.sif" {print $1}' "$C/configs/container.sha256")
[ "${#PIN}" -eq 64 ] || { echo "REFUSED: no pinned sha256 of f06_cpu.sif in $C/configs/container.sha256"; exit 4; }
DIG=$(sha256sum "$IMG" | cut -d' ' -f1)
[ "$DIG" = "$PIN" ] || { echo "REFUSED: $IMG has sha256 $DIG, pinned $PIN"; exit 4; }
echo "container $IMG sha256 $DIG equals the pinned line"
[ "$(sha256sum "$L" | cut -d' ' -f1)" = "$H" ] || { echo "REFUSED: $L does not have the published digest $H"; exit 4; }
in_box() { apptainer exec --cleanenv --no-home --bind "$W" --env F06_IMAGE="$DIG",OMP_NUM_THREADS=1,MKL_NUM_THREADS=1,PYTHONDONTWRITEBYTECODE=1,PYTHONUTF8=1,SCIKIT_LEARN_DATA="$W/partc/sklearn_data",PYTHONPATH="$C/vendor" "$IMG" python -B "$@"; }
ADAMP="de94765eec7fe5cd18cba792977cd15e871137d9495d6f9a09a1c02e62e9bd40  __init__.py
2f92db86d0d60e3d34457885471b54dff8c927e0f5cb22737ae822f91776806e  adamp.py
4747088d915ba72aa8b99da34b987e7c9caf4c74131451636f972fe32de2997d  sgdp.py"
( cd "$C/vendor/adamp" && printf '%s\n' "$ADAMP" | sha256sum -c --quiet ) || { echo "REFUSED: $C/vendor/adamp does not have the sha256 of adamp 0.3.0 written in this job file"; exit 4; }
in_box -c 'import hashlib, os, sys
import adamp
want, here = dict(reversed(x.split()) for x in sys.argv[2].splitlines()), os.path.realpath(sys.argv[1] + "/vendor/adamp")
for name in ("adamp", "adamp.adamp", "adamp.sgdp"):
    path = os.path.realpath(sys.modules[name].__file__)
    digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
    print("import %s: %s sha256 %s" % (name, path, digest))
    if os.path.dirname(path) != here or want.get(os.path.basename(path)) != digest:
        print("not the copy of adamp 0.3.0 in %s" % here)
        sys.exit(1)' "$C" "$ADAMP" || { echo "REFUSED: in the container, import adamp does not load the three files of $C/vendor/adamp with these sha256"; exit 4; }
echo "adamp 0.3.0 from $C/vendor/adamp: sha256 equal to the constants outside and inside the container"
set +e
in_box "$C/repeats/run_repeats.py" --run "$RUN" --project "$P" --freeze "$L" --lock-sha256 "$H" --image-digest "$C/configs/container.sha256" --workers 3
rc=$?
echo "SUPERVISOR END $(date -Is) rc=$rc"
if [ "$rc" -eq 0 ]; then
  mkdir -p "$CMP"
  n=1; while [ -e "$CMP/comparison_all_$(printf %02d $n)" ]; do n=$((n + 1)); done
  OUT="$CMP/comparison_all_$(printf %02d $n)"
  stopped=0; [ -e "$RUN/STOP" ] && { stopped=1; before=$(snap); }
  in_box "$C/repeats/compare.py" --project "$P" --cells "$RUN/cells" --out "$OUT" --stage all --freeze "$L" --lock-sha256 "$H" --image-digest "$C/configs/container.sha256"
  rc=$?
  echo "COMPARISON OF ALL UNITS END $(date -Is) rc=$rc ($OUT)"
  if [ "$stopped" -eq 1 ]; then
    after=$(snap)
    [ "$before" = "$after" ] && echo "the run folder holds a STOP and is unchanged (sha256 of its files $after)" || { echo "RUN FOLDER WITH STOP CHANGED ($before -> $after)"; rc=1; }
  fi
fi
( cd "$W/partc" && sha256sum -c --quiet FILES.sha256 ) && echo "archive unchanged" || { echo "ARCHIVE CHANGED"; [ "$rc" -ne 0 ] || rc=1; }
exit $rc
