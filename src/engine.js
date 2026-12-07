// Flowith 3.0 launch film — Flo walks through 3.0. Deterministic: window.render(t) draws time t (seconds).
// Music: music/take1.mp3 (100 BPM, beat grid fitted with librosa: downbeat 19.262 s, beat 0.6002 s).
"use strict"

// Tempo comes from the film script (window.FILM_BPM); scenes are laid out in beats.
const BEAT = 60 / (window.FILM_BPM || 99.967)

// ───────────────────────── math ─────────────────────────
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v))
const lerp = (a, b, p) => a + (b - a) * p
const prog = (t, a, b) => clamp((t - a) / (b - a))
const eOutExpo = p => (p >= 1 ? 1 : 1 - Math.pow(2, -10 * p))
const eInExpo = p => (p <= 0 ? 0 : Math.pow(2, 10 * p - 10))
const eOutCubic = p => 1 - Math.pow(1 - p, 3)
const eInCubic = p => p * p * p
const eIO = p => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2)
const eIOs = p => -(Math.cos(Math.PI * p) - 1) / 2
const eOutBack = (p, s = 1.6) => 1 + (s + 1) * Math.pow(p - 1, 3) + s * Math.pow(p - 1, 2)
const spring = (dt, f = 2.1, d = 7) => (dt <= 0 ? 0 : 1 - Math.exp(-d * dt) * Math.cos(2 * Math.PI * f * dt))
const EASE = { lin: p => p, io: eIO, ios: eIOs, out: eOutCubic, in: eInCubic, expo: eOutExpo, inexpo: eInExpo, back: eOutBack }
const ROOT = "../assets/"
const IMG = n => ROOT + "cdn/" + n
const FRAMES = { "k-film": 360, "k-shot1": 96, "k-shot2": 96, "k-shot3": 96, "k-shot4": 96, "k-shot5": 96, "k-shot6": 96,
  "hd-dancer": 120, "hd-waves": 120, "hd-train": 120, "hd-aurora": 120, "hd-pool": 120, "hd-prism": 120, "hd-grass": 120,
  "dir-chase-previs-hd": 120, "dir-chase-seedance-hd": 121, "dir-encounter-previs-hd": 168, "dir-encounter-seedance-hd": 169, "dir-dialogue-previs-hd": 144, "dir-dialogue-seedance-hd": 145, "bg-saltflat": 193, "n-site": 30, "n-drift": 141, "n-assemble": 141, "n-stage": 576, "r12s": 111, "n-gallery": 30, "n-cc_macro": 30, "n-seed_grid": 30, "n-fibre": 30, "n-idea": 30, "n-cc_wide": 30, "n-dock": 30, "n-director": 30, "n-compare": 30, "n-seed_macro": 30, "n-answers": 30, "n-team": 30, "n-flochat": 30, "n-field": 54, "n-dirhero": 30, "n-ccdark": 112, "n-ccpunch": 57, "b-intro": 240, "b-30": 40, "b-wordmark": 40, "b-flo": 40, "b-cards": 40, "b-edge": 40, "b-reveal": 60, "hd-saltflat": 120, "hd-forest": 120, "hd-alley": 120 }

// key tracks: [time, value, ease, arg]. A key's ease shapes the move that ARRIVES at it (from the previous key).
// "spring" starts at the previous key's time and is not normalised (give it >= 0.8 s); "step" jumps at the key time;
// "hop" (y only) adds a parabola of height arg.
function track(K, t) {
  if (t <= K[0][0]) return K[0][1]
  let i = 0
  while (i < K.length - 1 && t >= K[i + 1][0]) i++
  const a = K[i], b = K[i + 1]
  if (!b) return a[1]
  const [ta, va] = a, [tb, vb, e = "io", arg] = b
  if (e === "step") return va
  if (e === "spring") return lerp(va, vb, spring(t - ta, arg?.f ?? 2.1, arg?.d ?? 7))
  const p = (t - ta) / (tb - ta)
  if (e === "hop") return lerp(va, vb, p) - (arg ?? 80) * 4 * p * (1 - p)
  return lerp(va, vb, EASE[e](p))
}

