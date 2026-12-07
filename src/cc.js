// Claude Code & Codex on canvas — the film (cc-film/SCRIPT.md). Blender plates (blender/cc.py) + Liquid Glass UI (cc-glass.js, cc-cards.js).
"use strict"
const TEXMODE = new URLSearchParams(location.search).has("tex")
if (TEXMODE) {   // texture studio: scripts/cctex.mjs puts one card at a time here and photographs it; the glass is left to the 3D slab
  document.documentElement.style.background = document.body.style.background = "transparent"; document.body.classList.add("tex")
  for (const id of ["atmo", "flo", "grain", "fade"]) document.getElementById(id).style.display = "none"
  const st = div(stage, "", "", "position:absolute;left:0;top:0")
  window.TEXNAMES = Object.keys(CCK.TEX)
  window.setTex = async n => { st.innerHTML = CCK.TEX[n](); await document.fonts.ready; await Promise.all([...st.querySelectorAll("img")].map(i => i.decode().catch(() => {}))); return true }
}
else {
// ════════════════════ timeline: the score at 144.56 BPM. The band comes in at T0; the chorus at bar 24; the song breaks for one bar at 32 ════════════════════
const T0 = 7.16, BAR = 4 * BEAT, B = b => T0 + b * BAR
window.DURATION = B(45) + 2.2
window.GRAIN_FPS = 60   // the grain changes on every frame of a 60 fps film
Object.assign(FRAMES, { "n-xhook": 430, "n-xcards": 220, "n-xdive": 200, "n-xsite": 300, "n-xlight": 400, "n-xplug": 300, "n-xout": 600, "n-xpond": 996, "n-xcalm": 1 })   // every 3D plate at 60 fps — the loop under the 2D passages too (rendered at 30, motion-interpolated to 60: at 30 its rings stepped under the moving glass)
const SCENES = []
const addScene = (a, b, el, update) => SCENES.push({ a, b, el, update })
const plate = (el, name) => { const e = vbox(el, 1920, 1080, name, "abs"); e.style.borderRadius = "0"; e.style.boxShadow = "none"; e.style.background = "#000"; return e }
const box2 = (el, w, h, html = "", css = "") => { const e = div(el, "abs", html, `width:${w}px;height:${h}px;${css}`); e._w = w; e._h = h; return e }
/** How high the rings run at time t: still until the build before the chorus, full through it, still again after (as SWELL in blender/cc.py). */
const SWELL = t => { const b = (t - T0) / BAR, s = u => (u = clamp(u), u * u * (3 - 2 * u)); return s((b - 20) / 4) * (1 - s((b - 31) / 3)) }
/** Under the 2D passages: the rotunda from above, dimmed and soft — at rest, and around the chorus its rings leaving the running Mac on every downbeat (a seamless ten-bar loop). */
const pond = el => {
  const calm = plate(el, "n-xcalm"), wave = plate(el, "n-xpond")
  return (t, a, o = 0.5) => { const k = o * prog(t, a, a + 0.35); P(calm, 960, 540, 1.04, k); setVid(calm, 0, 0, false); blur(calm, 6); P(wave, 960, 540, 1.04, k * SWELL(t)); setVid(wave, t - T0, 0, true); blur(wave, 6) }
}

// ── supers, after Apple's films: one size, semibold and tight; a second thought in grey; words drift up out of a soft blur
const CJK = /[㐀-鿿　-〿＀-￯]/
/** A super: html may hold <g>…</g> for the grey part. */
function sup(el, html, size = 50) {
  html = window.tr ? window.tr(html) : html
  const e = div(el, "sup" + (CJK.test(html) ? " zh" : ""), "", `font-size:${size}px`)
  for (const part of html.split(/(<g>.*?<\/g>)/)) {
    if (!part) continue
    const grey = part.startsWith("<g>"), text = part.replace(/<\/?g>/g, "")
    for (const w of text.match(/[㐀-鿿　-〿＀-￯]|[^\s㐀-鿿　-〿＀-￯]+\s*|\s+/g) ?? []) {
      const s = document.createElement("span"); s.className = "w" + (grey ? " g" : ""); s.textContent = w; e.appendChild(s)
    }
  }
  e._words = [...e.children]; all.push(e); return e
}
/** Reveal a super centred on (x, y) at tin, word by word; it leaves all at once at tout. */
function showS(e, t, x, y, tin, tout, o = {}) {
  if (t < tin - 0.01 || t > tout + 0.6) { e.style.visibility = "hidden"; return }
  P(e, x, y, 1, 1)
  const st = o.stagger ?? 0.075, dur = o.dur ?? 0.85, q = eInCubic(prog(t, tout, tout + 0.45))
  e._words.forEach((w, i) => {
    const p = eOutCubic(prog(t, tin + i * st, tin + i * st + dur))
    w.style.opacity = p * (1 - q)
    w.style.transform = `translateY(${((1 - p) * 16).toFixed(2)}px)`
    const b = (1 - p) * 10 + q * 8; w.style.filter = b > 0.2 ? `blur(${b.toFixed(1)}px)` : "none"
  })
}
const LOW = 948, HIGH = 132   // where supers sit: the lower third over footage, the top over UI
const scrim = (el, where = "bottom") => box2(el, 1920, 420, "", `background:linear-gradient(${where === "bottom" ? "0deg" : "180deg"},rgba(0,0,0,.62),rgba(0,0,0,.28) 45%,transparent)`)
const showScrim = (e, t, a, b, where = "bottom") => P(e, 960, where === "bottom" ? 870 : 210, 1, prog(t, a - 0.3, a + 0.2) * (1 - prog(t, b, b + 0.4)))

// ── Liquid Glass pieces of the film
const enter = (t, a, b, k = 0.45) => ({ p: spring(t - a, 1.6, 8), o: prog(t, a, a + 0.25) * (1 - prog(t, b - k, b)) })
/** A Live Activity at the top of the frame: what the agent is doing right now. */
function island(el, w = 700) {
  const e = LG.surface(el, w, 80, 40)
  return (t, a, b, agent, title, sub, right, ring) => {
    const { p, o } = enter(t, a, b)
    e.innerHTML = `<div style="display:flex;align-items:center;gap:14px;height:100%;padding:0 16px 0 14px">${LG.icon(agent, 52)}
      <div style="display:flex;flex-direction:column;gap:5px;min-width:0"><b style="font:600 19px/1 var(--display);letter-spacing:-.01em;white-space:nowrap">${title}</b><span style="font:400 15px/1 var(--ui);color:rgba(245,245,247,.6);white-space:nowrap">${sub}</span></div>
      <span style="margin-left:auto;display:flex;align-items:center;gap:12px;font:500 17px/1 var(--ui);color:rgba(245,245,247,.75);font-variant-numeric:tabular-nums">${right}${ring}</span></div>`
    P(e, 960, 84 - (1 - Math.min(p, 1)) * 26, 0.94 + 0.06 * p, o)
  }
}
const mmss = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`

// ════════════════════ 0 · the hook: straight down on one Mac as light crosses its lid; then up and back, until the whole rotunda stands in the frame ════════════════════
{
  const el = scene(), pl = plate(el, "n-xhook"), sh = scrim(el)
  const l1 = sup(el, "In the cloud, a Mac is waiting."), l2 = sup(el, "<g>For your next task.</g>")
  addScene(0, T0, el, t => {
    P(pl, 960, 540, 1, 1); setVid(pl, t, 0, false); showScrim(sh, t, 1.6, T0 - 0.3)
    showS(l1, t, 960, LOW - 34, 1.9, T0 - 0.35); showS(l2, t, 960, LOW + 30, 4.2, T0 - 0.35)
  })
}

// ════════════════════ 1 · the three agents: their icons land on the downbeat, then the room comes into focus behind their glass cards ════════════════════
{
  const el = scene(), pl = plate(el, "n-xcards"), sh = scrim(el)
  const ic = ["cc", "codex", "antigravity"].map(a => box2(el, 220, 290, `<div style="display:flex;flex-direction:column;align-items:center;gap:24px">${LG.icon(a, 200, 1)}<b style="font:600 30px/1 var(--display);letter-spacing:-.015em;color:#F5F5F7;white-space:nowrap">${a === "antigravity" ? "Gemini" : CCK.AGENTS[a].name}</b></div>`))
  const sweep = box2(el, 1000, 360, "", "background:linear-gradient(105deg,transparent 35%,rgba(255,255,255,.28) 50%,transparent 65%);mix-blend-mode:overlay;border-radius:60px")
  const l1 = sup(el, "Claude Code, Codex and Gemini."), l2 = sup(el, "<g>Now on your canvas.</g>")
  addScene(B(0), B(2), el, t => {
    const focus = eIO(prog(t, B(1) - 0.25, B(1) + 0.35))
    P(pl, 960, 560, 1.0 + 0.04 * (1 - focus), lerp(0.4, 1, focus) * prog(t, B(0), B(0) + 0.2)); setVid(pl, t - B(0) + 0.3, 0, false); blur(pl, 22 * (1 - focus))
    ic.forEach((e, i) => {
      const s = spring(t - (B(0) + i * 0.09), 1.5, 7.5), out = eIO(prog(t, B(1) - 0.3, B(1) + 0.2))
      P(e, 960 + (i - 1) * 290 * (1 + 0.15 * out), 470 - 40 * out, (0.7 + 0.3 * s) * (1 - 0.2 * out), clamp(s * 1.6) * (1 - out))
    })
    P(sweep, lerp(380, 1540, prog(t, B(0) + 0.35, B(0) + 1.25)), 430, 1, (prog(t, B(0) + 0.3, B(0) + 0.5) * (1 - prog(t, B(0) + 1.05, B(0) + 1.25))) * (1 - focus))
    showScrim(sh, t, B(0) + 0.1, B(2) - 0.3)
    showS(l1, t, 960, LOW - 34, B(0) + 0.25, B(2) - 0.35); showS(l2, t, 960, LOW + 30, B(1), B(2) - 0.35)
  })
}

// ════════════════════ 2 · the ask: type it, @ the cards, send ════════════════════
const NODE_S = 1300 / 760
{
  const el = scene(), bg = pond(el), ed = edgeLayer(el)
  const SRC = ["src-film", "src-stills", "src-cast"].map((k, i) => { const e = box2(el, 420, 314, CCK.MEDIA[k]()); e._y = 300 + i * 250; e._edge = ed._add("rgba(255,255,255,.55)", 2); return e })
  const node = box2(el, 760, 430)
  const l1 = sup(el, "@ anything on your canvas."), l2 = sup(el, "<g>That's the brief.</g>")
  const R = CCK.RUNS.a1, chipT = [B(3.0), B(3.17), B(3.34)], SEND = B(3.5)
  addScene(B(2), B(4), el, t => {
    bg(t, B(2), 0.42)
    const k = eIO(prog(t, SEND, B(3.96))), nx = lerp(1220, 960, k), ns = lerp(1.3, NODE_S, k), nIn = eOutExpo(prog(t, B(2), B(2) + 0.5))
    const n = chipT.filter(c => t >= c).length
    node.innerHTML = t >= B(3.62) ? CCK.diveCard(t) : CCK.agentCard({ ...R, status: t >= SEND ? "running" : "ready", lines: [], prompt: typed(R.prompt, t, B(2.15), B(2.85)), chips: R.chips.slice(0, n), t,
      chipScale: chipT.map(c => 1 + 0.25 * Math.max(0, 1 - (t - c) * 6)), caret: t < SEND && Math.floor(t * 3) % 2, send: t < SEND, foot: t >= SEND ? "0:00" : "" })
    P(node, nx, 560 + (1 - nIn) * 40, ns * (1 + 0.025 * Math.max(0, 1 - Math.abs(t - SEND) * 7)), nIn)
    SRC.forEach((e, i) => {
      const s = spring(t - (B(2) + 0.08 * i), 2.0, 7.5), x = 330 - 760 * k
      P(e, x, e._y, 0.78 * (0.7 + 0.3 * s), clamp(s * 1.5) * (1 - k))
      e._edge._set(x + 164, e._y, nx - 380 * ns, 560 + (i - 1) * 18, eOutCubic(prog(t, chipT[i] - 0.3, chipT[i])), (1 - k) * 0.8)
    })
    showS(l1, t, 960, HIGH - 30, B(2.3), SEND - 0.05); showS(l2, t, 960, HIGH + 34, B(2.9), SEND - 0.05)
  })
}

// ════════════════════ 3 · through the glass, down to its own Mac ════════════════════
{
  const el = scene(), pl = plate(el, "n-xdive"), sh = scrim(el), ghost = box2(el, 760, 430)
  const l1 = sup(el, "Every task gets its own Mac."), l2 = sup(el, "<g>A real one, in the cloud.</g>")
  addScene(B(4), B(6), el, t => {
    P(pl, 960, 540, 1, 1); setVid(pl, t - B(4), 0, false)
    ghost.innerHTML = t < B(4) + 0.25 ? CCK.diveCard(t) : ""; P(ghost, 960, 540, NODE_S, 1 - prog(t, B(4), B(4) + 0.22))   // the 2D card dissolves into its 3D twin
    showScrim(sh, t, B(4.8), B(6) - 0.3)
    showS(l1, t, 960, LOW - 34, B(4.85), B(6) - 0.35); showS(l2, t, 960, LOW + 30, B(5.3), B(6) - 0.35)
  })
}

// ════════════════════ 4 · it builds the site and checks it ════════════════════
{
  const el = scene(), pl = plate(el, "n-xsite"), sh = scrim(el), I_ = island(el)
  const l1 = sup(el, "It builds the site."), l2 = sup(el, "<g>Then checks its own work.</g>")
  addScene(B(6), B(9), el, t => {
    P(pl, 960, 540, 1, 1); setVid(pl, t - B(6), 0, false)
    const step = t < B(7.4) ? "Writing the site" : t < B(8.3) ? "Laying out the gallery" : "Checking desktop and phone", el_ = 42 + 300 * prog(t, B(6), B(9))
    I_(t, B(6.1), B(9), "cc", tr(step), "Claude Code · Opus 5.5", mmss(el_), LG.sym.ring(30, prog(t, B(6.1), B(9) - 0.2), CCK.AMBER))
    showScrim(sh, t, B(6.4), B(9) - 0.3)
    showS(l1, t, 960, LOW - 34, B(6.5), B(9) - 0.35); showS(l2, t, 960, LOW + 30, B(7.3), B(9) - 0.35)
  })
}

// ════════════════════ 5 · it drives Blender: wireframe → clay → render ════════════════════
{
  const el = scene(), pl = plate(el, "n-xlight"), sh = scrim(el)
  const seg = LG.surface(el, 540, 60, 30), thumb = document.createElement("i")
  thumb.style.cssText = "position:absolute;top:6px;height:48px;width:172px;border-radius:999px;background:rgba(255,255,255,.2);box-shadow:inset 0 1px 1px rgba(255,255,255,.45),inset 0 0 0 .6px rgba(255,255,255,.18)"
  const segRow = document.createElement("div"); segRow.style.cssText = "display:flex;height:100%;padding:6px;font:500 18px/1 var(--ui)"
  seg.append(thumb, segRow)
  const l1 = sup(el, "It even drives Blender.")
  const S = [["Wireframe", 0], ["Clay", 62 / 30], ["Render", 112 / 30]]
  addScene(B(9), B(13), el, t => {
    const u = t - B(9)
    P(pl, 960, 540, 1, 1); setVid(pl, u, 0, false)
    const cur = S.filter(([, a]) => u >= a).length - 1, at = S[Math.max(cur, 0)][1], mv = eIO(prog(u, at, at + 0.4)), from = Math.max(cur - 1, 0)
    thumb.style.left = `${6 + 176 * lerp(from, cur, cur ? mv : 1)}px`
    segRow.innerHTML = S.map(([n], i) => `<span style="flex:1;display:flex;align-items:center;justify-content:center;gap:8px;${i === cur ? "color:#F5F5F7" : "color:rgba(245,245,247,.55)"}">${i < cur ? LG.sym.check(17) : ""}${tr(n)}</span>`).join("")
    const { p, o } = enter(t, B(9.1), B(13)); P(seg, 960, 84 - (1 - Math.min(p, 1)) * 24, 0.95 + 0.05 * p, o)
    showScrim(sh, t, B(10), B(13) - 0.3)
    showS(l1, t, 960, LOW, B(10.1), B(13) - 0.35)
  })
}

