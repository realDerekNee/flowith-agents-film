#!/bin/zsh
# (look-dev) variant.sh <name> <shot> <frame> <tweak>; for light strengths use TWEAK="G={...}; SP=…; GM={}; exec(open(\"blender/lookdev_lights.py\").read())" — the room's lights are animated (rotunda().dim), so plain energy changes are overridden
# tw.sh <name> <shot> <frame> <tweak>: one low-res look-dev still with a tweak, retried on GPU faults → /tmp/tw/<name>.png
cd ${0:A:h}; mkdir -p /tmp/tw/$1
for try in 1 2 3 4 5 6 7; do [[ -f /tmp/tw/$1/$(printf %04d $3).png ]] && break; TWEAK="$4" RES=${RES:-960x540} SAMPLES=${SAMPLES:-64} blender -b -P cc.py -- $2 /tmp/tw/$1 test $3 > /tmp/tw/$1.log 2>&1; done
cp /tmp/tw/$1/$(printf %04d $3).png /tmp/tw/$1.png 2>/dev/null && echo "$1 ok" || echo "$1 FAILED $(grep -m1 -E 'Traceback|Error' /tmp/tw/$1.log)"