// ───────────────────────── DOM helpers ─────────────────────────
const stage = document.getElementById("stage")
const pending = []
const all = []
function div(parent, cls = "", html = "", style = "") {
  const e = document.createElement("div")
  e.className = cls
  if (html) e.innerHTML = html
  if (style) e.style.cssText = style
  parent.appendChild(e)
  return e
}
function scene(cls = "") { return div(stage, "scene " + cls) }
function box(parent, w, h, src, cls = "card", extra = "") {
  const e = div(parent, cls, src ? `<img class="fill" src="${src}" ${extra}>` : "")
  e.style.width = w + "px"; e.style.height = h + "px"
  e._w = w; e._h = h
  if (src) e._img = e.firstChild
  return e
}
function vbox(parent, w, h, name, cls = "card") {
  const e = box(parent, w, h, null, cls)
  const img = document.createElement("img")
  img.className = "fill"
  e.appendChild(img)
  e._v = { img, name, n: FRAMES[name] ?? 96, cur: -1, fps: name === "n-ccpunch" || name === "n-stage" || /^n-x(?!calm)/.test(name) ? 60 : /^[nb]-/.test(name) ? 30 : 24 }
  return e
}
function setVid(e, lt, startFrame = 0, loop = true) {
  const v = e._v
  // 3D plates are sampled on the output frame grid, so the sub-frame motion-blur pass never blends two plate frames (ghosting)
  if (v.fps >= 30 && window.__TC != null) lt -= (window.__T ?? 0) - window.__TC   // __TC = centre time of the output frame (set by render.mjs)
  let f = Math.floor(lt * v.fps + startFrame + 1e-4)
  f = loop ? ((f % v.n) + v.n) % v.n : clamp(f, 0, v.n - 1)
  if (f !== v.cur) {
    v.cur = f
    v.img.src = `${ROOT}frames/${v.name}/${String(f + 1).padStart(4, "0")}.jpg`
    pending.push(v.img.decode().catch(() => {}))
  }
}
// place by centre
function P(e, x, y, s = 1, o = 1, extra = "") {
  if (o <= 0.001) { e.style.visibility = "hidden"; return }
  e.style.visibility = "visible"
  e.style.transform = `translate(${x - e._w / 2}px,${y - e._h / 2}px) scale(${s}) ${extra}`
  e.style.opacity = o
}
function blur(e, b) { e.style.filter = b > 0.15 ? `blur(${b.toFixed(2)}px)` : "none" }

