// Numbers and sentences. Everything is read from the recording.
// What the visitor picks from: the same words, said by a customer.
export const trouble = inc => wrong(inc, inc.real.last)[0].replace(/\.$/, '')
export const span = t => { const s = Math.round(Math.abs(t)), m = Math.floor(s / 60); return `${t < 0 ? '−' : ''}${m}:${String(s % 60).padStart(2, '0')}` }
export const long = t => { const s = Math.round(t), m = Math.floor(s / 60), r = s % 60; return [m ? `${m} min` : '', r ? `${r} s` : ''].filter(Boolean).join(' ').replace(/ /g, '\u00a0') || '0 s' }
export const amount = (signal, v) => v == null ? 'no reading' : signal === 'slowness' ? (v >= 995 ? `${(v / 1000).toFixed(2)} s` : v >= 10 ? `${Math.round(v)} ms` : `${v.toFixed(1)} ms`)
  : signal === 'errors' ? `${v > 0 && v < .1 ? (v * 100).toFixed(1) : Math.round(v * 100)}% fail` : signal === 'traffic' ? `${Math.round(v)}/min` : signal === 'memory' ? `${Math.round(v)} MB` : String(v)
export const sign = (signal, way) => ({ slowness: way > 0 ? 'slower' : 'quicker', errors: way > 0 ? 'failing' : 'failing less', traffic: way > 0 ? 'more calls' : 'fewer calls', memory: way > 0 ? 'more memory' : 'less memory', restarts: 'restarts' })[signal]
const cap = s => s[0].toUpperCase() + s.slice(1)

// What a customer would say is wrong, from the outermost part that is off.
export function wrong(inc, T) {
  const R = inc.real, has = (p, s, w) => R.cells.find(c => c.part === p && c.signal === s && c.way === w), door = inc.parts[0], since = p => R.hurtFrom[p] == null ? null : T - R.hurtFrom[p]
  const v = (p, s) => amount(s, R.at(p, s, T)), n = (p, s) => amount(s, R.calm(p, s)), per = x => { const k = Math.round(x * 100); return k === 0 ? 'None' : `${k} in 100` }
  const forHow = p => since(p) > 0 ? ` It has been like this for ${long(since(p))}.` : ''
  if (has(door, 'errors', 1)) return ['The shop fails.', `${per(R.at(door, 'errors', T))} pages fail. Normally ${per(R.calm(door, 'errors')).toLowerCase()} do.${forHow(door)}`]
  if (has(door, 'slowness', 1)) return ['The shop is slow.', `A page takes ${v(door, 'slowness')}. Normal is ${n(door, 'slowness')}.${forHow(door)}`]
  if (has('checkout', 'errors', 1)) return ['Orders fail.', `${per(R.at('checkout', 'errors', T))} checkouts fail. Normally ${per(R.calm('checkout', 'errors')).toLowerCase()} do.${forHow('checkout')}`]
  const c = [...R.cells].sort((a, b) => b.size - a.size)[0]
  return c ? [`${cap(inc.names[c.part])}: ${sign(c.signal, c.way)}.`, `${v(c.part, c.signal)}. Normal is ${n(c.part, c.signal)}.${forHow(c.part)}`] : ['Nothing is wrong.', '']
}
export const blame = (s, name) => ({ store: () => `It was the ${name}.`, change: () => `It was the new release of ${name}.`, link: () => `It was ${s.words.replace(/ is blocked$/, '')}.`, limit: () => `It was ${name}, short of room.` })[s.kind]()
// Three answers. The best one has to be close to the real failure and clearly ahead of the next fault (two copies of one fault don't compete).
export function verdicts(inc) {
  const key = s => [s.part, s.kind, s.words].join('|'), top = [...inc.suspects].sort((a, b) => a.distance - b.distance)[0]
  const next = Math.min(2, ...inc.suspects.filter(s => key(s) !== key(top)).map(s => s.distance)), found = top.distance < .35 && next - top.distance > .25
  return inc.suspects.map(s => found && key(s) === key(top) && s.distance < .35 ? 'it' : s.distance > .5 ? 'not' : 'unsure')
}
// A sign's size in words: doublings for most, a share of all calls for errors.
export const times = c => { if (c.signal === 'errors' || c.signal === 'restarts') return sign(c.signal, c.way); const x = 2 ** c.size, n = x >= 9.5 ? Math.round(x) : +x.toFixed(1); return x < 1.5 ? sign(c.signal, c.way) : c.way > 0 ? `${n} times ${c.signal === 'slowness' ? 'slower' : c.signal === 'traffic' ? 'the calls' : 'the memory'}` : c.signal === 'slowness' ? `${n} times quicker` : c.signal === 'memory' ? 'less memory' : x >= 20 ? 'nearly no calls' : `${Math.round((1 - 1 / x) * 100)}% fewer calls` }
// The difference that gives a wrong suspect away: the biggest one, said in a sentence.
const did = (signal, x) => { const f = 2 ** x.size, n = f >= 100 ? Math.round(f / 10) * 10 : f >= 9.5 ? Math.round(f) : +f.toFixed(1); return { slowness: `got ${n} times ${x.way > 0 ? 'slower' : 'quicker'}`, errors: x.size > .995 ? 'failed every call' : `failed ${Math.round(x.size * 100)} in 100 calls`, traffic: x.way > 0 ? `got ${n} times the calls` : f >= 20 ? 'lost nearly all its calls' : `lost ${Math.round((1 - 1 / f) * 100)} in 100 of its calls`, memory: `took ${x.way > 0 ? 'more' : 'less'} memory`, restarts: 'restarted' }[signal] }
export function giveaway(inc, s) {
  const v = (c, x) => x ? x.way * x.size * (c.signal === 'errors' ? 8 : 1) : 0, far = c => Math.abs(v(c, c.real) - v(c, c.copy)), c = inc.compare(s).filter(c => !c.same).sort((a, b) => far(b) - far(a))[0]; if (!c) return ''
  const who = cap(inc.names[c.part]), { real: a, copy: b, signal } = c
  if (!a) return `${who} ${did(signal, b)} on the copy. In the real one it did not.`
  if (!b) return `${who} ${did(signal, a)} in the real one. On the copy it did not.`
  const late = b.minute - a.minute
  return a.way === b.way && Math.abs(a.size - b.size) < (signal === 'errors' ? .1 : .6) && late ? `${who} ${did(signal, a)} in both, but ${Math.abs(late)} min ${late > 0 ? 'later' : 'sooner'} on the copy.` : `${who} ${did(signal, a)} in the real one. On the copy it ${did(signal, b)}.`
}
export const VERDICT = { it: 'This was it', not: 'Not this', unsure: "Can't tell" }
export function fix(inc, s) {
  const name = inc.names[s.part], rest = inc.parts.length - 1
  const what = { store: [`May I undo what slowed the ${name}?`, `the ${name} goes back to how it ran before`], change: [`May I put ${name} back on the release before?`, `${name} goes one release back`], link: ['May I open that line again?', `${s.words.replace(/ is blocked$/, '')} opens again`], limit: [`May I give ${name} more room?`, `${name} gets a higher limit`] }[s.kind]
  return { ask: what[0], change: `One thing changes: ${what[1]}. The other ${rest} parts stay as they are.` }
}
export { cap }
