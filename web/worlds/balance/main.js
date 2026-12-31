import { load, spring, clamp } from '../data/incident.js'
import { hang, weigh, sides, swing, MAX } from './mobile.js'
import { drawing, pose } from './flat.js'
import { span, amount, times, wrong, trouble, blame, verdicts, giveaway, VERDICT, fix, cap } from './words.js'

const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], params = new URLSearchParams(location.search), root = document.documentElement
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e }
const OUTAGES = await Promise.all(['/incident.json', '/incident-2.json'].map(load))
let which = params.get('inc') === '2' ? 1 : 0, inc = OUTAGES[which]
const tree = hang(inc), nodes = tree.nodes, N = nodes.length, real = swing(tree), copy = swing(tree)
// Everything that belongs to one outage. `take` swaps it while the room goes on moving.
import.meta.hot?.on('vite:beforeFullReload', p => { p.path = '/elsewhere.html' })      // three worlds share one dev server: a save in another one must not restart this page
let W0, side0, runs, first, last, story, gone, begin, verdict, best, decoy, calm, box0, boxCalm, away
// How far a mobile reaches over a whole recording, with the weight on it: left, right, lowest. The camera frames that, so it never moves while you scrub.
const reach = (w, side, ticks, r, only) => { const b = [9, -9, 9, -99]; for (const t of ticks) for (const p of pose(tree, w, side, t)) { if (only && !only.has(p.n.i)) continue; b[3] = Math.max(b[3], p.y + p.n.wire * (only ? .35 : 0) + p.n.size * .5 * Math.abs(Math.sin(p.th))); const c = Math.cos(p.th); b[0] = Math.min(b[0], p.x - p.n.a * c); b[1] = Math.max(b[1], p.x + p.n.b * c); b[2] = Math.min(b[2], p.y - p.n.h - (r && !r.link && r.i === p.n.i ? 1.45 : 0)) } return b }
// A copy has to be calm before it is broken. If its front door was already far from the real one's normal, the run says so on screen, and the opening leaves it alone.
const unsettled = s => { const d = inc.parts[0], a = s.calm(d, 'slowness'), b = inc.real.calm(d, 'slowness'); return a && b && Math.abs(Math.log2(a / b)) > 1.6 ? a : null }
function take(k) {
  which = k; inc = OUTAGES[k]; W0 = weigh(inc.real, inc.parts); side0 = sides(tree, inc.real, W0)
  runs = inc.suspects.map(s => { const w = weigh(s, inc.parts); return { s, w, side: sides(tree, s, w), i: tree.index[s.part], link: s.kind === 'link', early: unsettled(s) } })
  first = inc.real.first; last = inc.real.last
  verdict = verdicts(inc); best = inc.suspects.reduce((b, s, i, a) => s.distance < a[b].distance ? i : b, 0)
  // gone: the second by which everything that goes has gone. story: a minute later, where the opening compares.
  gone = Math.max(...[inc.real, inc.suspects[best]].flatMap(q => q.order.map(p => q.hurtFrom[p])), inc.real.step); story = Math.min(last, gone + 60)
  // The wrong suspect the opening tries: the one furthest from the real failure that still visibly tips. The near miss waits for the visitor.
  const off = runs.map((r, j) => verdict[j] !== 'not' ? -1 : r.early ? 0 : r.s.distance + .3 * Math.max(...pose(tree, r.w, r.side, story).map(p => p.w))), m = Math.max(...off); decoy = m < 0 ? best : off.indexOf(m)
  // The calmest recorded stretch: the longest run of readings with nothing off its normal.
  let a = 0, b = 0, c = -1; inc.real.ticks.forEach((t, i) => { const ok = t < 0 && inc.parts.every(p => !W0.at(p, t)); if (ok) { if (c < 0) c = i; if (i - c > b - a) { a = c; b = i } } else c = -1 }); calm = [inc.real.ticks[a], inc.real.ticks[b]]; begin = Math.max(calm[0], calm[1] - 75)
  const after = q => q.ticks.filter(t => t > 0); box0 = reach(W0, side0, after(inc.real)); boxCalm = reach(W0, side0, [calm[0]]); for (const r of runs) { r.box = reach(r.w, r.side, after(r.s), r); beside1(r) }
  away = [box0[1] - Math.min(...runs.map(r => r.box[0]), boxCalm[0]) + .5, box0[2] - 1.15]      // beside: to the right of it, or below it on a tall screen
}
// Where the words about a weight go: right of it, under it or left of it, wherever they cover no plate.
function beside1(r) {
  const both = [pose(tree, r.w, r.side, story), pose(tree, W0, side0, story)], p = both[0][r.i], n = p.n, x0 = r.link ? 0 : (n.b - n.a) * .25, y0 = r.link ? 0 : n.shape.low(x0), c = Math.cos(p.th), s = Math.sin(p.th)
  const x = p.x + x0 * c - y0 * s, y = p.y + x0 * s + y0 * c + (r.link ? n.wire * .6 : -.7), clash = (a, b, lo, hi) => both.flat().reduce((k, q) => k + Math.max(0, Math.min(b, q.x + q.n.b) - Math.max(a, q.x - q.n.a)) * Math.max(0, Math.min(hi, q.y + .1) - Math.max(lo, q.y - q.n.h)), 0)
  const off = r.link ? n.b + .15 : .46, tries = [['right', clash(x + off, x + off + 2.8, y - .55, y + .2)], ['under', clash(x - 1.4, x + 1.4, y - 1.25, y - .5) + .05], ['left', clash(x - 3.3, x - .46, y - .55, y + .2) + .1]]; r.say = tries.sort((a, b) => a[1] - b[1])[0][0]
  if (r.say === 'under') r.box[2] = Math.min(r.box[2], y - 1.3); r.right = r.say === 'right' && x + off + 2.8 > Math.max(box0[1], boxCalm[1])
}
// The same place in the window, for a tag of this size.
const saySpot = (r, e, px) => { const w = e.offsetWidth, lim = W - (S.mode === 'incident' && !tall() ? $('#sheet').offsetWidth : 0) - 8, say = S.grabbed || !r ? 'right' : S.lifted ? 'under' : r.say; world3d.screen([wx.x, wy.x, wz.x], sc)
  const off = px * (say === 'right' && r?.link && !S.grabbed ? nodes[r.i].b + .15 : .46), at = say === 'right' && sc[0] + off + w > lim ? 'under' : say
  e.style.textAlign = at === 'left' ? 'right' : at === 'under' ? 'center' : ''; return at === 'under' ? [clamp(sc[0] - w / 2, 10, lim - w), sc[1] + px * .5] : [at === 'left' ? Math.max(10, sc[0] - px * .46 - w) : sc[0] + off, sc[1] - (e.id === 'tag-copy' ? 9 : 15)] }
take(which)

// A part and all that hangs from it: what comes forward when you choose it in the room or in the table.
const branch = id => { const on = new Set([tree.index[id]]); for (const n of nodes) if (on.has(n.up)) on.add(n.i); return on }
// ---- state -----------------------------------------------------------------------------------------------------------
const still = matchMedia('(prefers-reduced-motion: reduce)')
const S = { mode: 'opening', o: 0, T: calm[0], tau: null, pick: null, on: 0, slide: 1, part: null, kept: null, playing: false, yaw: 0, pitch: 0, breeze: 1, dirty: true, reply: null, lifted: true, grabbed: false, empty: null, to: null, drawn: 0 }
const slide = { x: 0, v: 0 }, drop = { x: 13, v: 0 }, wx = { x: 0, v: 0 }, wy = { x: 0, v: 0 }, wz = { x: 0, v: 0 }, grow = { x: 0, v: 0 }
let world3d = null, W = innerWidth, H = innerHeight, clock = 0, hand = null, touched = performance.now(), flying = 0
const tall = () => W < 1000 || W / H < 1.05
const wake = () => { touched = performance.now(); S.dirty = true }

