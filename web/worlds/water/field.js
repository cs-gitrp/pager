// The shop as sources in water. One formula for the shader and for the small pictures drawn without WebGL.
import { clamp } from '../data/incident.js'

// Where each part sits, near what it calls. Fractions of the tray, drawn by hand for this shop; unknown parts get a free place.
const PLACES = {
  'frontend-proxy': [.085, .53], frontend: [.235, .36], ad: [.17, .81], recommendation: [.345, .66], 'product-catalog': [.45, .27], 'astronomy-db': [.625, .13],
  cart: [.40, .88], 'valkey-cart': [.575, .89], currency: [.52, .64], checkout: [.635, .46], payment: [.775, .29], shipping: [.74, .74], quote: [.90, .85],
  email: [.915, .60], kafka: [.80, .53], accounting: [.79, .10], 'fraud-detection': [.925, .33],
}
export function places(parts) {
  let free = 0
  return parts.map(p => PLACES[p] ?? [(.12 + .618 * ++free) % .84 + .08, (.2 + .414 * free) % .76 + .12])
}

export const WAVE = { k: 2 * Math.PI / .05, r0: .016, near: 9, far: 2.6, depth: 1.15 }
const beat = h => Math.pow(h, 1.9)

// Per part and reading: [slower/quicker, failing/fewer calls]. A part that fails and is slow points between the two. Its length is how far from normal, its direction is the kind of trouble.
export function sources(run) {
  const out = {}, busiest = Math.max(1, ...Object.keys(run.parts).map(p => run.calm(p, 'traffic') ?? 0)) // the shop's own traffic: the only movement on a calm day, never strong enough to show dye
  for (const [part, d] of Object.entries(run.parts)) {
    const calmSlow = run.calm(part, 'slowness'), calmErr = run.calm(part, 'errors') ?? 0, calmTraf = run.calm(part, 'traffic')
    out[part] = d.hurt.map((h, i) => {
      const flow = .062 * Math.sqrt(Math.min(1.4, (d.traffic?.[i] ?? 0) / busiest))
      if (!h) return [flow, 0]
      const a = beat(h), err = d.errors?.[i], slow = d.slowness?.[i], traf = d.traffic?.[i], turns = (v, was) => v == null || !was ? 0 : Math.log2(Math.max(v, .01) / was), late = turns(slow, calmSlow)
      const x = Math.abs(late) > .45 ? clamp(late / 6, -1, 1) : 0, fail = err != null && err - calmErr > .02 ? Math.sqrt(err - calmErr) : 0, y = fail || (x ? 0 : clamp(turns(traf, calmTraf), -1, 1)), n = Math.hypot(x, y)
      return n ? [flow + a * x / n, a * y / n] : [flow + a, 0]
    })
  }
  return out
}
const lerpAt = (rows, x, c) => { const i = clamp(Math.floor(x), 0, rows.length - 1), j = Math.min(rows.length - 1, i + 1); return rows[i][c] + (rows[j][c] - rows[i][c]) * clamp(x - i) }
const fall = r => Math.exp(-r * WAVE.far) / Math.sqrt(1 + r * WAVE.near)

// How much dye there is at one place: what decides whether a name is printed dark or light.
export function dyeAt(list, x, y, t, run, back) { let e = 0; for (const [sx, sy, R, C] of list) { const r = Math.sqrt((x - sx) ** 2 + (y - sy) ** 2 + WAVE.r0 ** 2), f = fall(r), q = (t - r * back - run.first) / run.step, a = lerpAt(R, q, 0) - (C ? lerpAt(C, q, 0) : 0), b = lerpAt(R, q, 1) - (C ? lerpAt(C, q, 1) : 0); e += (a * a + b * b) * f * f } return e }

// How hard the water moves at a part when the copy is laid over it: 0 still.
export function churn(real, copy, part, t, run) {
  const x = (t - run.first) / run.step, r = real[part], c = copy?.[part]
  return Math.hypot(lerpAt(r, x, 0) - (c ? lerpAt(c, x, 0) : 0), lerpAt(r, x, 1) - (c ? lerpAt(c, x, 1) : 0))
}

// The same picture without a graphics card. `cover` 0..1: from which x the copy lies over the real one.
export function paint(ctx, w, h, { parts, spots, real, copy, run, t, phase = 0, cover = 0, colors, aspect = w / h, back = 34 }) {
  const img = ctx.createImageData(w, h), px = img.data, u = Math.sqrt(aspect), v = 1 / u, k = WAVE.k * (w < 200 ? .62 : 1), D = WAVE.depth
  const src = []
  parts.forEach((p, i) => { const R = real[p], C = copy?.[p]; if (R.some(x => Math.abs(x[0]) + Math.abs(x[1]) > .08) || C?.some(x => Math.abs(x[0]) + Math.abs(x[1]) > .08)) src.push([spots[i][0] * u, spots[i][1] * v, R, C, i * 2.4]) })
  const lin = colors.water.map(x => Math.pow(x / 255, 2.2))
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const X = (i + .5) / w * u, Y = (j + .5) / h * v, m = copy ? clamp(((i + .5) / w - cover) * 40 + .5) : 0
    let xx = 0, xy = 0, yy = 0, e = 0
    for (const [sx, sy, R, C, ph] of src) {
      const dx = X - sx, dy = Y - sy, r = Math.sqrt(dx * dx + dy * dy + WAVE.r0 * WAVE.r0), f = fall(r), x = (t - r * back - run.first) / run.step
      let a = lerpAt(R, x, 0), b = lerpAt(R, x, 1); if (m) { a -= m * lerpAt(C, x, 0); b -= m * lerpAt(C, x, 1) }
      const q = k * r - phase - ph, c = Math.cos(q), s = Math.sin(q), n = Math.hypot(a, b) + 1e-5, c1 = a * c + b * s, s1 = a * s - b * c, hpp = -(c1 + .9 * (2 * c1 * c1 / n - n)) * f, hp = -(s1 + .9 * c1 * s1 / n) * f / (k * r), nx = dx / r, ny = dy / r
      xx += hpp * nx * nx + hp * (1 - nx * nx); xy += (hpp - hp) * nx * ny; yy += hpp * ny * ny + hp * (1 - ny * ny); e += (a * a + b * b) * f * f
    }
    const det = (1 + D * xx) * (1 + D * yy) - D * D * xy * xy, L = 1 / Math.sqrt(det * det + .05), d0 = Math.pow(Math.max(0, e - .0044), 1.3), d = d0 / (d0 + .0072) * 1.15, hot = Math.max(0, L - 1.35), day = 1 - ((i / w - .5) * .6 + (j / h - .5) * .75) * .6, o = (j * w + i) * 4
    for (let c = 0; c < 3; c++) px[o + c] = 255 * Math.pow(1 - Math.exp(Math.log(1 - lin[c] * .985) * day * Math.pow(L, 1.12) * Math.exp(-colors.absorb[c] * d ** colors.thin[c]) - hot * (.1 + .1 * d) - hot * hot * .06), 1 / 2.2)
    px[o + 3] = 255
  }
  ctx.putImageData(img, 0, 0)
}
