import { load, spring, clamp } from '../data/incident.js'
import { places, sources, churn, paint, dyeAt } from './field.js'
import { customer, since, verdict, change, clock, value, brief, apart, widest, telling, list, how } from './words.js'
import { makeWater } from './water.js'

const $ = (s, el = document) => el.querySelector(s), ask = new URLSearchParams(location.search), el = (tag, cls, html = '') => { const e = document.createElement(tag); if (cls) e.className = cls; e.innerHTML = html; return e }
const still = matchMedia('(prefers-reduced-motion: reduce)'), mixN = (a, b, m) => a + (b - a) * m, cap = s => s[0].toUpperCase() + s.slice(1)
const FILES = ['/incident.json', '/incident-2.json'], incs = await Promise.all(FILES.map(f => load(f)))
await Promise.all(['400 14px Geologica', '300 40px Geologica'].map(f => document.fonts.load(f))).catch(() => {})

// ── what the numbers say ────────────────────────────────────────────────────
const START = -12, LATER = 45
function facts(inc) {
  const { real, suspects, parts, names } = inc, spots = places(parts), R = sources(real), copies = new Map(suspects.map(s => [s, sources(s)])), verdicts = new Map(suspects.map(s => [s, verdict(s, suspects)]))
  const calmest = (run, src) => { let best = run.first, low = 1e9; for (let t = run.first + run.step; t <= -run.step; t += run.step) { const n = troubled(parts, src, t, run) + troubled(parts, src, t - run.step, run) * .7 + (t < run.first + 45 ? .01 : 0); if (n < low) { low = n; best = t } } return best }
  const HOLD = Math.min(real.last, Math.max(60, ...real.order.map(p => real.hurtFrom[p])) + LATER), right = suspects.find(s => verdicts.get(s).key === 'was') ?? suspects[0], cause = verdicts.get(right).key === 'was' ? right.part : null
  // The wrong one shown first: the most tempting, or, when none comes near, the one whose trouble sits in the most other places.
  const elsewhere = s => parts.reduce((n, p) => n + Math.abs(churn(R, null, p, HOLD, real) - churn(copies.get(s), null, p, HOLD, s)), 0), near = s => s.held / s.of >= .4 ? s.held / s.of : 0, wrong = suspects.filter(s => s !== right).sort((a, b) => near(b) - near(a) || elsewhere(b) - elsewhere(a))[0] ?? right
  const loud = [...real.order].sort((a, b) => churn(R, null, b, HOLD, real) - churn(R, null, a, HOLD, real))[0], silent = new Set(parts.filter(p => !real.parts[p] || ['traffic', 'errors', 'slowness'].every(s => (real.parts[p][s] ?? []).every(v => v == null))))
  return { inc, real, suspects, parts, names, spots, R, copies, verdicts, CALM: calmest(real, R), calmOf: new Map(suspects.map(s => [s, calmest(s, copies.get(s))])), HOLD, BACK: (HOLD - START) * .36 /* recorded seconds a ring needs to cross one tray */, right, wrong, cause, silent, SINCE: since(inc),
    why: new Map(suspects.map(s => [s, verdicts.get(s).key === 'was' ? widest(inc, s, names) : telling(inc, s, names) || widest(inc, s, names)])), RATE: Math.max(10, Math.round((real.last - since(inc) + 75) / 90) * 5),
    EDGE: gapNear((spots[parts.indexOf(loud)]?.[0] ?? .45) + .05, spots, parts, names), known: new Set([...real.order, ...real.cells.map(c => c.part), ...(cause ? [cause] : [])]), title: customer(inc, real.last).big }
}
// Where the edge of the copy rests: near the loudest part, but not across a name.
const gapNear = (want, spots, parts, names) => { let best = .5, low = 1e9; for (let x = .34; x <= .66; x += .005) { const n = Math.abs(x - want) * .15 + parts.reduce((s, p, i) => s + Math.max(0, .016 + names[p].length * .0042 - Math.abs(x - spots[i][0])), 0); if (n < low) { low = n; best = x } } return best }
const troubled = (parts, src, t, run) => parts.reduce((n, p) => n + Math.max(0, churn(src, null, p, t, run) - .07), 0)
const outages = incs.map(facts); let F = outages[ask.get('inc') === '2' ? 1 : 0]
let { inc, real, suspects, parts, names, spots, R, copies, verdicts, CALM, calmOf, HOLD, BACK, right, wrong, cause, silent, SINCE, EDGE, known, why, RATE } = F

// ── state: G is what we want, S is what is, springs in between ──────────────
const G = { split: 0, off: 2.3, cov: 1, inc: 0, quiet: 0 }, S = Object.fromEntries(Object.keys(G).map(k => [k, { x: G[k], v: 0 }])), PACE = { split: .9, off: .9, cov: 1.15, inc: 1.15, quiet: 1.15 }
let mode = 'film', wipe = false, T = CALM, Tc = CALM, goT = CALM, goTc = CALM, sus = wrong, phase = 0, film = null, filmT = 0, hold = null, solo = null, soloX = parts.map(() => 1), said = ['', ''], picked = null, playing = null, swap = null
const dirty = { rows: true, bars: true, strip: true, ink: true, thumbs: true, words: true }
let water = null, flat = null
const pack = src => parts.map(p => src[p]), env = () => water?.setEnv(pack(R), pack(copies.get(sus)))

// ── the film and an accusation are only lists of wishes; the springs do the moving ─
let reel = null // time running by itself to another moment
const runTo = (t, long) => { reel = { from: T, to: t, f: 0, long } }
const ramp = (f, a, b, from, to) => mixN(from, to, clamp((f - a) / (b - a)))
const verdictLine = (s, brief) => `${s.held} of ${s.of} signs the same${s.standIn ? ', in a stand-in copy' : ''}.${brief ? '' : ` ${why.get(s)}`}`
function opening(f) {
  const w = f < 8.35 ? wrong : right
  goT = f < 1.4 ? ramp(f, 0, 1.4, CALM, CALM + 6) : f < 1.75 ? ramp(f, 1.4, 1.75, CALM + 6, START) : ramp(f, 1.75, 4.1, START, HOLD)
  goTc = f < 5 ? calmOf.get(w) : f < 7.75 ? ramp(f, 5, 6.35, START, HOLD) : f < 8.35 ? ramp(f, 7.75, 8.3, HOLD, calmOf.get(w)) : f < 8.4 ? calmOf.get(w) : ramp(f, 8.4, 9.6, START, HOLD)
  accused(w); G.off = f < 4.2 ? 2.3 : f < 6.55 ? 1 : f < 7.75 ? 0 : f < 9.75 ? 1 : 0; G.split = f < 4.15 ? 0 : Math.min(1, G.off) // the two trays part, and meet again in the middle
  const c = customer(inc, T)
  say(...(f < 4.5 ? [c.big, c.now] : f < 5 ? ['A healthy copy.', 'The same shop, before anything went wrong.'] : f < 7.2 ? ['Was it this?', cap(w.words) + '.'] : f < 8 ? [verdicts.get(w).words + '.', verdictLine(w, true)] : f < 10.55 ? ['Or this?', cap(w.words) + '.'] : f < 11.8 ? [verdicts.get(w).words + '.', verdictLine(w, true)] : ['May I?', change(w, names)]))
  return f < 12.4
}
const accusing = s => f => {
  goT = HOLD; G.split = G.off = f < 1.9 ? 1 : 0
  if (f < .5 && sus !== s) goTc = calmOf.get(sus); else { accused(s); goTc = f < .6 ? calmOf.get(s) : ramp(f, .6, 1.75, START, HOLD) }
  say(...(f > 2.8 ? [verdicts.get(s).words + '.', verdictLine(s)] : ['Was it this?', cap(s.words) + '.'])); return f < 4
}
function accused(s) { if (s === sus) return; sus = s; env(); mark(s); dirty.rows = dirty.strip = dirty.words = true }
function say(a, b) {
  if (said[0] === a && said[1] === b) return
  const h = $('.say h1'), p = $('.say p'); if (said[0] !== a) { h.textContent = a; if (!still.matches) h.animate([{ opacity: 0, transform: 'translateY(.14em)' }, { opacity: 1, transform: 'none' }], { duration: 260, easing: 'cubic-bezier(.2,.8,.2,1)' }) }
  p.textContent = b; said = [a, b]
}
const yours = () => $('.turn').classList.add('on'), stopFilm = () => { if (film) { film = null; yours() } }

