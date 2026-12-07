// compare.mjs <entries.json> <outdir>: before/after review boards — the old plate left, the new still right, this round's changes listed on top
// and boxed on the new still. entries: [{ name, before, after, title, notes: [..], boxes: [[x, y, w, h, label]] (fractions of the frame), left?, right? (panel labels) }]
import puppeteer from "puppeteer-core"
import { readFileSync, mkdirSync, writeFileSync } from "node:fs"
const [list, out] = process.argv.slice(2); mkdirSync(out, { recursive: true })
const b = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless: true, args: ["--allow-file-access-from-files", "--disable-gpu"] })
const p = await b.newPage(); await p.setViewport({ width: 2400, height: 900 })
for (const e of JSON.parse(readFileSync(list, "utf8"))) {
  const W = 1180, H = W * 9 / 16
  const boxes = (e.boxes ?? []).map(([x, y, w, h, l]) => `<div style="position:absolute;left:${x * W}px;top:${y * H}px;width:${w * W}px;height:${h * H}px;border:3px solid #FF9F0A;border-radius:10px;box-shadow:0 0 0 2px rgba(0,0,0,.35)">${l ? `<span style="position:absolute;left:-3px;top:${y * H < 40 ? 4 : -34}px;background:#FF9F0A;color:#000;font:600 18px/1 'PingFang SC';padding:6px 9px;border-radius:7px;white-space:nowrap">${l}</span>` : ""}</div>`).join("")
  writeFileSync(`${out}/.board.html`, `<!doctype html><meta charset="utf-8"><body style="margin:0;background:#111;color:#F5F5F7;font-family:'PingFang SC',sans-serif;width:2400px">
    <div style="padding:22px 20px 14px"><div style="font:600 30px/1.2 'PingFang SC'">${e.title}</div><div style="margin-top:10px;font:400 21px/1.5 'PingFang SC';color:#C7C7CC">${e.notes.map(n => "· " + n).join("　")}</div></div>
    <div style="display:flex;gap:20px;padding:0 10px 20px 10px">
      <div style="position:relative;width:${W}px;height:${H}px"><img src="file://${e.before}" style="width:100%;height:100%;display:block;border-radius:8px"><span style="position:absolute;left:14px;top:14px;background:rgba(0,0,0,.6);font:600 20px/1 'PingFang SC';padding:8px 12px;border-radius:8px">${e.left ?? "改前"}</span></div>
      <div style="position:relative;width:${W}px;height:${H}px"><img src="file://${e.after}" style="width:100%;height:100%;display:block;border-radius:8px"><span style="position:absolute;left:14px;top:14px;background:#FF9F0A;color:#000;font:600 20px/1 'PingFang SC';padding:8px 12px;border-radius:8px">${e.right ?? "改后"}</span>${boxes}</div></div></body>`); await p.goto(`file://${out}/.board.html`)
  await p.evaluate(async () => Promise.all([...document.images].map(i => i.decode().catch(() => {}))))
  const h = await p.evaluate(() => document.body.scrollHeight); await p.setViewport({ width: 2400, height: h })
  await p.screenshot({ path: `${out}/${e.name}.jpg`, type: "jpeg", quality: 90 }); console.log("ok", e.name)
}
await b.close(); process.exit(0)