// ---- theme, outage ---------------------------------------------------------------------------------------------------
const theme = name => { root.dataset.theme = name; $('#theme').textContent = name === 'dark' ? 'Daylight' : 'Dusk'; world3d?.theme(name); $('meta[name=theme-color]').content = name === 'dark' ? '#1f2b26' : '#c3cfc2'; wake() }
$('#theme').onclick = () => theme(root.dataset.theme === 'dark' ? 'light' : 'dark')
// Two outages hang from the ceiling. Take one, and it happens.
OUTAGES.forEach((o, k) => { const b = el('button'); b.append(el('span', '', trouble(o))); b.onclick = () => outage(k); $('#choose').append(b) })
$('#choose').onpointerenter = $('#choose').onfocusin = () => { S.wait = true }; $('#choose').onpointerleave = $('#choose').onfocusout = () => { S.wait = false }
// Where they hang: under the question while you choose; then the one that happens is the headline, and the other waits by the menu.
function tags() {
  const bs = $$('#choose button'), t = tall(), choosing = document.body.classList.contains('choosing'), left = t ? 16 : 28; let x = left, x2 = (t ? 0 : $('nav').getBoundingClientRect().right) + 26
  bs.forEach((b, k) => {
    const w = b.offsetWidth, on = k === which; let X, Y, z, a = 0, drop
    if (choosing) { z = t ? 1.2 : 1.36; X = x; drop = 20 + k * 7; Y = $('#say').getBoundingClientRect().bottom + drop - 2; x += w * z + 18 }
    else if (on) { z = t ? 1.6 : 1.95; X = left; Y = t ? 66 : 76; a = S.broken ? 2.6 : 0; drop = t ? 12 : Y }
    else { z = 1; X = t ? left + bs[which].offsetWidth * 1.6 + 22 : x2; Y = t ? 72 : 17; drop = t ? 18 : Y; x2 += w + 14 }
    b.style.transform = `translate(${X.toFixed(1)}px,${Y.toFixed(1)}px) rotate(${a}deg) scale(${z})`; b.style.setProperty('--drop', `${(drop / z).toFixed(1)}px`); b.style.setProperty('--at', choosing || !on ? '50%' : `${((t ? 62 : 68) / z / w * 100).toFixed(1)}%`)
  })
}
function outage(k) {
  const was = S.mode; S.wait = false; take(k); fresh(); S.reply = null; S.kept = null; light(null)
  if (was === 'incident') { S.T = calm[1]; S.to = null; S.pick = null; showCopyMarks(); S.slide = 1; accuse(best); S.to = last; S.tau = calm[1]; if (still.matches || !world3d) { S.T = last; S.to = null; signs(); say(); drawMinis() } }
  else { enter('opening'); S.o = 1.4 }
  tags()
}

// ---- the sheet -------------------------------------------------------------------------------------------------------
const list = $('#suspects ul'); let minis = []
function suspects() {
  $('#suspects h2').textContent = `${runs.length} suspects, each tried on a copy`; minis = []; list.replaceChildren(...runs.map((r, k) => {
    const li = el('li'), b = el('button', 'suspect ' + verdict[k]), svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); svg.setAttribute('aria-hidden', 'true')
    minis.push(drawing(svg, tree, { small: true })); const t = el('span', 'txt')
    t.append(el('b', '', cap(r.s.words)), el('span', 'verdict', VERDICT[verdict[k]]), el('span', 'n', `${r.s.held} of ${r.s.of} signs the same`), r.s.standIn ? el('span', 'run', 'stand-in copy') : el('span', 'run', r.s.run))
    b.append(svg, t); li.append(b); b.onclick = () => accuse(k); return li
  }))
}
const drawMinis = () => { const t = S.mode === 'quiet' ? last : S.T, a = pose(tree, W0, side0, t); runs.forEach((r, k) => minis[k].differ(a, pose(tree, r.w, r.side, Math.min(t, r.s.last)))) }

const tilt = (signal, c) => c ? c.way * clamp(c.size / (signal === 'errors' ? .5 : 6), .18, 1) * 26 : 0, SLICE = 'M-16-2H16C13 3 7 5 0 5S-13 3-16-2Z'
function signs() {
  const k = S.pick ?? best, r = runs[k], cells = inc.compare(r.s), body = $('#signs tbody'), from = (run, p) => run.hurtFrom[p]
  const order = c => c.real ? from(inc.real, c.part) ?? 60 * c.real.minute + 1 : 1e5 + (from(r.s, c.part) ?? 0)
  cells.sort((a, b) => a.same - b.same || order(a) - order(b)); const odd = cells.filter(c => !c.same).length, band = t => { const x = el('tr', 'band'), d = el('td', '', t); d.colSpan = 4; x.append(d); return x }
  body.replaceChildren(...cells.flatMap((c, i) => {
    const tr = el('tr', c.same ? 'same' : 'differs'); tr.dataset.part = c.part; tr.tabIndex = 0
    const g = el('td', 'lean'); g.innerHTML = `<svg viewBox="-20 -13 40 26" aria-hidden="true"><path class="r${c.real?.way > 0 ? ' heavy' : ''}" transform="rotate(${tilt(c.signal, c.real)})" d="${SLICE}"/><path class="c" transform="rotate(${tilt(c.signal, c.copy)})" d="${SLICE}"/></svg>`
    const name = el('td', 'name'); name.append(el('b', '', inc.names[c.part]), el('span', '', times({ ...(c.real ?? c.copy), signal: c.signal })), el('i', 'off', c.same ? ' the same' : ' not the same'))
    const cell = (run, x, cls) => { const d = el('td', cls), h = from(run, c.part); const v = run.at(c.part, c.signal, S.T), n = run.calm(c.part, c.signal), was = `was ${c.signal === 'traffic' && n != null ? Math.round(n) : amount(c.signal, n).replace(' fail', '')}`; if (c.signal === 'restarts') { d.append(el('b', x ? '' : 'none', x ? 'restarted' : 'did not'), el('span', '', x ? `minute ${x.minute + 1}` : '')); return d } d.append(el('b', x ? '' : 'none', amount(c.signal, v)), el('span', '', x ? `${h != null ? `from ${span(h)}` : `minute ${x.minute + 1}`}, ${was}` : v != null && n && Math.abs(Math.log2(v / n)) > 1.5 ? `${was}, not steady` : was)); return d }
    tr.append(g, name, cell(inc.real, c.real, 'rv'), cell(r.s, c.copy, 'cv'))
    tr.onpointerenter = tr.onfocus = () => light(c.part); tr.onpointerleave = () => light(S.kept); tr.onclick = () => keep(S.kept === c.part ? null : c.part)
    return i === 0 ? [band(odd ? `${odd} ${odd > 1 ? 'differ' : 'differs'}` : 'None differ'), tr] : i === odd ? [band(`${cells.length - odd} the same`), tr] : [tr]
  }))
  const heads = $$('#signs thead th'), then = `at ${span(S.T)}`; heads[2].textContent = `Real ${then}`; heads[3].textContent = `${r.s.standIn ? 'Stand-in copy' : 'Copy'} ${then}`
  const one = inc.real.order[0], b = runs[best], sure = verdict[best] === 'it', together = inc.real.order.filter(p => inc.real.hurtFrom[p] === inc.real.hurtFrom[one])
  $('#signs .first').textContent = one == null ? '' : (together.length > 1 ? `${together.length} parts went together at ${span(inc.real.hurtFrom[one])}. ` : `${cap(inc.names[one])} went first, at ${span(inc.real.hurtFrom[one])}. `) + (!sure ? '' : b.link ? `The cause was ${b.s.words.replace(/ is blocked$/, '')}, which has no readings of its own.` : together.includes(b.s.part) ? `The cause was one of them, ${inc.names[b.s.part]}.` : W0.known(b.s.part) ? `The cause was ${inc.names[b.s.part]}${inc.real.hurtFrom[b.s.part] != null ? `, which only showed at ${span(inc.real.hurtFrom[b.s.part])}` : ''}.` : `The cause was none of them: the ${inc.names[b.s.part]} says nothing about its own speed.`)
  if (verdict[k] !== 'it') $('#signs .first').textContent = giveaway(inc, r.s)
  if (r.early) $('#signs .first').textContent = `This copy was not calm yet when its fault went in: its ${inc.names[inc.parts[0]]} already took ${amount('slowness', r.early)}. Read its quicker signs with care.`
  $('#signs .key').textContent = 'Solid is the real one, outlined is the copy. Dips: slower, failing or busier. Rises: quicker or fewer calls.'
  const f = fix(inc, b.s); $('#ask h2').textContent = sure ? f.ask : "I can't tell yet."; $('#ask .change').textContent = sure ? f.change : 'No copy failed closely enough like the real one, so there is nothing to ask for.'; $('#ask .acts').hidden = !sure
  $('#ask .small').textContent = S.reply ?? 'Stand-in: no fix has been tried on the copy yet, so nothing backs this one.'
  $$('.suspect').forEach((x, i) => x.setAttribute('aria-pressed', i === S.pick)); $$('[data-slide]').forEach(x => x.setAttribute('aria-pressed', +x.dataset.slide === S.slide))
}
$('#ask .yes').onclick = () => { S.reply = 'You said yes. This is a recording, so nothing was changed.'; signs() }
$('#ask .no').onclick = () => { S.reply = 'You said no. Nothing was changed.'; signs() }
$$('[data-slide]').forEach(b => b.onclick = () => { S.slide = +b.dataset.slide; signs(); wake() })

