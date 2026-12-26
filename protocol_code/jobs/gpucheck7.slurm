#!/bin/bash
#SBATCH -p GPU_PARTITION
#SBATCH -A ACCOUNT
#SBATCH -J f06-gpucheck7
#SBATCH -N 1
#SBATCH -n 1
#SBATCH -c 10
#SBATCH --gres=gpu:1
#SBATCH --time=01:00:00
#SBATCH --no-requeue
#SBATCH -o /path/to/work/logs/%x-%j.out
#SBATCH -e /path/to/work/logs/%x-%j.err
# F06-MC-010 Part B, version 7: the graphics container and the training program of the version on the GPU type of the experiment
# (V100), before the lock. The job measures the sha256 of the graphics container against the pinned line of f06_gpu.sif and refuses another
# value, prints the GPU, and runs cifar/cifar_speed.py of the version: random images and labels (no CIFAR file is read), every rule for two
# epochs, a repeated training and a training stopped after one epoch and continued. It passes if the deterministic setting of configs/cifar.json
# (deterministic mode, channels last) gives the same weights and traces bit by bit in the repeated and in the continued training, the device is
# a V100, every training ended usable and every rule (B included) and GCE ran (version 8). Exit code 1 otherwise or if a file of the
# version changed; 4 if the container is refused or the GPU is not a V100 (version 8: the job refuses to start).
# Version 9: the job computes on the GPU that Slurm assigned. It refuses (exit code 4) an empty or
# missing CUDA_VISIBLE_DEVICES and one that names more than one GPU, prints outside the container the table of all GPUs of the node (index, UUID,
# name, memory in use, total memory, utilisation) and names the assigned one (CUDA_VISIBLE_DEVICES mapped to its UUID with nvidia-smi -i), passes
# CUDA_VISIBLE_DEVICES (and CUDA_DEVICE_ORDER=PCI_BUS_ID, the order of nvidia-smi) into apptainer exec --cleanenv, and checks inside the
# container that torch sees exactly one GPU and that its UUID equals the UUID of the assigned GPU outside; otherwise the verdict is FAILED with
# exit code 4 and no speed run starts. Version 9.2 replaces the identification of the assigned GPU (the device block below, the
# same lines as in cifar5.slurm): the GRES index of the job (scontrol show job -d, IDX:) must equal the minor number of exactly one GPU of the
# node, a V100, whose UUID is passed into the container as CUDA_VISIBLE_DEVICES; a CUDA_VISIBLE_DEVICES that Slurm set must name the same GPU
# (by UUID), an empty one is allowed; so the check works on a node that confines the job and on one that does not, and the log prints the
# GRES index, the minor number, the UUID, the variable that Slurm set and the variable passed. Version 9: the verdict also requires that rule A, rule B and the GCE run, repeated and
# continued by cifar_speed.py in the setting of configs/cifar.json, give the same weights and traces. Version 9:
# the log starts with the job ID, the arguments, the partition, the constraint, the time limit, the script and the whole line of
# scontrol show job (with the submit line). Version 9.1: rules A and B are repeated and continued with three epochs, interrupted
# after epoch 2, so that their controller updates and the update is applied; the verdict requires the same applied coefficient trace in the
# first, repeated and continued training and a positive applied coefficient in epoch 3; the GCE check uses the constant rule, as in D7.
# The partition is given at submission; a -p on the command line overrides the #SBATCH line above. Submit lines (version 9):
#   sbatch -p GPU_PARTITION --gres=gpu:1 -c 10 --time=01:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/gpucheck7.slurm <version folder under code/>
#   sbatch -p debug -C GPU_PARTITION --gres=gpu:1 -c 10 --time=01:00:00 --no-requeue -A ACCOUNT code/<version>/jobs/gpucheck7.slurm <version folder under code/>   (V100 nodes of the debug partition)
set -euo pipefail
umask 077
W=/path/to/work
N="${1:?version}"; C="$W/code/$N"
: "${SLURM_JOB_ID:?this file runs only as a Slurm job}"
O="$W/out/gpucheck_${N}_${SLURM_JOB_ID}"
# version 9: what the kept log names about the job; the job refuses to start if Slurm cannot describe it
JOBINFO=$(scontrol -d -o show job "$SLURM_JOB_ID" 2>&1) || { echo "REFUSED: scontrol show job $SLURM_JOB_ID failed: $JOBINFO"; exit 4; }
field() { local v; v=$(grep -o " $1=[^ ]*" <<< " $JOBINFO" | head -n 1 | cut -d= -f2-) || true; printf '%s' "${v:-(none)}"; }
echo "JOB ${SLURM_JOB_ID} NODE ${SLURM_JOB_NODELIST:-${SLURM_NODELIST:-(none)}} START $(date -Is)"
echo "ARGUMENTS$(printf ' %q' "$@")"
echo "PARTITION $(field Partition) CONSTRAINT $(field Features) TIMELIMIT $(field TimeLimit) SCRIPT $(field Command) ACCOUNT $(field Account)"
echo "SCONTROL $JOBINFO"
[ "$(field Partition)" != "(none)" ] || { echo "REFUSED: scontrol names no partition for job $SLURM_JOB_ID"; exit 4; }
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv || { echo "REFUSED: nvidia-smi failed"; exit 4; }
# version 8: only the GPU type of the experiment; every GPU of the job must be a V100
GPU=$(nvidia-smi --query-gpu=name --format=csv,noheader 2>&1 || true)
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
cd "$W"; mkdir -p "$O"
( cd "$C" && sha256sum -c --quiet "../$N.sha256" ) || { echo "the version differs from its list before the job"; exit 1; }
IMG="$W/env/f06_gpu.sif"
PIN=$(awk '$2 == "f06_gpu.sif" {print $1}' "$C/configs/container.sha256")
DIG=$(sha256sum "$IMG" | cut -d' ' -f1)
[ "${#PIN}" -eq 64 ] && [ "$DIG" = "$PIN" ] || { echo "REFUSED: container $DIG, pinned $PIN"; exit 4; }
echo "container $IMG sha256 $DIG equals the pinned line"
# version 9: CUDA_VISIBLE_DEVICES and CUDA_DEVICE_ORDER reach the container (--cleanenv drops every exported variable)
in_box() { apptainer exec --nv --cleanenv --no-home --bind "$W" --env F06_IMAGE="$DIG",SLURM_JOB_ID="$SLURM_JOB_ID",CUDA_VISIBLE_DEVICES="$CVD",CUDA_DEVICE_ORDER=PCI_BUS_ID,OMP_NUM_THREADS=1,PYTHONDONTWRITEBYTECODE=1,PYTHONUTF8=1,CUBLAS_WORKSPACE_CONFIG=:4096:8 "$IMG" python -B "$@"; }
dev=0
in_box - "$UUID" > "$O/device.txt" 2>&1 <<'PY' || dev=$?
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
cat "$O/device.txt"
if [ "$dev" -ne 0 ]; then
  echo "REFUSED: the device check inside the container failed (rc=$dev): not exactly one visible GPU, or not the one that Slurm assigned ($UUID)"
  echo "ALL DONE $(date -Is) result=FAILED exit=4"
  exit 4
