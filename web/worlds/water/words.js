// Plain sentences made from the recorded numbers. Nothing here is written for one incident only.
export const secs = ms => ms == null ? 'no answer' : ms >= 9500 ? `${Math.round(ms / 1000)} s` : ms >= 95 ? `${(ms / 1000).toFixed(2)} s` : ms >= 10 ? `${Math.round(ms)} ms` : `${ms.toFixed(1)} ms`
export const pct = x => x == null ? 'no calls' : x === 0 ? 'none' : `${x < .1 ? (x * 100).toFixed(1).replace('.0', '') : Math.round(x * 100)} in 100`
export const clock = t => `${t < 0 ? '−' : ''}${Math.floor(Math.abs(t) / 60)}:${String(Math.floor(Math.abs(t) % 60)).padStart(2, '0')}`
export const value = (signal, v) => signal === 'slowness' ? secs(v) : signal === 'errors' ? pct(v) : v == null ? 'none seen' : signal === 'traffic' ? `${Math.round(v)} a min` : signal === 'memory' ? `${v.toFixed(v < 100 ? 1 : 0)} MB` : `${v}`
// The same in a narrow column.
export const brief = (signal, v) => signal === 'errors' ? (v == null ? 'no calls' : v === 0 ? 'none' : `${(v * 100).toFixed(v < .1 ? 1 : 0)}%`) : signal === 'traffic' ? (v == null ? '–' : `${Math.round(v)}/min`) : v == null ? '–' : value(signal, v)
export const sign = (signal, way) => ({ slowness: way > 0 ? 'slower' : 'quicker', errors: way > 0 ? 'failing' : 'failing less', traffic: way > 0 ? 'more calls' : 'fewer calls', memory: way > 0 ? 'memory' : 'less memory', restarts: 'restarts' })[signal] ?? signal
// A sign with its size: errors are a share of all calls, everything else is in doublings.
export const how = (signal, c) => { const x = 2 ** c.size, n = x < 9.5 ? x.toFixed(1).replace('.0', '') : Math.round(x)
  return signal === 'errors' ? (c.way > 0 ? `${Math.round(c.size * 100)} in 100 fail` : 'fails less') : signal === 'restarts' ? (n => n < 2 ? 'restarted once' : `restarted ${n} times`)(Math.round(2 ** c.size - 1)) : signal === 'traffic' && c.way < 0 && c.size > 3 ? 'almost no calls' : `${n}× ${sign(signal, c.way)}` }
// How far the copy is from the real one, in the sign's own unit. Nought when both would be written the same.
export const apart = (signal, a, b) => { if (a == null || b == null) return '–'; if (brief(signal, a) === brief(signal, b)) return '0'; const d = b - a, n = Math.abs(d); return `${d > 0 ? '+' : '−'}${signal === 'errors' ? `${n < .1 ? (n * 100).toFixed(1).replace('.0', '') : Math.round(n * 100)}%` : signal === 'traffic' ? Math.max(1, Math.round(n)) : signal === 'slowness' && n < 1 ? '1 ms' : signal === 'slowness' && n < 9.5 ? `${Math.round(n)} ms` : value(signal, n)}` }
// The worst number always stands beside the best: the sign on which the two are furthest apart at the end.
export function widest(inc, s, names) {
  const t = inc.real.last, far = c => { const a = inc.real.at(c.part, c.signal, t), b = s.at(c.part, c.signal, t); return a == null || b == null || brief(c.signal, a) === brief(c.signal, b) ? 0 : c.signal === 'errors' ? Math.abs(a - b) * 6 : Math.abs(Math.log2((a + 1) / (b + 1))) }
  const c = [...inc.compare(s)].sort((a, b) => far(b) - far(a))[0]; if (!c || !far(c)) return ''
  return `Furthest apart: ${names[c.part]}, ${brief(c.signal, inc.real.at(c.part, c.signal, t))} and ${brief(c.signal, s.at(c.part, c.signal, t))}.`
}
// What tells a wrong suspect from the real thing: the loudest signs that only one of the two showed.
export function telling(inc, s, names, most = 2) {
  const only = side => { const seen = new Set(); return inc.compare(s).filter(c => !c.same && (side === 'copy' ? c.copy && !c.real : c.real && !c.copy) && c[side].signal !== 'restarts').sort((a, b) => size(b, side) - size(a, side)).filter(c => !seen.has(c.part) && seen.add(c.part)) }, size = (c, side) => c.signal === 'errors' ? c[side].size * 8 : c[side].size
  const copy = only('copy'), real = only('real'), say = (cells, side) => cells.slice(0, most).map(c => `${names[c.part]} ${how(c.signal, c[side])}`).join(', ')
  const first = copy.length ? 'copy' : 'real', cells = first === 'copy' ? copy : real
  return cells.length ? `Only in the ${first === 'copy' ? 'copy' : 'shop'}: ${say(cells, first)}.` : ''
}
export const list = a => a.length < 2 ? a.join('') : `${a.slice(0, -1).join(', ')} and ${a.at(-1)}`

