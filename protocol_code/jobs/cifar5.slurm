#!/bin/bash
#SBATCH -p GPU_PARTITION
#SBATCH -A ACCOUNT
#SBATCH -J f06-cifar5
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 10
#SBATCH --gres=gpu:1
#SBATCH --time=04:00:00
#SBATCH --no-requeue
#SBATCH -o /path/to/work/logs/%x-%j.out
#SBATCH -e /path/to/work/logs/%x-%j.err
# F06-MC-010 Part B: CIFAR-10N with ResNet-18, main run (role main), on one V100. Version 6 (written in version 5; part of the locked and
# locked version from version 6 on). It is submitted only after the lock. The job measures the sha256 of the graphics container it starts, refuses to start if it differs from the line of
# f06_gpu.sif in configs/container.sha256, and passes the measured value with --env F06_IMAGE (apptainer exec --cleanenv drops exported
# variables). The programs then check the lock record with its published digest and the pinned container (--image-digest), at the first
# start, at every later start and at scoring.
# Version 8: the job refuses to start (exit code 4) if a GPU of the job is not a V100, in both
# modes, and passes SLURM_JOB_ID into the container (--cleanenv drops it), so that claims, logs and run records name the job.
# Version 9, in both modes and before any training or scoring: the job refuses (exit code 4) an
# empty or missing CUDA_VISIBLE_DEVICES and one that names more than one GPU, prints outside the container the table of all GPUs of the node
# (index, UUID, name, memory in use, total memory, utilisation) and names the assigned one (mapped to its UUID with nvidia-smi -i), passes
# CUDA_VISIBLE_DEVICES and CUDA_DEVICE_ORDER=PCI_BUS_ID into apptainer exec --cleanenv, and refuses (exit code 4) unless torch sees exactly
# one GPU inside the container and its UUID equals the UUID of the assigned GPU outside.
# Version 9.2 replaces the identification of the assigned GPU (the device block below, the same lines as in gpucheck7.slurm):
# it no longer rests on CUDA_VISIBLE_DEVICES. The GRES index of the job (scontrol show job -d, IDX:) must equal the minor number of exactly
# one GPU of the node, a V100; its UUID is passed into the container as CUDA_VISIBLE_DEVICES. A CUDA_VISIBLE_DEVICES that Slurm set must name
# the same GPU (by UUID); an empty one is allowed. This works on a node that confines the job (one GPU in the table) and on one that does
# not (several GPUs). The log prints the GRES index, the minor number, the UUID, the variable that Slurm set and the variable passed.
# Version 9: the log starts with the job ID, the arguments, the partition, the constraint, the
# time limit, the script and the whole line of scontrol show job (with the submit line). The minutes (8th argument, a whole number) must lie at
# least 15 minutes below the time limit of the job, in both modes (exit code 4 otherwise): the worker stops in time with exit code 75, and the
# scoring stops in time as well (version 9: cifar_score.py --minutes; the scoring had no guard before).
# Version 9: the worker runs with --single: one worker per run folder; a second job on the same folder is refused (exit code 4)
# while the first one holds it (a claim not renewed for 20 minutes is taken over). Several workers in one run folder are not used until a
# test on the cluster shows them safe.
# Version 9: an interrupted scoring or analysis is repeated by the same score command. Each program works in a
# numbered attempt folder (out/<run>_scores.attempts/NN, out/<run>_tables.attempts/NN; earlier attempts are kept and named in the log) and
# publishes out/<run>_scores and out/<run>_tables by one rename after checking them; published scores of this run folder are not computed
# again (exit code 0), so a repeated command goes on with the tables.
# Version 9.1: the authorized duration of every job of Part B is four hours with --minutes 225 (the limit of 4 hours minus 15
# minutes), in both routes of protocol Section 12: main route the V100 nodes of the debug partition (-p debug -C GPU_PARTITION), fallback route the
# normal partition GPU_PARTITION with the same four hours and the same 225 minutes. No longer job is part of the plan; the #SBATCH default above is
# four hours and the default minutes are 225. The number of jobs is stated in the protocol (Section 12), not here.
# Submit lines (version 9.1; the partition is given at submission, a -p on the command line overrides the #SBATCH line above):
#   run, main route:     sbatch -p debug -C GPU_PARTITION --gres=gpu:1 -c 10 --time=04:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/cifar5.slurm run <version folder under code/>
#                        <prepared CIFAR data under data/> <run folder under out/> <LOCK.json> <published sha256 of LOCK.json> <conditions, e.g. clean,random1> 225
#   run, fallback route: sbatch -p GPU_PARTITION --gres=gpu:1 -c 10 --time=04:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/cifar5.slurm run <the same six arguments> 225
#                        the same command continues an interrupted run; one job per run folder at a time (--single)
#   score, main route:   sbatch -p debug -C GPU_PARTITION --gres=gpu:1 -c 10 --time=04:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/cifar5.slurm score <the same six arguments> 225
#   score, fallback:     sbatch -p GPU_PARTITION --gres=gpu:1 -c 10 --time=04:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/cifar5.slurm score <the same six arguments> 225
#                        after the last run of the folder: the scores (out/<run>_scores) and the descriptive tables (out/<run>_tables); the same
#                        command repeats an interrupted scoring or analysis
set -euo pipefail
umask 077
W=/path/to/work
MODE="${1:?run or score}"; N="${2:?version}"; D="${3:?data}"; R="${4:?run}"; L="${5:?lock record}"; H="${6:?published digest}"; K="${7:?conditions}"; M="${8:-225}"
C="$W/code/$N"; RUN="$W/out/$R"
case "$MODE" in run|score) ;; *) echo "REFUSED: the first argument is run or score, not $MODE"; exit 4 ;; esac
: "${SLURM_JOB_ID:?this file runs only as a Slurm job}"
# version 9: what the kept log names about the job; the job refuses to start if Slurm cannot describe it
JOBINFO=$(scontrol -d -o show job "$SLURM_JOB_ID" 2>&1) || { echo "REFUSED: scontrol show job $SLURM_JOB_ID failed: $JOBINFO"; exit 4; }
field() { local v; v=$(grep -o " $1=[^ ]*" <<< " $JOBINFO" | head -n 1 | cut -d= -f2-) || true; printf '%s' "${v:-(none)}"; }
echo "JOB ${SLURM_JOB_ID} NODE ${SLURM_JOB_NODELIST:-${SLURM_NODELIST:-(none)}} MODE $MODE START $(date -Is)"
echo "ARGUMENTS$(printf ' %q' "$@")"
echo "PARTITION $(field Partition) CONSTRAINT $(field Features) TIMELIMIT $(field TimeLimit) SCRIPT $(field Command) ACCOUNT $(field Account)"
echo "SCONTROL $JOBINFO"
[ "$(field Partition)" != "(none)" ] || { echo "REFUSED: scontrol names no partition for job $SLURM_JOB_ID"; exit 4; }
# version 9: the minutes guard must end the program before Slurm ends the job (TimeLimit [D-]HH:MM:SS; UNLIMITED or another form is refused)
[[ "$M" =~ ^[0-9]+$ ]] || { echo "REFUSED: the minutes (8th argument) must be a whole number, not '$M'"; exit 4; }
TL=$(awk -v t="$(field TimeLimit)" 'BEGIN { d = 0; if (t ~ /^[0-9]+-[0-9]+:[0-9]+:[0-9]+$/) { split(t, a, "-"); d = a[1]; t = a[2] } if (t ~ /^[0-9]+:[0-9]+:[0-9]+$/) { split(t, b, ":"); print d * 1440 + b[1] * 60 + b[2] } }')
[ -n "$TL" ] || { echo "REFUSED: the time limit of the job ($(field TimeLimit)) cannot be read"; exit 4; }
[ "$M" -le $((TL - 15)) ] || { echo "REFUSED: --minutes $M is not at least 15 minutes below the time limit of the job ($TL minutes)"; exit 4; }
echo "minutes guard $M of a time limit of $TL minutes"
nvidia-smi --query-gpu=name,driver_version,memory.total,memory.used --format=csv || { echo "REFUSED: nvidia-smi failed"; exit 4; }
GPU=$(nvidia-smi --query-gpu=name --format=csv,noheader 2>&1 || true)          # version 8: only the GPU type of the experiment
echo "GPU ${GPU//$'\n'/; }"
if [ -z "$GPU" ] || grep -qv V100 <<< "$GPU"; then echo "REFUSED: the GPU is '${GPU//$'\n'/; }', not a V100 (protocol Sections 15 and 17)"; exit 4; fi
# >>> device block (version 9.2; the same lines in gpucheck7.slurm and cifar5.slurm; cifar/test_cifar.py runs them with stub nvidia-smi and scontrol) >>>
# The GPU that Slurm assigned is identified independently of CUDA_VISIBLE_DEVICES: the GRES index of this job (scontrol -d, IDX:) is the
# minor number of the device file of that GPU; exactly one GPU of the node table outside the container must have that minor number, and it
# must be a V100. Its UUID is passed into the container as CUDA_VISIBLE_DEVICES. If Slurm set CUDA_VISIBLE_DEVICES, it must name the same
# GPU (compared by UUID); an empty variable is allowed, because the binding does not need it. Every refusal has exit code 4, before any work.
DEVJOB=$(scontrol -d -o show job "$SLURM_JOB_ID" 2>&1) || { echo "REFUSED: scontrol show job $SLURM_JOB_ID failed: $DEVJOB"; exit 4; }
IDXS=$(grep -o 'IDX:[^) ]*' <<< "$DEVJOB" || true)
[ -n "$IDXS" ] && [ "$(grep -c . <<< "$IDXS")" -eq 1 ] || { echo "REFUSED: the job has not exactly one GRES index in scontrol show job -d (found '${IDXS//$'\n'/ }')"; exit 4; }
IDX="${IDXS#IDX:}"
[[ "$IDX" =~ ^[0-9]+$ ]] || { echo "REFUSED: the GRES index '$IDX' of the job does not name one GPU"; exit 4; }
TABLE=$(nvidia-smi --query-gpu=index,uuid,name,memory.used,memory.total,utilization.gpu --format=csv 2>&1) || { echo "REFUSED: nvidia-smi failed: $TABLE"; exit 4; }
echo "GPUs of the node outside the container:"
echo "$TABLE"
QUERY=$(nvidia-smi -q 2>&1) || { echo "REFUSED: nvidia-smi -q failed"; exit 4; }
MINORS=$(awk -F' *: ' 'function t(s) { sub(/ +$/, "", s); return s } /^GPU [0-9A-Fa-f]+:/ {n++} /^    Product Name/ {name[n] = t($2)} /^    GPU UUID/ {uuid[n] = t($2)} /^    Minor Number/ {minor[n] = t($2)} END {for (i = 1; i <= n; i++) print minor[i] "|" uuid[i] "|" name[i]}' <<< "$QUERY")
echo "minor number | UUID | name of every GPU of the node outside the container:"
echo "$MINORS"
HIT=$(awk -F'|' -v m="$IDX" '$1 == m' <<< "$MINORS")
[ -n "$HIT" ] && [ "$(grep -c . <<< "$HIT")" -eq 1 ] || { echo "REFUSED: not exactly one GPU of the node has the minor number $IDX of the job's GRES index (found '${HIT//$'\n'/; }')"; exit 4; }
IFS='|' read -r MINOR UUID GNAME <<< "$HIT"
[[ "$UUID" =~ ^GPU-[0-9a-fA-F-]+$ ]] || { echo "REFUSED: no GPU UUID for the minor number $IDX: '$HIT'"; exit 4; }
case "$GNAME" in *V100*) ;; *) echo "REFUSED: the GPU with the minor number $IDX is not a V100: $GNAME"; exit 4 ;; esac
SET="${CUDA_VISIBLE_DEVICES:-}"; SET_UUID="not set"
if [ -n "$SET" ]; then
  case "$SET" in *,*) echo "REFUSED: CUDA_VISIBLE_DEVICES=$SET set by Slurm names more than one GPU"; exit 4 ;; esac
  SET_UUID=$(nvidia-smi -i "$SET" --query-gpu=uuid --format=csv,noheader 2>&1) || { echo "REFUSED: CUDA_VISIBLE_DEVICES=$SET set by Slurm names no GPU of the node: $SET_UUID"; exit 4; }
  [ "$SET_UUID" = "$UUID" ] || { echo "REFUSED: CUDA_VISIBLE_DEVICES=$SET set by Slurm names $SET_UUID, not the GPU of the GRES index $IDX ($UUID)"; exit 4; }
