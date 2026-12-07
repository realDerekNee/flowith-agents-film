#!/bin/zsh
# samples.sh <name> <score> <from-to>…: pieces of the film (its UI and music over the plates now in assets/frames), joined with a short dip to black
# between them → out/<name>.mp4 (60 fps, 4-sample motion blur, 16 Mbps). Times in seconds of the film.
cd ${0:A:h}/..; n=$1; score=$2; shift 2; d=/tmp/samples-$n; rm -rf $d; mkdir -p $d; i=0
for r in "$@"; do
  i=$((i + 1)); a=${r%-*}; b=${r#*-}
  ( FILM_HTML=src/cc.html node scripts/render.mjs src/cc.html video $d/v$i.mp4 60 $a $b 4 > $d/v$i.log 2>&1
    ffmpeg -v error -y -i $d/v$i.mp4 -ss $a -t $(( b - a )) -i $score -filter_complex "[0:v]fade=t=in:st=0:d=0.25,fade=t=out:st=$(( b - a - 0.25 )):d=0.25[v];[1:a]afade=t=in:st=0:d=0.2,afade=t=out:st=$(( b - a - 0.3 )):d=0.3[a]" \
      -map "[v]" -map "[a]" -c:v libx264 -b:v 16M -preset slow -pix_fmt yuv420p -c:a aac -b:a 256k $d/s$i.mp4 ) &
done
wait
for k in $(seq 1 $i); do echo "file 's$k.mp4'"; done > $d/list.txt
ffmpeg -v error -y -f concat -safe 0 -i $d/list.txt -c copy -movflags +faststart out/$n.mp4 && ls -la out/$n.mp4
