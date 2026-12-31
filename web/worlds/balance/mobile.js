// The shop as a hanging mobile: silhouettes, how it is hung, what each part weighs at a given second, and how it swings.
// No three.js here, so the drawing without WebGL and the little outlines in the list use exactly the same thing.
import { clamp } from '../data/incident.js'

export const MAX = 26 * Math.PI / 180            // a part as far from its normal as the recording can say

// ---- weight ----------------------------------------------------------------------------------------------------------
// `hurt` says how far, not which way. The way is that of the signal that is furthest out, worked out as data/make.py does it.
// + = heavy: slower, failing, busier.  - = light: quicker, fewer calls.
const FLOOR = { errors: 0.01, slowness: 0.15, traffic: 0.15 }, LOG = { slowness: 1, traffic: 1 }
const mid = a => { const s = [...a].sort((x, y) => x - y), n = s.length; return n ? (n % 2 ? s[n >> 1] : (s[n / 2 - 1] + s[n / 2]) / 2) : null }
export function weigh(run, parts) {
  const out = {}
  for (const p of parts) {
    const rec = run.parts[p]; if (!rec) { out[p] = null; continue }
    const best = run.ticks.map(() => [0, 1, null])
    for (const name of ['traffic', 'errors', 'slowness']) {
      const f = LOG[name] ? x => Math.log2(Math.max(x, 1e-6)) : x => x, v = rec[name] ?? []
      const calm = v.filter((x, i) => x != null && run.ticks[i] <= 0).map(f); if (calm.length < 5) continue
      const m = mid(calm), spread = Math.max(1.4826 * mid(calm.map(c => Math.abs(c - m))), FLOOR[name])
      v.forEach((x, i) => { if (x != null) { const z = (f(x) - m) / spread; if (Math.abs(z) > best[i][0]) best[i] = [Math.abs(z), Math.sign(z), name] } })
    }
    out[p] = { signed: rec.hurt.map((h, i) => h * best[i][1]), why: best.map((b, i) => rec.hurt[i] ? b[2] : null), known: ['traffic', 'errors', 'slowness'].some(k => rec[k]?.some(x => x != null)) }
  }
  const at = (p, t) => {
    const s = out[p]?.signed; if (!s) return 0
    const x = clamp((t - run.first) / run.step, 0, s.length - 1), i = Math.floor(x), j = Math.min(s.length - 1, i + 1)
    return s[i] + (s[j] - s[i]) * (x - i)
  }
  const why = (p, t) => out[p]?.why[Math.round(clamp((t - run.first) / run.step, 0, run.ticks.length - 1))] ?? null
  return { at, why, known: p => !!out[p]?.known }
}

