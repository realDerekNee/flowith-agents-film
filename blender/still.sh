#!/bin/zsh
# still.sh <outdir> <shot> <frame…>: full-quality stills (output frames, 60 fps numbering) on this Mac, retried when the GPU faults; env SAMPLES (160), RES
cd ${0:A:h}; out=$1; s=$2; shift 2
for f in "$@"; do
  p=$out/$s/$(printf %04d $f).png
  for try in 1 2 3 4 5 6; do [[ -f $p ]] && break; SAMPLES=${SAMPLES:-160} blender -b -P cc.py -- $s $out/$s test $f > $out/$s-$f.log 2>&1; done
  [[ -f $p ]] && echo "$s $f ok ($try)" || echo "$s $f FAILED: $(grep -m1 -E 'Traceback|Error:' $out/$s-$f.log)"
done