// ── where things are ────────────────────────────────────────────────────────
let W = innerWidth, H = innerHeight, tall = false, boxes = {}
function layout() {
  W = innerWidth; H = innerHeight; tall = W < H
  const tiny = W < 700, top = W <= 900 ? 98 : 72, foot = tiny ? 344 : Math.min(330, 206 + W * .055), m = tiny ? 16 : 32, room = H - top - foot, gap = tall ? 40 : 36
  const sw = Math.min(W - 2 * m, (room - 28) * 1.72), sh = Math.min(room - 28, sw / (tiny ? .92 : tall ? 1.18 : 1.72)), tw = tall ? Math.min(W - 2 * m, 720) : (W - 2 * m - gap) / 2, th = tall ? (room - gap - 28) / 2 : Math.min(room - 28, tw / 1.6)
  const box = q => { const r = $(q).getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height } }
  boxes = { gap, solo: { x: (W - sw) / 2, y: top + (room - 28 - sh) / 2, w: sw, h: sh }, twin: { x: tall ? (W - tw) / 2 : m, y: tall ? top : top + (room - 28 - th) / 2, w: tw, h: th }, inc: box('#tray'), quiet: box('#trayQ'), incTop: $('#tray').offsetTop }
  dirty.bars = dirty.strip = dirty.ink = dirty.words = true
}
const mixR = (a, b, m) => ({ x: mixN(a.x, b.x, m), y: mixN(a.y, b.y, m), w: mixN(a.w, b.w, m), h: mixN(a.h, b.h, m) }), filmRect = split => mixR(boxes.solo, boxes.twin, split)
const trayRect = () => mixR(mixR(filmRect(clamp(S.split.x)), boxes.inc, S.inc.x), boxes.quiet, S.quiet.x)
const sheetRect = r => wipe ? { ...r, x: r.x + S.cov.x * r.w } : tall ? { ...r, x: r.x + Math.max(0, S.off.x - 1) * W * 2.2, y: r.y + Math.min(1, S.off.x) * (r.h + boxes.gap) } : { ...r, x: r.x + S.off.x * (r.w + boxes.gap) }

// ── one step of everything ──────────────────────────────────────────────────
const drops = []; let hand = 0, idle = 0, beat = 1 // rest is still: left alone, the water stops, and a hand anywhere on the page starts it again
const soloTo = i => solo == null || solo === i ? 1 : .1
function step(dt) {
  if (film) { filmT += dt; if (filmT >= 0 && !film(filmT)) { film = null; yours() } }
  if (reel) { reel.f = Math.min(1, reel.f + dt / reel.long); const e = reel.f * reel.f * (3 - 2 * reel.f); goT = goTc = mixN(reel.from, reel.to, e); if (reel.f === 1) reel = null }
  const was = T, wasC = Tc, follow = 1 - Math.exp(-dt * (hold === 'time' ? 60 : 16)); T += (goT - T) * follow; Tc += (goTc - Tc) * follow; if (Math.abs(goT - T) < .01) T = goT; if (Math.abs(goTc - Tc) < .01) Tc = goTc
  if (dt) rate += (Math.max(Math.abs(T - was), Math.abs(Tc - wasC)) / dt - rate) * Math.min(1, dt * 9)
  // The rings run on by themselves, faster when time runs, and backwards when time does. Never quicker than 2.6 a second at one place.
  const a = T - was, b = Tc - wasC, dT = (Math.abs(a) >= Math.abs(b) ? a : Math.max(0, b)) * 30 / BACK
  idle = moving() ? 0 : idle + dt; beat += ((idle < (mode === 'quiet' ? 5 : 14) ? 1 : 0) - beat) * (1 - Math.exp(-dt * (idle < 1 ? 7 : 1.4))); if (beat < .004) beat = 0
  phase += (still.matches ? 0 : dt * 2 * Math.PI * .7 * beat) + clamp(dT * .5, -dt * 16, dt * 11)
  for (const k in S) if (hold !== k) { spring(S[k], G[k], dt, PACE[k], 1); if (Math.abs(S[k].x - G[k]) < .0004 && Math.abs(S[k].v) < .002) { S[k].x = G[k]; S[k].v = 0 } }
  if (mode === 'film' && wipe && (S.cov.x < .003 || S.cov.x > .985)) { if (S.cov.x > .5) { S.off.x = G.off = 2.3; S.off.v = 0 } wipe = false }
  if (mode !== 'film' && !wipe && S.off.x < .004) { wipe = true; S.cov.x = 0; S.cov.v = 0 }
  for (const d of drops) d.age += dt; while (drops.length && drops[0].age > 1.9) drops.shift()
  soloX = soloX.map((x, i) => mixN(x, soloTo(i), 1 - Math.exp(-dt * 12)))
}
const moving = () => film || reel || next || T !== goT || Tc !== goTc || Object.keys(S).some(k => S[k].x !== G[k]) || drops.length || hold || soloX.some((x, i) => Math.abs(x - soloTo(i)) > .01)