// ---- how it is hung --------------------------------------------------------------------------------------------------
// a, b: how far the sheet reaches left and right of its wire. h: how deep. x: where on the caller it hangs. wire: how long. lean: which end dips when heavy.
const HANG = {
  'frontend-proxy':  { kind: 'door',  a: 2.15, b: 2.15, h: .88, x: 0,     wire: 0,    lean: -1, yaw: .05 },
  'frontend':        { kind: 'page',  a: 4.5,  b: 3.7,  h: .9,  x: -1.4,  wire: 0.46,   lean: 0,  yaw: -.05 },
  'product-catalog': { kind: 'part',  a: 1.32, b: 1.0,  h: .78, x: -4.05, wire: 0.96,  lean: -1, yaw: .14 },
  'recommendation':  { kind: 'part',  a: .86,  b: .86,  h: .8,  x: -2.89, wire: 3.4, lean: -1, yaw: -.15 },
  'cart':            { kind: 'part',  a: .82,  b: .82,  h: .68, x: -1.9,  wire: 0.65,  lean: -1, yaw: .12 },
  'ad':              { kind: 'part',  a: .74,  b: .74,  h: .6,  x: -0.9,  wire: 3.03,  lean: -1, yaw: -.16 },
  'currency':        { kind: 'part',  a: .78,  b: .78,  h: .6,  x: 2.81,   wire: 0.78,  lean: 1,  yaw: .14 },
  'checkout':        { kind: 'part',  a: 1.95, b: 2.4,  h: .84, x: 1.24,   wire: 1.74, lean: 0,  yaw: .07 },
  'payment':         { kind: 'part',  a: .84,  b: .88,  h: .8,  x: 2.16,   wire: 0.92,   lean: 1,  yaw: -.14 },
  'shipping':        { kind: 'part',  a: .86,  b: .86,  h: .7,  x: 1.33,  wire: 1.94, lean: 1,  yaw: .12 },
  'quote':           { kind: 'part',  a: .82,  b: .84,  h: .8,  x: 0.37,   wire: 0.37,   lean: 1,  yaw: -.1 },
  'email':           { kind: 'part',  a: .74,  b: .74,  h: .76, x: -0.13,    wire: 0.51,   lean: -1, yaw: .15 },
  'kafka':           { kind: 'queue', a: 1.08, b: 1.08, h: .66, x: -1.07,  wire: 2.74,  lean: 0,  yaw: -.08 },
  'accounting':      { kind: 'part',  a: .82,  b: .8,   h: .66, x: -0.97,   wire: 0.55,   lean: -1, yaw: .14 },
  'fraud-detection': { kind: 'part',  a: .78,  b: .78,  h: .76, x: 0.71,   wire: 0.38, lean: 1,  yaw: -.13 },
  'astronomy-db':    { kind: 'store', a: .84,  b: .84,  h: 1.1, x: -0.5,   wire: 0.42,  lean: -1, yaw: -.07 },
  'valkey-cart':     { kind: 'store', a: .66,  b: .66,  h: .9,  x: -0.17,    wire: 0.41,  lean: -1, yaw: -.12 },
}
// Who a part hangs from: its main caller. The other calls are real too; they are named beside a part's numbers.
const CALLER = { 'product-catalog': 'frontend', currency: 'frontend', cart: 'frontend', 'astronomy-db': 'product-catalog' }

export function hang(inc) {
  const up = {}
  for (const [from, to] of inc.calls) if (!up[to] || CALLER[to] === from) up[to] = from
  const top = inc.parts.find(p => !up[p]), depth = p => up[p] ? 1 + depth(up[p]) : 0
  const names = [...inc.parts].sort((a, b) => depth(a) - depth(b)), index = Object.fromEntries(names.map((n, i) => [n, i]))
  const nodes = names.map((id, i) => {
    const kids = names.filter(n => up[n] === id), g = HANG[id] ?? { kind: 'part', a: .6, b: .6, h: .46, wire: .8 + .5 * (i % 3), lean: 1, yaw: 0 }
    const x = g.x ?? 0, size = g.a + g.b
    return { id, i, name: inc.names[id] ?? id, up: id === top ? -1 : index[up[id]], kids: kids.map(k => index[k]), ...g, x, size, seed: i * 2.399, freq: clamp(1.25 / Math.sqrt(size), .5, 1.15) }
  })
  for (const n of nodes) n.shape = shape(n)
  for (const n of nodes) if (n.up >= 0) n.y = nodes[n.up].shape.low(n.x) + .075     // where on the caller the wire is tied
  const others = inc.calls.filter(([a, b]) => up[b] !== a).map(([a, b]) => [index[a], index[b]])
  return { nodes, index, others }
}

// Which side of a many-armed part the trouble hangs on, once for a whole recording, so that a lean never flips by itself.
export function sides(tree, run, weight) {
  const mean = tree.nodes.map(n => { let s = 0, k = 0; for (const t of run.ticks) if (t > 0) { s += Math.abs(weight.at(n.id, t)); k++ } return s / Math.max(1, k) })
  return tree.nodes.map(n => { if (n.lean) return n.lean; const t = n.kids.reduce((s, k) => s + mean[k] * tree.nodes[k].x, 0); return t < 0 ? -1 : 1 })
}