// ---- names on the plates, and the exact numbers ----------------------------------------------------------------------
const names = nodes.map(n => {
  const b = el('button', 'pl'); b.setAttribute('aria-label', n.name); b.dataset.part = n.id; b.onfocus = () => light(n.id); b.onblur = () => light(S.kept); b.onclick = () => keep(S.kept === n.id ? null : n.id); $('#names').append(b)
  return { b, n, x: 0, y: 0, size: 0 }
})
// Lettering cut to the sheet: one line or two, as large as the belly allows.
function fitNames() {
  const c = document.createElement('canvas').getContext('2d'); c.font = '600 100px Familjen'; const wide = t => c.measureText(t).width / 100
  for (const l of names) {
    const n = l.n, xs = n.shape.T.map((t, i) => [t[0], n.shape.B[i][1]]), chord = y => { let q = xs.filter(p => p[1] < y - .07).map(p => p[0]); if (n.kind === 'door') q = q.filter(x => x > .5); return q.length ? [q[0], q[q.length - 1]] : [0, 0] }
    const words = n.name.split(' '), best = lines => { for (let s = n.size > 3 ? .31 : .235; s > .06; s -= .005) { const pad = n.kind === 'store' ? n.h * .5 - s * .55 * lines.length : n.size > 3 ? .15 : .085, ends = lines.map((_, i) => chord(-pad - s * (i + .92))); if (ends.every((e, i) => e[1] - e[0] - .1 >= wide(lines[i]) * s)) return { s, lines, y: -pad - s * lines.length / 2, x: ends.reduce((a, e) => a + (e[0] + e[1]) / 2, 0) / ends.length } } return { s: 0, lines, x: 0, y: 0 } }
    let f = best([n.name]); if (words.length > 1) for (let i = 1; i < words.length; i++) { const g = best([words.slice(0, i).join(' '), words.slice(i).join(' ')]); if (g.s > f.s * 1.03) f = g }
    l.size = f.s; l.x = f.x; l.y = f.y; l.lines = f.lines; l.b.replaceChildren(...f.lines.flatMap((t, i) => i ? [' ', el('b', '', t)] : [el('b', '', t)]))
  }
}

const moved = (run, p, s) => { const d = el('td'), a = amount(s, run.calm(p, s)), b = amount(s, run.at(p, s, S.T)); d.append(el('b', '', b)); if (a !== b && S.mode !== 'quiet') d.append(el('span', '', `was ${a}`)); return d }
let lit = null, chosen = new Set()
function light(part) { if (lit === part) return; lit = part; chosen = S.kept ? branch(S.kept) : new Set(); S.part = part; wake(); card(); $$('[data-part]').forEach(x => x.classList.toggle('lit', x.dataset.part === part)) }
const keep = id => { S.kept = id; document.body.classList.toggle('chosen', !!id); lit = 0; light(id); $$('#signs tr[data-part]').forEach(x => x.setAttribute('aria-selected', x.dataset.part === id)) }
function card() {
  const c = $('#card'), kept = S.kept && S.part === S.kept; if (!S.part || S.mode === 'opening' || !kept && !S.over) { c.hidden = true; return } c.classList.toggle('by', !kept && !!world3d && !tall()); c.classList.toggle('kept', !!kept)
  const p = S.part, r = S.pick != null && S.on ? runs[S.pick] : null; c.replaceChildren(el('b', 'n', inc.names[p])); const t = el('table'), head = el('tr'); let any = false
  head.append(el('td'), el('th', '', S.mode === 'quiet' ? 'Now' : 'Real')); if (r) head.append(el('th', '', r.s.standIn ? 'Stand-in' : 'Copy')); t.append(head)
  for (const s of ['slowness', 'errors', 'traffic', 'memory']) { const v = inc.real.at(p, s, S.T); if (v == null && r?.s.at(p, s, S.T) == null) continue; if (s !== 'memory') any = true; const row = el('tr'); row.append(el('th', '', { slowness: 'Time', errors: 'Errors', traffic: 'Calls', memory: 'Memory' }[s]), moved(inc.real, p, s)); if (r) row.append(moved(r.s, p, s)); t.append(row) }
  if (t.rows.length > 1) c.append(t); if (!any) c.append(el('p', '', 'Says nothing about its own speed. What is measured is everything that calls it.'))
  const calls = inc.calls.filter(([a]) => a === p).map(x => inc.names[x[1]]), by = inc.calls.filter(([, b]) => b === p).map(x => inc.names[x[0]])
  if (by.length) c.append(el('p', 'who', `Called by ${by.join(', ')}`)); if (calls.length) c.append(el('p', 'who', `Calls ${calls.join(', ')}`)); c.hidden = false
}

// ---- minutes ---------------------------------------------------------------------------------------------------------
const track = $('#track'), stops = () => { const a = Math.max(first, -2 * inc.real.step), b = Math.min(last, Math.ceil((gone + 60) / 30) * 30); return last - b < b * .4 ? [[first, 0], [last, 1]] : [[first, 0], [a, .1], [b, .76], [last, 1]] }
const bend = (v, i, j) => { const s = stops(); let k = 1; while (k < s.length - 1 && v > s[k][i]) k++; const p = s[k - 1], q = s[k]; return p[j] + (v - p[i]) / (q[i] - p[i]) * (q[j] - p[j]) }
const ex = t => bend(t, 0, 1) * 100, unex = f => bend(f, 1, 0)
const lineWidth = () => W - (tall() ? 32 : 56 + (S.mode === 'incident' ? $('#sheet').offsetWidth : 0)), slot = () => (ex(inc.real.step) - ex(0)) / 100 * lineWidth()
function ticks() {
  const box = $('.ticks'), w = lineWidth() / 100, on = [0, last, first], room = t => on.every(q => Math.abs(ex(q) - ex(t)) * w > (q === last ? 58 : q === first ? 44 : 38))
  for (const m of [1, 2, .5, 5, 10, 1.5, 30, 60, .25, .75, 3, 20, 45, 90, 7]) for (const t of [m * 60, -m * 60]) if (t > first && t < last && (t > 0 || m >= 1) && room(t)) on.push(t)
  track.style.setProperty('--mw', clamp(slot() / 2 - 2, 9, 19).toFixed(1) + 'px'); marks($('.marks.real'), inc.real, W0); showCopyMarks()
  const s = stops(); $('.line').style.setProperty('--a', s.length > 2 ? s[1][1] * 100 + '%' : '0%'); $('.line').style.setProperty('--b', s.length > 2 ? s[2][1] * 100 + '%' : '100%')
  box.replaceChildren(...on.sort((a, b) => a - b).map(t => { const m = Math.abs(t) / 60, k = el('i', t === 0 ? 'zero' : '', t === 0 ? 'fault' : `${t < 0 ? '−' : ''}${m % 1 ? span(Math.abs(t)) : m}${t === last ? ' min' : ''}`); k.style.left = ex(t) + '%'; return k }))
}
function marks(box, run, w) {
  const by = {}; for (const p of run.order) (by[run.hurtFrom[p]] ??= []).push(p); box.replaceChildren()
  for (const t in by) by[t].forEach((p, i, all) => { const cols = Math.min(all.length, slot() < 34 ? 2 : 2 + (all.length > 4)), lone = i >= all.length - all.length % cols ? all.length % cols : 0; const m = el('i', w.at(p, +t) < 0 ? 'light' : ''); m.dataset.part = p; m.title = `${inc.names[p]}, ${span(+t)}`; m.style.left = ex(+t) + '%'; m.style.setProperty('--i', Math.floor(i / cols)); m.style.setProperty('--c', i % cols - ((lone || cols) - 1) / 2); box.append(m) })
}
const showCopyMarks = () => S.pick == null ? $('.marks.copy').replaceChildren() : marks($('.marks.copy'), runs[S.pick].s, runs[S.pick].w)
const fresh = () => { suspects(); ticks(); marks($('.marks.real'), inc.real, W0); $$('#choose button').forEach((b, k) => b.setAttribute('aria-pressed', k === which)) }
const setT = t => { S.T = clamp(t, first, last); S.to = S.tau = null; S.lifted = S.pick == null; if (S.mode === 'opening') enter('yours'); wake() }
{
  let down = false; const to = e => { const b = track.getBoundingClientRect(); setT(unex(clamp((e.clientX - b.left) / b.width))) }
  track.onpointerdown = e => { down = true; track.setPointerCapture(e.pointerId); S.playing = false; root.classList.add('scrub'); to(e) }
  track.onpointermove = e => { if (down) return to(e); light(e.target.dataset.part ?? S.kept) }; track.onpointerleave = () => light(S.kept); track.onpointerup = track.onpointercancel = () => { down = false; root.classList.remove('scrub') }
}
$('#play').onclick = () => { if (S.mode === 'opening') enter('yours'); S.playing = !S.playing; S.to = null; if (S.playing && S.T >= last - 1) S.T = calm[1]; wake() }