// ── names printed on the bottom of the tray ─────────────────────────────────
const inkCv = el('canvas'), ink = inkCv.getContext('2d'), INKPAD = .01; let inkKey = '', inkSay = ''
const halo = (() => { const c = el('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, 'rgba(0,255,0,1)'); r.addColorStop(.55, 'rgba(0,255,0,.75)'); r.addColorStop(1, 'rgba(0,255,0,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); return c })()
const nameSize = w => clamp(9.2 + w * .0036, 10.5, 15), named = (p, w) => w > 520 || known.has(p) || picked === p
function drawInk(r, ratio) {
  const w = Math.round(r.w * (1 + 2 * INKPAD) * ratio), h = Math.round(r.h * (1 + 2 * INKPAD) * ratio), found = cause && sus === right && mode !== 'quiet' && (mode === 'incident' ? wipe : S.off.x < .3 && !film), accusedPart = mode !== 'quiet' && Tc >= START && (mode === 'incident' ? wipe && S.cov.x < .97 : S.off.x < 1.3) ? sus.part : null, say = [picked, found, accusedPart].join(), key = [w, h, say].join()
  if (key === inkKey && !dirty.ink) return
  // While a tray changes size its names stretch a little and are printed afresh every few steps, not every frame.
  if (!dirty.ink && say === inkSay && ['split', 'inc', 'quiet'].some(k => Math.abs(S[k].v) > .03) && Math.abs(w / inkCv.width - 1) < .07 && Math.abs(h / inkCv.height - 1) < .07) return
  inkKey = key; inkSay = say; dirty.ink = false
  inkCv.width = w; inkCv.height = h; ink.setTransform(1, 0, 0, 1, 0, 0); ink.fillStyle = '#000'; ink.fillRect(0, 0, w, h); ink.setTransform(ratio, 0, 0, ratio, r.w * INKPAD * ratio, r.h * INKPAD * ratio); ink.globalCompositeOperation = 'source-over'
  const size = nameSize(r.w); ink.textAlign = 'center'; ink.textBaseline = 'middle'; ink.font = `400 ${size}px Geologica`; ink.globalCompositeOperation = 'source-over'
  parts.forEach((p, i) => { const tw = named(p, r.w) ? ink.measureText(names[p]).width * 1.06 : size, x = clamp(spots[i][0] * r.w, tw / 2 + 16, r.w - tw / 2 - 16); ink.fillStyle = `rgb(0,0,${(i + 1) * 8})`; const more = p === accusedPart ? size * .8 : 0; ink.fillRect(x - tw / 2 - 3 - more, spots[i][1] * r.h - size * .6 - more, tw + 6 + 2 * more, size * 2.8 + 2 * more) }) // whose name it is
  ink.globalCompositeOperation = 'lighter'; ink.strokeStyle = ink.fillStyle = '#f00'
  parts.forEach((p, i) => {
    const x = spots[i][0] * r.w, y = spots[i][1] * r.h, dot = size * .27; ink.font = `${picked === p || (found && p === cause) ? 600 : 400} ${size}px Geologica`; ink.lineWidth = 1.3
    ink.beginPath(); ink.arc(x, y, dot, 0, 7); silent.has(p) ? ink.stroke() : ink.fill()
    if (picked === p) { ink.beginPath(); ink.arc(x, y, dot + 4, 0, 7); ink.stroke() }
    if (!named(p, r.w)) return
    const tw = ink.measureText(names[p]).width, lx = clamp(x, tw / 2 + 16, r.w - tw / 2 - 16), ly = y + size * 1.35; ink.drawImage(halo, lx - tw / 2 - size * 1.2, ly - size * 1.7, tw + size * 2.4, size * 3); ink.fillText(names[p], lx, ly)
    if (p === accusedPart) { const a = tw / 2 + (r.w > 520 ? 11 : 6), t = y - size * 1.05, b = ly + size * 1.05, c = found ? 7 : 5; ink.lineWidth = found ? 1.7 : 1; ink.beginPath(); for (const s of [-1, 1]) { ink.moveTo(lx + s * (a - c), t); ink.lineTo(lx + s * a, t); ink.lineTo(lx + s * a, b); ink.lineTo(lx + s * (a - c), b) } ink.stroke() }
  }); water?.setInk(inkCv)
}

// ── drawing ─────────────────────────────────────────────────────────────────
const THEMES = {
  light: { table: '#F1F2F2', water: '#A5D9D4', deep: '#2F7274', light: '#FFFFFF', dye: '#EA9A06', thin: [.62, .8, 2], inkCol: '#0F2E30', onDye: '#2C1800' },
  dark: { table: '#2B2C2E', water: '#48928E', deep: '#12393B', light: '#FFFFFF', dye: '#EA9A06', thin: [.5, .9, 2.5], inkCol: '#F3FBFA', onDye: '#2C1800' },
}
// What the dye takes out of the light, per colour, so that water full of it is exactly that colour. `thin`: which colour goes first when there is little of it (never through green).
const linear = hex => [1, 3, 5].map(i => Math.pow(parseInt(hex.slice(i, i + 2), 16) / 255, 2.2)), through = x => -Math.log(1 - Math.min(.985, x * .985))
for (const c of Object.values(THEMES)) { const w = linear(c.water), d = linear(c.dye); c.absorb = w.map((x, i) => -Math.log(through(d[i]) / through(x))) }
let canvas = $('#water'), theme = 'light', ratio = Math.min(devicePixelRatio || 1, 1.5)
if (!ask.has('nogl')) try { if (!canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' })?.getExtension('EXT_color_buffer_float')) throw 0; water = makeWater(canvas) } catch (e) { if (e) console.warn('drawing without WebGL:', e.message); water = null }
if (!water) { const c = canvas.cloneNode(); canvas.replaceWith(c); canvas = c; flat = c.getContext('2d'); document.body.classList.add('flat') }
const thumbColors = () => Object.fromEntries(Object.entries(THEMES[theme]).map(([k, c]) => [k, Array.isArray(c) ? c : [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16))]))
function setTheme(t) { theme = t; document.documentElement.dataset.theme = t; if (water) { water.colors(THEMES[t]); water.s.night.value = t === 'dark' ? 1 : 0 } for (const k in dirty) dirty[k] = true; wake() }

function draw() {
  const r = trayRect(), s = sheetRect(r), on = wipe ? S.cov.x < .999 : S.off.x < 2.2; drawInk(r, water ? ratio : 1)
  if (water) {
    const u = water.s, f = water.f, a = Math.sqrt(r.w / r.h); u.real.value.set(r.x, r.y, r.w, r.h); u.sheet.value.set(s.x, s.y, s.w, s.h); u.copyOn.value = on ? 1 : 0; u.wipe.value = wipe ? 1 : 0; u.inkPad.value.set(INKPAD, INKPAD)
    f.clock.value.set(T, Tc, real.first, real.last - real.first); f.phase.value = phase % (2 * Math.PI); f.back.value = BACK; f.hand.value = hand
    parts.forEach((p, i) => f.src.value[i]?.set(spots[i][0] * a, spots[i][1] / a, (i * 2.4) % 6.283, R[p] ? soloX[i] : 0)); f.count.value = Math.min(water.N, parts.length)
    for (let i = 0; i < water.DROPS; i++) { const d = drops[i]; f.drop.value[i].set(d ? d.x * a : 0, d ? d.y / a : 0, d?.age ?? 0, d?.power ?? 0) }
    const src = (A, B) => parts.flatMap((p, i) => A[p] ? [[spots[i][0] * a, spots[i][1] / a, A[p], B?.[p]]] : []), C = copies.get(sus), bare = src(R), both = on ? src(R, C) : bare, alone = src(C)
    parts.forEach((p, i) => { const x = spots[i][0] * a, y = spots[i][1] / a, px = r.x + spots[i][0] * r.w, over = on && px > s.x && r.y + spots[i][1] * r.h > s.y, v = u.tones.value[i]; if (!v) return; const want = (q, now) => { const e = q; return clamp(now + (e > (now > .5 ? .018 : .024) ? .16 : -.16)) }; v.x = want(dyeAt(over ? both : bare, x, y, T, real, BACK), v.x); v.y = want(on && !wipe ? dyeAt(alone, x, y, Tc, real, BACK) : 0, v.y) })
    water.draw()
  } else drawFlat(r, s, on)
  // the things of the page that hang on the water
  const edge = $('#edge'), up = tall && !wipe, showEdge = on && (mode === 'incident' ? wipe : mode === 'film' && !film && S.off.x < 1.02); edge.hidden = !showEdge; edge.classList.toggle('y', up)
  if (showEdge) { edge.classList.toggle('bare', !wipe || S.cov.x > .93 || S.cov.x < .06); edge.style.setProperty('--eh', wipe ? r.h.toFixed(0) + 'px' : '72px'); const covers = Math.round((1 - clamp(wipe ? S.cov.x : S.off.x)) * 100); edge.style.transform = `translate(${(up ? s.x + s.w / 2 : s.x).toFixed(1)}px,${(up ? s.y : s.y + s.h / 2).toFixed(1)}px)`; edge.setAttribute('aria-valuenow', covers); edge.setAttribute('aria-valuetext', `The copy covers ${covers} percent`) }
  if (mode === 'film') { const a = $('#tagReal'), b = $('#tagCopy'); a.style.transform = `translate(${r.x + 4}px,${r.y + r.h + 9}px)`; b.style.transform = `translate(${s.x + 4}px,${s.y + s.h + 9}px)`; a.style.opacity = clamp(S.split.x * 1.6 - .4); b.style.opacity = clamp(S.off.x * 3 - 1.4) }
  else Object.assign($('#parts').style, { transform: `translate(${r.x}px,${r.y}px)`, width: r.w + 'px', height: r.h + 'px' })
}
// Without WebGL: the same formula at a third of the size, drawn only when something changed.
const small = el('canvas')
function drawFlat(r, s, on) {
  const c = THEMES[theme]; if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H }
  flat.fillStyle = c.table; flat.fillRect(0, 0, W, H); if (r.w < 2) return
  small.width = Math.round(r.w / 3); small.height = Math.round(r.h / 3); paint(small.getContext('2d'), small.width, small.height, { parts, spots, real: R, copy: on ? copies.get(sus) : null, run: real, t: T, phase: .6, cover: wipe ? S.cov.x : 0, colors: thumbColors(), back: BACK })
  flat.save(); flat.beginPath(); flat.roundRect(r.x, r.y, r.w, r.h, 22); flat.clip(); flat.imageSmoothingQuality = 'high'; flat.drawImage(small, r.x, r.y, r.w, r.h)
  const a = Math.sqrt(r.w / r.h), list = (A, B) => parts.flatMap((p, i) => A[p] ? [[spots[i][0] * a, spots[i][1] / a, A[p], B?.[p]]] : []), bare = list(R), both = on ? list(R, copies.get(sus)) : bare, tones = parts.map((p, i) => dyeAt(on && wipe && spots[i][0] > S.cov.x ? both : bare, spots[i][0] * a, spots[i][1] / a, T, real, BACK))
  flat.textAlign = 'center'; flat.textBaseline = 'middle'; const size = nameSize(r.w); flat.font = `400 ${size}px Geologica`
  parts.forEach((p, i) => { const x = r.x + spots[i][0] * r.w, y = r.y + spots[i][1] * r.h; flat.fillStyle = flat.strokeStyle = tones[i] > .024 ? c.onDye : c.inkCol; flat.beginPath(); flat.arc(x, y, 3.2, 0, 7); silent.has(p) ? flat.stroke() : flat.fill(); if (named(p, r.w)) { const tw = flat.measureText(names[p]).width; flat.fillText(names[p], clamp(x, r.x + tw / 2 + 14, r.x + r.w - tw / 2 - 14), y + size * 1.35) } })
  if (on && wipe) { flat.fillStyle = c.light; flat.fillRect(s.x - 1, r.y, 2, r.h) } flat.restore()
}

// ── the clock: how hard the whole shop beats, the real one above, the copy below ─
let stripCopy = true, rate = 0, rateShown = 0; const strips = [], X = t => (t - real.first) / (real.last - real.first), css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim()
function makeStrip(box) {
  const cv = el('canvas'), head = el('div', 'head'), now = el('div', 'now', '<b></b><span></span>'); box.append(cv, head, now); box.tabIndex = 0
  for (const [k, v] of [['role', 'slider'], ['aria-label', 'Time'], ['aria-valuemin', real.first], ['aria-valuemax', real.last]]) box.setAttribute(k, v)
  const to = x => { const b = cv.getBoundingClientRect(); setTime(mixN(real.first, real.last, clamp((x - b.left) / b.width))) }
  box.addEventListener('pointerdown', e => { if (e.target.closest('.now')) return; box.setPointerCapture(e.pointerId); hold = 'time'; box.classList.add('held'); stopFilm(); playing = reel = null; to(e.clientX) })
  box.addEventListener('pointermove', e => { if (hold === 'time' && box.hasPointerCapture(e.pointerId)) to(e.clientX) })
  const up = () => { if (hold === 'time') hold = null; box.classList.remove('held') }; box.addEventListener('pointerup', up); box.addEventListener('pointercancel', up)
  box.addEventListener('keydown', e => { if (e.target !== box) return; const d = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -4, PageUp: 4, Home: -1e4, End: 1e4 }[e.key] * real.step; if (!d) return; e.preventDefault(); stopFilm(); playing = reel = null; setTime(clamp(goT + d, real.first, real.last)) })
  strips.push({ box, cv, head, now })
}
function setTime(t) { goT = goTc = t; if (mode === 'film') yours(); wake() }
function fit(cv, w, h) { const d = Math.min(devicePixelRatio || 1, 2); cv.width = Math.round(w * d); cv.height = Math.round(h * d); cv.style.width = w + 'px'; cv.style.height = h + 'px'; const g = cv.getContext('2d'); g.setTransform(d, 0, 0, d, 0, 0); return g }
function drawStrips() {
  const total = (src, run) => run.ticks.map(t => troubled(parts, src, t, run)), a = total(R, real), b = total(copies.get(sus), sus), top = Math.max(...a.filter((x, i) => real.ticks[i] > 0), .5), ink = css('--ink'), dim = css('--dim'), broken = css('--dye')
  for (const { box, cv } of strips) {
    const w = box.clientWidth, h = box.clientHeight; if (!w) continue; const g = fit(cv, w, h), mid = (h - 14) * .52
    const hill = (v, dir, color, alpha) => { g.globalAlpha = alpha; g.fillStyle = color; g.beginPath(); g.moveTo(0, mid); v.forEach((n, i) => g.lineTo(i * w / (v.length - 1), mid + dir * Math.min(1, n / top) * (mid - 1))); g.lineTo(w, mid); g.fill() }
    hill(a, -1, broken, 1); if (stripCopy) hill(b, 1, ink, .5); g.globalAlpha = .35; g.fillStyle = ink; g.fillRect(0, mid - .5, w, 1); g.globalAlpha = 1; g.font = '400 11px Geologica'; g.fillStyle = dim
    const every = [60, 120, 180, 300].find(e => w * e / (real.last - real.first) > 52) ?? 600
    for (let t = Math.ceil(real.first / every) * every; t <= real.last; t += every) { g.textAlign = t === real.first ? 'left' : t === real.last ? 'right' : 'center'; g.fillText(clock(t), X(t) * w, h - 1) }
  }
}
makeStrip($('#strip1')); makeStrip($('#strip2'))
const play = el('button', 'play', '<svg viewBox="0 0 34 34" aria-hidden="true"><circle cx="17" cy="17" r="16" fill="none" stroke="currentColor" stroke-width="1.4"/><path class="a" d="M14 11l9 6-9 6z" fill="currentColor"/><path class="b" d="M13 11h3v12h-3zM18.500 11h3v12h-3z" fill="currentColor"/></svg><span></span>'); play.type = 'button'; $('.when').append(play)
play.onclick = () => { reel = null; playing = playing ? null : { t: T > real.last - 5 ? Math.max(real.first, SINCE - 75) : T }; if (playing) { T = goT = Tc = goTc = playing.t } wake() }

