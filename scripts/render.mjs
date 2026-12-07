// node render.mjs <page.html> stills <out-dir> t1 t2 ...          → PNG stills at those seconds
// node render.mjs <page.html> video <out.mp4> [fps] [from] [to] [subframes]
//   subframes > 1 renders that many samples across a 180° shutter per frame and averages them (motion blur).
// NOGPU=1 keeps Chrome off the GPU (a Blender render may be using it). VERT=1 renders the 9:16 layout (1080×1920, page opened with ?v). CUT=15 renders the 15 s edit (page opened with ?cut=15).
import puppeteer from "puppeteer-core"
import { spawn } from "node:child_process"
import { mkdirSync } from "node:fs"
import { resolve } from "node:path"

const [page_, mode, out, ...rest] = process.argv.slice(2)
const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  headless: true,
  args: ["--force-color-profile=srgb", "--hide-scrollbars", "--font-render-hinting=none", "--allow-file-access-from-files", "--disable-gpu-vsync", ...(process.env.NOGPU ? ["--disable-gpu"] : [])],   // NOGPU=1: leave the GPU to a render running alongside
  protocolTimeout: 600_000,
})
const page = await browser.newPage()
const vert = process.env.VERT === "1"
await page.setViewport({ width: vert ? 1080 : 1920, height: vert ? 1920 : 1080, deviceScaleFactor: 1 })
page.on("console", m => console.log("[page]", m.text()))
page.on("pageerror", e => console.error("[page error]", e.message))
const query = [vert && "v", process.env.CUT && `cut=${process.env.CUT}`, process.env.FILM_QUERY].filter(Boolean).join("&")
await page.goto("file://" + resolve(page_) + (query ? "?" + query : ""), { waitUntil: "load" })
await page.evaluate(async () => { await (window.READY ?? document.fonts.ready) })

if (mode === "stills") {
  mkdirSync(out, { recursive: true })
  for (const t of rest.map(Number)) {
    await page.evaluate(t => window.render(t), t)
    await page.screenshot({ path: `${out}/t${t.toFixed(2).padStart(6, "0")}.png` })
  }
} else {
  const fps = Number(rest[0] ?? 60)
  const from = Number(rest[1] ?? 0)
  const to = Number(rest[2] ?? (await page.evaluate(() => window.DURATION)))
  const sub = Number(rest[3] ?? 1)
  const vf = sub > 1 ? ["-vf", `tmix=frames=${sub},select='not(mod(n+1\\,${sub}))',setpts=N/(${fps}*TB)`] : []
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps * sub), "-i", "-", ...vf, "-r", String(fps),
    "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], { stdio: ["pipe", "inherit", "inherit"] })
  const frames = Math.round((to - from) * fps)
  const started = Date.now()
  const shutter = 0.5 / fps
  for (let i = 0; i < frames; i++) {
    for (let k = 0; k < sub; k++) {
      const t = from + i / fps + (sub > 1 ? (k / (sub - 1) - 0.5) * shutter : 0)
      await page.evaluate((t, tc) => { window.__TC = tc; return window.render(t) }, Math.max(0, t), from + i / fps)
      const buf = await page.screenshot({ type: "jpeg", quality: 97, optimizeForSpeed: true })
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r))
    }
    if (i % 300 === 0) console.log(`frame ${i}/${frames} ${((Date.now() - started) / 1000).toFixed(0)}s`)
  }
  ff.stdin.end()
  await new Promise(r => ff.on("close", r))
}
await Promise.race([browser.close(), new Promise(r => setTimeout(r, 5000))])
process.exit(0)