// What a customer notices at second t: the worst of the things they can touch.
export function customer(inc, t) {
  const r = inc.real, at = (p, s) => r.at(p, s, t), calm = (p, s) => r.calm(p, s), out = []
  const all = x => x > .995, orders = at('checkout', 'errors'), pages = at('frontend-proxy', 'errors'), slow = at('frontend-proxy', 'slowness'), was = calm('frontend-proxy', 'slowness'), flow = at('checkout', 'traffic'), flowWas = calm('checkout', 'traffic')
  if (pages > .05) out.push({ part: 'frontend-proxy', bad: pages * 3, big: 'Pages don’t open.', now: `${pct(pages)} fail.`, before: `Before, ${pct(calm('frontend-proxy', 'errors'))}.` })
  if (orders > .05) out.push({ part: 'checkout', bad: orders, big: 'Orders fail.', now: all(orders) ? 'Every checkout ends in an error.' : `${pct(orders)} checkouts end in an error.`, before: `Before, ${pct(calm('checkout', 'errors'))}.` })
  if (flowWas > 5 && flow < flowWas * .1) out.push({ part: 'checkout', bad: 1, big: 'Nobody can order.', now: `${Math.round(flow)} orders a minute.`, before: `Before, ${Math.round(flowWas)}.` })
  if (slow > was * 3 && slow > 200) out.push({ part: 'frontend-proxy', bad: Math.min(.9, Math.log2(slow / was) / 7), big: 'Every page is slow.', now: `The slowest pages take ${secs(slow)}.`, before: `Before, ${secs(was)}.` })
  return out.sort((a, b) => b.bad - a.bad)[0] ?? { part: null, big: 'Nothing is wrong.', now: slow == null ? '' : `Even the slowest pages take ${secs(slow)}. ${Math.round(at('frontend-proxy', 'traffic') ?? 0)} calls a minute.`, before: '' }
}
// When the thing customers notice at the end began.
export function since(inc) {
  const end = customer(inc, inc.real.last).big; let t = inc.real.last
  while (t - inc.real.step > 0 && customer(inc, t - inc.real.step).big === end) t -= inc.real.step
  return t
}
// Three answers. The limits are ours until the proof's own limit is set (EVALS): same needs a clear lead.
export function verdict(s, all) {
  const rival = Math.min(...all.filter(x => x !== s).map(x => x.distance), 1)
  if (s.of > 1 && s.distance < .4 && rival - s.distance > .25) return { key: 'was', words: 'This was it' }
  // When another copy matches clearly, a near miss is still a miss, and it says that it was near.
  if (s.distance > .6 || (rival < .4 && s.distance - rival > .25)) return s.held / s.of >= .5 ? { key: 'near', words: 'Close, but not this' } : { key: 'not', words: 'Not this' }
  return { key: 'tell', words: 'Can’t tell' }
}
// What Pager would ask to change. Fixes haven't been tried yet: every screen that shows this says "example".
export function change(s, names) {
  const part = names[s.part] ?? s.part
  return { store: `Put the ${part}’s settings back to the last ones that worked.`, change: `Put ${part} back to the release before this one.`, link: `Open the line to ${part} again.`, limit: `Give ${part} back the room it had.` }[s.kind] ?? `Undo the last change to ${part}.`
}