fi
CVD="$UUID"
echo "ASSIGNED GPU: GRES index $IDX, minor number $MINOR, $UUID, $GNAME; CUDA_VISIBLE_DEVICES set by Slurm: '$SET' ($SET_UUID); passed into the container: CUDA_VISIBLE_DEVICES=$CVD"
# <<< device block <<<
cd "$W"
( cd "$C" && sha256sum -c --quiet "../$N.sha256" ) || { echo "the version differs from its list"; exit 1; }
echo "code unchanged"
IMG="$W/env/f06_gpu.sif"
PIN=$(awk '$2 == "f06_gpu.sif" {print $1}' "$C/configs/container.sha256")
[ "${#PIN}" -eq 64 ] || { echo "REFUSED: no pinned sha256 of f06_gpu.sif in $C/configs/container.sha256"; exit 4; }
DIG=$(sha256sum "$IMG" | cut -d' ' -f1)
[ "$DIG" = "$PIN" ] || { echo "REFUSED: $IMG has sha256 $DIG, pinned $PIN"; exit 4; }
echo "container $IMG sha256 $DIG equals the pinned line"
[ "$(sha256sum "$L" | cut -d' ' -f1)" = "$H" ] || { echo "REFUSED: $L does not have the published digest $H"; exit 4; }
# version 9: CUDA_VISIBLE_DEVICES and CUDA_DEVICE_ORDER reach the container (--cleanenv drops every exported variable)
in_box() { apptainer exec --nv --cleanenv --no-home --bind "$W" --env F06_IMAGE="$DIG",SLURM_JOB_ID="$SLURM_JOB_ID",CUDA_VISIBLE_DEVICES="$CVD",CUDA_DEVICE_ORDER=PCI_BUS_ID,OMP_NUM_THREADS=1,PYTHONDONTWRITEBYTECODE=1,PYTHONUTF8=1,CUBLAS_WORKSPACE_CONFIG=:4096:8 "$IMG" python -B "$@"; }
dev=0
in_box - "$UUID" <<'PY' || dev=$?
import os, sys
import torch
want = sys.argv[1]
n = torch.cuda.device_count()
print("inside the container: CUDA_VISIBLE_DEVICES=%s CUDA_DEVICE_ORDER=%s, visible GPUs: %d" % (os.environ.get("CUDA_VISIBLE_DEVICES"), os.environ.get("CUDA_DEVICE_ORDER"), n), flush=True)
seen = []
for i in range(n):
    p = torch.cuda.get_device_properties(i)
    seen.append(str(getattr(p, "uuid", "")))
    print("  device %d: %s, uuid %s" % (i, p.name, seen[-1]), flush=True)
