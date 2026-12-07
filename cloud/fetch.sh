#!/bin/zsh
# fetch.sh: on each render machine turn every finished frame into the film's JPEG (a light RGB bloom) — a tenth of the PNG's size, so the copy home is quick —
# then pull them into assets/frames/n-x<shot>/. Run once every machine's render.log says ALL DONE.
cd ${0:A:h}/..; R=/opt/homebrew/bin/rsync; typeset -A NF; NF=(hook 430 cards 220 dive 200 site 300 light 400 plug 300 out 600 pond 498 calm 1)   # output frames: the 3D plates at 60 fps, the loop under the 2D passages at 30
for h in $(cat cloud/hosts); do
  ssh -F cloud/ssh_config $h 'cd ~/out && for s in */; do mkdir -p ~/jpg/${s%/}; done; ls */*.png | xargs -P 20 -I{} sh -c '"'"'f={}; ffmpeg -v error -y -i "$f" -vf "format=gbrp,split[a][b];[b]gblur=sigma=22[g];[a][g]blend=all_mode=screen:all_opacity=0.1,format=yuvj444p" -q:v 2 ~/jpg/${f%.png}.jpg'"'"'' 2>/dev/null &
done; wait
rm -rf /tmp/cc-jpg; mkdir -p /tmp/cc-jpg
for h in $(cat cloud/hosts); do $R -a -e "ssh -F cloud/ssh_config" ${h}:jpg/ /tmp/cc-jpg/ 2>/dev/null & done; wait
for s in ${(k)NF}; do
  n=$(ls /tmp/cc-jpg/$s/*.jpg 2>/dev/null | wc -l | tr -d ' '); echo "$s $n/$NF[$s]"
  [[ $n -eq $NF[$s] ]] && rm -rf assets/frames/n-x$s && mv /tmp/cc-jpg/$s assets/frames/n-x$s
done
