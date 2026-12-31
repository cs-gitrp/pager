// The recorded incident, the same for all three worlds. Load it with:  const inc = await load()
// Time is in seconds: 0 is the moment the fault went in, negative is calm. Nothing here smooths over a gap: a missing value is null.
export async function load(url = '/incident.json') {
  const raw = await (await fetch(url)).json()
  const parts = Object.keys(raw.shop.parts), calls = raw.shop.calls
  const wrap = r => {
    const ticks = r.ticks, first = ticks[0], step = ticks[1] - ticks[0], last = ticks[ticks.length - 1]
    const at = (part, name, t) => {            // value between two readings; null if either is missing
      const v = r.parts[part]?.[name]; if (!v) return null
      const x = Math.min(ticks.length - 1, Math.max(0, (t - first) / step)), i = Math.floor(x), j = Math.min(ticks.length - 1, i + 1)
      return v[i] == null || v[j] == null ? (v[Math.round(x)] ?? null) : v[i] + (v[j] - v[i]) * (x - i)
    }
    const calm = (part, name) => { const v = (r.parts[part]?.[name] ?? []).filter((x, i) => x != null && ticks[i] <= 0).sort((a, b) => a - b); return v.length ? v[v.length >> 1] : null }
    // First moment a part is clearly hurt after the fault and stays so for 30 s; null = never.
    const hurtFrom = Object.fromEntries(parts.map(p => { const h = r.parts[p]?.hurt ?? []; const i = h.findIndex((x, i) => ticks[i] > 0 && x > 0 && h[i + 1] > 0 && h[i + 2] > 0); return [p, i < 0 ? null : ticks[i]] }))
    const order = parts.filter(p => hurtFrom[p] != null).sort((a, b) => hurtFrom[a] - hurtFrom[b])
    return { ...r, first, last, step, at, calm, hurt: (p, t) => at(p, 'hurt', t) ?? 0, hurtFrom, order }
  }
  const real = wrap(raw.real), suspects = raw.suspects.map(wrap)
  // A cell's size: for errors the share of all calls that failed, for the rest how many times it doubled (or halved): 2 = four times.
  // Sign by sign: what moved in either failure, and whether the copy did the same. gap 0 = same, 1 = only in one of them.
  const compare = s => {
    const key = c => c.part + '|' + c.signal, a = new Map(real.cells.map(c => [key(c), c])), b = new Map(s.cells.map(c => [key(c), c]))
    return [...new Set([...a.keys(), ...b.keys()])].map(k => { const r = a.get(k), c = b.get(k), [part, signal] = k.split('|')
      const gap = !r || !c || r.way !== c.way ? 1 : (Math.min(1, Math.abs(r.size - c.size) / (signal === 'errors' ? .5 : 3)) + Math.min(1, Math.abs(r.minute - c.minute) / 5)) / 2
      return { part, signal, real: r ?? null, copy: c ?? null, gap, same: gap < 0.5 } }).sort((x, y) => (x.real?.minute ?? 99) - (y.real?.minute ?? 99))
  }
  return { raw, parts, calls, names: raw.shop.parts, real, suspects, compare, standIn: raw.standIn ?? null }
}
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x))
// A damped spring you can interrupt. s = {x, v}; call every frame with dt in seconds.
export function spring(s, to, dt, freq = 3, damp = 0.75) { const w = 2 * Math.PI * freq; const n = Math.ceil(dt / 0.008); const h = dt / n; for (let i = 0; i < n; i++) { s.v += (w * w * (to - s.x) - 2 * damp * w * s.v) * h; s.x += s.v * h } return s.x }
