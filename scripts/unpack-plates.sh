#!/bin/zsh
# unpack-plates.sh: plates/<name>.mp4 → assets/frames/<name>/0001.jpg …, the frames the page and the export read.
# The plates are the Blender renders and the film clip the page composites, kept as video (4:4:4, CRF 12) to stay small.
cd ${0:A:h}/..; set -e
for v in plates/*.mp4; do
  n=${${v:t}:r}; d=assets/frames/$n
  rm -rf $d; mkdir -p $d
  ffmpeg -v error -y -i $v -fps_mode passthrough -q:v 2 -start_number 1 $d/%04d.jpg
done
echo "unpacked $(ls plates/*.mp4 | wc -l | tr -d ' ') plates into assets/frames"