// ── the incident screen ─────────────────────────────────────────────────────
const same = '<svg viewBox="0 0 12 12" role="img" aria-label="same"><path d="M1 4h10M1 8h10" stroke="currentColor" stroke-width="1.7"/></svg>', differs = '<svg viewBox="0 0 12 12" role="img" aria-label="not the same"><path d="M1 4h10M1 8h10M8.500 .5l-5 11" stroke="currentColor" stroke-width="1.7" fill="none"/></svg>'
let rows = [], rowCv = null
function buildRows() {
  const cells = inc.compare(sus).sort((a, b) => a.same - b.same || (a.real ? 0 : 1) - (b.real ? 0 : 1) || (real.hurtFrom[a.part] ?? 1e6) - (real.hurtFrom[b.part] ?? 1e6)), box = $('.signs'); box.innerHTML = ''; rowCv = el('canvas'); box.style.setProperty('--rows', (n => n > 8 ? 8.5 : n)(Math.max(...suspects.map(s => inc.compare(s).length)))) // the same height for every suspect, so the tray never jumps
  box.append(rowCv, el('div', 'row top', `<span>${cells.filter(c => c.same).length} of ${cells.length} signs the same over ${Math.round(real.last / 60)} minutes, ${sus.standIn ? 'stand-in copy' : `run ${sus.run}`}</span><span></span><span class="nums"><span>began</span><span>normal</span><span class="at">real</span><span>copy</span><span>apart</span><span></span></span>`))
  const began = (run, c, side) => !side ? '–' : run.hurtFrom[c.part] != null ? clock(run.hurtFrom[c.part]) : `min ${side.minute + 1}`
  rows = cells.map(c => {
    const b = el('button', `row${c.same ? '' : ' off'}`, `<span>${names[c.part]}<i${c.real ? ' class="r"' : ''}>${how(c.signal, c.real ?? c.copy)}</i></span><span></span><span class="nums"><span>${[...new Set([began(real, c, c.real), began(sus, c, c.copy)])].join(' / ')}</span><span>${brief(c.signal, real.calm(c.part, c.signal))}</span><span></span><span></span><span></span>${c.same ? same : differs}</span>`), n = b.querySelectorAll('.nums > span'), i = parts.indexOf(c.part)
    b.type = 'button'; b.setAttribute('aria-pressed', picked === c.part); b.title = `Real: ${c.real ? how(c.signal, c.real) : 'normal'}. Copy: ${c.copy ? how(c.signal, c.copy) : 'normal'}.`
    const call = on => { solo = on ? i : null; wake() }; b.onpointerenter = e => e.pointerType === 'mouse' && call(true); b.onpointerleave = () => call(false); b.onfocus = () => b.matches(':focus-visible') && call(true); b.onblur = () => call(false); b.onclick = () => pick(picked === c.part ? null : c.part); box.append(b)
    return { c, b, r: n[2], k: n[3], d: n[4] }
  })
}
const dev = (signal, v, calm) => v == null || calm == null ? null : signal === 'slowness' ? Math.log2(Math.max(v, .1) / Math.max(calm, .1)) : signal === 'errors' ? (v - calm) * 6 : signal === 'traffic' ? Math.log2((v + 1) / (calm + 1)) : Math.log2(Math.max(v, .1) / Math.max(calm, .1)) * 4
const ROW = 26
function drawRows() {
  const w = $('#strip2').clientWidth; if (!rowCv || W <= 700 || !w) return; const g = fit(rowCv, w, rows.length * ROW), n = real.ticks.length, bw = clamp(w / (n - 1) * .7, 1.5, 9), broken = css('--dye'), ink = css('--ink')
  rows.forEach(({ c }, j) => {
    const mid = j * ROW + ROW / 2 + .5, line = run => (run.parts[c.part]?.[c.signal] ?? []).map(v => dev(c.signal, v, run.calm(c.part, c.signal))), A = line(real), B = line(sus), top = Math.max(1, ...A.map(x => Math.abs(x ?? 0)), ...B.map(x => Math.abs(x ?? 0))); g.globalAlpha = .16; g.fillStyle = ink; g.fillRect(0, mid - .5, w, 1)
    for (const [v, up, col, run] of [[A, 1, broken, real], [B, 0, ink, sus]]) v.forEach((x, i) => { const px = X(run.ticks[i]) * w - bw / 2; if (x == null) { g.globalAlpha = .3; g.fillStyle = ink; g.fillRect(px + bw / 2 - .75, mid + (up ? -5 : 4), 1.5, 1.5); return } const m = Math.abs(x) / top, hh = Math.max(.8, m * (ROW / 2 - 2.5)); g.globalAlpha = m > .22 ? (up ? 1 : .6) : .22; g.fillStyle = m > .22 ? col : ink; g.fillRect(px, up ? mid - .7 - hh : mid + .7, bw, hh) })
  })
}
let cards = [], chips = []
function buildLists() {
$('.suspects').innerHTML = $('.picks').innerHTML = $('#parts').innerHTML = ''
cards = suspects.map(s => { const b = el('button', 'sus', `<canvas width="136" height="76" aria-hidden="true"></canvas><span><b>${verdicts.get(s).words}</b><span class="w">${cap(s.words)}</span><small>${s.held} of ${s.of} signs the same${s.standIn ? ', stand-in copy' : ''}</small><small>${why.get(s)}</small></span>`); b.type = 'button'; b.setAttribute('role', 'radio'); b.title = `Run ${s.run}`; b.onclick = () => choose(s); $('.suspects').append(b); return { s, b, g: b.querySelector('canvas').getContext('2d') } })

chips = suspects.map(s => { const b = el('button', '', `<span>${cap(s.words)}</span><em>${verdicts.get(s).words.toLowerCase()}</em>`); b.type = 'button'; b.onclick = () => accuse(s); $('.picks').append(b); return { s, b } })
parts.forEach((p, i) => { const b = el('button'); b.type = 'button'; b.setAttribute('aria-label', names[p]); b.style.left = spots[i][0] * 100 + '%'; b.style.top = spots[i][1] * 100 + '%'; b.onclick = () => pick(picked === p ? null : p); $('#parts').append(b) })
}
$('.suspects').addEventListener('keydown', e => { const d = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]; if (!d) return; e.preventDefault(); const i = (suspects.indexOf(swap?.s ?? sus) + d + suspects.length) % suspects.length; choose(suspects[i]); cards[i].b.focus() })
$('.ask').onsubmit = e => { e.preventDefault(); $('.ask .small').textContent = e.submitter?.value === 'yes' ? 'You said yes. This is a recording, so nothing was changed.' : 'You said no. Nothing was changed.' }
function mark(s) { cards.forEach(c => { c.b.setAttribute('aria-checked', c.s === s); c.b.tabIndex = c.s === s ? 0 : -1 }); chips.forEach(c => c.b.setAttribute('aria-pressed', c.s === s)) }
let thumbLeft = 0, thumbT = null, thumbN = 0
function thumbs() { if (thumbT !== T || dirty.thumbs) { thumbLeft = cards.length; thumbT = T; dirty.thumbs = false } if (!thumbLeft) return; thumbLeft--; const c = cards[thumbN++ % cards.length]; paint(c.g, 136, 76, { parts, spots, real: R, copy: copies.get(c.s), run: real, t: T, phase: 1.2, cover: -1, colors: thumbColors(), back: BACK }) }