// ---- silhouettes -----------------------------------------------------------------------------------------------------
// Every sheet is flat on top and has its own belly: two rows of points, top and bottom, left to right.
function shape({ kind, a, b, h }) {
  const belly = {
    part: v => (1 - v ** 2) ** .78, page: v => (1 - v ** 2.6) ** .8, store: v => (1 - v ** 5) ** .42, door: v => (1 - v ** 26) ** .5, queue: v => (1 - v ** 16) ** .5,
  }[kind] ?? (v => Math.sqrt(1 - v * v))
  const arch = kind === 'door' ? { x: 0, w: .92, h: h * .7 } : null
  const low = x => {
    const v = clamp(x < 0 ? x / -a : x / b), u = (x + a) / (a + b)
    let y = -h * belly(v)
    if (kind === 'queue') y *= .66 + .34 * Math.sqrt(Math.abs(Math.sin(Math.PI * 3 * u)))
    if (arch) { const s = (x - arch.x) / (arch.w / 2); if (Math.abs(s) < 1) y += arch.h * Math.sqrt(1 - s ** 4) }
    return Math.min(y, -.035)
  }
  const xs = new Set(), n = Math.round(26 + (a + b) * 9)
  for (let i = 0; i <= n; i++) { const c = (1 - Math.cos(Math.PI * i / n)) / 2, u = .55 * c + .45 * i / n; xs.add(-a + (a + b) * u) }
  for (const e of [.0004, .002, .006, .012, .022, .035]) { xs.add(-a + (a + b) * e); xs.add(b - (a + b) * e) }
  if (arch) for (let i = 0; i <= 22; i++) xs.add(arch.x - arch.w / 2 * Math.cos(Math.PI * i / 22))
  if (kind === 'queue') for (const k of [1, 2]) for (const d of [-.03, -.014, -.005, 0, .005, .014, .03]) xs.add(-a + (a + b) * (k / 3 + d))
  const cols = [...xs].sort((p, q) => p - q), r = kind === 'part' || kind === 'page' ? 0 : .06
  const high = x => { const d = Math.min(x + a, b - x); return d >= r ? 0 : -(r - Math.sqrt(Math.max(0, r * r - (r - d) ** 2))) * .7 }
  const T = cols.map(x => [x, high(x)]), B = cols.map(x => [x, Math.min(low(x), high(x) - .02)])
  // Inner rims: the outline moved inwards by w, measured square to the edge.
  const inset = w => {
    const loop = [...T, ...[...B].reverse()], m = loop.length, area = Math.sign(loop.reduce((s, p, i) => { const q = loop[(i + 1) % m]; return s + p[0] * q[1] - q[0] * p[1] }, 0))
    const moved = loop.map((p, i) => {
      const a0 = loop[(i + m - 1) % m], a1 = loop[(i + 1) % m]
      const e0 = [p[0] - a0[0], p[1] - a0[1]], e1 = [a1[0] - p[0], a1[1] - p[1]], l0 = Math.hypot(...e0) || 1, l1 = Math.hypot(...e1) || 1
      const n0 = [-e0[1] / l0 * area, e0[0] / l0 * area], n1 = [-e1[1] / l1 * area, e1[0] / l1 * area]
      let nx = n0[0] + n1[0], ny = n0[1] + n1[1]; const l = Math.hypot(nx, ny) || 1; nx /= l; ny /= l
      const k = Math.min(1.8, 1 / Math.max(.4, nx * n0[0] + ny * n0[1]))
      return [p[0] + nx * w * k, p[1] + ny * w * k]
    })
    return { T: moved.slice(0, T.length), B: moved.slice(T.length).reverse() }
  }
  return { T, B, low, inset, loop: [...T, ...[...B].reverse()] }
}

