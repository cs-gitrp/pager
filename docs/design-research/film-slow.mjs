// Films real sites slowly, for our own study. Two steps, so the frames can be looked at again without going back to the site:
//   node film-slow.mjs film  antithesis linear      opens each site, plays its recipe, writes every painted frame with its time
//   node film-slow.mjs sheet antithesis linear      measures the frames and builds one contact sheet per site in frames/
// Its own Edge, its own profile, everything under E:/chandan/.cache/pager-refs. No log-ins, no forms.
import { createRequire } from 'module'
import fs from 'fs'
import os from 'os'
import path from 'path'
import { fileURLToPath } from 'url'
const require = createRequire('E:/chandan/.tools/shots/x.js')
const puppeteer = require('puppeteer-core')
const ROOT = 'E:/chandan/.cache/pager-refs', RAW = `${ROOT}/raw`, STILLS = `${ROOT}/stills`
const SHEETS = path.join(path.dirname(fileURLToPath(import.meta.url)), 'frames')
for (const d of [RAW, STILLS, SHEETS]) fs.mkdirSync(d, { recursive: true })
// Each site: address, how long to watch it load, and what a visitor would do there. Times in ms, places in CSS pixels at 1440x900.
const sites = {
  // A. rivals and neighbours
  antithesis: { sheet: 'A01-antithesis', url: 'https://antithesis.com/', load: 9000, loadAt: [500, 1000, 2000, 3000, 4000, 5000, 6500, 8800], play: async s => {
    await s.act('rest', null, 6000, [0, 1000, 2000, 3000, 4000, 5000, 5500, 6000])
    await s.act('pointer over the lines', () => s.glide(900, 150, 1300, 520, 1200), 2000, [100, 500, 1000, 1800])
    await s.act('scroll', () => s.wheel(2600, 2500), 3800, [500, 1200, 2200, 3700])
  } },
  resolve: { sheet: 'A02-resolve', url: 'https://resolve.ai/', load: 9000, loadAt: [500, 1000, 2000, 3000, 4500, 6000, 7500, 8800], play: async s => {
    await s.act('rest', null, 6000, [0, 1500, 3500, 6000])
    await s.act('scroll 1', () => s.wheel(1800, 2000), 3500, [600, 1400, 2200, 3400])
    await s.act('scroll 2', () => s.wheel(3000, 3000), 5000, [1000, 2200, 3400, 4900])
  } },
  incident: { sheet: 'A03-incident', url: 'https://incident.io/', load: 8000, loadAt: [500, 1000, 2000, 3000, 4000, 5000, 6500, 7900], play: async s => {
    await s.act('scroll into the desktop', () => s.wheel(700, 1200), 9000, [400, 1200, 2500, 4000, 5000, 6000, 7500, 8900])
    await s.act('scroll on', () => s.wheel(2600, 2500), 5000, [1000, 2200, 3500, 4900])
  } },
  traversal: { sheet: 'A04-traversal', url: 'https://www.traversal.com/', load: 8000, loadAt: [500, 1000, 2000, 3000, 4000, 5000, 6500, 7900], play: async s => {
    await s.act('scroll to the ball', () => s.wheel(420, 700), 2500, [300, 800, 1500, 2400])
    await s.act('drag the ball', () => s.drag(620, 420, 860, 480, 1200), 2500, [200, 700, 1300, 2400])
    await s.act('scroll on', () => s.wheel(3000, 3000), 5000, [1000, 2200, 3500, 4900])
  } },
  // B. calm and exact, kept open all day
  linear: { sheet: 'B01-linear', url: 'https://linear.app/', load: 7000, play: async s => {
    await s.act('rest', null, 3000, [0, 1000, 2000, 2900])
    await s.act('scroll to the app picture', () => s.wheel(500, 900), 2500, [300, 700, 1200, 2400])
    await s.act('pointer down the list', () => s.glide(560, 330, 600, 760, 1600), 2600, [300, 900, 1500, 2500])
    await s.still('app')
    await s.act('scroll on', () => s.wheel(2600, 2500), 4500, [1000, 2000, 3000, 4400])
    await s.still('later')
  } },
  turbopuffer: { sheet: 'B02-turbopuffer', url: 'https://turbopuffer.com/', load: 5000, loadAt: [300, 600, 1000, 4900], play: async s => {
    await s.act('rest', null, 3000, [0, 1000, 2000, 2900])
    await s.act('scroll', () => s.wheel(330, 500), 1500, [200, 400, 700, 1400])
    const r = await s.p.$$eval('input[type=range]', e => e.map(x => { const b = x.getBoundingClientRect(); return [b.x, b.y + b.height / 2, b.width, +x.value] }))
    s.notes.sliders = JSON.stringify(r)
    const [x, y, w] = r[0]
    await s.act('drag the first slider', () => s.drag(x + w / 2, y, 800, y, 1200), 2200, [150, 500, 900, 2100])
    await s.still('slider')
    await s.act('arrow key on it', async () => { await s.p.focus('input[type=range]'); await s.p.keyboard.press('ArrowLeft'); await s.wait(400); await s.p.keyboard.press('ArrowLeft') }, 1500, [50, 300, 700, 1400])
    await s.act('scroll on', () => s.wheel(1500, 1500), 2500, [500, 1000, 1500, 2400])
    await s.still('limits')
  } },
  perfetto: { sheet: 'B03-perfetto', url: 'https://ui.perfetto.dev/', load: 5000, loadAt: [500, 1500, 3000, 4900], play: async s => {
    await s.act('open the Chrome example', () => s.click('Open Chrome example'), 13000, [500, 2000, 4000, 12900])
    await s.p.addStyleTag({ content: '.pf-cookie-consent,.cookie-consent{display:none!important}' })
    await s.act('open one process', () => s.p.mouse.click(300, 266), 2000, [50, 200, 600, 1900])
    await s.act('W: zoom in at the pointer', async () => { await s.p.mouse.move(1130, 330); await s.p.keyboard.down('w'); await s.wait(1900); await s.p.keyboard.up('w') }, 3200, [100, 500, 1500, 3100])
    await s.still('zoomed')
    await s.act('press a slice', async () => { await s.p.mouse.move(1131, 300); await s.wait(300); await s.p.mouse.move(1130, 302); await s.wait(100); await s.p.mouse.down(); await s.wait(40); await s.p.mouse.up() }, 3000, [50, 460, 700, 2900])
    await s.still('picked')
    await s.act('F: frame it', () => s.p.keyboard.press('f'), 2500, [50, 200, 700, 2400])
    await s.still('framed')
  } },
  honeycomb: { sheet: 'B04-honeycomb', fresh: true, url: 'https://play.honeycomb.io/', load: 6000, loadAt: [1000, 3000, 4500, 5900], play: async s => {
    await s.click('^start demo'); const ready = () => s.p.waitForFunction(() => /run query/i.test(document.body.innerText), { timeout: 25000 })
    await ready().catch(async () => { await s.p.reload({ waitUntil: 'domcontentloaded' }); await ready() })
    await s.wait(3000); await s.click('^start demo').catch(() => {}); await s.wait(1500)
    await s.click('^minimize walkthrough').catch(() => {}); await s.wait(1500)
    const run = async () => {
      const at = await s.p.evaluate(() => { const e = [...document.querySelectorAll('button,a')].filter(e => /^run query$/i.test((e.innerText || '').trim())).at(-1); if (!e) return null; const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2] })
      if (at) await s.p.mouse.click(...at) }
    await s.act('run the heatmap', async () => { await run(); await s.wait(4000); await run(); await s.wait(3000); await run() }, 13000, [300, 4500, 9000, 12900])
    await s.act('drag a box round the slow ones', () => s.drag(440, 640, 780, 755, 1200), 3000, [200, 800, 1400, 2900])
    await s.still('boxed')
    await s.act('BubbleUp', () => s.p.mouse.click(877, 717), 8000, [300, 1500, 3500, 7900])
    await s.still('bubble')
    await s.act('scroll to the comparison', async () => { await s.p.mouse.move(500, 700); await s.wheel(700, 900) }, 3500, [300, 900, 1500, 3400])
    await s.still('compare')
  } },
  tbsim: { sheet: 'B05-tigerbeetle-sim', url: 'https://sim.tigerbeetle.com/', load: 7000, loadAt: [1000, 3000, 5000, 6900], play: async s => {
    await s.act('start the scenario', () => s.p.mouse.click(740, 726), 14000, [1000, 2500, 5000, 7500, 9000, 10500, 12000, 13900])
    await s.act('watch', null, 14000, [1000, 3000, 5000, 7000, 9000, 11000, 12500, 13900])
    await s.still('play'); await s.fps('playing')
    await s.act('take the hammer, hit a server', async () => { await s.p.mouse.click(1155, 60); await s.wait(900); await s.p.mouse.move(700, 250); await s.wait(300); await s.p.mouse.click(720, 250) }, 9000, [500, 1300, 1700, 2500, 4000, 5500, 7000, 8900])
    await s.still('hit')
  } },
  iss: { sheet: 'B06-iss-docking', url: 'https://iss-sim.spacex.com/', load: 12000, loadAt: [1000, 3000, 6000, 11900], play: async s => {
    await s.act('begin', () => s.p.mouse.click(720, 512), 11000, [300, 1000, 2000, 3500, 5000, 7000, 9000, 10900])
    await s.still('hud'); await s.fps('flying')
    await s.act('one press: roll right', () => s.p.mouse.click(1165, 395), 4000, [50, 300, 1000, 3900])
    await s.act('key: pitch', async () => { await s.p.keyboard.press('ArrowUp'); await s.wait(200); await s.p.keyboard.press('ArrowUp') }, 4000, [50, 300, 1000, 3900])
    await s.still('hud2')
  } },
  // C. real-time 3D and motion
  igloo: { sheet: 'C01-igloo', url: 'https://www.igloo.inc/', load: 24000, loadAt: [1000, 3000, 5000, 7000, 9000, 11000, 13000, 15000, 17000, 19000, 21000, 23900], play: async s => {
    await s.fps('at rest')
    await s.act('rest', null, 3000, [0, 1000, 2000, 2900])
    await s.act('pointer across', () => s.glide(300, 300, 1150, 560, 1600), 3000, [200, 800, 1600, 2900])
    await s.act('scroll', () => s.wheel(3000, 4000), 7000, [700, 1500, 2300, 3100, 4000, 5000, 6000, 6900])
    await s.act('scroll on', () => s.wheel(5000, 5000), 8000, [700, 1500, 2500, 3500, 4500, 5500, 6700, 7900])
    await s.fps('later')
  } },
  lusion: { sheet: 'C02-lusion', url: 'https://lusion.co/', load: 20000, loadAt: [1000, 2500, 4000, 6000, 9000, 12000, 16000, 19900], play: async s => {
    await s.fps('at rest')
    await s.act('rest', null, 3000, [0, 1000, 2000, 2900])
    await s.act('pointer through it', async () => { await s.glide(300, 420, 1100, 620, 1000); await s.glide(1100, 620, 500, 500, 700) }, 3500, [200, 600, 1000, 1400, 1800, 2300, 2900, 3400])
    await s.act('scroll', () => s.wheel(3500, 4000), 6000, [700, 1500, 2300, 3100, 4000, 4700, 5300, 5900])
  } },
  oryzo: { sheet: 'C03-oryzo', url: 'https://oryzo.ai/', load: 25000, loadAt: [1000, 3000, 5000, 7000, 9000, 11000, 13000, 15000, 17000, 19000, 22000, 24900], play: async s => {
    await s.fps('at rest')
    await s.act('drag the object', () => s.drag(620, 460, 900, 400, 1200), 3000, [200, 700, 1300, 2900])
    await s.act('scroll', () => s.wheel(4000, 5000), 7000, [700, 1500, 2300, 3100, 4000, 5000, 6000, 6900])
    await s.act('scroll on', () => s.wheel(6000, 6000), 8000, [700, 1700, 2700, 3700, 4700, 5700, 6800, 7900])
    await s.fps('later')
  } },
  basement: { sheet: 'C04-basement', url: 'https://basement.studio/', load: 18000, loadAt: [1000, 2500, 4000, 6000, 8000, 11000, 14000, 17900], play: async s => {
    await s.fps('at rest')
    await s.act('pointer across', () => s.glide(300, 300, 1150, 560, 1600), 3000, [200, 800, 1600, 2900])
    await s.act('scroll', () => s.wheel(3000, 3500), 5500, [700, 1500, 2300, 3100, 3700, 4300, 4900, 5400])
  } },
  teenage: { sheet: 'C05-teenage', url: 'https://teenage.engineering/', load: 7000, loadAt: [500, 1000, 2000, 6900], play: async s => {
    await s.act('rest', null, 2500, [0, 800, 1600, 2400])
    await s.act('pointer', () => s.glide(300, 300, 1100, 600, 1200), 2000, [200, 700, 1200, 1900])
    await s.act('scroll', () => s.wheel(2500, 3000), 4500, [600, 1200, 1800, 2400, 3000, 3500, 4000, 4400])
  } },
  break3: { sheet: 'C06-three-break', url: 'https://threejs.org/examples/physics_ammo_break.html', load: 9000, loadAt: [500, 2000, 4000, 8900], play: async s => {
    await s.fps('at rest')
    await s.act('throw a ball', () => s.p.mouse.click(720, 470), 3000, [50, 150, 250, 350, 500, 800, 1500, 2900])
    await s.act('throw three more', async () => { for (const x of [560, 900, 760]) { await s.p.mouse.click(x, 480); await s.wait(500) } }, 4000, [200, 600, 1000, 1400, 1800, 2400, 3200, 3900])
    await s.fps('with the pieces')
    await s.act('turn it', () => s.drag(400, 300, 900, 360, 1000), 2000, [100, 500, 1000, 1900])
  } },
  glass3: { sheet: 'C06b-three-glass', url: 'https://threejs.org/examples/webgl_materials_physical_transmission_alpha.html', load: 10000, loadAt: [500, 2500, 5000, 9900], play: async s => {
    await s.fps('at rest')
    await s.act('turn it', () => s.drag(500, 450, 950, 520, 1200), 2500, [100, 600, 1200, 2400])
    await s.fps('after turning')
  } },
  bruno: { sheet: 'C07-bruno-simon', url: 'https://bruno-simon.com/', load: 24000, loadAt: [1000, 3000, 6000, 9000, 12000, 15000, 19000, 23900], play: async s => {
    await s.fps('at rest'); await s.still('start')
    await s.act('press the start', () => s.p.mouse.click(720, 450), 6000, [300, 1000, 1800, 2600, 3400, 4200, 5000, 5900])
    await s.act('drive', async () => { await s.p.keyboard.down('ArrowUp'); await s.wait(2200); await s.p.keyboard.down('ArrowRight'); await s.wait(900); await s.p.keyboard.up('ArrowRight'); await s.wait(1200); await s.p.keyboard.up('ArrowUp') }, 6500, [100, 500, 1200, 2000, 3000, 4000, 5000, 6400])
    await s.fps('driving')
  } },
  // D. explanations you can touch
  watch: { sheet: 'D01-ciechanowski-watch', url: 'https://ciechanow.ski/mechanical-watch/', load: 6000, loadAt: [500, 1000, 2500, 5900], play: async s => {
    await s.act('drag the first watch', () => s.drag(720, 640, 900, 560, 1200), 2500, [100, 600, 1200, 2400])
    await s.wheel(440, 600); await s.wait(900)
    await s.still('slider')
    const k = await s.p.evaluate(() => { const e = [...document.querySelectorAll('.slider_knob, [class*=slider] [class*=knob]')].map(e => e.getBoundingClientRect()).find(r => r.y > 100 && r.y < 880); return e && [e.x + e.width / 2, e.y + e.height / 2] })
    s.notes.knob = JSON.stringify(k)
    if (k) await s.act('drag the slider: look inside', () => s.drag(k[0], k[1], k[0] + 370, k[1], 2600), 4000, [100, 600, 1100, 1600, 2100, 2600, 3000, 3900])
    await s.act('scroll', () => s.wheel(6000, 4000), 5500, [700, 1500, 2300, 3100, 3900, 4400, 4900, 5400])
  } },
  momentum: { sheet: 'D02-distill-momentum', url: 'https://distill.pub/2017/momentum/', load: 6000, loadAt: [500, 1500, 3000, 5900], play: async s => {
    await s.act('drag momentum down', () => s.drag(670, 634, 560, 634, 1200), 2500, [100, 500, 1000, 2400])
    await s.act('drag momentum up again', () => s.drag(560, 634, 715, 634, 1400), 2600, [100, 600, 1200, 2500])
    await s.act('move the starting point', () => s.drag(424, 323, 900, 330, 1400), 2800, [100, 600, 1200, 2700])
    await s.still('moved')
    await s.act('scroll', () => s.wheel(4000, 3500), 5000, [800, 1800, 3000, 4900])
  } },
  earth: { sheet: 'D03-earth-nullschool', url: 'https://earth.nullschool.net/', load: 12000, loadAt: [1000, 2500, 4000, 5500, 7000, 8500, 10000, 11900], play: async s => {
    await s.act('turn the globe', () => s.drag(720, 450, 980, 380, 900), 5000, [100, 400, 800, 1200, 1800, 2600, 3800, 4900])
    await s.act('press one place', () => s.p.mouse.click(640, 420), 2500, [50, 200, 700, 2400])
    await s.still('place')
  } },
  // the best ones at phone width
  quake: { sheet: 'D04-seismic-waves', url: 'https://www.earthscope.org/app/swaves/', load: 5000, loadAt: [1000, 2000, 3000, 4900], play: async s => {
    await s.act('launch', () => s.p.mouse.click(720, 430), 2500, [100, 300, 600, 2400])
    await s.act('press play', () => s.p.mouse.click(1211, 387), 24000, [500, 2000, 4000, 6000, 9000, 12000, 18000, 23900])
    await s.still('running'); await s.fps('running')
    await s.act('turn the Earth while it runs', () => s.drag(560, 420, 460, 400, 900), 3000, [100, 500, 900, 2900])
    await s.still('later')
  } },
  crowds: { sheet: 'D05-ncase-crowds', url: 'https://ncase.me/crowds/', load: 4000, loadAt: [500, 1500, 2500, 3900], play: async s => {
    await s.act('press play', () => s.p.mouse.click(720, 546), 1800, [100, 400, 900, 1700])
    await s.act('go to part 2', () => s.p.mouse.click(552, 874), 3000, [300, 900, 1500, 2900])
    await s.act('start the simulation', () => s.p.mouse.click(720, 344), 9000, [100, 800, 1800, 2800, 4000, 5500, 7000, 8900])
    await s.still('run')
    await s.act('press whatever comes next', () => s.p.mouse.click(720, 344), 3500, [100, 800, 1800, 3400])
    await s.act('draw a line between two', () => s.drag(620, 474, 780, 660, 900), 2500, [200, 600, 900, 2400])
    await s.still('drawn')
  } },
  raft: { sheet: 'D06-raftscope', url: 'https://raft.github.io/raftscope/index.html', load: 3000, loadAt: [500, 1000, 1500, 2900], play: async s => {
    await s.act('make time faster', () => s.drag(405, 516, 470, 516, 700), 9000, [300, 1500, 3000, 4500, 6000, 7000, 8000, 8900])
    await s.act('press a server', () => s.p.mouse.click(204, 183), 1800, [100, 400, 900, 1700])
    await s.still('server')
    await s.act('stop it', () => s.click('^stop'), 9000, [100, 700, 1500, 3000, 4500, 6000, 7500, 8900])
    await s.act('drag time back', () => s.drag(838, 465, 420, 465, 1800), 3500, [100, 500, 900, 1200, 1500, 1800, 2400, 3400])
    await s.still('back')
  } },
  phoneTurbo: { sheet: 'P01-turbopuffer-phone', phone: true, size: [390, 844], url: 'https://turbopuffer.com/', load: 3500, loadAt: [400, 800, 1500, 3400], play: async s => { await s.act('scroll', () => s.wheel(3000, 3000), 4000, [500, 1000, 1500, 2000, 2500, 3000, 3500, 3900]) } },
  phoneWatch: { sheet: 'P02-watch-phone', phone: true, size: [390, 844], url: 'https://ciechanow.ski/mechanical-watch/', load: 4000, loadAt: [400, 1000, 2000, 3900], play: async s => { await s.act('scroll', () => s.wheel(2600, 3000), 4000, [500, 1000, 1500, 2000, 2500, 3000, 3500, 3900]) } },
  phoneAnti: { sheet: 'P03-antithesis-phone', phone: true, size: [390, 844], url: 'https://antithesis.com/', load: 9000, loadAt: [500, 1500, 2500, 3500, 5000, 6000, 7500, 8900], play: async s => { await s.act('scroll', () => s.wheel(2600, 3000), 4000, [500, 1000, 1500, 2000, 2500, 3000, 3500, 3900]) } },
  zero: { sheet: 'C08-why-zero', url: 'https://why.zero.university/', load: 17000, loadAt: [1000, 3000, 5000, 7000, 9000, 11000, 14000, 16900], play: async s => {
    await s.fps('at rest')
    await s.act('draw the zero', async () => {
      const at = a => [720 - 178 * Math.sin(a), 448 - 178 * Math.cos(a)]
      await s.p.mouse.move(...at(0)); await s.wait(150); await s.p.mouse.down()
      for (let i = 1; i <= 66; i++) { await s.p.mouse.move(...at(i / 63 * 2 * Math.PI)); await s.wait(28) }
      await s.p.mouse.up()
    }, 9000, [100, 700, 1500, 2300, 3200, 4500, 6500, 8900])
    await s.still('after')
    await s.act('scroll', () => s.wheel(3000, 4000), 7000, [700, 1500, 2300, 3100, 4000, 5000, 6000, 6900])
    await s.act('scroll on', () => s.wheel(4000, 4000), 6500, [700, 1500, 2300, 3100, 4000, 5000, 5800, 6400])
    await s.fps('later')
  } },
}
const wait = ms => new Promise(r => setTimeout(r, ms))
const freeMB = () => Math.round(os.freemem() / 1048576)
const [, , cmd, ...names] = process.argv