// ---- acts ------------------------------------------------------------------------------------------------------------
// Put the weight on a suspect: the copy goes level, takes the weight, and plays its own recorded run up to the same second.
function accuse(k) {
  if (S.mode === 'opening') enter('yours'); if (S.mode === 'quiet') enter('incident')
  S.pick = k; S.on = 1; S.empty = null; $('#word').hidden = true; if (S.T < story / 2) S.to = story; showCopyMarks(); signs(); say(); card(); wake()
  if (still.matches || !world3d) { S.tau = null; S.lifted = false; if (S.to != null) { S.T = S.to; S.to = null } drawMinis(); return }
  S.lifted = true; S.tau = calm[1]; flying = 0
}
function drops(i, link) {                                      // the visitor let go of the weight at part i
  const same = runs.map((r, k) => [r, k]).filter(([r]) => r.i === i), hit = same.find(([r]) => r.link === link) ?? same[0]
  if (hit) return accuse(hit[1])
  S.empty = { i, until: performance.now() + 2800 }; S.lifted = true; S.tau = calm[1]
  tell(`Nobody ran a copy with the weight on ${inc.names[nodes[i].id]}, so there is nothing to show.`)
}
// What is left over after the best comparison, by name.
const apart = s => { const d = inc.compare(s).filter(c => !c.same), at = [...new Set(d.map(c => inc.names[c.part]))]; if (!d.length) return ''
  return `${d.length === 1 ? 'One differs' : `${d.length} differ`}, at ${at.length > 4 ? `${at.slice(0, 3).join(', ')} and ${at.length - 3} more parts` : at.length > 1 ? `${at.slice(0, -1).join(', ')} and ${at[at.length - 1]}` : at[0]}.` }
let wordT; const tell = t => { const w = $('#word'); w.textContent = t; w.hidden = false; clearTimeout(wordT); wordT = setTimeout(() => { w.hidden = true }, 4200) }

const lines = t => t.replace(/\. /g, '.\n')
let sayH = 260
function say() { speak(); sayH = $('#say').offsetHeight; closeFor = '' }
function speak() {
  const h = $('#say h1'), p = $('#say p'), a = $('#say .acts'); a.replaceChildren(); const m = S.mode
  if (m === 'opening') return opening()
  if (m === 'yours') {
    const k = S.pick ?? best, r = runs[k], it = verdict[k] === 'it'
    h.replaceChildren(...(it ? [blame(r.s, inc.names[r.s.part]), el('span', '', 'May I?')] : [''])); if (!it) h.textContent = verdict[k] === 'not' ? `Not ${r.link ? 'that line' : inc.names[r.s.part]}.` : "Can't tell."
    p.textContent = `${r.s.held} of ${r.s.of} signs the same. ${it ? apart(r.s) : giveaway(inc, r.s)}`
    const go = el('button', 'go', it ? 'See what it would change' : 'Compare them all'); go.onclick = () => enter('incident'); a.append(go)
    const others = it ? runs.map((x, j) => [x, j]).filter(([, j]) => verdict[j] !== 'it') : [[runs[best], best]], seen = new Set()
    for (const [x, j] of others.slice(0, tall() && H < 1000 ? 2 : 4)) { const t = !it ? 'Put it back' : x.s.kind === 'change' ? `Was it ${x.s.words}?` : `What if ${x.s.words}?`; if (seen.has(t)) continue; seen.add(t); const c = el('button', 'try', t); c.onclick = () => accuse(j); a.append(c) }
  } else if (m === 'incident') { const [a, b] = wrong(inc, S.T); h.textContent = a; p.textContent = lines(b) }
  else { const d = inc.parts[0], t = calm[0]; h.textContent = 'All level.'; p.textContent = `${Math.round(inc.real.at(d, 'traffic', t))} calls a minute at the ${inc.names[d]}. A page takes ${amount('slowness', inc.real.at(d, 'slowness', t))}. Recorded ${day}.` }
}

