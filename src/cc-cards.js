// Card looks shared by the Claude Code / Codex film (cc.js) and its 3D textures (cc.html?tex=1 → scripts/cctex.mjs), in Liquid Glass (cc-glass.js).
// Pure functions returning HTML, so a card in the 2D film and the same card on a Blender plane match. In texture mode the glass itself is left out:
// in 3D it is a real slab of frosted glass, and the texture carries only what sits on it.
"use strict"
const CCK = (() => {
  const CORAL = "#E8815E", GREEN = "#30D158", AMBER = "#FF9F0A", I = n => "../assets/cdn/" + n
  const AGENTS = { cc: { name: "Claude Code", accent: CORAL }, codex: { name: "Codex", accent: "#7A9DFF" }, antigravity: { name: "Antigravity", accent: "#3186FF" } }   // the Hyperstation's three, in the product's order and colours
  const THUMB = { Film: "k-board1.webp", Stills: "k-board3.webp", Cast: "k-lighthouse.webp", Site: "gen-site-hero.jpg", Trailer: "k-board6.webp", Turntable: "cc-lighthouse.jpg" }
  const tex = () => document.body.classList.contains("tex")
  /** a glass box as HTML, w × h, radius r */
  const glass = (w, h, r, inner, css = "", o = {}) => `<div class="lg ${o.cls ?? ""}" style="width:${w}px;height:${h}px;--r:${r}px;position:relative;${tex() ? "" : `backdrop-filter:${LG.backdrop(w, h, r, o.blur ?? 22)};`}${css}">${inner}</div>`
  /** an @ token: a glass capsule with the card's picture */
  const chip = (n, s = 1) => `<span class="cap" style="height:38px;padding:0 14px 0 5px;margin:0 3px;vertical-align:4px;font-size:18px;transform:scale(${s});transform-origin:50% 60%">
    <img src="${I(THUMB[n] ?? "k-board1.webp")}" style="width:28px;height:28px;border-radius:9px;object-fit:cover;display:block">${n}</span>`
  const STATUS = {
    ready: () => `<span class="cap dim">${LG.sym.dot("rgba(245,245,247,.5)", 7)}Ready</span>`,
    running: t => `<span class="cap">${LG.sym.spin(16, t ?? 0, AMBER)}Running</span>`,
    done: () => `<span class="cap">${LG.sym.check(17)}Done</span>`,
  }
  /** An agent card, 760 × 430. o: agent, model, status, prompt, chips[], chipScale[], lines[text], live (index of the line still running), t, foot, caret, send */
  function agentCard(o) {
    const A = AGENTS[o.agent], live = o.live ?? -1
    const steps = (o.lines ?? []).map((l, i) => `<div class="row" style="height:34px;gap:12px;font-size:19px;${i === live ? "" : "color:rgba(245,245,247,.86)"}">${i === live ? LG.sym.spin(21, o.t ?? 0) : LG.sym.check(21)}${l}</div>`).join("")
    const placeholder = !o.prompt
    const body = `<div style="padding:26px 28px 0;display:flex;align-items:center;gap:14px">${LG.icon(o.agent, 52)}
        <div style="display:flex;flex-direction:column;gap:3px"><b style="font:600 22px/1 var(--display);letter-spacing:-.01em">${A.name}</b><span style="font:400 16px/1.1 var(--ui);color:rgba(245,245,247,.55)">${o.model}</span></div>
        <span style="margin-left:auto">${STATUS[o.status ?? "ready"](o.t)}</span></div>
      <div style="padding:22px 30px 0;font:500 27px/1.42 var(--display);letter-spacing:-.012em;color:${placeholder ? "rgba(245,245,247,.38)" : "#F5F5F7"}">${placeholder ? "Describe a task, @ a card" : o.prompt}${(o.chips ?? []).map((c, i) => chip(c, o.chipScale?.[i] ?? 1)).join("")}${o.caret ? `<span style="display:inline-block;width:2.5px;height:31px;border-radius:2px;background:${A.accent};vertical-align:-5px;margin-left:3px"></span>` : ""}</div>
      <div style="padding:14px 30px 0;display:flex;flex-direction:column;gap:2px">${steps}</div>
      <div style="position:absolute;left:28px;right:28px;bottom:0;height:64px;display:flex;align-items:center;gap:10px;border-top:.6px solid rgba(255,255,255,.12);font:400 16px/1 var(--ui);color:rgba(245,245,247,.55)">
        ${LG.sym.mac(20)}<span>${o.where ?? "Cloud Mac"}</span><span style="margin-left:auto;display:flex;align-items:center;gap:10px">${o.foot ?? ""}${o.send ? `<i style="display:flex;width:40px;height:40px;border-radius:50%;background:#F5F5F7;align-items:center;justify-content:center;box-shadow:0 6px 18px -6px rgba(0,0,0,.5)">${LG.sym.up(20, "#000")}</i>` : ""}</span></div>`
    return glass(760, 430, 44, body)
  }
  /** a picture or a page in a glass frame with a caption: the inner corner follows the outer one */
  const shell = (w, mh, media, title, sub) => glass(w, mh + 78, 34, `<div style="margin:10px 10px 0;height:${mh}px;border-radius:25px;overflow:hidden;position:relative;background:#0B0C0E">${media}</div>
    <div style="height:68px;padding:0 22px;display:flex;align-items:center;gap:10px"><b style="font:600 20px/1 var(--display);letter-spacing:-.01em">${title}</b><span style="font:400 15px/1 var(--ui);color:rgba(245,245,247,.55)">${sub}</span></div>`)
  const pic = (f, extra = "") => `<img src="${I(f)}" style="width:100%;height:100%;object-fit:cover;display:block">${extra}`
  const badge = t => `<span class="cap" style="position:absolute;left:12px;bottom:12px;height:30px;font-size:14px;background:rgba(0,0,0,.35);backdrop-filter:blur(12px)">${t}</span>`
  const keeper = (px, sub = "") => `<div style="position:absolute;left:7%;bottom:12%;color:#fff"><div style="font:600 ${px}px/1 var(--display);letter-spacing:-.035em">The Keeper</div>${sub}</div>`
  const browser = (body, url = "flo.fun/keeper") => `<div style="position:absolute;inset:0;background:#07080A">${body}
    <span class="cap" style="position:absolute;left:50%;top:10px;transform:translateX(-50%);height:26px;font-size:12px;background:rgba(0,0,0,.4);backdrop-filter:blur(12px)">${url}</span></div>`
  const MEDIA = {
    "src-film": () => shell(420, 236, pic("k-board1.webp", badge(`${LG.sym.play(12)}0:30`)), "Film", "MP4"),
    "src-stills": () => shell(420, 236, `<div style="height:100%;display:grid;grid-template-columns:1fr 1fr;gap:3px">${["k-board1.webp", "k-board3.webp", "k-board6.webp", "gen-site-hero.jpg"].map(f => `<img src="${I(f)}" style="width:100%;height:116.5px;object-fit:cover;display:block">`).join("")}</div>`, "Stills", "6 images"),
    "src-cast": () => shell(420, 236, pic("k-lighthouse.webp"), "Cast", "4 sheets"),
    "r-site": () => shell(560, 330, browser(`<img src="${I("gen-site-hero.jpg")}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:brightness(.8)">${keeper(54)}`), "Site", "Web page"),
    "r-trailer": () => shell(560, 330, pic("k-board3.webp", `<span style="position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:78px;height:78px;border-radius:50%;background:rgba(255,255,255,.16);backdrop-filter:blur(14px);box-shadow:inset 0 1px 1px rgba(255,255,255,.5);display:flex;align-items:center;justify-content:center;padding-left:4px">${LG.sym.play(34)}</span>${badge("0:15")}`), "Trailer", "MP4 · 0:15"),
    "r-turn": () => shell(560, 330, pic("cc-lighthouse.jpg", badge("360°")), "Turntable", "MP4 · Blender"),
    "r-kit": () => shell(460, 330, `<div style="height:100%;background:#F5F5F7;color:#1D1D1F;padding:30px"><div style="font:600 13px/1 var(--ui);letter-spacing:.2em;color:#86868B">PRESS KIT</div><div style="font:600 44px/1 var(--display);letter-spacing:-.035em;margin-top:12px">The Keeper</div>
      <div style="display:flex;gap:6px;margin-top:18px;font:500 15px/1 var(--ui)">${["EN", "中文", "日本語", "ES", "FR"].map((l, i) => `<span style="padding:6px 11px;border-radius:999px;${i ? "box-shadow:inset 0 0 0 1px #d2d2d7" : "background:#1D1D1F;color:#fff"}">${l}</span>`).join("")}</div>
      ${[100, 92, 96, 60].map(w => `<div style="height:8px;width:${w}%;background:#e3e3e8;border-radius:4px;margin-top:14px"></div>`).join("")}</div>`, "Press kit", "PDF · 5 languages"),
    "r-v2": () => shell(700, 410, browser(`<img src="${I("cc-lighthouse.jpg")}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover">${keeper(64, `<div style="display:inline-flex;align-items:center;gap:8px;margin-top:14px;background:#fff;color:#000;border-radius:999px;padding:9px 18px;font:600 15px/1 var(--ui)">${LG.sym.play(13, "#000")}Trailer</div>`)}`), "Site v2", "Web page"),
    // what sits on the site's little glass discs (blender: a frosted glass disc): a fine ring of light and a thin green check, softly lit
    check: () => `<svg width="200" height="200" viewBox="0 0 200 200" style="display:block"><defs><filter id="gw" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6"/></filter></defs>
      <circle cx="100" cy="100" r="95" fill="rgba(6,10,8,.55)" stroke="rgba(255,255,255,.5)" stroke-width="2.5"/>
      <path d="M60 103 L88 130 L141 72" fill="none" stroke="#34C759" stroke-width="16" stroke-linecap="round" stroke-linejoin="round" filter="url(#gw)"/>
      <path d="M60 103 L88 130 L141 72" fill="none" stroke="#6BF08C" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    // the site Claude Code builds, at desktop and phone widths
    "page-desk": () => `<div style="width:1280px;height:800px;background:#07080A;color:#F5F5F7;position:relative;overflow:hidden;font-family:var(--ui)">
      <div style="height:64px;display:flex;align-items:center;padding:0 48px;font-size:18px;background:#0b0c0f"><b style="font:600 19px/1 var(--display)">The Keeper</b><span style="margin-left:auto;display:flex;gap:34px;color:#A1A1A6">Story<span>Cast</span><span>Stills</span><span>Watch</span></span></div>
      <div style="height:416px;position:relative"><img src="${I("gen-site-hero.jpg")}" style="width:100%;height:100%;object-fit:cover;filter:brightness(.82)">
        <div style="position:absolute;left:48px;bottom:44px"><div style="font:600 14px/1 var(--ui);letter-spacing:.3em;color:rgba(255,255,255,.65)">A SHORT FILM</div><div style="font:600 110px/1 var(--display);letter-spacing:-.04em;margin-top:10px">The Keeper</div></div></div>
      <div style="height:104px;display:flex;align-items:center;padding:0 48px;gap:48px"><span style="font:600 13px/1 var(--ui);letter-spacing:.22em;color:#86868B">STORY</span><span style="font:500 27px/1.2 var(--display);letter-spacing:-.01em">Every night she talks to the ships passing in the fog. One night, a ship answers.</span></div>
      <div style="height:216px;display:grid;grid-template-columns:repeat(3,1fr)">${["k-board1.webp", "k-board3.webp", "k-board6.webp"].map(f => `<img src="${I(f)}" style="width:100%;height:216px;object-fit:cover;display:block">`).join("")}</div></div>`,
    "page-phone": () => `<div style="width:390px;height:844px;background:#07080A;color:#F5F5F7;overflow:hidden;font-family:var(--ui)">
      <div style="height:380px;position:relative"><img src="${I("gen-site-hero.jpg")}" style="width:100%;height:100%;object-fit:cover;object-position:38% 50%;filter:brightness(.82)"><div style="position:absolute;left:22px;bottom:24px"><div style="font:600 11px/1 var(--ui);letter-spacing:.3em;color:rgba(255,255,255,.65)">A SHORT FILM</div><div style="font:600 54px/1 var(--display);letter-spacing:-.04em;margin-top:6px">The Keeper</div></div></div>
      <div style="height:160px;padding:26px 22px;font:500 21px/1.35 var(--display)">Every night she talks to the ships passing in the fog. One night, a ship answers.</div>
      ${["k-board3.webp", "k-board6.webp"].map(f => `<img src="${I(f)}" style="width:100%;height:152px;object-fit:cover;display:block">`).join("")}</div>`,
  }
  // the five runs of the story
  const RUNS = {
    a1: { agent: "cc", model: "Opus 5.5", prompt: "Build the site for our film", chips: ["Film", "Stills", "Cast"], lines: ["Read 11 cards from the canvas", "Wrote the site", "Checked it on desktop and phone"], done: "8 min · 82k tokens" },
    a2: { agent: "codex", model: "GPT-6.2 Astra", prompt: "Cut a 15-second trailer", chips: ["Film", "Stills"], lines: ["Picked 9 moments from the cut", "Titles, music, fades", "Saved trailer.mp4"], done: "3 min · 21k tokens" },
    a3: { agent: "cc", model: "Fable 5.2", prompt: "Model the lighthouse, render a turntable", chips: ["Stills"], lines: ["Built the model in Blender", "Rendered 120 frames", "Saved turntable.mp4"], done: "11 min · 64k tokens" },
    a4: { agent: "antigravity", model: "Gemini 4 Neon", prompt: "A press kit in five languages", chips: ["Site", "Trailer"], lines: ["Read the site and the trailer", "Wrote it in 5 languages", "Saved press-kit.pdf"], done: "4 min · 39k tokens" },
    a5: { agent: "cc", model: "Opus 5.5", prompt: "Put the turntable and trailer on the site", chips: ["Site", "Trailer", "Turntable"], lines: ["Read the site, trailer, turntable", "New hero: turntable, then trailer", "Put version 2 on the canvas"], done: "3 min · 17k tokens" },
  }
  const doneCard = k => agentCard({ ...RUNS[k], status: "done", foot: RUNS[k].done })
  /** The card at the moment the film dives through it: sent, running, first step in. */
  const diveCard = (t = 0) => agentCard({ ...RUNS.a1, status: "running", lines: [RUNS.a1.lines[0], "Planning the site"], live: 1, t, foot: "0:04" })
  const TEX = {
    "hero-cc": () => agentCard({ agent: "cc", model: "Opus 5.5", send: true, foot: "" }),
    "hero-codex": () => agentCard({ agent: "codex", model: "GPT-6.2 Astra", send: true, foot: "" }),
    "hero-antigravity": () => agentCard({ agent: "antigravity", model: "Gemini 4 Neon", send: true, foot: "" }),
    "dive-card": () => diveCard(0.35), "done-card": () => doneCard("a1"), "a-trailer": () => doneCard("a2"), "a-light": () => doneCard("a3"), "a-kit": () => doneCard("a4"), "a-v2": () => doneCard("a5"),
    ...MEDIA,
  }
  return { CORAL, GREEN, AMBER, chip, glass, agentCard, diveCard, doneCard, MEDIA, RUNS, TEX, AGENTS, THUMB, I }
})()