norm = lambda u: u.strip().lower()[4:] if u.strip().lower().startswith("gpu-") else u.strip().lower()
ok = n == 1 and seen[0] != "" and norm(seen[0]) == norm(want)
print("device check: %s (exactly one visible GPU whose UUID equals the assigned %s)" % ("PASSED" if ok else "FAILED", want), flush=True)
sys.exit(0 if ok else 4)
PY
[ "$dev" -eq 0 ] || { echo "REFUSED: the device check inside the container failed (rc=$dev): not exactly one visible GPU, or not the one that Slurm assigned ($UUID)"; exit 4; }
LOCKED=(--freeze "$L" --lock-sha256 "$H" --image-digest "$C/configs/container.sha256")
set +e
if [ "$MODE" = run ]; then
  in_box "$C/cifar/cifar_run.py" --run "$RUN" --data "$W/data/$D" --config "$C/configs/cifar.json" "${LOCKED[@]}" --conditions "$K" --minutes "$M" --single
  rc=$?
  echo "WORKER END $(date -Is) rc=$rc"
else
  in_box "$C/cifar/cifar_score.py" --run "$RUN" --data "$W/data/$D" --config "$C/configs/cifar.json" "${LOCKED[@]}" --conditions "$K" --out "$W/out/${R}_scores" --minutes "$M"
  rc=$?
  echo "SCORES END $(date -Is) rc=$rc"
  if [ "$rc" -eq 0 ]; then
    in_box "$C/cifar/cifar_analyze.py" --scores "$W/out/${R}_scores" --out "$W/out/${R}_tables"
    rc=$?
    echo "TABLES END $(date -Is) rc=$rc"
  fi
fi
exit $rc