// Another suspect: the copy slides off, comes back as the other one.
function choose(s) { if (s === sus && !swap) { if (G.cov > .9) G.cov = EDGE; return wake() } swap = { s, back: swap?.back ?? (G.cov > .9 ? EDGE : G.cov) }; G.cov = 1; mark(s); wake() }
function accuse(s) { yours(); film = accusing(s); filmT = S.off.x > .9 ? .3 : 0; mark(s); wake() }

function buildAsk() {
$('.made').textContent = inc.standIn ?? ''
$('.ask .what').textContent = cause ? change(right, names) : 'No suspect failed the way the shop did, so there is nothing safe to change yet.'; $('.answers').hidden = !cause
$('.ask .small').textContent = 'An example: fixes haven’t been tried on the copy yet. Only this would be touched, and nothing happens until you answer.'

{
  const groups = new Map(); real.order.forEach(p => groups.set(real.hurtFrom[p], [...(groups.get(real.hurtFrom[p]) ?? []), names[p]]))
  const quietCause = cause && real.hurtFrom[cause] == null
  $('.order').innerHTML = '<span>First to go wrong</span>' + [...groups].map(([t, n]) => `<span><b>${clock(t)}</b> ${n.join(', ')}</span>`).join('') + (cause && !quietCause ? `<span><b>Began</b> ${right.kind === 'link' ? 'on the line to' : 'in'} ${names[cause]}</span>` : cause ? `<span><b>Never</b> ${names[cause]}${quietCause ? `, ${silent.has(cause) ? 'which reports nothing about its calls' : 'by its own numbers'}. Yet it began there.` : ''}</span>` : '')
}
const c = customer(inc, CALM), n = parts.length - silent.size; $('#quiet h1').textContent = c.big; $('#quiet .wrong p').textContent = c.now; $('#quiet .small').textContent = `The calmest minute of the recording, ${clock(-CALM)} before it broke. The faint rings are the shop’s own traffic. ${n} of ${parts.length} parts report their calls; the hollow ones don’t.`
{ const day = new Date(inc.raw.recordedAt * 1000), d = o => day.toLocaleDateString('en-GB', o); $('.rec').innerHTML = `Recorded ${d({ day: 'numeric', month: 'short' })}<span> ${d({ year: 'numeric' })}</span>` }
for (const s of strips) { s.box.setAttribute('aria-valuemin', real.first); s.box.setAttribute('aria-valuemax', real.last) }
}