function enter(mode, opt = {}) {
  if (mode === 'opening' && (still.matches || !world3d)) mode = world3d ? 'yours' : 'incident'
  const was = S.mode; S.mode = mode; document.body.dataset.mode = mode; document.body.classList.toggle('choosing', mode === 'quiet'); told = asked = null; wake(); S.empty = S.to = null; S.playing = false
  $$('[data-go]').forEach(b => b.dataset.go === mode ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'))
  if (mode === 'opening') { S.o = BEGIN; S.on = S.slide = S.yaw = S.pitch = 0; S.pick = null; S.T = calm[0]; S.lifted = true; S.kept = null; light(null) }
  if (mode === 'yours') { S.on = 1; S.slide = still.matches ? 0 : 1; if (S.pick == null) S.pick = best; S.tau = null; S.lifted = false; if (S.T <= calm[1]) S.T = story }
  if (mode === 'incident') { S.yaw = S.pitch = 0; S.on = S.slide = 1; if (S.pick == null) S.pick = best; S.tau = null; S.lifted = false; if (was === 'yours' && !opt.jump && !still.matches) S.to = last; else S.T = last }
  if (mode === 'quiet') { S.yaw = S.pitch = S.on = 0; S.pick = null; S.T = calm[0]; S.tau = null; S.lifted = true; S.kept = null; light(null) }
  const hash = mode === 'incident' ? '#incident' : mode === 'quiet' ? '#quiet' : ''; if (!opt.silent) history.replaceState(null, '', location.pathname + location.search + hash)
  showCopyMarks(); say(); tags(); ticks(); signs(); drawMinis(); card(); $('#sheet').inert = mode !== 'incident'
  if (still.matches || opt.jump) jump()
}
$$('[data-go]').forEach(b => b.onclick = () => enter(b.dataset.go)); $('.brand').onclick = e => { e.preventDefault(); enter('opening') }
addEventListener('hashchange', () => enter(location.hash === '#incident' ? 'incident' : location.hash === '#quiet' ? 'quiet' : 'opening', { silent: true }))

// ---- the opening: a function of its own clock ------------------------------------------------------------------------
const BEGIN = -2.2, END = 10.8, line = (x, a, b) => clamp((x - a) / (b - a)), ramp = (x, a, b) => { const k = line(x, a, b); return k * k * (3 - 2 * k) }
let told = null, asked = null
const five = x => Math.max(5, Math.round(x / 5) * 5), pace = () => { const g = gone + 30; return S.T > calm[1] - 1 && S.T < g ? five(g / 7) : five((last - g) / 6) }
function opening() {                                           // what is said while it plays: first the choice, then what a customer notices
  const ask = S.o < 1.4, [h, p] = ask ? ['What goes wrong?', ''] : S.T > 0 && inc.real.order.some(q => inc.real.hurtFrom[q] <= S.T) ? wrong(inc, S.T) : ['', '']; if (ask !== asked) { asked = ask; document.body.classList.toggle('choosing', ask); told = null }
  const key = h + p; if (key !== told) { told = key; $('#say h1').textContent = h; $('#say p').textContent = lines(p.replace(/ It has been.*$/, '')); $('#say .acts').replaceChildren(); tags() }
}
function script(o) {
  S.T = o < 1.6 ? begin * (1 - line(o, BEGIN, 1.6)) : story * line(o, 1.6, 4.2); S.fast = o < 1.6 ? five(-begin / (1.6 - BEGIN)) : o < 4.2 ? five(story / 2.6) : 0      // slowly enough to see the order
  S.on = o > 3.5 ? 1 : 0
  if (o < 6.85) { S.pick = o > 4.75 ? decoy : null; S.lifted = o < 5.05; S.tau = o < 5.05 ? calm[1] : story * line(o, 5.05, 5.95); S.slide = ramp(o, 5.75, 6.45) }
  else { S.pick = best; S.lifted = o < 7.55; S.tau = o < 7.55 ? calm[1] : story * line(o, 7.55, 8.45); S.slide = o < 7.5 ? 1 - ramp(o, 6.85, 7.4) : ramp(o, 9.1, 9.9) }
  if (o >= END) { S.T = story; enter('yours', { silent: true }) }
}

// ---- where to look ---------------------------------------------------------------------------------------------------
const beside = () => tall() ? [0, away[1]] : [away[0], 0]
const round = (boxes, dx = 0, dy = 0) => { const x0 = Math.min(...boxes.map(b => b[0])), x1 = Math.max(...boxes.map(b => b[1])) + dx, y0 = Math.min(...boxes.map(b => b[2])) + dy; return { x: (x0 + x1) / 2, y: (.8 + y0) / 2, w: x1 - x0 + .3, h: 1 - y0 } }
let closeFor = '', close = null
function closeUp() {
  const on = S.pick != null && S.on, key = [S.kept, S.pick, S.on, which, S.mode, S.slide > .5, W, H].join(); if (key === closeFor) return close && { ...close, yaw: S.yaw, pitch: S.pitch }
  closeFor = key; close = null; const only = branch(S.kept); if (only.size > nodes.length * .7) return null
  const ts = S.mode === 'quiet' ? [calm[0]] : [calm[0], ...inc.real.ticks.filter(q => q > 0)], r = on ? runs[S.pick] : null, bs = [reach(W0, side0, ts, null, only)]; if (r) { const b = reach(r.w, r.side, ts.map(q => Math.min(q, r.s.last)), r, only), [dx, dy] = S.slide > .5 ? [0, 0] : beside(); bs.push([b[0] + dx, b[1] + dx, b[2] + dy, b[3] + dy]) }
  const x0 = Math.min(...bs.map(b => b[0])), x1 = Math.max(...bs.map(b => b[1])), y0 = Math.min(...bs.map(b => b[2])), y1 = Math.max(...bs.map(b => b[3])), t = tall(), inc0 = S.mode === 'incident'
  const free = t ? { l: 12, r: 12, t: inc0 ? 150 : 130, b: inc0 ? H * .38 + 128 : S.mode === 'yours' ? sayH + 150 : 190 } : { l: inc0 ? 60 : Math.min(370, W * .25), r: (inc0 ? $('#sheet').offsetWidth : 0) + 268, t: 130, b: 160 }
  close = { x: (x0 + x1) / 2, y: (y0 + y1) / 2, w: Math.max(x1 - x0 + .4, t ? 4.4 : 6), h: Math.max(y1 - y0 + .3, 4), free }; return { ...close, yaw: S.yaw, pitch: S.pitch }
}
function view() {
  const m = S.mode, t = tall(), near = m !== 'opening' && S.kept && closeUp(); if (near) return near
  const [bx, by] = beside(), cast = m === 'quiet' ? [boxCalm] : m === 'opening' ? S.o < 3.4 ? [boxCalm, box0] : [boxCalm, box0, runs[decoy].box, runs[best].box] : S.pick != null && S.on ? [box0, runs[S.pick].box] : [boxCalm, box0]
  const one = round(cast), two = round(cast, bx, by), side = !t && (m === 'opening' ? S.o > 3.4 && (runs[decoy].right || runs[best].right) : m === 'yours' && S.pick != null && runs[S.pick].right) ? 200 : 40      // room for the words beside a weight on the far right
  if (m === 'opening') { const o = S.o, wide = o > 3.4 && o < 9.2; return { ...(wide ? two : one), yaw: S.yaw + (o < 3.4 ? -.3 + o * .06 : 0), pitch: S.pitch, free: t ? { l: 10, r: 10, t: o < 1.4 ? 262 : 214, b: 184 } : { l: wide ? 30 : Math.min(370, W * .25), r: side, t: 64, b: 142 } } }
  let free; const apart = S.on && S.slide < .5
  if (m === 'incident') free = t ? { l: 12, r: 12, t: W < 640 ? 196 : 128, b: H * .38 + 116 } : { l: 36, r: $('#sheet').offsetWidth + (S.pick != null && runs[S.pick].right && runs[S.pick].link ? 84 : 36), t: 92, b: 134 }
  else if (m === 'yours') free = t ? { l: 10, r: 10, t: 120, b: sayH + 150 } : { l: Math.min(370, W * .25), r: side, t: 60, b: 142 }
  else free = t ? { l: 10, r: 10, t: 290, b: 90 } : { l: Math.min(370, W * .25), r: 40, t: 64, b: 50 }
  return { ...(apart ? two : one), yaw: S.yaw, pitch: S.pitch, free }
}

// ---- hand ------------------------------------------------------------------------------------------------------------
const stage = $('#stage'); let near = null
const overWeight = (x, y) => { if (!world3d || grow.x < .5) return false; const p = world3d.screen([wx.x, wy.x, wz.x], sd); return Math.hypot(p[0] - x, p[1] - y) < Math.max(26, world3d.scale() * .5) }
const pickAt = (x, y) => world3d.pick(x, y, S.on && drop.x < 2)
stage.addEventListener('pointerdown', e => {
  if (!world3d || e.target.closest('button')) return; wake(); stage.setPointerCapture(e.pointerId); const x = e.clientX, y = e.clientY; root.classList.add('grab')
  if (overWeight(x, y)) { if (S.mode === 'opening') enter('yours'); hand = { what: 'weight', x, y, sx: x, sy: y, moved: 0 }; S.lifted = true; S.tau = calm[1]; S.grabbed = true; S.empty = null; return }
  const hit = pickAt(x, y)
  if (hit && S.mode !== 'opening') light(nodes[hit.i].id); hand = hit ? { what: 'plate', hit, mob: hit.which === 'copy' ? copy : real, x, y, sx: x, sy: y, moved: 0, slide: S.slide, was: (hit.which === 'copy' ? copy : real).x[hit.i], hx: [], z: hit.point[2] } : { what: 'room', x, y, sx: x, sy: y, moved: 0, yaw: S.yaw, pitch: S.pitch, hx: [] }
})
stage.addEventListener('pointermove', e => {
  if (!world3d) return; const x = e.clientX, y = e.clientY
  if (!hand) { if (e.pointerType !== 'mouse') return; wake(); const w = overWeight(x, y), h = w ? null : pickAt(x, y); stage.style.cursor = w || h ? 'grab' : ''; if (S.mode !== 'opening') { const on = h && nodes[h.i].id !== S.kept; if (S.over !== !!on) { S.over = !!on; lit = 0 } if (h) S.overOn = h.which === 'copy' ? copy : real; light(h ? nodes[h.i].id : S.kept) } return }
  wake(); hand.x = x; hand.y = y; hand.moved = Math.max(hand.moved, Math.hypot(x - hand.sx, y - hand.sy)); hand.hx?.push([performance.now(), x, y]); if (hand.hx?.length > 6) hand.hx.shift()
  if (hand.what === 'room') { S.yaw = hand.yaw - (x - hand.sx) * .0042; const lim = 1.05; if (Math.abs(S.yaw) > lim) S.yaw = Math.sign(S.yaw) * (lim + (Math.abs(S.yaw) - lim) * .25); S.pitch = clamp(hand.pitch + (y - hand.sy) * .0016, -.16, .3) }
  if (hand.what === 'plate' && hand.moved > 5) {
    const { hit } = hand, dx = Math.abs(x - hand.sx), dy = Math.abs(y - hand.sy), t = tall()
    hand.way ??= hit.which === 'copy' && S.mode !== 'opening' && (t ? hit.i === 0 && dy > dx : dx > dy * 1.3) ? 'slide' : 'tip'
    if (S.over) { S.over = false; card() }
    if (hand.way === 'slide') { S.slide = clamp(hand.slide - (t ? (y - hand.sy) / away[1] * -1 : (x - hand.sx) / away[0]) / world3d.scale(), -.05, 1.05); slide.x = S.slide; slide.v = 0 }
  }
})
function tip(h) {                                              // the sheet goes where the finger goes; everything it hangs from gives a little
  const { hit, mob } = h, i = hit.i, p = world3d.plane(h.x, h.y, h.z), P = mob.P[i], lx = hit.local[0], ly = hit.local[1]; mob.held = i; let want
  if (Math.abs(lx) < .22) want = h.was + (h.sy - h.y) / world3d.scale() * (lx < 0 ? -1 : 1) * .6
  else { const s = Math.sign(lx), a = Math.atan2(p[1] - P[1], Math.max(.05, (p[0] - P[0]) * s / Math.max(.35, Math.cos(mob.yaw[i])))) * s, b = Math.atan2(ly, Math.abs(lx)) * s; want = a - b }
  const lim = .95; if (Math.abs(want) > lim) want = Math.sign(want) * (lim + (1 - Math.exp(lim - Math.abs(want))) * .25)
  const by = want - mob.x[i]; mob.v[i] = mob.v[i] * .6 + clamp(by * 60, -7, 7) * .4; mob.x[i] = want; const pull = want - mob.lean[i], down = (Math.sign(lx) || 1) * pull      // down < 0: the finger pulls down
  for (let j = i, f = Math.min(.3, Math.abs(pull) * .4); nodes[j].up >= 0; f *= .5) { const s = Math.sign(nodes[j].x) || 1; j = nodes[j].up; mob.hand[j] = Math.sign(down) * s * f }
}
const lift = () => {
  if (!hand) return; wake(); const h = hand; hand = null; root.classList.remove('grab')
  if (h.what === 'plate') {
    h.mob.held = -1; h.mob.hand.fill(0)
    if (h.way === 'slide') { const a = h.hx[0], b = h.hx[h.hx.length - 1], v = b[0] > a[0] ? (tall() ? (b[2] - a[2]) / -away[1] : (b[1] - a[1]) / away[0]) / (b[0] - a[0]) / world3d.scale() : 0; S.slide = S.slide - v * 220 > .5 ? 1 : 0; signs() }
    else if (h.moved < 5 && S.mode !== 'opening') { const id = nodes[h.hit.i].id; keep(S.kept === id ? null : id) }
  }
  if (h.what === 'room') { S.yaw = clamp(S.yaw, -1.05, 1.05); if (h.moved < 4) keep(null) }
  if (h.what === 'weight') { S.grabbed = false; const n = near; near = null; if (n && h.moved > 6) drops(n.i, n.link); else if (h.moved <= 6 && S.pick != null) accuse(S.pick); else { S.off = true; S.pick = null; S.lifted = true; S.tau = calm[1]; showCopyMarks(); signs(); card() } }
}
stage.addEventListener('pointerup', lift); stage.addEventListener('pointercancel', lift)
// Without WebGL the flat plates answer too: point for the numbers, click to keep them.
$('#flat').onpointermove = e => { S.over = !!e.target.dataset.part; light(e.target.dataset.part ?? S.kept) }; $('#flat').onpointerleave = () => light(S.kept); $('#flat').onclick = e => { keep(e.target.dataset.part ?? null) }
stage.addEventListener('pointerleave', () => { if (!hand && S.over) { S.over = false; lit = 0; light(S.kept) } })
stage.addEventListener('dblclick', () => { S.yaw = S.pitch = 0; wake() })
addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.altKey) return; const k = e.key, on = e.target.tagName
  if (k === 'ArrowLeft' || k === 'ArrowRight') { S.playing = false; setT(S.T + (k === 'ArrowLeft' ? -1 : 1) * (e.shiftKey ? 30 : 5)); e.preventDefault() }
  else if (k === 'Home' && on !== 'BODY') setT(first); else if (k === 'End' && on !== 'BODY') setT(last)
  else if (k === ' ' && on !== 'BUTTON') { $('#play').click(); e.preventDefault() }
  else if (/^[1-9]$/.test(k) && runs[k - 1]) accuse(k - 1)
  else if (k === 's' && S.mode !== 'opening') { S.slide = S.slide > .5 ? 0 : 1; signs(); wake() } else if (k === 'f') { S.yaw = S.pitch = 0; wake() } else if (k === 'q') enter(S.mode === 'quiet' ? 'incident' : 'quiet')
  else if (k === 'Escape') keep(null); else if (k === 'Enter' && on === 'TR') e.target.click()
})