// ════════════════════ 6 · more power, mid-run: a GPU slides out of the wall, and light runs across the floor to the Mac ════════════════════
{
  const el = scene(), pl = plate(el, "n-xplug"), sh = scrim(el)
  const ban = LG.surface(el, 720, 98, 30), PLUG = B(13) + 105 / 30   // the plate's frame 106: the current reaches the Mac
  const l1 = sup(el, "Need more power?"), l2 = sup(el, "<g>Plug in a GPU. Mid-run.</g>")
  addScene(B(13), B(16), el, t => {
    P(pl, 960, 540, 1, 1); setVid(pl, t - B(13), 0, false)
    const on = t >= PLUG
    ban.innerHTML = `<div style="display:flex;align-items:center;gap:16px;height:100%;padding:0 22px 0 18px">
      <div class="tile" style="width:58px;height:58px;background:radial-gradient(120% 120% at 50% 30%,#A6DB45,#76B900 50%,#4A7600)">${LG.sym.gpu(34)}</div>
      <div style="display:flex;flex-direction:column;gap:6px"><b style="font:600 20px/1 var(--display);letter-spacing:-.01em">${tr(on ? "RTX PRO 6000 connected" : "Connecting RTX PRO 6000")}</b><span style="font:400 16px/1 var(--ui);color:rgba(245,245,247,.62)">${tr("96 GB · added to this run")}</span></div>
      <span style="margin-left:auto">${on ? LG.sym.check(26) : LG.sym.spin(26, t, "#9BD13C")}</span></div>`
    const { p, o } = enter(t, B(13) + 1.0, B(16) - 0.2), pop = on ? 1 + 0.04 * Math.exp(-(t - PLUG) * 9) : 1; P(ban, 960, 96 - (1 - Math.min(p, 1)) * 60, (0.96 + 0.04 * p) * pop, o)
    showScrim(sh, t, B(13.2), B(16) - 0.3)
    showS(l1, t, 960, LOW - 34, B(13.25), B(16) - 0.35); showS(l2, t, 960, LOW + 30, B(14.1), B(16) - 0.35)
  })
}