// parts you can press

const card = $('#card')
function pick(p) { picked = p; card.hidden = !p; rows.forEach(r => r.b.setAttribute('aria-pressed', r.c.part === p)); if (p) fillCard(); dirty.ink = true; wake() }
const SLOW = { p95: 'Slowest 1 in 20', p75: 'Slowest 1 in 4', p50: 'A typical call' }
function fillCard() {
  const p = picked, r = trayRect(), i = parts.indexOf(p), row = (s, n) => { const now = real.at(p, s, T), c = real.calm(p, s); return now == null && c == null ? '' : `<tr><td>${n}</td><td>${value(s, now)}</td><td>${value(s, c)}</td></tr>` }
  const by = inc.calls.filter(c => c[1] === p).map(c => names[c[0]]), to = inc.calls.filter(c => c[0] === p).map(c => names[c[1]]), h = real.hurtFrom[p]
  card.innerHTML = `<b>${names[p]}</b> <span class="id">${p}</span><table><tr><th></th><th>at ${clock(T)}</th><th>normal</th></tr>${row('slowness', SLOW[real.parts[p]?.slownessIs] ?? 'Time to answer')}${row('errors', 'Calls that fail')}${row('traffic', 'Calls')}${row('memory', 'Memory')}</table><p>${silent.has(p) ? 'It sends no numbers about its calls. ' : h == null ? 'Never clearly in trouble. ' : `In trouble since ${clock(h)}. `}${by.length ? `Called by ${list(by)}. ` : ''}${to.length ? `Calls ${list(to)}.` : ''}</p>`
  const x = r.x + spots[i][0] * r.w, y = r.y + spots[i][1] * r.h, w = Math.min(276, W - 24), h2 = card.offsetHeight; card.style.transform = `translate(${clamp(x + 34 + w < W - 12 ? x + 34 : x - w - 34, 12, W - w - 12)}px,${clamp(y - h2 / 2, 64, Math.max(64, H - h2 - 12))}px)`
}

// ── numbers in words, only when they change ─────────────────────────────────
const put = (e, t) => { if (e.textContent !== t) e.textContent = t }; let wordsT = ''
function words() {
  rateShown = !still.matches && (film || playing || reel) && rate > 8 ? Math.round(rate / 5) * 5 : 0; const key = `${T},${Tc < 0},${rateShown}`; if (key === wordsT && !dirty.words) return; wordsT = key; dirty.words = false; const c = customer(inc, T), part = (T < 0 ? 'before it broke' : 'since it broke') + (rateShown ? ` · ${rateShown}× life` : '')
  for (const s of strips) { s.head.style.transform = `translateX(${X(T) * s.cv.clientWidth}px)`; put(s.now.children[0], clock(Math.abs(T))); put(s.now.children[1], part); s.box.setAttribute('aria-valuenow', Math.round(T)); s.box.setAttribute('aria-valuetext', `${clock(Math.abs(T))} ${T < 0 ? 'before it broke' : 'since it broke'}. ${c.big}`) }
  if (mode === 'film') { $('#tagReal').innerHTML = `The real one <span>${c.now}</span>`; $('#tagCopy').innerHTML = `${sus.standIn && Tc >= 0 ? 'A stand-in copy' : 'A copy'} <span>${Tc < 0 ? 'nothing wrong yet' : cap(sus.words)}</span>`; if (!film && hold === 'time') say(c.big, c.now) }
  put($('#incident h1'), c.big); put($('#incident .wrong p'), c.part ? `${c.now} ${c.before} Since ${new Date((inc.raw.recordedAt + SINCE) * 1000).toLocaleTimeString('en-GB')}, ${clock(SINCE)} after it broke.` : c.now)
  dirty.box = mode === 'incident' && $('#tray').offsetTop !== boxes.incTop
  if (rows.length) put($('.row.top .at'), `real ${clock(T)}`)
  rows.forEach(({ c, r, k, d }) => { const a = real.at(c.part, c.signal, T), b = sus.at(c.part, c.signal, T); put(r, brief(c.signal, a)); put(k, brief(c.signal, b)); put(d, apart(c.signal, a, b)) }); if (picked) fillCard()
}

