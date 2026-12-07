#!/bin/zsh
# selfcheck.sh <film.mp4> <outdir>: a pass over a finished cut before anyone sees it, scene by scene (the scene edges of src/cc.js):
#  - how much each frame differs from the one before (ffmpeg tblend + signalstats), so a stutter shows as repeated frames (0 change while things move),
#    a jump as one frame changing far more than its neighbours, a flicker as change that zigzags high/low from frame to frame
#  - a contact sheet of 8 frames per scene, for the eye: anything showing through that should not
cd ${0:A:h}/..; f=$1; o=$2; mkdir -p $o
ffmpeg -v error -i $f -vf "scale=320:-1,format=gray,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=$o/diff.txt" -f null -
python3 - "$f" "$o" <<'EOF'
import re, sys, statistics, subprocess
f, o = sys.argv[1], sys.argv[2]
v = [float(x) for x in re.findall(r"YAVG=([\d.]+)", open(f"{o}/diff.txt").read())]   # v[i] = change from frame i to frame i+1
fps = 60; BAR = 4 * 60 / 144.56; T0 = 7.16; B = lambda b: T0 + b * BAR
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode().strip().strip(","))
edges = [0, T0] + [B(b) for b in (2, 4, 6, 9, 13, 16, 19, 22, 28, 33, 36, 39, 42)] + [dur]
names = ["00 hook", "01 agents", "02 ask", "03 dive", "04 site", "05 blender", "06 plug", "07 before-after", "08 codex", "09 one-canvas", "10 what-else", "11 hyperstation", "12 models", "13 price", "14 end"]   # the scene numbers of src/cc.js
rows = []
for k in range(len(edges) - 1):
    a, b = int(edges[k] * fps) + 2, int(edges[k + 1] * fps) - 2   # skip the frames either side of a cut
    s = v[a:b]
    if len(s) < 4: continue
    med = statistics.median(s)
    still = sum(1 for x in s if x < 0.05)
    jumps = [(round((a + i + 1) / fps, 2), round(x, 1)) for i, x in enumerate(s) if x > max(4 * med, 3.0) and (i == 0 or x > 2.5 * s[i - 1]) and (i + 1 >= len(s) or x > 2.5 * s[i + 1])]
    zz = sum(1 for i in range(1, len(s) - 1) if med > 1 and ((s[i] > 2 * s[i - 1] and s[i] > 2 * s[i + 1]) or (s[i] < s[i - 1] / 2 and s[i] < s[i + 1] / 2)))
    rows.append((names[k], round(edges[k], 2), round(edges[k + 1], 2), round(med, 2), still, len(s), zz, jumps[:6]))
with open(f"{o}/report.txt", "w") as w:
    for r in rows:
        line = f"{r[0]:<16} {r[1]:6.2f}-{r[2]:6.2f}s  median change {r[3]:5.2f}  repeated frames {r[4]:3d}/{r[5]}  zigzag {r[6]:3d}  jumps {r[7]}"
        print(line); w.write(line + "\n")
with open(f"{o}/edges.txt", "w") as w:
    for k in range(len(edges) - 1): w.write(f"{names[k].replace(' ', '_')} {edges[k]} {edges[k + 1]}\n")
EOF
while read n a b; do
  ffmpeg -nostdin -v error -y -ss $a -t $(( b - a )) -i $f -vf "fps=8/($b-$a),scale=480:-1,tile=4x2" -frames:v 1 $o/sheet-$n.jpg
done < $o/edges.txt
ls $o