// ════════════════════ 7 · what it buys: the same render, before and after ════════════════════
{
  const el = scene(), bg = pond(el)
  const W = 1000, card = LG.surface(el, W, 400, 44)
  const big = box2(el, 520, 330, "", "display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px")
  const l1 = sup(el, "The same render."), l2 = sup(el, "<g>Ten times faster.</g>")
  const MAC = 22 * 60 + 10, GPU = 133, RUN = 2.2   // seconds for 120 frames on the cloud Mac mini and with the RTX PRO 6000: 10×, the low end of the Hyperstation's "renders 10–20× faster"; RUN = how long the race takes on screen
  const row = (icon, name, sub, f, time, done, c) => `<div style="display:grid;grid-template-columns:60px 300px 1fr 120px;align-items:center;gap:18px;height:92px">
      ${icon}<div style="display:flex;flex-direction:column;gap:6px"><b style="font:600 22px/1 var(--display);letter-spacing:-.01em">${name}</b><span style="font:400 16px/1 var(--ui);color:rgba(245,245,247,.55)">${sub}</span></div>
      <div style="height:14px;border-radius:7px;background:rgba(255,255,255,.1);box-shadow:inset 0 1px 1px rgba(0,0,0,.25);overflow:hidden"><i style="display:block;height:100%;width:${(f * 100).toFixed(2)}%;border-radius:7px;background:${c};box-shadow:0 0 18px ${c}"></i></div>
      <span style="display:flex;align-items:center;justify-content:flex-end;gap:8px;font:500 22px/1 var(--display);font-variant-numeric:tabular-nums;color:${done ? "#F5F5F7" : "rgba(245,245,247,.7)"}">${done ? LG.sym.check(22) : ""}${time}</span></div>`
  addScene(B(16), B(19), el, t => {
    bg(t, B(16), 0.42)
    const go = B(16) + 0.55, u = clamp((t - go) / RUN), gpu = u, mac = u * GPU / MAC
    card.innerHTML = `<div style="padding:30px 36px 0;display:flex;align-items:center;gap:14px">${LG.icon("cc", 44)}<div style="display:flex;flex-direction:column;gap:5px"><b style="font:600 22px/1 var(--display)">${tr("Rendering the turntable")}</b><span style="font:400 16px/1 var(--ui);color:rgba(245,245,247,.55)">${tr("Blender · 120 frames · 1080p")}</span></div></div>
      <div style="padding:22px 36px 0">${row(`<div class="tile" style="width:52px;height:52px;background:linear-gradient(160deg,#5A5A60,#2C2C30)">${LG.sym.mac(32, "#fff")}</div>`, tr("Cloud Mac"), "Mac mini", mac, mmss(mac * MAC), false, "rgba(245,245,247,.75)")}
      <div class="sep" style="margin:0 0 0 78px"></div>${row(`<div class="tile" style="width:52px;height:52px;background:linear-gradient(160deg,#9BD13C,#76B900 55%,#4E7D00)">${LG.sym.gpu(32)}</div>`, tr("+ RTX PRO 6000"), "96 GB", gpu, mmss(gpu * GPU), gpu >= 1, "#9BD13C")}</div>`
    const { p, o } = enter(t, B(16) + 0.05, B(19) - 0.1); P(card, 700, 560 + (1 - Math.min(p, 1)) * 30, 0.96 + 0.04 * p, o)
    const hit = go + RUN + 0.15, s = spring(t - hit, 1.4, 7)
    big.innerHTML = `<div style="font:600 200px/1 var(--display);letter-spacing:-.05em;background:linear-gradient(180deg,#FFD3B0,#FF8A4C 55%,#F2541D);-webkit-background-clip:text;color:transparent;padding:0 10px">10×</div><div style="font:600 34px/1 var(--display);letter-spacing:-.015em;color:#F5F5F7">${tr("faster")}</div>`
    P(big, 1500, 545, 0.85 + 0.15 * s, clamp(s * 1.6) * (1 - prog(t, B(19) - 0.4, B(19) - 0.05))); blur(big, (1 - clamp(s)) * 14)
    showS(l1, t, 960, LOW - 34, B(16.4), B(19) - 0.35); showS(l2, t, 960, LOW + 30, hit + 0.1, B(19) - 0.35)
  })
}