// ── the loop: runs only while something moves ───────────────────────────────
let raf = 0, last = 0, slow = 0, frames = 0
function wake() { if (!raf && !document.hidden) { last = 0; raf = requestAnimationFrame(tick) } }
function tick(now) {
  raf = 0; const dt = Math.min(.05, last ? (now - last) / 1000 : .016); if (last) quality(now - last); last = now
  if (playing) { playing.t += dt * RATE; goT = goTc = Math.min(real.last, playing.t); if (playing.t >= real.last) playing = null }
  step(dt); if (next && !reel && T === goT && (wipe ? S.cov.x > .97 : S.off.x > 1.9)) { const n = next; next = null; use(n.to); n.then() } if (swap && S.cov.x > .985) { accused(swap.s); G.cov = swap.back; swap = null }
  render(); const seen = mode !== 'incident' || boxes.inc.y + boxes.inc.h > 0, beating = !still.matches && water && seen && beat
  if ((moving() || playing || swap || thumbLeft || beating) && !document.hidden) raf = requestAnimationFrame(tick)
}
function render() {
  const copyHere = mode !== 'film' || S.off.x < 1.9; if (copyHere !== stripCopy) { stripCopy = copyHere; dirty.strip = true }
  if (dirty.rows) { buildRows(); dirty.rows = false; layout() } if (dirty.bars) { drawRows(); dirty.bars = false } if (dirty.strip) { drawStrips(); dirty.strip = false; dirty.words = true }
  words(); if (dirty.box) { dirty.box = false; layout() } draw(); if (mode === 'incident') thumbs(); play.classList.toggle('on', !!playing); put(play.lastChild, playing ? `${RATE} times faster` : 'Play it'); play.setAttribute('aria-label', playing ? `${RATE} times faster, pause` : 'Play it')
}
// Sharpness goes before frames do.
function quality(ms) { if (!water || ms > 120) return; slow += ms; if (++frames < 45) return; const avg = slow / frames; slow = frames = 0; if (avg > 20 && ratio > .62) { ratio = Math.max(.6, ratio * .85); water.size(W, H, ratio); dirty.ink = true } }

// ── hands ───────────────────────────────────────────────────────────────────
let lastDrop = null
const within = (e, b, m = 0) => e.clientX > b.x + m && e.clientX < b.x + b.w - m && e.clientY > b.y + m && e.clientY < b.y + b.h - m
function splash(e, power, force) {
  const r = trayRect(), s = sheetRect(r), b = within(e, r, 8) ? r : !wipe && S.off.x < 2 && within(e, s, 8) ? s : null; if (!b || (still.matches && !force)) return false
  const far = lastDrop ? Math.hypot(e.clientX - lastDrop.x, e.clientY - lastDrop.y) : 99; if (!force && far < 24) return true
  lastDrop = { x: e.clientX, y: e.clientY }; hand = b === s ? 1 : 0; if (drops.length >= 12) drops.shift(); drops.push({ x: (e.clientX - b.x) / b.w, y: (e.clientY - b.y) / b.h, age: 0, power: force ? power : power * clamp(far / 60, .35, 1) }); wake(); return true
}
const overUI = e => e.target.closest?.('#edge, header, aside, .strip, .signs, .say, .turn, #card, a')
for (const n of ['pointermove', 'pointerdown', 'keydown', 'focusin']) addEventListener(n, () => { idle = 0; if (!raf) wake() }, { passive: true, capture: true })
addEventListener('pointermove', e => { if (!hold && !overUI(e)) splash(e, .42) }, { passive: true })
addEventListener('pointerdown', e => {
  if (picked && !e.target.closest('#card, #parts, .signs')) pick(null)
  if (!overUI(e) && splash(e, 1.1, true) && mode === 'film' && S.off.x < 1.6 && within(e, sheetRect(trayRect()))) grab(e, canvas)
})
// The copy follows the hand exactly; let go, and it keeps its speed and settles.
function grab(e, target) {
  const key = mode === 'film' ? 'off' : 'cov', up = tall && key === 'off', pos = ev => up ? ev.clientY : ev.clientX, start = pos(e), s0 = sheetRect(trayRect()), from = up ? s0.y : s0.x; let moved = false; const trail = []
  const at = p => { if (key === 'cov') { const r = trayRect(); return clamp((p - r.x) / r.w) } let lo = 0, hi = up ? 1 : 1.25; for (let i = 0; i < 18; i++) { const m = (lo + hi) / 2, r = filmRect(clamp(m)), q = up ? r.y + m * (r.h + boxes.gap) : r.x + m * (r.w + boxes.gap); if (q < p) lo = m; else hi = m } return lo }
  try { target.setPointerCapture(e.pointerId) } catch {}
  const move = ev => {
    const p = pos(ev); if (!moved && Math.abs(p - start) < 5) return; if (!moved) { moved = true; stopFilm(); playing = swap = reel = null; hold = key; $('#edge').classList.add('held') }
    const x = at(from + p - start); S[key].x = G[key] = x; S[key].v = 0; trail.push([ev.timeStamp, x]); if (trail.length > 6) trail.shift()
    if (key === 'off') { S.split.x = G.split = clamp(x); S.split.v = 0; if (goT !== goTc) goTc = goT; say(...(x < .12 ? [verdicts.get(sus).words + '.', verdictLine(sus)] : ['Was it this?', cap(sus.words) + '.'])) } wake()
  }
  const end = ev => {
    target.removeEventListener('pointermove', move); target.removeEventListener('pointerup', end); target.removeEventListener('pointercancel', end); $('#edge').classList.remove('held'); if (!moved) return; hold = null
    const a = trail[0], b = trail.at(-1), vel = b[0] - a[0] > 8 && ev.timeStamp - b[0] < 80 ? (b[1] - a[1]) / (b[0] - a[0]) * 1000 : 0; let to = clamp(S[key].x + (Math.abs(vel) > 1.2 ? vel * .07 : 0)); S[key].v = clamp(vel, -4, 4)
    if (key === 'off') { to = to > .5 ? 1 : 0; G.split = to } else to = to < .03 ? 0 : to > .97 ? 1 : to; G[key] = to; wake()
  }
  target.addEventListener('pointermove', move); target.addEventListener('pointerup', end); target.addEventListener('pointercancel', end)
}
$('#edge').addEventListener('pointerdown', e => grab(e, $('#edge')))
$('#edge').addEventListener('keydown', e => { const d = { ArrowLeft: -.05, ArrowUp: -.05, ArrowRight: .05, ArrowDown: .05, Home: -1, End: 1 }[e.key]; if (!d) return; e.preventDefault(); if (mode === 'film') { stopFilm(); G.off = G.split = d < 0 ? 0 : 1 } else G.cov = clamp(G.cov + d); wake() })
addEventListener('keydown', e => { if (e.key === 'Escape') pick(null); const s = suspects[+e.key - 1]; if (s && !e.ctrlKey && !e.metaKey && !e.altKey) mode === 'film' ? accuse(s) : mode === 'incident' && choose(s) })