// headline made of per-character spans; "<i>..</i>" parts are set in Laica italic
function H(parent, html, size = 84, color = "#f5f5f7", weight = 600, extraStyle = "") {
  html = window.tr ? window.tr(html) : html
  // Chinese titles: no negative tracking (it crowds CJK), a touch of air instead, same size and weight
  if (/[\u3400-\u9fff]/.test(html)) extraStyle = extraStyle.replace(/letter-spacing:[^;"]*/g, "") + ";letter-spacing:0.02em"
  const e = div(parent, "h", "", `font-size:${size}px;color:${color};font-weight:${weight};${extraStyle}`)
  for (const part of html.split(/(<i>.*?<\/i>)/)) {
    if (!part) continue
    const it = part.startsWith("<i>")
    for (const ch of part.replace(/<\/?i>/g, "")) {
      const s = document.createElement("span")
      s.className = "ch" + (it ? " laica" : "")
      s.textContent = ch
      e.appendChild(s)
    }
  }
  e._chars = [...e.children]
  all.push(e)
  return e
}
// reveal/hide a headline at centre (x, y)
function showH(e, t, x, y, tin, tout, o = {}) {
  const st = o.stagger ?? 0.028, dur = o.dur ?? 0.7, dy = o.dy ?? 26, bl = o.blur ?? 12
  if (t < tin - 0.01 || t > tout + 0.9) { e.style.visibility = "hidden"; return }
  P(e, x, y, o.s ?? 1, 1)
  const n = e._chars.length
  e._chars.forEach((c, i) => {
    const p = eOutExpo(prog(t, tin + i * st, tin + i * st + dur))
    const q = eInCubic(prog(t, tout + i * st * 0.4, tout + i * st * 0.4 + 0.45))
    const op = p * (1 - q)
    c.style.opacity = op
    c.style.transform = `translateY(${((1 - p) * dy - q * dy * 0.7).toFixed(2)}px)`
    const b = (1 - p) * bl + q * bl
    c.style.filter = b > 0.2 ? `blur(${b.toFixed(1)}px)` : "none"
  })
}
function measureAll() {
  for (const e of all) { e._w = e.offsetWidth; e._h = e.offsetHeight }
}
// pill grows to fit its content (w is a minimum); measured with everything else at start
function pill(parent, html, w, h = 76, extra = "") {
  const e = div(parent, "pill", html, `min-width:${w}px;width:max-content;white-space:nowrap;height:${h}px;${extra}`)
  e._w = w; e._h = h; all.push(e)
  return e
}
function label(parent, text, size = 20, color = "#6e6e73", extra = "") {
  const e = div(parent, "label", text, `font-size:${size}px;color:${color};${extra}`)
  all.push(e)
  return e
}
// one bezier edge in an svg layer
function edgeLayer(parent, w = 1920, h = 1080) {
  const ns = "http://www.w3.org/2000/svg"
  const s = document.createElementNS(ns, "svg")
  s.setAttribute("class", "edge"); s.setAttribute("width", w); s.setAttribute("height", h)
  s.style.overflow = "visible"
  parent.appendChild(s)
  s._add = (stroke = "#BFC5CC", width = 2.5) => {
    const p = document.createElementNS(ns, "path")
    p.setAttribute("fill", "none"); p.setAttribute("stroke", stroke); p.setAttribute("stroke-width", width); p.setAttribute("stroke-linecap", "round")
    s.appendChild(p)
    p._set = (x1, y1, x2, y2, draw = 1, op = 1) => {
      const mx = (x1 + x2) / 2
      p.setAttribute("d", `M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`)
      const L = p.getTotalLength()
      p.style.strokeDasharray = `${L}`
      p.style.strokeDashoffset = `${L * (1 - draw)}`
      p.style.opacity = draw > 0.001 ? op : 0
    }
    return p
  }
  return s
}
function typed(full, t, a, b) { return full.slice(0, Math.round(full.length * prog(t, a, b))) }

// ───────────────────────── Flo ─────────────────────────
const C = { highlight: "#FFE3BD", body: "#7BE3C6", rim: "#009DBF", shade: "rgba(0, 40, 60, 0.18)", eye: "#0D1214", glow: "0, 157, 191" }
const fctx = document.getElementById("flo").getContext("2d")

// Flo's choreography. Positions are stage pixels (centre), R = body radius.
const FX = [], FY = [], FR = [], FA = [], EA = [], LX = [], LY = [], GLOW = [], AMP = []
const LAND = [], TAKE = [], BLINK = [], HAPPY = [], WINK = []
const OVR = [] // {a, b, fn(t, st)} position overrides (Flo riding on moving things)
function at(t, o) { // set any channels at time t
  if ("x" in o) FX.push([t, o.x, o.xe ?? o.e, o.xa])
  if ("y" in o) FY.push([t, o.y, o.ye ?? o.e, o.ya])
  if ("r" in o) FR.push([t, o.r, o.re ?? o.e, o.ra])
  if ("a" in o) FA.push([t, o.a, o.ae ?? "lin"])
  if ("ea" in o) EA.push([t, o.ea, "lin"])
  if ("lx" in o) LX.push([t, o.lx, o.le ?? "io"])
  if ("ly" in o) LY.push([t, o.ly, o.le ?? "io"])
  if ("glow" in o) GLOW.push([t, o.glow, o.ge ?? "io"])
  if ("amp" in o) AMP.push([t, o.amp, "io"])
}
// a hop from wherever Flo is at t0 to (x, y), landing at t1
function hop(t0, t1, x, y, h = 80, land = 0.3, take = 0.18) {
  FX.sort((p, q) => p[0] - q[0]); FY.sort((p, q) => p[0] - q[0])
  FX.push([t0, track(FX, t0), "step"]); FY.push([t0, track(FY, t0), "step"])
  FX.push([t1, x, "lin"]); FY.push([t1, y, "hop", h])
  LAND.push([t1, land]); if (take) TAKE.push([t0, take])
}


function finalizeFlo() {
const sortK = K => K.sort((a, b) => a[0] - b[0])
;[FX, FY, FR, FA, EA, LX, LY, GLOW, AMP].forEach(sortK)
}

function floState(t) {
  const st = {
    x: track(FX, t), y: track(FY, t), R: track(FR, t), alpha: track(FA, t), ea: track(EA, t),
    lx: track(LX, t), ly: track(LY, t), glow: track(GLOW, t), amp: track(AMP, t), sq: 0, rot: 0,
  }
  for (const o of OVR) if (t >= o.a && t < o.b) o.fn(t, st)
  // squash & stretch
  const vy = (track(FY, t + 0.008) - track(FY, t - 0.008)) / 0.016
  const vx = (track(FX, t + 0.008) - track(FX, t - 0.008)) / 0.016
  st.sq -= clamp(Math.abs(vy) / Math.max(st.R, 20) / 34, 0, 0.2)
  st.rot = clamp(vx / 9000, -0.18, 0.18)
  for (const [L, s] of LAND) if (t >= L && t < L + 1.4) st.sq += s * Math.exp(-(t - L) * 6) * Math.cos((t - L) * 2 * Math.PI * 2.3)
  for (const [T, s] of TAKE) if (t >= T - 0.16 && t < T) st.sq += s * Math.sin(Math.PI * 0.5 * prog(t, T - 0.16, T))
  st.blink = 0
  for (const b of BLINK) if (t >= b && t < b + 0.2) st.blink = Math.sin(Math.PI * (t - b) / 0.2)
  st.wink = 0
  for (const b of WINK) if (t >= b && t < b + 0.42) st.wink = Math.sin(Math.PI * (t - b) / 0.42)
  st.happy = 0
  for (const [a, b] of HAPPY) st.happy = Math.max(st.happy, prog(t, a, a + 0.08) * (1 - prog(t, b - 0.1, b)))
  return st
}

function drawFlo(t) {
  const st = floState(t)
  fctx.setTransform(1, 0, 0, 1, 0, 0)
  fctx.clearRect(0, 0, 1920, 1080)
  const { x: X, y: Y, R, alpha } = st
  if (alpha <= 0.002 || R < 0.4) return
  floVfx(t, st)
  fctx.globalAlpha = alpha
  fctx.translate(X, Y)
  fctx.rotate(st.rot)
  const time = t, seed = 3.7, amp = st.amp
  const sq = st.sq
  const breathe = 1 + Math.sin(time * 1.3) * 0.018 * amp
  const path = () => {
    fctx.beginPath()
    for (let i = 0; i <= 120; i++) {
      const a = (i / 120) * Math.PI * 2
      const n = Math.sin(a * 2 + time * 0.9 + seed) * 0.035 + Math.sin(a * 3 - time * 0.7 + seed * 2) * 0.025 + Math.sin(a * 5 + time * 1.4) * 0.012
      const r = R * breathe * (1 + n * amp)
      const x = st.lx * R * 0.06 + Math.cos(a) * r * (1 + sq)
      const y = st.ly * R * 0.05 + Math.sin(a) * r * 0.97 * (1 - sq) + R * sq * 0.5
      if (i) fctx.lineTo(x, y); else fctx.moveTo(x, y)
    }
    fctx.closePath()
  }
  // glow halo
  const g = st.glow + beatPulse(t) * 0.9
  if (g > 1.01) {
    const halo = fctx.createRadialGradient(0, R * 0.1, R * 0.6, 0, R * 0.1, R * (1.3 + g * 0.55))
    halo.addColorStop(0, `rgba(${C.glow}, ${0.22 * (g - 1)})`)
    halo.addColorStop(1, `rgba(${C.glow}, 0)`)
    fctx.fillStyle = halo
    fctx.fillRect(-R * 4, -R * 4, R * 8, R * 8)
  }
  path()
  const grad = fctx.createRadialGradient(-R * 0.35 + st.lx * R * 0.15, -R * 0.45 + st.ly * R * 0.12, R * 0.05, 0, R * 0.2, R * 1.25)
  grad.addColorStop(0, C.highlight); grad.addColorStop(0.38, C.body); grad.addColorStop(1, C.rim)
  fctx.save()
  fctx.shadowColor = `rgba(${C.glow}, ${Math.min(0.9, 0.3 * g)})`
  fctx.shadowBlur = R * 0.32 * g
  fctx.shadowOffsetY = R * 0.14
  fctx.fillStyle = grad
  fctx.fill()
  fctx.restore()
  fctx.save()
  fctx.clip()
  const shade = fctx.createLinearGradient(0, -R, 0, R)
  shade.addColorStop(0.55, "rgba(0, 40, 60, 0)"); shade.addColorStop(1, C.shade)
  fctx.fillStyle = shade; fctx.fillRect(-R * 2, -R * 2, R * 4, R * 4)
  const rim = fctx.createRadialGradient(R * 0.55, R * 0.75, 0, R * 0.55, R * 0.75, R * 0.8)
  rim.addColorStop(0, "rgba(255,255,255,0.32)"); rim.addColorStop(1, "rgba(255,255,255,0)")
  fctx.fillStyle = rim; fctx.fillRect(-R * 2, -R * 2, R * 4, R * 4)
  fctx.restore()
  // eyes
  if (st.ea > 0.01) {
    fctx.globalAlpha = alpha * st.ea
    const ex = st.lx * R * 0.32, ey = -R * 0.05 + st.ly * R * 0.26 + R * sq * 0.4
    const gap = R * 0.27, er = R * 0.085
    fctx.fillStyle = C.eye; fctx.strokeStyle = C.eye; fctx.lineWidth = er * 0.7; fctx.lineCap = "round"
    for (const side of [-1, 1]) {
      const close = Math.max(st.blink, side === 1 ? st.wink : 0)
      const open = 1 - close
      fctx.beginPath()
      if (st.happy > 0.5) {
        fctx.arc(ex + side * gap, ey + er * 0.5, er * 1.05, Math.PI * 1.15, Math.PI * 1.85)
        fctx.stroke()
      } else {
        fctx.ellipse(ex + side * gap, ey, er, Math.max(er * 0.12, er * 1.35 * open), 0, 0, Math.PI * 2)
        fctx.fill()
      }
    }
  }
  fctx.setTransform(1, 0, 0, 1, 0, 0)
  fctx.globalAlpha = 1
}



// ───────────────────────── atmosphere, grain, Flo light ─────────────────────────
const hash = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x) }
// music kick: decays after every beat (film sets window.PULSE(t) → 0..1 to gate it by section)
function beatPulse(t) {
  const gate = window.PULSE ? window.PULSE(t) : 0
  if (gate <= 0) return 0
  const ph = ((t - (window.FILM_OFFSET ?? 0)) % BEAT + BEAT) % BEAT
  return gate * Math.exp(-ph / 0.09)
}
// light trail + landing sparks around Flo (drawn under the body, additive)
function floVfx(t, st) {
  fctx.save()
  fctx.globalCompositeOperation = "lighter"
  for (let k = 1; k <= 9; k++) {
    const p = floState(t - k * 0.018)
    const d = Math.hypot(p.x - st.x, p.y - st.y)
    if (d < st.R * 0.35 || p.alpha < 0.05) continue
    const a = 0.16 * (1 - k / 10) * Math.min(1, d / (st.R * 2)) * st.alpha
    const gr = fctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.R * (1.05 - k * 0.05))
    gr.addColorStop(0, `rgba(123,227,198,${a})`); gr.addColorStop(1, "rgba(0,157,191,0)")
    fctx.fillStyle = gr
    fctx.beginPath(); fctx.arc(p.x, p.y, p.R * (1.05 - k * 0.05), 0, Math.PI * 2); fctx.fill()
  }
  for (const [L, s] of LAND) {
    const u = (t - L) / 0.95
    if (u <= 0 || u >= 1 || s < 0.18) continue
    const p0 = floState(L)
    const n = 18, by = p0.y + p0.R * 0.85
    for (let i = 0; i < n; i++) {
      const ang = (i / n) * Math.PI * 2 + hash(L * 10 + i) * 0.4
      const sp = 0.7 + hash(L * 7 + i * 3) * 0.6
      const dist = p0.R * (0.9 + 2.6 * eOutCubic(u) * sp) * (0.6 + s)
      const x = p0.x + Math.cos(ang) * dist, y = by + Math.sin(ang) * dist * 0.28 - Math.sin(Math.PI * u) * 18 * sp
      const r = Math.max(0.6, 3.2 * (1 - u) * sp)
      fctx.fillStyle = `rgba(160,240,220,${(1 - u) * 0.85 * st.alpha})`
      fctx.beginPath(); fctx.arc(x, y, r, 0, Math.PI * 2); fctx.fill()
    }
  }
  fctx.restore()
}
const actx = document.getElementById("atmo").getContext("2d")
// deep space: horizon glow, drifting dust in depth, faint receding floor grid. p = {on, glow, speed, grid}
function drawAtmo(t, p = {}) {
  // pure black; only a faint neutral dust drifting in depth
  const speed = p.speed ?? 1
  actx.setTransform(1, 0, 0, 1, 0, 0)
  actx.fillStyle = "#000"; actx.fillRect(0, 0, 1920, 1080)
  const on = p.on ?? 1
  if (on <= 0.001) return
  for (let i = 0; i < 220; i++) {
    const sx = hash(i) * 2 - 1, sy = hash(i + 999) * 2 - 1
    const z = ((hash(i + 77) - t * 0.03 * speed) % 1 + 1) % 1 + 0.02
    const x = 960 + sx * 520 / z, y = 540 + sy * 330 / z
    if (x < -10 || x > 1930 || y < -10 || y > 1090) continue
    const a = Math.pow(1 - z, 1.8) * 0.38 * on
    const r = 0.35 + (1 - z) * 1.4
    actx.fillStyle = `rgba(235,238,240,${a})`
    actx.beginPath(); actx.arc(x, y, r, 0, Math.PI * 2); actx.fill()
  }
}
const gctx = document.getElementById("grain").getContext("2d")
const noise = document.createElement("canvas"); noise.width = noise.height = 256
{
  const nc = noise.getContext("2d"), im = nc.createImageData(256, 256)
  for (let i = 0; i < im.data.length; i += 4) { const v = Math.floor(hash(i * 0.37) * 255); im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255 }
  nc.putImageData(im, 0, 0)
}
function drawGrain(t) {
  gctx.setTransform(1, 0, 0, 1, 0, 0)
  gctx.clearRect(0, 0, 1920, 1080)
  const v = gctx.createRadialGradient(960, 540, 600, 960, 540, 1200)
  v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, "rgba(0,0,0,0.4)")
  gctx.fillStyle = v; gctx.fillRect(0, 0, 1920, 1080)
  gctx.globalAlpha = 0.035
  const f = Math.floor(t * (window.GRAIN_FPS || 24))   // a film at 60 sets 60: grain drawn at 24 lands on a 2-3-2-3 cadence there and shimmers
  gctx.translate(-hash(f) * 256, -hash(f + 3) * 256)
  gctx.fillStyle = gctx.createPattern(noise, "repeat")
  gctx.fillRect(0, 0, 1920 + 256, 1080 + 256)
  gctx.globalAlpha = 1
}
