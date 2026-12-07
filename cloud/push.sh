#!/bin/zsh
# push.sh: copy the scene, its textures and the render scripts to every machine in ./hosts, then on each one install Blender
# (setup.sh) and start rendering its share of the plates (/tmp/jobs-<i>.txt from jobs.sh → ~/jobs.txt). macOS's rsync is
# openrsync: set RSYNC to a GNU rsync (Homebrew's) if a copy fails.
cd ${0:A:h}/..; R=${RSYNC:-rsync}; i=1
for h in $(cat cloud/hosts); do
  ( ssh -F cloud/ssh_config $h 'mkdir -p ~/film/blender ~/film/cc-film ~/out' &&
    $R -a -e "ssh -F cloud/ssh_config" blender/cc.py ${h}:film/blender/ &&
    $R -a -e "ssh -F cloud/ssh_config" cc-film/tex ${h}:film/cc-film/ &&
    $R -a -e "ssh -F cloud/ssh_config" cloud/setup.sh cloud/render.sh ${h}: &&
    $R -a -e "ssh -F cloud/ssh_config" /tmp/jobs-$i.txt ${h}:jobs.txt &&
    ssh -F cloud/ssh_config $h "nohup bash -c 'bash ~/setup.sh > ~/setup.log 2>&1 && bash ~/render.sh 2 > ~/render.log 2>&1' > /dev/null 2>&1 < /dev/null &"
    echo "$h started" ) & i=$((i + 1))
done
wait