// ---- every frame -----------------------------------------------------------------------------------------------------
const heatA = new Float64Array(N), heatB = new Float64Array(N), dim = new Float64Array(N), spot = [0, 0, 0], P3 = [0, 0, 0], Q3 = [0, 0, 0], sc = [0, 0], sd = [0, 0], se = [0, 0]
const lean = (mob, w, side, t, heat) => { for (const n of nodes) { const v = w ? w.at(n.id, t) : 0; mob.lean[n.i] = -side[n.i] * v * MAX; heat[n.i] = clamp(v / .36) } }
// Where a weight on part i hangs; fills `out` and returns the point it is tied to.
function under(mob, { i, link }, out) {
  const n = nodes[i]; if (link) { const a = mob.A[i], b = mob.P[i]; for (let k = 0; k < 3; k++) out[k] = a[k] + (b[k] - a[k]) * .4; out[1] -= .1; return a }
  const x = (n.b - n.a) * .25; mob.point(i, x, n.shape.low(x) + .06, 0, P3); out[0] = P3[0]; out[1] = P3[1] - .74; out[2] = P3[2]; return P3
}
function targets() {
  lean(real, W0, side0, S.T, heatA); const r = S.pick != null ? runs[S.pick] : null, bare = !r || S.lifted || S.grabbed || S.empty
  lean(copy, bare ? null : r.w, r ? r.side : side0, r ? Math.min(S.tau ?? S.T, r.s.last) : 0, heatB)
}
let tied = [0, 0, 0], landed = -1
function place(dt) {                                            // where the copy and the weight are
  const [bx, by] = beside(), d = still.matches ? null : dt, to = (s, x, f, z = 1) => { if (d == null) { s.x = x; s.v = 0 } else spring(s, x, d, f, z) }
  if (hand?.way !== 'slide') to(slide, S.slide, S.mode === 'opening' ? 2.4 : .8); to(drop, S.on ? 0 : 13, .62, .92)
  const k = slide.x, t = tall(); copy.origin[0] = bx * (1 - k); copy.origin[1] = by * (1 - k) + drop.x; copy.origin[2] = (t ? 1.1 * (1 - k) : 0) + Math.sin(Math.PI * clamp(k)) * .9
  const r = S.pick != null ? runs[S.pick] : null, px = copy.origin[0] + (t ? -4.6 : 5.9), py = copy.origin[1] - (t ? 6.9 : 6.6); let tie = null; near = null
  if (S.grabbed && hand) {
    const p = world3d.plane(hand.x, hand.y, copy.origin[2]); let bestD = .8; spot[0] = p[0]; spot[1] = p[1]; spot[2] = copy.origin[2] + .35
    for (const n of nodes) for (const link of [false, true]) {
      if (link && !runs.some(q => q.link && q.i === n.i)) continue; const c = Math.cos(copy.x[n.i]), k = Math.sin(copy.x[n.i]), dx = p[0] - copy.P[n.i][0], dy = p[1] - copy.P[n.i][1], lx = dx * c + dy * k, ly = dy * c - dx * k
      const D = link ? Math.hypot(dx, Math.max(-dy, dy - n.wire, 0)) + .12 : Math.hypot(Math.max(-n.a - lx, lx - n.b, 0), Math.max(ly, -n.h - ly, 0)) + n.size * .02; if (D < bestD) { bestD = D; near = { i: n.i, link } }
    }
    if (near) { tie = under(copy, near, Q3); spot[0] += (Q3[0] - spot[0]) * .75; spot[1] += (Q3[1] - spot[1]) * .75 }
  } else if (S.empty) { if (performance.now() > S.empty.until) { S.empty = null; if (S.pick != null) accuse(S.pick) } else tie = under(copy, { i: S.empty.i }, spot) }
  else if (r && S.on && !(S.lifted && flying < .2 && S.mode !== 'opening')) tie = under(copy, r, spot)
  if (!tie && !S.grabbed) { spot[0] = px; spot[1] = py; spot[2] = copy.origin[2] }
  const hung = S.on && drop.x < 6, f = S.grabbed ? 5 : tie && !S.lifted ? 3.2 : 1.9
  if (!hung) { wx.x = px; wy.x = py; wz.x = spot[2]; wx.v = wy.v = wz.v = 0 } else { to(wx, spot[0], f, .85); to(wy, spot[1], f, .85); to(wz, spot[2], f) }
  to(grow, hung ? 1 : 0, 1.6); const there = tie && Math.hypot(wx.x - spot[0], wy.x - spot[1]) < .6
  if (there) for (let q = 0; q < 3; q++) tied[q] = tie[q]; else { tied[0] = wx.x; tied[1] = wy.x + (tie || S.grabbed || S.lifted && r ? .46 : 20); tied[2] = wz.x }
}
function advance(dt) {
  if (S.mode === 'opening') { S.o += dt; if (S.wait && S.o > 1.2 && S.o < 1.4) S.o = 1.2; script(S.o); if (S.mode === 'opening') opening(); return }
  if (S.playing) { S.T = Math.min(last, S.T + dt * pace()); if (S.T >= last) S.playing = false }
  if (S.to != null) { S.T += (S.to - S.T) * Math.min(1, dt * 4); if (Math.abs(S.to - S.T) < .5) { S.T = S.to; S.to = null } }
  if (S.pick != null && S.lifted && !S.grabbed && !S.empty) { flying += dt; if (flying > .75) { S.lifted = false; S.tau = 0 } }       // the weight is on its way
  else if (S.pick != null && S.tau != null && !S.grabbed && !S.empty) { S.tau += dt * Math.max(60, S.T / 1.4); if (S.tau >= S.T) S.tau = null }      // the copy plays its own run
}
function jump() {                                               // no travel: straight to how it is at this instant
  targets(); real.snap(clock, S.breeze); for (let k = 0; k < 2; k++) { place(1e-4); slide.x = S.slide; drop.x = S.on ? 0 : 13; slide.v = drop.v = 0; place(1e-4); copy.snap(clock, S.breeze); place(1e-4); wx.x = spot[0]; wy.x = spot[1]; wz.x = spot[2]; wx.v = wy.v = 0; grow.x = S.on ? 1 : 0 }
  place(1e-4); world3d?.look(view(), null); S.dirty = true
}