fi
rc=0
in_box "$C/cifar/cifar_speed.py" "$O/speed" > "$O/speed.log" 2>&1 || rc=$?
echo "rc=$rc" >> "$O/speed.log"
tail -n 3 "$O/speed.log"
ok=0
if [ "$rc" -eq 0 ]; then
  in_box - "$O/speed/speed.json" "$C/configs/cifar.json" > "$O/verdict.txt" <<'PY' || ok=1
import json, sys
r, c = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
key = ("deterministic" if c["deterministic"] else "free") + (", channels last" if c["channels_last"] else ", channels first")
cont = "channels last" if c["channels_last"] else "channels first"
print("device", r["device"], "torch", r["torch"], "cuda", r["cuda"], "cudnn", r["cudnn"])
print("setting of configs/cifar.json:", key, "| repeated identical:", r["repeat_is_identical"].get(key), "| continued identical:", r["continued_is_identical"].get(cont))
print("all repeats:", r["repeat_is_identical"], "all continued:", r["continued_is_identical"])
# version 8: the check also needs the GPU type of the experiment and trainings that ended usable (every rule, B included)
v100 = "V100" in r["device"]
usable = [x["name"] for x in r["rows"] if x["usable"] is not True]
rules = sorted({x["spec"]["rule"] for x in r["rows"]})                       # the names of tuning.RULES, as cifar_speed.py writes them
gce = any(x["spec"].get("loss") == "gce" for x in r["rows"])
print("V100:", v100, "| runs:", len(r["rows"]), "| not usable:", usable or "none", "| rules:", rules, "| GCE:", gce)
ok = v100 and not usable and gce and {"fixed", "A", "B", "AdaDecay", "AWD", "SWD", "CWD"} <= set(rules)
# version 9: rule A, rule B and the GCE run repeated and continued in the setting of configs/cifar.json
want = dict(deterministic=bool(c["deterministic"]), channels_last=bool(c["channels_last"]), amp=bool(c["amp"]))
rs, rr, rk = r.get("rules_setting") or {}, r.get("rules_repeat_is_identical") or {}, r.get("rules_continued_is_identical") or {}
three = {k: rs.get(k) for k in want} == want and all(rr.get(k) is True and rk.get(k) is True for k in ("A", "B", "gce"))
print("rules A, B and GCE in the setting", rs, "(configs/cifar.json:", want, ") | repeated identical:", rr, "| continued identical:", rk, "| passed:", three)
# version 9.1: A and B with three epochs, interrupted after epoch 2: the controller updated after epoch 2 and epoch 3 applied a
# positive coefficient, with the same applied coefficient trace in the first, repeated and continued training; GCE with the constant rule
at = r.get("rules_applied_trace") or {}
feedback = rs.get("feedback_epochs") == 3 and rs.get("feedback_interrupted_after") == 2 and all(
    k in at and at[k]["first"] == at[k]["repeat"] == at[k]["continued"] and len(at[k]["first"]["internal"]) == 3 and at[k]["first"]["internal"][:2] == [0, 0]
    and at[k]["first"]["internal"][2] > 0 and (at[k]["first"]["coefficient"][2] or 0) > 0 for k in ("A", "B"))
gce_fixed = rs.get("gce_rule") == "fixed" and any(x["name"] == "gce" and x["spec"].get("rule") == "fixed" and x["spec"].get("loss") == "gce" for x in r["rows"])
print("applied coefficient traces (internal, applied) of A and B:", at, "| feedback exercised and identical:", feedback, "| GCE with the constant rule:", gce_fixed)
print("seconds per epoch of every row:", {x["name"]: x["seconds"] for x in r["rows"]})
sys.exit(0 if ok and three and feedback and gce_fixed and r["repeat_is_identical"].get(key) is True and r["continued_is_identical"].get(cont) is True else 1)
PY
  cat "$O/verdict.txt"
else
  ok=1
fi
bad=0
[ "$ok" -eq 0 ] || bad=1
echo "device check: passed ($UUID, CUDA_VISIBLE_DEVICES=$CVD)"
( cd "$C" && sha256sum -c --quiet "../$N.sha256" ) && echo "files of the version unchanged" || { echo "FILES OF THE VERSION CHANGED"; bad=1; }
if [ "$bad" -eq 0 ]; then echo "ALL DONE $(date -Is) result=PASSED exit=0"; else echo "ALL DONE $(date -Is) result=FAILED exit=$bad"; fi
exit "$bad"
