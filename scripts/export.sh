#!/bin/zsh
# export.sh <name> <score.wav> [query]: the film at 60 fps with motion blur → out/<name>.mp4 (master, CRF 14) and out/<name>-share.mp4 (two-pass 16 Mbps:
# enough for 1080p60 that dark gradients don't band and fine lines don't block)
cd ${0:A:h}/..; n=$1
FILM_HTML=src/cc.html MUSIC=$2 FILM_QUERY=${3:-} scripts/queue2.sh 60 4 out/$n.mp4 || exit 1
ffmpeg -v error -y -i out/$n.mp4 -c:v libx264 -b:v 16M -maxrate 24M -bufsize 32M -pass 1 -passlogfile /tmp/$n -preset slow -an -f mp4 /dev/null && \
ffmpeg -v error -y -i out/$n.mp4 -c:v libx264 -b:v 16M -maxrate 24M -bufsize 32M -pass 2 -passlogfile /tmp/$n -preset slow -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart out/$n-share.mp4
rm -rf out/chunks-$n /tmp/$n*.log*; ls -la out/$n.mp4 out/$n-share.mp4
