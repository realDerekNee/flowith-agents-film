#!/bin/bash
# render.sh <workers>: render this machine's share of the plates, listed in ~/jobs.txt as "<shot> <first> <last> [fps]" (output frames) — <workers> Blenders at once
# on its one GPU, so one builds its scene while another renders. SAMPLES (160) for every job; fps 60 unless the line says otherwise.
cd ~/film/blender
export SAMPLES=${SAMPLES:-160}
xargs -P "${1:-2}" -L 1 bash -c 'mkdir -p ~/out/$0 && FRAMES=$1-$2 FPS=${3:-60} ~/blender-5.3.0-linux-x64/blender -b -P cc.py -- $0 ~/out/$0 > ~/out/$0-$1.log 2>&1; echo "$0 $1-$2 $(date +%T)"' < ~/jobs.txt
echo ALL DONE