const day = new Date(inc.raw.recordedAt * 1000).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' }), put = (e, t) => { if (e.textContent !== t) e.textContent = t }
function dom() {
  const T = S.T, txt = T < 0 ? `${span(-T)} before the fault` : `${span(T)} after the fault`; put($('#now'), txt)
  $('#knob').style.transform = `translateX(${ex(T) / 100 * track.clientWidth}px)`; track.setAttribute('aria-valuemin', first); track.setAttribute('aria-valuemax', last); track.setAttribute('aria-valuenow', Math.round(T)); track.setAttribute('aria-valuetext', txt)
  const fast = S.mode === 'opening' ? S.fast : S.playing ? pace() : 0; put($('#speed'), `Recorded ${day}${fast ? `, ${fast} times faster than life` : ''}`); document.body.classList.toggle('playing', S.playing || S.mode === 'opening')
  if (!world3d) return
  const px = world3d.scale(), show = S.mode === 'incident' || S.mode === 'quiet' || !!S.kept || S.grabbed || !!S.empty
  const onCopy = S.grabbed || !!S.empty, nm = onCopy ? copy : real, cut = !onCopy && S.on && S.pick != null && verdict[S.pick] !== 'it' && S.slide > .5; if (S.cut !== cut) $('#names').classList.toggle('cut', S.cut = cut); if (S.ghost !== onCopy) { S.ghost = onCopy; $('#names').classList.toggle('ghost', onCopy) }
  for (const l of names) {
    const s = l.b.style, o = show && l.size * px > 7.4 ? (S.kept && !S.grabbed && !chosen.has(l.n.i) ? 0 : 1) : 0; if (l.on !== o) { s.opacity = o; s.visibility = o ? 'visible' : 'hidden'; l.on = o } if (!o) continue
    nm.point(l.n.i, l.x, l.y, .04, P3); world3d.screen(P3, sc); nm.point(l.n.i, l.x + .5, l.y, .04, P3); world3d.screen(P3, sd); nm.point(l.n.i, l.x, l.y - .5, .04, P3); world3d.screen(P3, se)
    const k = l.size / 10, f = v => v.toFixed(4); s.transform = `matrix(${f((sd[0] - sc[0]) * k)},${f((sd[1] - sc[1]) * k)},${f((se[0] - sc[0]) * k)},${f((se[1] - sc[1]) * k)},${sc[0].toFixed(2)},${sc[1].toFixed(2)}) translate(-50%,-50%)`
    const hot = heatA[l.n.i] > .5; if (l.hot !== hot) l.b.classList.toggle('hot', l.hot = hot)
  }
  const tc = $('#tag-copy'), r = S.pick != null ? runs[S.pick] : null; tc.hidden = !(r && S.on && drop.x < 1) || !!S.kept && S.mode === 'incident' || S.grabbed || !!S.empty
  if (!tc.hidden) { put(tc, r.s.standIn ? 'stand-in copy' : 'copy, recorded'); const low = S.mode === 'incident' && grow.x > .9; if (low) { const [a, b] = saySpot(r, tc, px); sc[0] = a - 9; sc[1] = b + 9 } else if (tall()) { copy.point(0, -nodes[0].a, 0, 0, P3); world3d.screen(P3, sd); copy.point(0, nodes[0].b, 0, 0, P3); world3d.screen(P3, sc); sc[0] = Math.max(sc[0], sd[0]) - tc.offsetWidth - 9; sc[1] = Math.min(sc[1], sd[1]) - 18 } else { copy.point(0, nodes[0].b, 0, 0, P3); world3d.screen(P3, sc) } tc.style.transform = `translate(${Math.min(sc[0] + 9, W - (S.mode === 'incident' && !tall() ? $('#sheet').offsetWidth : 0) - tc.offsetWidth - 10).toFixed(1)}px,${(sc[1] - 9).toFixed(1)}px)` }
  const tw = $('#tag-weight'), told2 = S.grabbed && near || r && S.on && grow.x > .9 && (S.mode === 'opening' || S.mode === 'yours' && !tall()) && !S.grabbed && !S.empty; tw.hidden = !told2; tw.style.opacity = S.grabbed || Math.abs(slide.v) < .25 && !(S.lifted && Math.abs(wx.v) > 1.5) ? 1 : 0
  if (told2) { if (S.grabbed) { const k = runs.filter(q => q.i === near.i && (q.link === near.link || !near.link)).length; put(tw.firstElementChild, near.link ? `the line to ${inc.names[nodes[near.i].id]}` : inc.names[nodes[near.i].id]); put(tw.lastElementChild, k ? `${k} recorded ${k > 1 ? 'runs' : 'run'}` : 'nobody ran this one') } else { const done = !S.lifted && (S.tau == null || S.tau >= S.T - 1); put(tw.firstElementChild, r.s.words); put(tw.lastElementChild, !done ? '' : verdict[S.pick] === 'it' ? `${r.s.held} of ${r.s.of} signs the same` : `${r.s.of - r.s.held} of ${r.s.of} signs differ`) }
    let [x, y] = saySpot(r, tw, px); if (tall() && S.mode === 'opening') { x = clamp(sc[0] - tw.offsetWidth / 2, 16, W - 16 - tw.offsetWidth); y = H - 134 - tw.offsetHeight } tw.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)` }
  const cd = $('#card'); if (!cd.hidden) { if (cd.classList.contains('by')) { const i = tree.index[S.part], m = S.overOn ?? real, n = nodes[i], right = W - (S.mode === 'incident' ? $('#sheet').offsetWidth : 0) - 10; m.point(i, n.b, 0, 0, P3); world3d.screen(P3, sc); m.point(i, -n.a, 0, 0, P3); world3d.screen(P3, sd); const cw = cd.offsetWidth, ch = cd.offsetHeight, a = Math.max(sc[0], sd[0]) + 14, x = a + cw < right ? a : Math.max(10, Math.min(sc[0], sd[0]) - cw - 14), y = clamp(Math.min(sc[1], sd[1]) - 6, 66, H - ch - 130); cd.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)` } else cd.style.transform = '' }
  const was = $('#was'), held = hand?.what === 'plate' && hand.way === 'tip'; was.hidden = !held
  if (held) { const i = hand.hit.i, m = hand.mob, n = nodes[i]; world3d.screen(m.P[i], sc); was.style.transform = `translate(${sc[0]}px,${sc[1]}px) rotate(${(-m.lean[i] * 180 / Math.PI).toFixed(2)}deg)`; was.firstElementChild.style.cssText = `left:${-(n.a + .35) * px}px;width:${(n.size + .7) * px}px`; was.lastElementChild.style.left = `${(n.b + .42) * px}px` }
}

