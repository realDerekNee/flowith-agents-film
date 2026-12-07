# camcheck.py: blender -b -P camcheck.py -- <shot> — builds the shot without rendering and reports the camera's largest turn per half frame and its sharpest change
# (a jolt in a move shows as a turn-change far above its neighbours). Uses cc.py up to the render.
import sys, math, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cc.py")).read()
exec(compile(src[:src.index("os.makedirs(OUT, exist_ok=True)")].replace("os.path.abspath(__file__)", repr(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cc.py"))), "cc.py", "exec"))
prev = None; out = []
for k in range(2, 2 * nf + 1):
    t_ = k / 2; sc.frame_set(int(t_), subframe=t_ - int(t_)); m = cam.matrix_world.copy(); fwd = -m.col[2].xyz; up = m.col[1].xyz
    if prev: pf, pu, pp = prev; out.append((t_, math.degrees(fwd.angle(pf)), math.degrees(up.angle(pu)), (m.translation - pp).length))
    prev = (fwd, up, m.translation.copy())
worst = sorted(out, key=lambda r: -max(r[1], r[2]))[:3]
jerk = sorted([(out[i][0], abs(out[i][1] - out[i - 1][1]) + abs(out[i][2] - out[i - 1][2])) for i in range(1, len(out))], key=lambda r: -r[1])[:3]
print("CAM", SHOT, "max turn/half-frame", [(f, round(a, 2), round(r, 2)) for f, a, r, _ in worst], "max turn change", [(f, round(j, 2)) for f, j in jerk])