// ════════════════════ 8 · Codex cuts the trailer — and keeps going with the tab closed ════════════════════
{
  const el = scene(), bg = pond(el), I_ = island(el)
  const pv = LG.surface(el, 700, 404, 36), vid = vbox(pv, 680, 384, "k-film", "abs"); vid.style.borderRadius = "27px"; vid.style.boxShadow = "none"
  const ttl = box2(pv, 680, 384, `<div style="font:600 15px/1 var(--ui);letter-spacing:.32em;color:rgba(255,255,255,.75)">A SHORT FILM</div><div style="font:600 76px/1.05 var(--display);letter-spacing:-.035em">The Keeper</div>`, "border-radius:27px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;background:rgba(0,0,0,.42);color:#fff")
  const track = LG.surface(el, 1420, 132, 36)
  const N = 9, W = [140, 104, 176, 120, 160, 112, 188, 132, 150], CL = W.map((w, i) => { const e = box(el, w, 92, `${ROOT}frames/k-film/${String(20 + i * 38).padStart(4, "0")}.jpg`); e.style.borderRadius = "16px"; e.style.boxShadow = "inset 0 0 0 .6px rgba(255,255,255,.2),0 8px 18px -8px rgba(0,0,0,.6)"; e._w = w; e._h = 92; return e })
  const head = box2(el, 3, 120, "", "background:#fff;border-radius:2px;box-shadow:0 0 14px rgba(255,255,255,.8)")
  const total = W.reduce((a, b) => a + b, 0) + 8 * (N - 1), X0 = 960 - total / 2, TY = 760
  const l1 = sup(el, "It runs for hours on its own."), l2 = sup(el, "<g>Close the tab.</g>")
  addScene(B(19), B(22), el, t => {
    bg(t, B(19), 0.42)
    const pin = eOutExpo(prog(t, B(19), B(19) + 0.5))
    P(pv, 960, 420 + (1 - pin) * 30, 0.95 + 0.05 * pin, pin); P(vid, 350, 202, 1, 1); setVid(vid, (t - B(19)) * 2.2, 20, true)
    P(ttl, 350, 202, 1, prog(t, B(20.75), B(21.0)) * (1 - prog(t, B(21.5), B(21.7))))
    P(track, 960, TY, 1, pin * 0.95)
    let x = X0
    CL.forEach((e, i) => {   // the cut: one clip lands on every half-beat
      const a = B(19.4) + i * BEAT * 0.5, s = spring(t - a, 2.2, 8)
      P(e, x + e._w / 2, TY - (1 - clamp(s)) * 200, 0.6 + 0.4 * s, t >= a ? clamp(s * 2) : 0); x += e._w + 8
    })
    const ph = prog(t, B(20.7), B(21.9)); P(head, X0 + total * ph, TY, 1, prog(t, B(20.6), B(20.7)))
    const step = t < B(20.7) ? "Picking the moments" : t < B(21.6) ? "Titles, music, fades" : "Saved trailer.mp4"
    I_(t, B(19.1), B(22), "codex", tr(step), "Codex · GPT-6.2 Astra", t < B(21.6) ? tr("Tab closed") : "", t < B(21.6) ? LG.sym.spin(28, t, "#F5F5F7") : LG.sym.check(28))
    showS(l1, t, 960, LOW + 16 - 34, B(19.6), B(22) - 0.35); showS(l2, t, 960, LOW + 16 + 30, B(20.6), B(22) - 0.35)
  })
}

