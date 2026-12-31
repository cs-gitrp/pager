// The same mobile as a flat drawing: small outlines in the list, and the whole map when there is no WebGL.
import { flat } from './mobile.js'
import { clamp } from '../data/incident.js'
const NS = 'http://www.w3.org/2000/svg', el = (n, a = {}) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); return e }
const r = x => x.toFixed(3), path = pts => 'M' + pts.map(p => `${r(p[0])} ${r(-p[1])}`).join('L') + 'Z'
const thin = loop => loop.filter((p, i) => i % 2 === 0 || i === loop.length - 1)

export function drawing(svg, tree, { small = false, names = null } = {}) {
  svg.replaceChildren(); const box = [-6.1, -1.05, 11.4, 9.4]; svg.setAttribute('viewBox', box.join(' ')); svg.classList.add('mob')
  const make = cls => { const g = el('g', { class: cls }), line = el('path', { class: 'wire' }); g.append(line); const parts = tree.nodes.map(n => { const p = el('path', { d: path(small ? thin(n.shape.loop) : n.shape.loop), 'data-part': n.id }); g.append(p); return p }); svg.append(g); return { g, line, parts } }
  const real = make('real'), copy = make('copy'), weight = el('g', { class: 'weight' }); weight.append(el('path', { d: 'M-.38 .02H.38C.36 .3 .2 .46 0 .46S-.36 .3 -.38 .02ZM-.09 .03V-.2H.09V.03Z' }), el('path', { class: 'wire', d: '' })); svg.append(weight)
  // The same lettering as in the room, printed on the real plates.
  const texts = names && names.map(l => { const t = el('text', { class: 'nm', 'text-anchor': 'middle', 'font-size': r(l.size) }); (l.lines ?? []).forEach((s, i) => { const u = el('tspan', { x: r(l.x), y: r(-l.y + l.size * (i - (l.lines.length - 1) / 2 + .34)) }); u.textContent = s; t.append(u) }); real.g.append(t); return t })
  const put = (set, pose) => {
    let w = 'M0 -9L0 0'
    for (const p of pose) { set.parts[p.n.i].setAttribute('transform', `translate(${r(p.x)} ${r(-p.y)}) rotate(${r(-p.th * 180 / Math.PI)})`); set.parts[p.n.i].style.setProperty('--heat', clamp(p.w / .36).toFixed(2)); if (p.n.up >= 0) w += `M${r(p.x)} ${r(-p.y - p.n.wire)}V${r(-p.y)}` }
    set.line.setAttribute('d', w)
  }
  let shift = [0, 0]
  // Small drawing for a suspect: only the parts that hang differently on its copy, as large as they will go. Nothing differs: the whole mobile, once.
  const differ = (a, b) => {
    put(real, a); put(copy, b); weight.style.display = 'none'; real.line.style.display = copy.line.style.display = 'none'
    const odd = a.map((p, i) => Math.abs(p.th - b[i].th) > .085), any = odd.some(Boolean); let x0 = 99, x1 = -99, y0 = 99, y1 = -99
    a.forEach((p, i) => { const on = !any || odd[i]; real.parts[i].style.display = on ? '' : 'none'; copy.parts[i].style.display = any && on ? '' : 'none'
      if (on) for (const q of any ? [p, b[i]] : [p]) for (const x of [-q.n.a, q.n.b]) for (const y of [0, -q.n.h]) { const X = q.x + x * Math.cos(q.th) - y * Math.sin(q.th), Y = q.y + x * Math.sin(q.th) + y * Math.cos(q.th); x0 = Math.min(x0, X); x1 = Math.max(x1, X); y0 = Math.min(y0, -Y); y1 = Math.max(y1, -Y) } })
    const w = Math.max(x1 - x0, 5), h = Math.max(y1 - y0, 3.6), m = w * .07; svg.setAttribute('viewBox', [(x0 + x1 - w) / 2 - m, (y0 + y1 - h) / 2 - m, w + 2 * m, h + 2 * m].map(r).join(' ')); svg.style.setProperty('--px', r(Math.max((w + 2 * m) / 88, (h + 2 * m) / 64)))
  }
  return {
    svg, box, differ,
    set(a, b, at, away = null) {            // a, b: poses; at: {i, link} where the weight hangs on the copy; away: how far beside the real one it hangs
      put(real, a); if (texts) a.forEach((p, i) => { texts[i].setAttribute('transform', real.parts[i].getAttribute('transform')); texts[i].classList.toggle('hot', p.w / .36 > .5) })
      if (!small) { const [dx, dy] = away ?? [0, 0]; copy.g.setAttribute('transform', `translate(${dx} ${-dy})`); svg.setAttribute('viewBox', `${box[0]} ${box[1]} ${box[2] + dx} ${box[3] - dy}`); shift = [dx, -dy] }
      copy.g.style.display = b ? '' : 'none'; if (b) put(copy, b)
      weight.style.display = b && at ? '' : 'none'
      if (b && at) { const p = b[at.i], n = p.n, x0 = at.link ? 0 : (n.b - n.a) * .25, y0 = at.link ? 0 : n.shape.low(x0), c = Math.cos(p.th), s = Math.sin(p.th), x = p.x + x0 * c - y0 * s, y = p.y + x0 * s + y0 * c; weight.setAttribute('transform', at.link ? `translate(${r(p.x + shift[0])} ${r(-p.y - n.wire / 2 - .2 + shift[1])})` : `translate(${r(x + shift[0])} ${r(-y + .3 + shift[1])})`); weight.lastChild.setAttribute('d', at.link ? '' : 'M0 -.3V0') }
    },
  }
}
export const pose = flat
