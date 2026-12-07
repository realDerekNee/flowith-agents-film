// 3D textures for blender/cc.py: every card in src/cc-cards.js → cc-film/tex/<name>.png (transparent, 3x)
import puppeteer from "puppeteer-core"
import { resolve } from "node:path"
const b = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless: true, args: ["--allow-file-access-from-files"] })
const p = await b.newPage(); await p.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 3 })
await p.goto("file://" + resolve("src/cc.html") + "?tex=1")
const only = process.argv.slice(2)
for (const n of await p.evaluate(() => window.TEXNAMES)) {
  if (only.length && !only.includes(n)) continue
  await p.evaluate(n => window.setTex(n), n)
  const h = await p.evaluateHandle(() => document.querySelector("#stage > div:last-child").firstElementChild)
  await h.asElement().screenshot({ path: `cc-film/tex/${n}.png`, omitBackground: true }); console.log("ok", n)
}
await b.close(); process.exit(0)
