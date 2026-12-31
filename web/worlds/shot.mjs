// Look at a world.  node shot.mjs URL OUT.jpg [w=1440 h=900 at=500,1500,3000 do="click:x,y@1200;drag:x,y>x,y@2000;key:ArrowRight@3000" fps=1 still=1 dark=1 cols=3]
// One browser at a time on this PC: a lock folder says who has it. Prints console errors, frames a second and who draws.
import { createRequire } from 'module'
import fs from 'fs'
const puppeteer = createRequire('E:/chandan/.tools/shots/x.js')('puppeteer-core')
const [url, out, ...rest] = process.argv.slice(2)
const o = Object.fromEntries(rest.map(r => { const i = r.indexOf('='); return [r.slice(0, i), r.slice(i + 1)] }))
const W = +(o.w ?? 1440), H = +(o.h ?? 900), at = (o.at ?? '400,1500,3000').split(',').map(Number), cols = +(o.cols ?? 3)
const wait = ms => new Promise(r => setTimeout(r, ms))
const LOCK = 'E:/chandan/.cache/pager-refs/browser.lock'
for (let i = 0; ; i++) {
  try { fs.mkdirSync(LOCK); break } catch {
    if (Date.now() - fs.statSync(LOCK).mtimeMs > 240000) { fs.rmSync(LOCK, { recursive: true, force: true }); continue }
    if (i === 0) console.log('waiting for the browser'); await wait(2000)
  }
}
let b
try {
  b = await puppeteer.launch({ executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless: true, userDataDir: 'E:/chandan/.cache/pager-refs/prof-worlds',
    args: ['--mute-audio', '--no-first-run', '--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', `--window-size=${W},${H}`] })
  const p = await b.newPage(); await p.setViewport({ width: W, height: H, deviceScaleFactor: +(o.dpr ?? 1), isMobile: W < 700, hasTouch: W < 700 })
  const errs = []; p.on('console', m => { if (['error', 'warn'].includes(m.type())) errs.push(m.text().slice(0, 300)) }); p.on('pageerror', e => errs.push('PAGE ' + e.message.slice(0, 400)))
  const media = []; if (o.still) media.push({ name: 'prefers-reduced-motion', value: 'reduce' }); media.push({ name: 'prefers-color-scheme', value: o.dark ? 'dark' : 'light' }); await p.emulateMediaFeatures(media)
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 })
  const t0 = Date.now(), jobs = at.map(t => ({ t, shot: 1 }))
  for (const a of (o.do ?? '').split(';').filter(Boolean)) { const m = a.match(/^(\w+):(.*)@(\d+)$/); jobs.push({ t: +m[3], kind: m[1], arg: m[2] }) }
  jobs.sort((a, c) => a.t - c.t); const frames = []
  for (const j of jobs) {
    await wait(Math.max(0, j.t - (Date.now() - t0)))
    if (j.shot) { frames.push([Date.now() - t0, await p.screenshot({ type: 'jpeg', quality: 80, encoding: 'base64' })]); continue }
    const pts = j.arg.split('>').map(s => s.split(',').map(Number))
    if (j.kind === 'click') await p.mouse.click(...pts[0])
    if (j.kind === 'move') await p.mouse.move(...pts[0], { steps: 8 })
    if (j.kind === 'down') { await p.mouse.move(...pts[0]); await p.mouse.down() }
    if (j.kind === 'up') await p.mouse.up()
    if (j.kind === 'drag') { await p.mouse.move(...pts[0]); await p.mouse.down(); await p.mouse.move(...pts[1], { steps: 14 }); if (!j.hold) await p.mouse.up() }
    if (j.kind === 'key') await p.keyboard.press(j.arg)
    if (j.kind === 'wheel') await p.mouse.wheel({ deltaY: +j.arg })
    if (j.kind === 'sel') await p.click(j.arg)
    if (j.kind === 'eval') console.log('eval', JSON.stringify(await p.evaluate(j.arg)))
  }
  if (o.fps) console.log('fps', await p.evaluate(() => new Promise(r => { let n = 0, worst = 0, last = performance.now(); const s = last; const f = t => { n++; worst = Math.max(worst, t - last); last = t; t - s < 3000 ? requestAnimationFrame(f) : r(`${(n / 3).toFixed(1)} a second, worst frame ${worst.toFixed(0)} ms`) }; requestAnimationFrame(f) })))
  console.log('drawn by', await p.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'); const e = g?.getExtension('WEBGL_debug_renderer_info'); return g ? g.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : g.RENDERER) : 'no webgl' }))
  if (errs.length) console.log('ERRORS', [...new Set(errs)].slice(0, 8))
  await p.close()
  if (frames.length === 1) fs.writeFileSync(out, Buffer.from(frames[0][1], 'base64'))
  else {
    const c = Math.min(cols, frames.length), cw = Math.round(1800 / c), ch = Math.round(cw * H / W), t = await b.newPage(); await t.setViewport({ width: 1800, height: Math.ceil(frames.length / c) * (ch + 20) })
    await t.setContent(`<body style="margin:0;background:#777;font:12px sans-serif;color:#fff"><div style="display:grid;grid-template-columns:repeat(${c},1fr)">${frames.map(f => `<div style="height:${ch + 20}px">${(f[0] / 1000).toFixed(1)} s<br><img style="width:${cw - 4}px" src="data:image/jpeg;base64,${f[1]}"></div>`).join('')}</div>`)
    await t.screenshot({ path: out, type: 'jpeg', quality: 80 })
  }
  console.log('wrote', out)
} finally { await b?.close().catch(() => {}); fs.rmSync(LOCK, { recursive: true, force: true }) }