// ════════════════════ 9 · back out: results land, the launch runs on one canvas ════════════════════
{
  const el = scene(), pl = plate(el, "n-xout"), sh = scrim(el)
  const a = sup(el, "Everything lands right on your canvas."), b1 = sup(el, "One canvas."), b2 = sup(el, "<g>A whole launch team.</g>")
  addScene(B(22), B(28), el, t => {
    P(pl, 960, 540, 1, 1); setVid(pl, t - B(22), 0, false)
    showScrim(sh, t, B(23), B(28) - 0.3)
    showS(a, t, 960, LOW, B(23.1), B(25.4)); showS(b1, t, 960, LOW - 34, B(25.9), B(28) - 0.35); showS(b2, t, 960, LOW + 30, B(26.4), B(28) - 0.35)
  })
}

// ════════════════════ 10–14 · the ending, one unbroken passage over the rotunda: what else it makes, drifting past → the full Claude Code, Codex and Gemini with
// their newest models → each on its own Mac, with an RTX PRO 6000 → up to 95% off → flowith. One background throughout, and every change a dissolve: nothing cuts ════════════════════
{
  const el = scene(), black = box2(el, 1920, 1080, "", "background:#000"), bg = pond(el)
  const CW = 1040, CH = 600, pal = ["#0A84FF", "#FF9F0A", "#30D158", "#FF375F", "#BF5AF2"]
  const win = (agent, name, note, inner) => { const e = LG.surface(el, CW, CH, 46); e.innerHTML = `<div style="height:76px;display:flex;align-items:center;gap:14px;padding:0 22px">${LG.icon(agent, 40)}<b style="font:600 22px/1 var(--display);letter-spacing:-.01em">${tr(name)}</b>
      <span class="cap" style="margin-left:auto">${LG.sym.check(16)}${tr(note)}</span></div><div class="body" style="position:absolute;left:14px;right:14px;top:76px;bottom:14px;border-radius:32px;overflow:hidden;background:rgba(0,0,0,.28);box-shadow:inset 0 0 0 .6px rgba(255,255,255,.08)">${inner}</div>`; return e }
  const CASES = [
    (() => { const e = win("cc", "Mini game", "game.html", `<div style="position:absolute;inset:0;background:linear-gradient(180deg,#0B1B33,#1C3157)"></div><div class="sc" style="position:absolute;right:26px;top:22px;font:600 24px/1 var(--display);font-variant-numeric:tabular-nums"></div>
        <img class="cat" src="${IMG("char-kitten.webp")}" style="position:absolute;bottom:0;width:170px;height:170px;object-fit:cover;object-position:50% 20%;border-radius:50% 50% 0 0">${Array.from({ length: 6 }, () => `<span class="fish" style="position:absolute;font-size:50px">🐟</span>`).join("")}`)
      const cat = e.querySelector(".cat"), fish = [...e.querySelectorAll(".fish")], sc = e.querySelector(".sc")
      e._up = u => { cat.style.left = 420 + 290 * Math.sin(u * 7) + "px"; fish.forEach((f, i) => { f.style.left = 80 + i * 160 + "px"; f.style.top = ((u * 760 + i * 180) % 700) - 80 + "px"; f.style.transform = `rotate(${90 + 20 * Math.sin(u * 9 + i)}deg)` }); sc.textContent = "SCORE " + String(Math.floor(40 + u * 90)).padStart(4, "0") }; return e })(),
    (() => { const e = win("codex", "Data report", "4 charts", `<div style="padding:28px 32px;font-family:var(--ui)"><div style="font:600 28px/1 var(--display)">Sales report</div><div style="font-size:17px;color:rgba(245,245,247,.55);margin-top:8px">sales.csv · 12,480 rows</div>
        <div style="display:grid;grid-template-columns:1.3fr 1fr;gap:16px;margin-top:22px"><div class="bars" style="height:170px;border-radius:22px;background:rgba(255,255,255,.06);display:flex;align-items:flex-end;gap:12px;padding:18px"></div>
        <div style="height:170px;border-radius:22px;background:rgba(255,255,255,.06);display:flex;align-items:center;justify-content:center"><div class="donut" style="width:120px;height:120px;border-radius:50%"></div></div>
        <div style="height:150px;border-radius:22px;background:rgba(255,255,255,.06);padding:10px"><svg viewBox="0 0 400 150" width="100%" height="100%"><path class="ln" d="M10 130 L70 104 L130 114 L190 72 L250 82 L310 38 L390 20" fill="none" stroke="#64D2FF" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1"/></svg></div>
        <div style="height:150px;border-radius:22px;background:rgba(255,255,255,.06);padding:22px 26px"><div style="font-size:16px;color:rgba(245,245,247,.55)">Revenue, Q3</div><div class="kpi" style="font:600 56px/1.1 var(--display);letter-spacing:-.03em;margin-top:6px"></div><div style="font-size:17px;color:#30D158">▲ 18.4% vs Q2</div></div></div></div>`)
      const bars = e.querySelector(".bars"), dn = e.querySelector(".donut"), ln = e.querySelector(".ln"), kpi = e.querySelector(".kpi"), HB = [40, 62, 48, 80, 66, 92, 74, 100]
      e._up = u => { const k = eOutCubic(clamp(u / 0.6)); bars.innerHTML = HB.map((h, i) => `<i style="flex:1;height:${h * eOutCubic(clamp((u - i * 0.03) / 0.45))}%;border-radius:7px;background:${i === 7 ? "#64D2FF" : "rgba(255,255,255,.18)"}"></i>`).join("")
        dn.style.background = `conic-gradient(#FF9F0A ${k * 150}deg,#64D2FF ${k * 150}deg ${k * 270}deg,rgba(255,255,255,.14) ${k * 270}deg)`; dn.style.mask = dn.style.webkitMask = "radial-gradient(circle,transparent 40px,#000 41px)"
        ln.style.strokeDashoffset = 1 - k; kpi.textContent = "$" + (1.24 * k).toFixed(2) + "M" }; return e })(),
    (() => { const e = win("cc", "Slides", "10 slides", Array.from({ length: 10 }, (_, i) => `<div class="sl" style="position:absolute;left:50%;top:50%;width:290px;height:164px;margin:-82px 0 0 -145px;border-radius:18px;background:#F5F5F7;color:#1D1D1F;padding:18px 20px;box-shadow:0 20px 40px rgba(0,0,0,.45);font-family:var(--ui)">
        <i style="display:block;width:40px;height:6px;border-radius:3px;background:${pal[i % 5]}"></i><div style="font:600 21px/1 var(--display);margin-top:14px">${["Research", "The market", "Who buys", "Why now", "Product", "Pricing", "Plan", "Team", "Numbers", "Ask"][i]}</div>${[90, 70, 80].map(w => `<i style="display:block;height:6px;width:${w}%;background:#dcdce1;border-radius:3px;margin-top:10px"></i>`).join("")}<span style="position:absolute;right:14px;bottom:10px;font-size:13px;color:#86868B">${i + 1}</span></div>`).join(""))
      const S = [...e.querySelectorAll(".sl")]
      e._up = u => S.forEach((s, i) => { const k = eOutExpo(clamp((u - i * 0.035) / 0.45)), c = i % 5, r = Math.floor(i / 5); s.style.transform = `translate(${lerp(0, (c - 2) * 192, k)}px,${lerp(0, (r - 0.5) * 220, k)}px) rotate(${lerp((i - 5) * 5, (c - 2) * -1.5, k)}deg) scale(${lerp(1, 0.6, k)})`; s.style.zIndex = 10 - i }); return e })(),
    (() => { const e = win("codex", "Batch images", "60 crops", `<div style="position:absolute;inset:26px 28px 78px;display:grid;grid-template-columns:repeat(5,1fr);gap:10px">${Array.from({ length: 20 }, (_, i) => `<div style="position:relative;border-radius:14px;overflow:hidden;background:rgba(255,255,255,.06)"><img src="${IMG("img-product.webp")}" style="width:100%;height:100%;object-fit:cover;filter:hue-rotate(${i * 18}deg) saturate(1.1)"><i class="cr" style="position:absolute;left:50%;top:50%;box-shadow:0 0 0 400px rgba(0,0,0,.5),inset 0 0 0 2px #fff;border-radius:6px"></i></div>`).join("")}</div>
        <div class="sz" style="position:absolute;left:28px;right:28px;bottom:22px;display:flex;gap:10px;font-family:var(--ui)"></div>`)
      const CR = [...e.querySelectorAll(".cr")], sz = e.querySelector(".sz"), SZ = [["Shop 1:1", 80, 80], ["Instagram 4:5", 70, 88], ["Banner 16:9", 140, 79]]
      e._up = u => { const f = clamp(u / 0.8) * 2.999, i = Math.floor(f), k = eIO(f - i), [, w0, h0] = SZ[Math.max(0, i - 1)], [, w1, h1] = SZ[i], w = lerp(i ? w0 : 140, w1, k), h = lerp(i ? h0 : 92, h1, k)
        CR.forEach(c => { c.style.width = w + "px"; c.style.height = h + "px"; c.style.margin = `${-h / 2}px 0 0 ${-w / 2}px` })
        sz.innerHTML = SZ.map(([n], j) => `<span class="cap" style="${j === i ? "background:#F5F5F7;color:#1D1D1F" : ""}">${n}</span>`).join("") + `<span style="margin-left:auto;align-self:center;font:500 18px/1 var(--display);font-variant-numeric:tabular-nums;color:rgba(245,245,247,.6)">${Math.min(60, Math.floor(u / 0.8 * 60))} / 60</span>` }; return e })(),
    (() => { const rows = ["Northlight", "Framewise", "Kiln", "Parallel", "Motif", "Halcyon", "Tessera", "Verso", "Lumen"], e = win("antigravity", "Web research", "10 sites compared", `<div style="padding:22px 34px;font:400 20px/1 var(--ui)"><div style="display:grid;grid-template-columns:2fr 1fr 1fr 1fr;color:rgba(245,245,247,.5);font-size:15px;letter-spacing:.06em;padding-bottom:12px;border-bottom:.6px solid rgba(255,255,255,.14)"><span>PRODUCT</span><span>FREE</span><span>PRO</span><span>TEAM</span></div>
        ${rows.map((n, i) => `<div class="rw" style="display:grid;grid-template-columns:2fr 1fr 1fr 1fr;height:46px;align-items:center;border-bottom:.6px solid rgba(255,255,255,.07)"><b style="font-weight:500">${n}</b><span style="color:rgba(245,245,247,.6)">${i % 3 ? "Yes" : "—"}</span><span>$${[12, 15, 20, 9, 24, 18, 10, 16, 29][i]}</span><span>$${[30, 39, 49, 25, 60, 45, 28, 40, 79][i]}</span></div>`).join("")}</div>`)
      const RW = [...e.querySelectorAll(".rw")]
      e._up = u => RW.forEach((r, i) => { const k = eOutExpo(clamp((u - i * 0.055) / 0.25)); r.style.opacity = k; r.style.transform = `translateX(${(1 - k) * 40}px)` }); return e })(),
    (() => { const e = win("cc", "3D & render", "turntable.mp4", ""); const v = vbox(e.querySelector(".body"), CW - 28, CH - 90, "n-xlight", "abs"); v.style.borderRadius = "0"; v.style.boxShadow = "none"; e._up = u => { P(v, (CW - 28) / 2, (CH - 90) / 2, 1.06, 1); setVid(v, u * 1.6, 304, false) }; return e })(),
  ]
  const l1 = sup(el, "If code can make it,"), l2 = sup(el, "<g>hand it over.</g>")
  const COLS = [["cc", "Claude Code", ["Fable 5.2", "Fable 5.1", "Opus 5.5", "Sonnet 5.5"]], ["codex", "Codex", ["GPT-6 Astra", "GPT-6.2 Astra", "GPT-6 Luna"]], ["antigravity", "Gemini", ["Gemini 4 Carbon", "Gemini 4 Neon", "Gemini 4 Hydrogen"]]]
  const heads = COLS.map(([a, n]) => box2(el, 300, 170, `<div style="display:flex;flex-direction:column;align-items:center;gap:20px">${LG.icon(a, 110, 1)}<b style="font:600 30px/1 var(--display);letter-spacing:-.015em;color:#F5F5F7;white-space:nowrap">${n}</b></div>`))
  const chips = COLS.flatMap(([, , ms], c) => ms.map((m, r) => { const e = LG.surface(el, 270, 66, 33); e.innerHTML = `<div style="height:100%;display:flex;align-items:center;justify-content:center;font:500 23px/1 var(--display);letter-spacing:-.01em">${m}</div>`; e._c = c; e._r = r; return e }))
  const a1 = sup(el, "Full-power Claude Code, Codex and Gemini."), a2 = sup(el, "<g>With the newest models.</g>")
  const layer = (tile, title, sub) => { const e = LG.surface(el, 720, 104, 34); e.innerHTML = `<div style="display:flex;align-items:center;gap:18px;height:100%;padding:0 26px 0 22px">${tile}
      <div style="display:flex;flex-direction:column;gap:7px"><b style="font:600 24px/1 var(--display);letter-spacing:-.01em">${tr(title)}</b><span style="font:400 17px/1 var(--ui);color:rgba(245,245,247,.6)">${tr(sub)}</span></div></div>`; return e }
  const mac = layer(`<div class="tile" style="width:60px;height:60px;background:linear-gradient(160deg,#5A5A60,#2C2C30)">${LG.sym.mac(36, "#fff")}</div>`, "Dedicated Mac mini", "Your own Mac, in the cloud")
  const gpu = layer(`<div class="tile" style="width:60px;height:60px;background:radial-gradient(120% 120% at 50% 30%,#A6DB45,#76B900 50%,#4A7600)">${LG.sym.gpu(36)}</div>`, "NVIDIA RTX PRO 6000", "96 GB · Renders 10–20× faster")
  const m1 = sup(el, "Its own Mac. <g>And an RTX PRO 6000.</g>")
  const p1 = sup(el, "Up to 95% off.", 64), p2 = sup(el, "<g>of API usage, for $200.</g>")
  const big = box2(el, 1000, 240, "", "font:600 220px/240px var(--display);letter-spacing:-.05em;text-align:center;font-variant-numeric:tabular-nums;background:linear-gradient(180deg,#FFD3B0,#FF8A4C 55%,#F2541D);-webkit-background-clip:text;color:transparent")
  const h = sup(el, "Hand it the next one.", 64)
  const logo = box2(el, 97 * 5.4, 18 * 5.4, `<img src="${ROOT}flowith-logo.svg" style="height:100%;filter:invert(1);display:block">`)
  const trio = box2(el, 330, 90, `<div style="display:flex;gap:26px;justify-content:center">${["cc", "codex", "antigravity"].map(a => LG.icon(a, 78, 1)).join("")}</div>`)
  const sub = sup(el, "Claude Code, Codex and Gemini, on your canvas", 30), url = sup(el, "<g>flowith.io/canvas/claude-code</g>", 22)
  const tm = sup(el, "<g>Claude and Claude Code are trademarks of Anthropic, PBC. OpenAI and Codex are trademarks of OpenAI. Google, Gemini and Antigravity are trademarks of Google LLC.</g>", 14)
  for (const e of [l1, l2]) e.style.zIndex = 20   // the line over the receding jobs
  /** one way in and out for everything here: up out of a soft blur, and away drifting up into one. → [opacity, dy, blur] */
  const soft = (t, a, b, d = 0.7, rise = 22) => { const p = eOutCubic(prog(t, a, a + d)), q = eInCubic(prog(t, b, b + 0.5)); return [p * (1 - q), (1 - p) * rise - q * 14, (1 - p) * 10 + q * 8] }
  const S0 = B(28) - 0.5   // the passage dissolves in over the canvas
  addScene(S0, window.DURATION + 1, el, t => {
    P(black, 960, 540, 1, prog(t, S0, B(28)))
    bg(t, S0, lerp(0.4, 0.22, prog(t, B(42), B(42.6))) * (1 - prog(t, B(43.4), B(44))))

    // ── what else: the six jobs drift past in one slow move, each playing out as it comes to the centre; then they sink back behind the line as the song breaks
    const c = lerp(-0.35, 5.15, eIOs(prog(t, S0, B(31.7)))), sink = eIO(prog(t, B(31), B(31.9))), gone = prog(t, B(32.6), B(33.2))
    CASES.forEach((e, j) => {
      const d = j - c, ad = Math.abs(d)
      if (ad > 2.2 || gone >= 1) { e.style.display = "none"; return }   // display, not visibility: the turntable inside one sets its own visibility and would show through
      e.style.display = ""; e._up(Math.max(0, c - (j - 1.2)) * 0.9)
      P(e, 960 + d * 660 * (1 - 0.3 * sink), 520, (0.6 - 0.08 * Math.min(ad, 1.5)) * (1 - 0.22 * sink), clamp(1.4 - 0.65 * ad) * (1 - 0.7 * sink) * (1 - gone) * prog(t, S0, S0 + 0.5),
        `perspective(1800px) rotateY(${(clamp(d, -1.5, 1.5) * -14).toFixed(2)}deg)`)
      blur(e, Math.max(0, ad - 0.8) * 3 + 8 * sink); e.style.zIndex = String(10 - Math.round(ad * 2))
    })
    showS(l1, t, 960, 540 - 36, B(31) + 0.2, B(33) - 0.35); showS(l2, t, 960, 540 + 30, B(31) + 0.75, B(33) - 0.35)

    // ── the full Claude Code, Codex and Gemini: one on each half beat as the song comes back, their newest models under them; then the three draw together over their machine
    const A0 = B(33), up = eIO(prog(t, B(35.7), B(36.4)))
    heads.forEach((e, i) => {
      const [o, dy, bl] = soft(t, A0 + 0.1 + i * BEAT * 0.5, B(38.6), 0.8, 30)
      P(e, lerp(960 + (i - 1) * 440, 960 + (i - 1) * 210, up), lerp(400, 250, up) + dy, lerp(1, 0.8, up), o); blur(e, bl)
    })
    chips.forEach(e => { const [o, dy, bl] = soft(t, A0 + 0.9 + e._c * 0.12 + e._r * 0.1, B(35.6) + e._r * 0.05, 0.6, 18); P(e, 960 + (e._c - 1) * 440, 560 + e._r * 82 + dy, 1, o); blur(e, bl) })
    showS(a1, t, 960, 170, A0 + 0.2, B(36) - 0.35); showS(a2, t, 960, 232, A0 + 0.8, B(36) - 0.35)

    // ── each on its own Mac, with an RTX PRO 6000
    ;[[mac, 0.2, 470], [gpu, 0.45, 590]].forEach(([e, at, y]) => { const [o, dy, bl] = soft(t, B(36) + at, B(38.6), 0.7, 26); P(e, 960, y + dy, 1, o); blur(e, bl) })
    showS(m1, t, 960, 760, B(36.6), B(39) - 0.35)

    // ── up to 95% off: what $200 runs, counted up to $4,000
    const [bo, bdy, bbl] = soft(t, B(39) + 0.3, B(41.6), 0.8, 26), n = lerp(200, 4000, eIO(prog(window.__TC ?? t, B(39.5), B(39.5) + 1.7)))   // one figure per frame (its centre time): the motion-blur samples never stack two numbers
    big.textContent = "$" + (Math.round(n / 10) * 10).toLocaleString("en-US"); P(big, 960, 500 + bdy, 1, bo); blur(big, bbl)
    showS(p1, t, 960, 250, B(39) + 0.1, B(42) - 0.35); showS(p2, t, 960, 690, B(40.5), B(42) - 0.35)

    // ── hand it the next one: the three marks, then flowith
    showS(h, t, 960, 520, B(42) + 0.1, B(43.4))
    const li = eOutExpo(prog(t, B(43.6), B(43.6) + 1.0)), ii = eOutCubic(prog(t, B(43.9), B(43.9) + 0.9))
    P(trio, 960, 330 + (1 - ii) * 20, 1, ii); blur(trio, (1 - ii) * 10); P(logo, 960, 480, 0.94 + 0.06 * li, li); blur(logo, (1 - li) * 12)
    showS(sub, t, 960, 600, B(44.1), 999); showS(url, t, 960, 652, B(44.5), 999); showS(tm, t, 960, 1032, B(44.8), 999, { stagger: 0.005 })
  })
}

// ════════════════════ render ════════════════════
const fade = document.getElementById("fade")
let ready = false
window.READY = (async () => {
  await document.fonts.ready
  await Promise.all([...document.images].map(i => (i.complete ? null : new Promise(r => { i.onload = i.onerror = r }))))
  for (const s of SCENES) s.el.style.display = "block"
  measureAll()
  for (const s of SCENES) s.el.style.display = "none"
  ready = true
})()
window.render = async t => {
  window.__T = t
  if (!ready) await window.READY
  pending.length = 0
  for (const s of SCENES) { const on = t >= s.a && t < s.b; s.el.style.display = on ? "block" : "none"; if (on) s.update(t) }
  drawAtmo(t, { on: 0, glow: 0, speed: 0.8, grid: 0 }); drawGrain(t)
  fade.style.opacity = Math.max(1 - prog(t, 0, 0.4), prog(t, window.DURATION - 1.2, window.DURATION - 0.1))
  await Promise.all(pending)
}
}