// ---- how it moves ----------------------------------------------------------------------------------------------------
// One mobile. `lean` is always the recorded angle; spring, air and hand are added on top and always die away.
export function swing(tree) {
  const N = tree.nodes.length, zero = () => new Float64Array(N)
  const s = { x: zero(), v: zero(), lean: zero(), hand: zero(), yaw: zero(), yv: zero(), sx: zero(), sv: zero(), ax: zero(), px: zero(), pv: zero(), P: Array.from({ length: N }, () => [0, 0, 0]), A: Array.from({ length: N }, () => [0, 0, 0]), held: -1, origin: [0, 0, 0], still: false }
  const air = (n, t) => .5 * Math.sin(t * .23 + n.seed) + .32 * Math.sin(t * .137 + n.seed * 2.1) + .18 * Math.sin(t * .41 + n.seed * .7)
  s.place = () => {
    for (const n of tree.nodes) {
      const i = n.i, p = s.P[i], a = s.A[i]
      if (n.up < 0) { a[0] = s.origin[0]; a[1] = s.origin[1]; a[2] = s.origin[2]; p[0] = a[0]; p[1] = a[1]; p[2] = a[2]; continue }
      const u = n.up, q = s.P[u], c = Math.cos(s.x[u]), k = Math.sin(s.x[u]), lx = n.x * c - n.y * k, ly = n.x * k + n.y * c, cy = Math.cos(s.yaw[u]), sy = Math.sin(s.yaw[u])
      a[0] = q[0] + lx * cy; a[1] = q[1] + ly; a[2] = q[2] - lx * sy
      p[0] = a[0] + n.wire * Math.sin(s.sx[i]); p[1] = a[1] - n.wire * Math.cos(s.sx[i]); p[2] = a[2]
    }
  }
  // dt seconds; clock drives the air (shared by both mobiles, so they turn as one); ease 0..1 = how free it swings.
  s.step = (dt, clock, breeze, free = 1) => {
    const n = Math.max(1, Math.ceil(dt / .009)), h = dt / n
    for (let k = 0; k < n; k++) {
      for (const m of tree.nodes) {
        const i = m.i, w = 2 * Math.PI * m.freq * (1 + (1 - free) * 1.6), z = .4 + .6 * (1 - free)
        if (i !== s.held) { s.v[i] += (w * w * (s.lean[i] + s.hand[i] - s.x[i]) - 2 * z * w * s.v[i]) * h; s.x[i] += s.v[i] * h }
        const yt = m.yaw + breeze * .15 * air(m, clock)
        s.yv[i] += (5 * (yt - s.yaw[i]) - 1.5 * s.yv[i]) * h; s.yaw[i] += s.yv[i] * h
        if (m.up >= 0) {                                             // the wire itself: a small pendulum, pushed by whatever it hangs from
          const u = m.up, vx = -s.v[u] * (m.x * Math.sin(s.x[u]) + m.y * Math.cos(s.x[u])) + s.pv[u], acc = clamp((vx - s.ax[i]) / h, -40, 40); s.ax[i] = vx
          s.sv[i] += (-(7 / Math.max(.5, m.wire)) * Math.sin(s.sx[i]) - 1.3 * s.sv[i] - acc * .35 / Math.max(.6, m.wire)) * h
          s.sx[i] = clamp(s.sx[i] + s.sv[i] * h, -.5, .5); s.pv[i] = vx + s.sv[i] * m.wire
        }
      }
    }
    s.place()
  }
  s.snap = (clock, breeze) => { for (const m of tree.nodes) { const i = m.i; s.x[i] = s.lean[i]; s.v[i] = s.hand[i] = s.sx[i] = s.sv[i] = s.yv[i] = 0; s.yaw[i] = m.yaw + breeze * .15 * air(m, clock) } s.place() }
  s.kick = (i, amount) => { for (let j = i, f = amount; j >= 0; j = tree.nodes[j].up, f *= .45) s.v[j] += f }
  s.energy = () => { let e = 0; for (let i = 0; i < N; i++) e = Math.max(e, Math.abs(s.v[i]), Math.abs(s.x[i] - s.lean[i] - s.hand[i]) * 3, Math.abs(s.sv[i])); return e }
  // A point on a sheet -> the room.
  s.point = (i, x, y, z = 0, out = [0, 0, 0]) => { const p = s.P[i], c = Math.cos(s.x[i]), k = Math.sin(s.x[i]), lx = x * c - y * k, ly = x * k + y * c, cy = Math.cos(s.yaw[i]), sy = Math.sin(s.yaw[i]); out[0] = p[0] + lx * cy + z * sy; out[1] = p[1] + ly; out[2] = p[2] - lx * sy + z * cy; return out }
  return s
}

// Standing still, seen square on: for the small drawings, the fallback, and measuring how far two outlines are apart.
export function flat(tree, weight, side, t) {
  const pos = [], out = tree.nodes.map(n => {
    const th = side[n.i] * -1 * weight.at(n.id, t) * MAX
    if (n.up < 0) pos[n.i] = [0, 0]
    else { const u = out0[n.up], c = Math.cos(u), k = Math.sin(u), q = pos[n.up]; pos[n.i] = [q[0] + n.x * c - n.y * k, q[1] + n.x * k + n.y * c - n.wire] }
    out0[n.i] = th; return { n, th, x: pos[n.i][0], y: pos[n.i][1], w: weight.at(n.id, t) }
  })
  return out
}
const out0 = []
