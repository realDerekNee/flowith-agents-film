// Liquid Glass for the Claude Code film: the lens that bends the backdrop at a glass edge, glass surfaces, app icons and symbols.
"use strict"
const LG = (() => {
  const NS = "http://www.w3.org/2000/svg"
  let defs = null
  const made = new Map()
  /** An SVG lens for a w × h glass shape with corner radius r: inside a band along the rim the backdrop is sampled from further out,
   *  so what lies behind the edge bends round it, as through the thick edge of real glass. Returns the filter's url() for backdrop-filter. */
  function lens(w, h, r, band = 22, strength = 34) {
    w = Math.round(w); h = Math.round(h); r = Math.min(r, w / 2, h / 2)
    const key = `${w}x${h}r${r}b${band}s${strength}`
    if (made.has(key)) return made.get(key)
    if (!defs) { const s = document.createElementNS(NS, "svg"); s.setAttribute("width", 0); s.setAttribute("height", 0); s.style.position = "absolute"; defs = document.createElementNS(NS, "defs"); s.appendChild(defs); document.body.appendChild(s) }
    const S = 0.5, cw = Math.ceil(w * S), ch = Math.ceil(h * S), c = document.createElement("canvas"); c.width = cw; c.height = ch
    const g = c.getContext("2d"), im = g.createImageData(cw, ch), hx = w / 2 - r, hy = h / 2 - r
    for (let j = 0; j < ch; j++) for (let i = 0; i < cw; i++) {
      const x = (i + 0.5) / S - w / 2, y = (j + 0.5) / S - h / 2, qx = Math.abs(x) - hx, qy = Math.abs(y) - hy
      const ox = Math.max(qx, 0), oy = Math.max(qy, 0), out = Math.hypot(ox, oy)
      const d = r - (out + Math.min(Math.max(qx, qy), 0))   // distance in from the rim
      let nx = 0, ny = 0
      if (out > 0) { nx = Math.sign(x) * ox / out; ny = Math.sign(y) * oy / out } else if (qx > qy) nx = Math.sign(x); else ny = Math.sign(y)
      const k = d < band ? Math.pow(1 - Math.max(d, 0) / band, 2.2) : 0, p = (j * cw + i) * 4
      im.data[p] = 128 + 127 * nx * k; im.data[p + 1] = 128 + 127 * ny * k; im.data[p + 2] = 128; im.data[p + 3] = 255
    }
    g.putImageData(im, 0, 0)
    const id = "lens" + made.size, f = document.createElementNS(NS, "filter")
    f.setAttribute("id", id); f.setAttribute("x", 0); f.setAttribute("y", 0); f.setAttribute("width", w); f.setAttribute("height", h)
    f.setAttribute("filterUnits", "userSpaceOnUse"); f.setAttribute("primitiveUnits", "userSpaceOnUse"); f.setAttribute("color-interpolation-filters", "sRGB")
    f.innerHTML = `<feImage href="${c.toDataURL()}" x="0" y="0" width="${w}" height="${h}" preserveAspectRatio="none" result="map"/>
      <feDisplacementMap in="SourceGraphic" in2="map" scale="${strength}" xChannelSelector="R" yChannelSelector="G"/>`
    defs.appendChild(f)
    const u = `url(#${id})`; made.set(key, u); return u
  }
  const backdrop = (w, h, r, blur = 20, o = {}) => `${o.flat ? "" : lens(w, h, r, o.band, o.strength) + " "}blur(${blur}px) saturate(${o.sat ?? 1.8}) brightness(${o.bright ?? 1.06})`
  /** A glass surface w × h, radius r, inside parent. o: cls (clear | tinted | light), tint, blur, css */
  function surface(parent, w, h, r = 34, o = {}) {
    const e = document.createElement("div"); e.className = "lg " + (o.cls ?? "")
    e.style.cssText = `width:${w}px;height:${h}px;--r:${r}px;${o.tint ? `--tint:${o.tint};` : ""}${o.css ?? ""}`
    if (!document.body.classList.contains("tex")) e.style.backdropFilter = backdrop(w, h, r, o.blur ?? 22, o)
    parent.appendChild(e); e._w = w; e._h = h; return e
  }

  // ── the Agents' marks as the product draws them (cc-marks.js), each on a dark tile and lit from within, glowing in its own colour
  const GLOW = { cc: "rgba(217,119,87,.85)", codex: "rgba(122,157,255,.85)", antigravity: "rgba(49,134,255,.8)" }
  const TILE = "radial-gradient(120% 120% at 50% 28%,#1C1D21 0%,#0E0F12 55%,#060607 100%)"
  /** An app icon px wide: the Agent's own mark on a dark tile, glowing softly; glow adds a halo in its colour. */
  const icon = (agent, px, glow = 0) => `<div class="tile" style="width:${px}px;height:${px}px;background:${TILE};${glow ? `box-shadow:inset 0 0 0 .6px rgba(255,255,255,.14),0 0 ${px * 0.34}px ${GLOW[agent].replace(/[\d.]+\)$/, ".3)")};` : ""}">
    <i style="position:absolute;inset:16%;border-radius:50%;background:radial-gradient(circle,${GLOW[agent].replace(/[\d.]+\)$/, ".22)")},transparent 70%)"></i>
    <div style="position:relative;filter:drop-shadow(0 0 ${Math.max(1, px * 0.03)}px ${GLOW[agent]}) drop-shadow(0 0 ${Math.max(2, px * 0.1)}px ${GLOW[agent].replace(/[\d.]+\)$/, ".4)")})">${MARKS(agent, Math.round(px * (agent === "cc" ? 0.6 : 0.56)))}</div></div>`
  /** The Hyperstation's mark, as the product draws it: the three marks in one tile, ringed by a turning light in their colours (t turns it). */
  const TRIO = "conic-gradient(from 0deg,#D97757,#B48CFF,#7A9DFF,#3186FF,#5FD3C8,#D97757)"
  const station = (px, t = 0) => `<div style="position:relative;box-sizing:border-box;width:${px}px;height:${px}px;border-radius:${px * 0.29}px;overflow:hidden;padding:${Math.max(1, px / 90)}px;box-shadow:0 0 ${px * 0.4}px rgba(122,157,255,.22)">
    <span style="position:absolute;inset:-50%;background:${TRIO};transform:rotate(${(t * 360 / 7) % 360}deg)"></span>
    <div style="position:relative;box-sizing:border-box;width:100%;height:100%;border-radius:${px * 0.29 - 1}px;background:${TILE};display:grid;grid-template-columns:1fr 1fr;place-items:center;padding:${px * 0.15}px ${px * 0.15}px ${px * 0.17}px">
      ${["cc", "codex", "antigravity"].map(a => `<div style="${a === "antigravity" ? "grid-column:span 2;" : ""}justify-self:center;filter:drop-shadow(0 0 ${px * 0.03}px ${GLOW[a]})">${MARKS(a, Math.round(px / 4))}</div>`).join("")}</div></div>`

  // ── symbols, drawn after SF Symbols' weight and proportions
  const sym = {
    check: (px, c = "#30D158") => `<svg width="${px}" height="${px}" viewBox="0 0 24 24" style="display:block;flex:none"><circle cx="12" cy="12" r="11" fill="${c}"/><path d="M7 12.4l3.2 3.2L17.2 8.6" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    ring: (px, p, c = "#fff") => `<svg width="${px}" height="${px}" viewBox="0 0 24 24" style="display:block;flex:none;transform:rotate(-90deg)"><circle cx="12" cy="12" r="9.5" fill="none" stroke="rgba(255,255,255,.18)" stroke-width="2.6"/><circle cx="12" cy="12" r="9.5" fill="none" stroke="${c}" stroke-width="2.6" stroke-linecap="round" pathLength="1" stroke-dasharray="${Math.max(p, 0.001)} 1"/></svg>`,
    spin: (px, t, c = "#fff") => `<svg width="${px}" height="${px}" viewBox="0 0 24 24" style="display:block;flex:none;transform:rotate(${(t * 400) % 360}deg)"><circle cx="12" cy="12" r="9.5" fill="none" stroke="rgba(255,255,255,.16)" stroke-width="2.6"/><circle cx="12" cy="12" r="9.5" fill="none" stroke="${c}" stroke-width="2.6" stroke-linecap="round" pathLength="1" stroke-dasharray=".28 1"/></svg>`,
    dot: (c, px = 8) => `<i style="display:block;flex:none;width:${px}px;height:${px}px;border-radius:50%;background:${c};box-shadow:0 0 ${px}px ${c}"></i>`,
    mac: (px, c = "rgba(245,245,247,.7)") => `<svg width="${px}" height="${px}" viewBox="0 0 24 24" fill="none" stroke="${c}" stroke-width="1.6" style="display:block;flex:none"><rect x="3" y="7" width="18" height="10" rx="3.2"/><path d="M7 14h2.5" stroke-linecap="round"/></svg>`,
    gpu: (px, c = "#fff") => `<svg width="${px}" height="${px}" viewBox="0 0 24 24" fill="none" stroke="${c}" stroke-width="1.6" stroke-linejoin="round" style="display:block;flex:none"><rect x="2.5" y="6.5" width="19" height="10" rx="2.4"/><circle cx="9" cy="11.5" r="2.6"/><circle cx="16" cy="11.5" r="2.6"/><path d="M5 16.5v2.5M8 16.5v2.5M11 16.5v2.5"/></svg>`,
    up: (px, c = "#000") => `<svg width="${px}" height="${px}" viewBox="0 0 24 24" fill="none" stroke="${c}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" style="display:block;flex:none"><path d="M12 19V5M5.5 11.5L12 5l6.5 6.5"/></svg>`,
    play: (px, c = "#fff") => `<svg width="${px}" height="${px}" viewBox="0 0 24 24" style="display:block;flex:none"><path d="M8 5.5v13l10.5-6.5z" fill="${c}"/></svg>`,
    bolt: (px, c = "#fff") => `<svg width="${px}" height="${px}" viewBox="0 0 24 24" style="display:block;flex:none"><path d="M13.2 2.5L5 13.4h5.6L9.8 21.5 19 10.2h-5.7z" fill="${c}"/></svg>`,
  }
  return { lens, backdrop, surface, icon, station, sym, GLOW }
})()