const launch = gpu => puppeteer.launch({
  executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless: true,
  userDataDir: `${ROOT}/prof-${gpu ? 'slow' : 'sheet'}`, protocolTimeout: 90000,
  args: ['--mute-audio', '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disk-cache-size=200000000',
    ...(gpu ? ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist'] : ['--disable-gpu'])],
})

async function film(b, name) {
  const site = sites[name]
  const [W, H] = site.size ?? [1440, 900]
  const dir = `${RAW}/${name}`; fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true })
  const ctx = site.fresh ? await b.createBrowserContext() : b, p = await ctx.newPage() // fresh = as a first-time visitor
  await p.setViewport({ width: W, height: H, isMobile: !!site.phone, hasTouch: !!site.phone, deviceScaleFactor: 1 })
  p.on('dialog', d => d.dismiss().catch(() => {}))
  const c = await p.createCDPSession()
  const frames = [], acts = [], notes = {}
  let bytes = 0, reqs = 0, n = 0
  await c.send('Network.enable')
  c.on('Network.loadingFinished', e => { bytes += e.encodedDataLength; reqs++ })
  c.on('Page.screencastFrame', e => {
    c.send('Page.screencastFrameAck', { sessionId: e.sessionId }).catch(() => {})
    const f = `${String(n++).padStart(5, '0')}.jpg`
    frames.push({ t: e.metadata.timestamp * 1000, f }); fs.writeFile(`${dir}/${f}`, Buffer.from(e.data, 'base64'), () => {})
  })
  const roll = () => c.send('Page.startScreencast', { format: 'jpeg', quality: 72, maxWidth: W, maxHeight: H, everyNthFrame: 1 })
  const cut = () => c.send('Page.stopScreencast')
  const s = {
    p, c, W, H, wait, notes,
    // one act: note the time, do the thing, keep filming until `dur` has passed. `at` = which moments go on the sheet
    async act(label, fn, dur, at) {
      const a = { label, t0: Date.now(), at }; acts.push(a)
      try { await fn?.() } catch (e) { a.err = e.message.slice(0, 120) }
      a.did = Date.now() - a.t0
      const left = dur - a.did; if (left > 0) await wait(left)
      a.dur = Date.now() - a.t0
    },
    async glide(x1, y1, x2, y2, ms = 800) {
      const k = Math.max(4, Math.round(ms / 30))
      for (let i = 0; i <= k; i++) { await p.mouse.move(x1 + (x2 - x1) * i / k, y1 + (y2 - y1) * i / k); await wait(ms / k - 4) }
    },
    async drag(x1, y1, x2, y2, ms = 900) { await p.mouse.move(x1, y1); await wait(80); await p.mouse.down(); await s.glide(x1, y1, x2, y2, ms); await p.mouse.up() },
    async wheel(dy, ms = 800) { const k = Math.round(ms / 50); for (let i = 0; i < k; i++) { await p.mouse.wheel({ deltaY: dy / k }); await wait(46) } },
    async click(text, sel = 'button,a,[role=button],[role=tab],summary,label') {
      const pos = await p.evaluate((text, sel) => {
        const re = new RegExp(text, 'i')
        const el = [...document.querySelectorAll(sel)].find(e => re.test((e.innerText || e.getAttribute('aria-label') || '').trim()) && e.getBoundingClientRect().width > 0)
        if (!el) return null
        el.scrollIntoView({ block: 'nearest' }); const r = el.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]
      }, text, sel)
      if (!pos) throw new Error(`no "${text}" to click`)
      await p.mouse.move(...pos); await wait(60); await p.mouse.click(...pos)
    },
    async still(tag) { await p.screenshot({ path: `${STILLS}/${name}-${tag}.jpg`, type: 'jpeg', quality: 80 }).catch(e => { notes[`still ${tag}`] = e.message.slice(0, 80) }) },
    // frames a second the page itself manages, with the filming switched off
    async fps(tag) {
      await cut(); await wait(150)
      notes[`fps ${tag}`] = await p.evaluate(() => new Promise(done => {
        const d = []; let last = performance.now(); const t0 = last
        const f = t => { d.push(t - last); last = t; if (t - t0 < 1500) requestAnimationFrame(f); else { d.shift(); d.sort((a, b) => a - b); done(`${Math.round(1000 * d.length / d.reduce((a, b) => a + b, 0))} (slowest frame ${Math.round(d.at(-1))} ms)`) } }
        requestAnimationFrame(f)
      })).catch(e => e.message.slice(0, 60)); await roll()
    },
    // say no to cookies when there is a no; otherwise leave the bar alone and note it
    async noCookies() {
      const hit = await p.evaluate(() => {
        const re = /^(reject|reject all|decline|decline all|deny|deny all|refuse|no,? thanks|necessary only|only necessary|use necessary cookies only|essential only|reject non-essential|opt out)\b/i
        const el = [...document.querySelectorAll('button,a,[role=button]')].find(e => re.test((e.innerText || '').trim()) && e.getBoundingClientRect().width > 0)
        if (el) { el.click(); return el.innerText.trim() } return null
      }).catch(() => null)
      if (hit) notes.cookies = `pressed "${hit}"`
    },
  }
  await roll()
  let nav
  await s.act('load', async () => { nav = p.goto(site.url, { waitUntil: 'domcontentloaded', timeout: 45000 }).catch(e => { notes.nav = e.message.slice(0, 120) }) }, site.load ?? 6500,
    site.loadAt ?? [300, 600, 1000, 1500, 2200, 3000, 4500, 6300])
  await nav
  Object.assign(notes, await p.evaluate(() => {
    const paint = Object.fromEntries(performance.getEntriesByType('paint').map(e => [e.name, Math.round(e.startTime)]))
    const g = document.createElement('canvas').getContext('webgl'); const x = g?.getExtension('WEBGL_debug_renderer_info')
    return { title: document.title, firstPaint: paint['first-contentful-paint'] ?? paint['first-paint'], tall: document.documentElement.scrollHeight,
      gpu: x ? g.getParameter(x.UNMASKED_RENDERER_WEBGL) : 'no WebGL', canvases: document.querySelectorAll('canvas').length }
  }).catch(e => ({ evalErr: e.message.slice(0, 80) })))
  await s.noCookies()
  await site.play?.(s)
  await cut().catch(() => {}); await wait(200)
  notes.mb = +(bytes / 1048576).toFixed(1); notes.requests = reqs; notes.freeMB = freeMB()
  fs.writeFileSync(`${dir}/meta.json`, JSON.stringify({ name, url: site.url, W, H, notes, acts, frames }))
  await p.close(); if (site.fresh) await ctx.close()
  console.log(name, frames.length, 'frames', JSON.stringify(notes), acts.filter(a => a.err).map(a => `${a.label}: ${a.err}`).join(' | '))
}

