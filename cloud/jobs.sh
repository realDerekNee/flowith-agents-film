#!/bin/zsh
# jobs.sh <chunk> <shot[:fps]...>: split the shots into chunks of output frames and deal them round the machines in ./hosts → /tmp/jobs-<i>.txt
setopt null_glob; cd ${0:A:h}; C=$1; shift
typeset -A NF=(hook 215 cards 110 dive 100 site 150 light 200 plug 150 out 300 pond 498 calm 1)   # scene frames (at 30)
hosts=($(cat hosts)); n=${#hosts}; k=0; rm -f /tmp/jobs-*.txt
for a in "$@"; do
  s=${a%:*}; fps=60; [[ $a == *:* ]] && fps=${a#*:}; total=$(( NF[$s] * fps / 30 ))
  for ((f = 1; f <= total; f += C)); do echo "$s $f $((f + C - 1 < total ? f + C - 1 : total)) $fps" >> /tmp/jobs-$((k % n + 1)).txt; k=$((k + 1)); done
done
wc -l /tmp/jobs-*.txt | tail -1
