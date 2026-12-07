// The film's posters → out/cc-cover/: the rotunda as the opening ends with the three Agents' marks (Claude Code, Codex, Gemini) glowing over it — "cover" with the title and logo, "visual" with no words at all
import puppeteer from "puppeteer-core"
import { resolve } from "node:path"
import { mkdirSync, writeFileSync } from "node:fs"
mkdirSync("out/cc-cover", { recursive: true })
const page = `<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="cc-glass.css">
<style>html,body{margin:0;width:1920px;height:1080px;overflow:hidden;background:#000}
.bg{position:absolute;inset:0;background:url(../assets/frames/n-xhook/0430.jpg) center/cover;filter:brightness(.92) contrast(1.04)}
.shade{position:absolute;inset:0;background:radial-gradient(60% 46% at 50% 47%,rgba(0,0,0,.5),transparent 70%),linear-gradient(0deg,rgba(0,0,0,.82),rgba(0,0,0,.35) 38%,transparent 60%)}
.icons{position:absolute;left:0;right:0;top:300px;display:flex;justify-content:center;gap:64px}
.icons .t{display:flex;flex-direction:column;align-items:center;gap:22px}
.icons .r{transform:scaleY(-1);opacity:.16;-webkit-mask:linear-gradient(0deg,#000,transparent 55%);margin-top:-14px;filter:blur(1.5px)}
.ttl{position:absolute;left:0;right:0;top:640px;text-align:center;font:600 78px/1.06 var(--display);letter-spacing:-.03em;color:#F5F5F7}
.ttl .g{color:#86868B}
.foot{position:absolute;left:0;right:0;bottom:64px;display:flex;justify-content:center;align-items:center;gap:22px}
.foot img{height:34px;filter:invert(1)}
.foot span{font:500 20px/1 var(--ui);color:rgba(245,245,247,.55);letter-spacing:.01em}
.foot i{width:1px;height:26px;background:rgba(255,255,255,.22)}
/* the wordless one: the icons alone, larger, at the room's centre, a halo of their own colour behind them */
body.visual .words{display:none}
body.visual .shade{background:radial-gradient(70% 60% at 50% 50%,transparent 40%,rgba(0,0,0,.55)),linear-gradient(0deg,rgba(0,0,0,.6),transparent 40%)}
body.visual .icons{top:372px;gap:76px}
body.visual .halo{position:absolute;left:50%;top:505px;width:1100px;height:520px;transform:translate(-50%,-50%);background:radial-gradient(closest-side,rgba(150,160,255,.16),rgba(232,129,94,.05) 55%,transparent);filter:blur(10px)}
.halo{display:none} body.visual .halo{display:block}</style>
<body><div class="bg"></div><div class="shade"></div><div class="halo"></div>
<div class="icons"><div class="t" id="a"></div><div class="t" id="b"></div><div class="t" id="c"></div></div>
<div class="words"><div class="ttl">Claude Code, Codex and Gemini.<br><span class="g">Now on your canvas.</span></div>
<div class="foot"><img src="../assets/flowith-logo.svg"><i></i><span>flowith.io/canvas/claude-code</span></div></div>
<script src="cc-marks.js"></script><script src="cc-glass.js"></script>
<script>const px = new URLSearchParams(location.search).has("visual") ? 260 : 220; if (px > 220) document.body.classList.add("visual")
for (const [id, a] of [["a", "cc"], ["b", "codex"], ["c", "antigravity"]]) document.getElementById(id).innerHTML = LG.icon(a, px, 1) + '<div class="r">' + LG.icon(a, px) + "</div>"</script></body>`
writeFileSync("src/.cc-cover.html", page)
const b = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless: true, args: ["--allow-file-access-from-files", "--force-color-profile=srgb"] })
const p = await b.newPage(); await p.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 })
for (const [name, hash] of [["cover", ""], ["visual", "?visual"]]) {
  await p.goto("file://" + resolve("src/.cc-cover.html") + hash); await p.evaluate(async () => { await document.fonts.ready; await Promise.all([...document.images].map(i => i.decode().catch(() => {}))) })
  await p.screenshot({ path: `out/cc-cover/${name}-1920x1080.png` })
}
await b.close(); process.exit(0)