async function sheet(b, name) {
  const dir = `${RAW}/${name}`, m = JSON.parse(fs.readFileSync(`${dir}/meta.json`)), p = await b.newPage()
  await p.setContent('<canvas id=c></canvas>')
  // how much of the picture changes between two frames (share of 1/6-size pixels that move by more than 10 of 255)
  await p.evaluate(() => {
    const cache = new Map()
    window.px = async (k, src, w, h) => {
      if (cache.has(k) && k !== 'base' && k !== 'flat') return; const i = new Image(); i.src = src; await i.decode()
      const o = new OffscreenCanvas(w, h).getContext('2d', { willReadFrequently: true }); o.drawImage(i, 0, 0, w, h); cache.set(k, o.getImageData(0, 0, w, h).data)
      if (cache.size > 6) cache.delete([...cache.keys()].find(x => x !== 'base'))
    }
    window.diff = (a, b, w) => {
      const A = cache.get(a), B = cache.get(b); let n = 0, x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1
      for (let i = 0; i < A.length; i += 4) if (Math.max(Math.abs(A[i] - B[i]), Math.abs(A[i + 1] - B[i + 1]), Math.abs(A[i + 2] - B[i + 2])) > 10) {
        n++; const x = (i / 4) % w, y = (i / 4 / w) | 0; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y }
      return { pct: +(100 * n * 4 / A.length).toFixed(2), box: x1 < 0 ? null : [x0 * 6, y0 * 6, x1 * 6 + 6, y1 * 6 + 6] }
    }
    window.flat = k => { const D = cache.get(k), h = {}; for (let i = 0; i < D.length; i += 4) { const q = (D[i] >> 3) << 10 | (D[i + 1] >> 3) << 5 | D[i + 2] >> 3; h[q] = (h[q] || 0) + 1 }
      const [q, n] = Object.entries(h).sort((a, b) => b[1] - a[1])[0]; return { pct: Math.round(400 * n / D.length), rgb: [(q >> 10) * 8, (q >> 5 & 31) * 8, (q & 31) * 8] } }
  })
  const w = Math.round(m.W / 6), h = Math.round(m.H / 6), b64 = f => 'data:image/jpeg;base64,' + fs.readFileSync(`${dir}/${f}`, 'base64')
  const put = async (k, f) => p.evaluate((k, s, w, h) => px(k, s, w, h), k, b64(f), w, h)
  const rows = [], report = []
  for (const a of m.acts) {
    const inAct = m.frames.filter(f => f.t >= a.t0 && f.t <= a.t0 + a.dur), before = m.frames.filter(f => f.t < a.t0).at(-1) ?? inAct[0]
    if (!before) continue
    let line = `${inAct.length} frames`
    if (a.label !== 'load' && inAct.length) {
      const step = Math.max(1, Math.ceil(inAct.length / 90)), some = inAct.filter((_, i) => i < 12 || i % step === 0 || i === inAct.length - 1)
      await put('base', before.f); let prev = 'base', first = null, last = 0, peak = [0, 0], box = null
      for (const f of some) {
        await put(f.f, f.f); const d0 = await p.evaluate((x, w) => diff('base', x, w), f.f, w), d1 = await p.evaluate((x, y, w) => diff(x, y, w), prev, f.f, w)
        const t = Math.round(f.t - a.t0)
        if (first === null && d0.pct > 0.03) first = t
        if (d1.pct > 0.03) last = t
        if (d0.pct > peak[0]) { peak = [d0.pct, t]; box = d0.box }
        prev = f.f
      }
      line += ` · first change ${first ?? 'none'} ms · last change ${last} ms · most changed ${peak[0]}% at ${peak[1]} ms, inside ${box}`
    }
    const lastF = inAct.at(-1) ?? before; await put('flat', lastF.f); const fl = await p.evaluate(() => flat('flat'))
    line += ` · ${fl.pct}% is one colour rgb(${fl.rgb})`
    report.push(`  ${a.label} [did ${a.did} ms]: ${line}`)
    const pick = (a.at ?? [100, 400, 900, a.dur]).map(t => ({ t, f: (m.frames.filter(f => f.t <= a.t0 + t).at(-1) ?? inAct[0] ?? before).f }))
    rows.push(`<h3>${a.label} <i>${line}</i></h3><div class=g>${pick.map(k => `<figure><img src="${b64(k.f)}"><figcaption>${(k.t / 1000).toFixed(2)} s</figcaption></figure>`).join('')}</div>`)
  }
  const cols = m.W < 600 ? 8 : 4
  await p.setViewport({ width: 1640, height: 800 })
  await p.setContent(`<style>body{margin:0;padding:8px;background:#777;font:13px sans-serif;color:#fff}h2{font-size:15px;margin:0 0 4px}h3{font-size:14px;margin:8px 0 3px}i{font-weight:400;font-style:normal;font-size:11px;opacity:.85}.g{display:grid;grid-template-columns:repeat(${cols},1fr);gap:5px}figure{margin:0;position:relative}img{width:100%;display:block}figcaption{position:absolute;right:0;top:0;background:#000a;padding:0 5px;font-size:12px}</style>
    <h2>${name} · ${m.url} · first paint ${m.notes.firstPaint} ms · ${m.notes.mb} MB · ${m.notes.requests} requests · ${JSON.stringify(Object.fromEntries(Object.entries(m.notes).filter(([k]) => k.startsWith('fps'))))}</h2>${rows.join('')}`)
  await p.screenshot({ path: `${SHEETS}/${sites[name].sheet ?? name}.jpg`, type: 'jpeg', quality: 74, fullPage: true })
  await p.close(); console.log(name); console.log(report.join('\n'))
}

// one browser at a time across sessions: hold the lock folder while ours is open; a lock older than 4 minutes was left behind
const LOCK = `${ROOT}/browser.lock`
const takeLock = async () => {
  for (;;) {
    try { fs.mkdirSync(LOCK); return } catch (e) { if (e.code !== 'EEXIST') throw e }
    try { if (Date.now() - fs.statSync(LOCK).mtimeMs > 240000) fs.rmdirSync(LOCK) } catch {}
    await wait(2000)
  }
}
await takeLock()
process.on('exit', () => { try { fs.rmdirSync(LOCK) } catch {} })
for (const sig of ['SIGINT', 'SIGTERM']) process.on(sig, () => process.exit(1))
if (freeMB() < 1500) { console.log('not enough free memory:', freeMB(), 'MB'); process.exit(1) }
const b = await launch(cmd === 'film')
try {
  for (const n of names) {
    if (freeMB() < 900) { console.log('stopping, memory is low:', freeMB(), 'MB'); break }
    try { await (cmd === 'film' ? film : sheet)(b, n) } catch (e) { console.log(n, 'FAILED', e.message.slice(0, 200)) }
  }
} finally { await b.close() }