// ── choosing the outage ─────────────────────────────────────────────────────
// Time runs back, the rings close in on where they began, the water is glass; the other outage starts from there.
let next = null
function use(o) { F = o; ({ inc, real, suspects, parts, names, spots, R, copies, verdicts, CALM, calmOf, HOLD, BACK, right, wrong, cause, silent, SINCE, EDGE, known, why, RATE } = F); soloX = parts.map(() => 1); sus = mode === 'film' ? wrong : right; T = goT = CALM; Tc = goTc = calmOf.get(sus); env(); buildLists(); buildAsk(); mark(sus); for (const k in dirty) dirty[k] = true }
function outage(o) {
  pick(null); playing = swap = null; if (o === F && !next) { if (mode !== 'incident') go('film'); return } film = null; $('.turn').classList.remove('on'); outages.forEach((x, i) => $('.outages').children[i].setAttribute('aria-pressed', x === o))
  const stay = mode === 'incident'; runTo(CALM, 1); if (wipe) G.cov = 1; else G.off = 2.3; G.split = 0; if (!stay) { const c = customer(inc, CALM); say(c.big, c.now) }
  next = { to: o, then: () => { if (stay) { runTo(real.last, 1.7); G.cov = EDGE } else if (mode === 'film') { film = opening; filmT = .7 } else go('film') } }; if (still.matches) { next = reel = null; use(o); go(stay ? 'incident' : 'film', true) } wake()
}
outages.forEach(o => { const b = el('button', '', o.title.replace(/\.$/, '')); b.type = 'button'; b.onclick = () => outage(o); $('.outages').append(b) })

// ── going from one view to another ──────────────────────────────────────────
function go(to, jump) {
  const old = mode; mode = to; document.body.dataset.mode = to; pick(null); playing = solo = swap = reel = next = null; scrollTo(0, 0); document.querySelectorAll('nav a').forEach(a => a.dataset.go === to ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')); layout()
  G.inc = to === 'film' ? 0 : 1; G.quiet = to === 'quiet' ? 1 : 0; G.split = 0
  if (to === 'film') { film = opening; filmT = old === 'film' ? 0 : -.6; $('.turn').classList.remove('on'); if (wipe) G.cov = 1; else S.off = { x: G.off = 2.3, v: 0 }; goT = goTc = CALM }
  else { film = null; const away = S.off.x > 1.9; G.off = 0; if (away) { wipe = true; S.cov = { x: 1, v: 0 }; S.off = { x: 0, v: 0 } } G.cov = to === 'incident' ? EDGE : 1; if (to === 'incident') accused(right); const far = to === 'incident' ? real.last : CALM; jump ? goT = goTc = far : runTo(far, to === 'incident' ? .9 : 1.3) }
  outages.forEach((o, i) => $('.outages').children[i].setAttribute('aria-pressed', o === F && to !== 'quiet'))
  mark(sus); for (const k in dirty) if (k !== 'rows') dirty[k] = true
  if (jump || still.matches) { for (const k in S) S[k] = { x: G[k], v: 0 }; reel = null; if (to !== 'film') goT = goTc = to === 'incident' ? real.last : CALM; T = goT; Tc = goTc; wipe = to !== 'film'; if (to === 'film') { S.off.x = G.off = 2.3; filmT = 0; if (still.matches) stills() } } wake()
}
// Any moment of the film, by running it from the start.
function seek(f) { mode = 'film'; document.body.dataset.mode = 'film'; Object.assign(G, { split: 0, off: 2.3, cov: 1, inc: 0, quiet: 0 }); for (const k in S) S[k] = { x: G[k], v: 0 }; wipe = false; phase = 0; T = Tc = goT = goTc = CALM; film = opening; filmT = 0; for (let t = 0; t < f && film; t += 1 / 120) step(1 / 120); dirty.words = true; render() }
// Less motion: the same film as seven stills.
let stillTimer = 0
function stills() { clearTimeout(stillTimer); const marks = [.8, 4.1, 6.3, 7.6, 9.7, 11, 12.45]; let i = 0; const next = () => { if (mode !== 'film') return; seek(marks[i]); film = null; if (++i < marks.length) stillTimer = setTimeout(next, 2600); else { yours(); for (const k in S) S[k] = { x: G[k], v: 0 }; wake() } }; next() }
document.querySelectorAll('[data-go], .open, .mark').forEach(a => a.addEventListener('click', e => { e.preventDefault(); const to = a.dataset.go ?? (a.classList.contains('open') ? 'incident' : 'film'); history.replaceState(null, '', to === 'film' ? location.pathname + location.search : '#' + to); go(to) }))
const fromHash = () => ({ '#incident': 'incident', '#quiet': 'quiet' })[location.hash] ?? 'film'; addEventListener('hashchange', () => go(fromHash()))
addEventListener('wheel', e => { if (mode === 'film' && !film && e.deltaY > 30) { history.replaceState(null, '', '#incident'); go('incident') } }, { passive: true })
addEventListener('resize', () => { water?.size(innerWidth, innerHeight, ratio); layout(); wake() })
addEventListener('scroll', () => { const r = $('#tray').getBoundingClientRect(); boxes.inc = { x: r.left, y: r.top, w: r.width, h: r.height }; if (picked) fillCard(); wake() }, { passive: true })
document.addEventListener('visibilitychange', wake); still.addEventListener('change', wake); canvas.addEventListener('webglcontextrestored', () => { env(); dirty.ink = true; wake() })
let saved = null; try { saved = localStorage.getItem('water-theme') } catch {}
const system = matchMedia('(prefers-color-scheme: dark)'); setTheme(saved ?? (system.matches ? 'dark' : 'light')); system.addEventListener('change', () => { if (!saved) setTheme(system.matches ? 'dark' : 'light') })
$('.theme').onclick = () => { saved = theme === 'dark' ? 'light' : 'dark'; try { localStorage.setItem('water-theme', saved) } catch {} setTheme(saved) }

if (import.meta.hot && ask.has('steady')) import.meta.hot.on('vite:beforeFullReload', () => { throw Error('steady: not reloading for somebody else’s save') }) // for measuring only
water?.size(W, H, ratio); env(); film = null; use(F); go(water ? fromHash() : fromHash() === 'quiet' ? 'quiet' : 'incident', true)
window.world = { outage: i => outage(outages[i]), seek: f => { clearTimeout(stillTimer); seek(f); film = null; for (const k in G) G[k] = S[k].x; goT = T; goTc = Tc; wake() }, go, time: setTime, accuse: i => accuse(suspects[i]), choose: i => choose(suspects[i]), get state() { return { mode, T: +T.toFixed(1), Tc: +Tc.toFixed(1), suspect: sus.run, filmT: +filmT.toFixed(2), ratio, wipe, S: Object.fromEntries(Object.entries(S).map(([k, v]) => [k, +v.x.toFixed(3)])) } } }
