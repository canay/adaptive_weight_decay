#!/bin/bash
# progress.sh <run folder> <units in total>: writes PROGRESS.txt once a minute (finished units, percent, speed, last state)
run="$1"; total="$2"
while true; do
  done_=$(find "$run/cells" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l)
  live=$(find "$run/scratch" -name '*.json' -mmin -5 2>/dev/null | wc -l)
  {
    echo "$(date '+%H:%M:%S')  biten ${done_} / ${total} parca  (%$(( 100 * done_ / total )))  calisan ${live}"
    tail -n 2 "$run/units.jsonl" 2>/dev/null | cut -c1-200
  } > "$run/PROGRESS.tmp" && mv "$run/PROGRESS.tmp" "$run/PROGRESS.txt"
  sleep 60
done