let fade = 0, then = performance.now(), fps = [], lastT = null, big = null
function flatDraw() { big ??= drawing($('#flat'), tree, { names }); const r = S.pick != null ? runs[S.pick] : null, f = view().free; $('#flat').style.cssText = `position:absolute;left:${f.l}px;top:${f.t}px;width:${W - f.l - f.r}px;height:${H - f.t - f.b}px`; big.set(pose(tree, W0, side0, S.T), r && S.on ? pose(tree, r.w, r.side, S.T) : null, r ? { i: r.i, link: r.link } : null, S.slide > .5 || !r ? null : beside()) }
function frame(now) {
  requestAnimationFrame(frame); if (document.hidden) { then = now; return }
  let dt = clamp((now - then) / 1000, .001, .05); then = now; const idle = (now - touched) / 1000
  S.breeze = still.matches ? 0 : S.breeze + ((idle > 5 && S.mode !== 'opening' ? 0 : 1) - S.breeze) * Math.min(1, dt * .7)
  if (!S.dirty && S.breeze < .004 && !S.playing) return
  S.drawn++; clock += dt; advance(dt); targets(); const free = root.classList.contains('scrub') ? .25 : 1
  if (still.matches) { real.snap(clock, 0); copy.snap(clock, 0) } else { real.step(dt, clock, S.breeze, free); copy.step(dt, clock, S.breeze, free) }
  if (hand?.way === 'tip') { tip(hand); hand.mob.place() }
  place(dt); copy.place()
  if (S.pick != null && !S.lifted) { if (landed !== S.pick) { landed = S.pick; if (!still.matches) copy.kick(runs[landed].i, (nodes[runs[landed].i].lean || 1) * -.5) } } else landed = -1
  let e = 0; for (const n of nodes) { const to = S.grabbed || S.mode === 'opening' ? 0 : S.kept ? (chosen.has(n.i) ? 0 : .88) : S.part && S.part !== n.id ? .12 : 0, d = to - dim[n.i]; dim[n.i] += d * Math.min(1, still.matches ? 1 : dt * 12); e = Math.max(e, Math.abs(d) * .3) }
  { const to = S.grabbed || S.empty ? .72 : 0, d = to - fade; fade += d * Math.min(1, still.matches ? 1 : dt * 11); if (fade < .004) fade = 0; else e = Math.max(e, Math.abs(d) * .3) }
  if (world3d) { e = Math.max(e, world3d.look(view(), still.matches ? null : dt, S.mode === 'opening' ? .62 : .75)); world3d.draw({ a: real, b: copy, heatA, heatB, copyOn: drop.x < 12.5, dim, fade, weightAt: [wx.x, wy.x, wz.x], weightWire: tied, weightTilt: clamp(-wx.v * .03, -.35, .35), weightOn: grow.x > .01 ? grow.x : 0 }) } else flatDraw()
  dom(); const hit = S.mode !== 'quiet' && inc.real.order.some(q => inc.real.hurtFrom[q] <= S.T); if (S.broken !== hit) { document.body.classList.toggle('broken', S.broken = hit); tags() } const wide = !!(S.pick != null && S.on && S.slide < .5); if (S.apart !== wide) document.body.classList.toggle('apart', S.apart = wide); const step = S.to == null && !S.playing && !hand ? S.T : `about ${Math.round(S.T / 5)}`; if (lastT !== step) { lastT = step; if (S.mode === 'incident') { signs(); say(); drawMinis() } if (S.mode !== 'opening') card() }
  e = Math.max(e, real.energy(), copy.energy(), Math.abs(slide.v), Math.abs(drop.v), Math.abs(wx.v), Math.abs(wy.v)); S.dirty = S.mode === 'opening' || !!hand || !!S.empty || S.tau != null || S.to != null || S.lifted && S.pick != null || e > .003
  if (world3d && dt < .05) { fps.push(dt); if (fps.length >= 50) { const m = [...fps].sort((a, b) => a - b)[25]; fps = []; if (m > .0195 && world3d.ratio() > .6) world3d.size(W, H, world3d.ratio() * .86) } }      // give up sharpness before frames
}

const fit = () => { W = innerWidth; H = innerHeight; world3d?.size(W, H, Math.min(devicePixelRatio || 1, W < 700 ? 1.6 : 1.25)); world3d?.look(view(), null); wake() }
addEventListener('resize', () => { fit(); tags(); ticks() })
try { if (params.get('gl') === '0') throw 0; const { room } = await import('./room.js'); world3d = room($('#room'), tree) } catch (e) { if (e) console.info('No WebGL here, drawing it flat.', e.message); document.body.classList.add('noweb'); $('#room').remove(); $('#flat').removeAttribute('hidden') }
theme(params.get('theme') ?? (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'))
await Promise.race([document.fonts.load('600 20px Familjen'), new Promise(r => setTimeout(r, 1200))]); fitNames()
fit(); fresh(); enter(location.hash === '#incident' ? 'incident' : location.hash === '#quiet' ? 'quiet' : 'opening', { silent: true, jump: true })
document.body.classList.add('ready'); requestAnimationFrame(t => { then = t; frame(t) })
window.world = { born: performance.now(),                                                // seek: in the opening its own seconds, elsewhere seconds of the recording
  seek: s => { if (S.mode === 'opening') { S.o = s; script(s); if (S.mode === 'opening') jump() } else { setT(s); jump(); say() } wake() },
  go: (m, k) => { enter(m); if (k != null) accuse(k) }, accuse, light, S, info: () => ({ ...world3d?.gl.info.render, ratio: world3d?.ratio() }), yaw: v => { S.yaw = v; wake() },
  where: id => { const n = id && nodes[tree.index[id]]; const p = world3d.screen(n ? copy.point(n.i, (n.b - n.a) / 2, -n.h * .4) : [wx.x, wy.x, wz.x], [0, 0]); return p.map(Math.round) },      // for tests: where the weight, or a plate of the copy, is in the window
}
