// The room, drawn with three.js: walls and light, both mobiles, the weight, the camera.
import * as THREE from 'three'
import { clamp, spring } from '../data/incident.js'

export const THEMES = {
  light: { shade: '#93a596', lit: '#ecf2e8', floorShade: '#8c9d8f', floorLit: '#cdd7ca', solid: '#f4f6f1', rim: '#25332f', wire: '#2b3834', red: '#cf2f34', sky: '#ffffff', ground: '#a9b9ab', hemi: 2.1, sun: 2.0, pool: .2, joint: '#1c2825' },
  dark: { shade: '#16201c', lit: '#4a5f54', floorShade: '#121a17', floorLit: '#35463d', solid: '#e4ebe1', rim: '#86a395', wire: '#8ba095', red: '#d63b38', sky: '#c9d8d0', ground: '#2c3a34', hemi: 1.75, sun: 1.7, pool: .42, joint: '#a9bab0' },
}
const FOV = 24, DOWN = -10.4

function sheet(T, B, deep, bend, inner) {          // inner = null: a full sheet. inner = {T,B}: only the rim.
  const pos = [], nor = [], idx = [], z = x => bend * x * x, h = deep / 2
  const vert = (x, y, dz, nx, ny, nz) => { const t = Math.atan(2 * bend * x), c = Math.cos(t), s = Math.sin(t); pos.push(x - s * dz, y, z(x) + dz * c); nor.push(nx * c - nz * s, ny, nx * s + nz * c); return pos.length / 3 - 1 }
  const quad = (a, b, c, d) => idx.push(a, b, c, a, c, d)
  const low = Math.min(...B.map(p => p[1])), lit = y => .34 - .8 * y / low      // a face is beaten very slightly round, so the light runs down it
  const band = (top, bot, dz, nz) => { let p = null; top.forEach((t, i) => { const a = vert(t[0], t[1], dz, 0, lit(t[1]), nz), b = vert(bot[i][0], bot[i][1], dz, 0, lit(bot[i][1]), nz); if (p) nz > 0 ? quad(p[0], p[1], b, a) : quad(a, b, p[1], p[0]); p = [a, b] }) }
  const wall = (loop, face, out, cut) => {          // the edge, with a small bevel that catches the light
    const m = loop.length, N = loop.map((_, i) => { const a = loop[(i + m - 1) % m], b = loop[(i + 1) % m], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / l * out, (b[0] - a[0]) / l * out] })
    const row = (ring, dz, nz) => ring.map((p, i) => vert(p[0], p[1], dz, N[i][0] * (1 - Math.abs(nz) * .4), N[i][1] * (1 - Math.abs(nz) * .4), nz))
    const join = (a, b) => { for (let i = 0; i < m; i++) { const j = (i + 1) % m; out > 0 ? quad(a[i], a[j], b[j], b[i]) : quad(b[i], b[j], a[j], a[i]) } }
    if (face) { join(row(loop, h - cut, .75), row(face, h, .75)); join(row(face, -h, -.75), row(loop, -h + cut, -.75)) }
    join(row(loop, -h + cut, 0), row(loop, h - cut, 0))
  }
  const loop = [...T, ...[...B].reverse()]
  if (!inner) {
    const f = T.inset
    band(f.T, f.B, h, 1); band(f.T, f.B, -h, -1); wall(loop, [...f.T, ...[...f.B].reverse()], 1, .014)
  } else {
    // where the sheet is too thin for a hole, both rims meet in the middle and close it
    const I = { T: [], B: [] }
    T.forEach((t, i) => { let a = inner.T[i], b = inner.B[i]; if (a[1] - b[1] < .012 || a[0] < T[0][0] + .02 || a[0] > T[T.length - 1][0] - .02) { const y = (t[1] + B[i][1]) / 2; a = [t[0], y]; b = [t[0], y] } I.T.push(a); I.B.push(b) })
    for (const s of [1, -1]) { band(T, I.T, h * s, s); band(I.B, B, h * s, s) }
    wall(loop, null, 1, 0); wall([...I.T, ...[...I.B].reverse()], null, -1, 0)
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setIndex(idx); return g
}

export function room(canvas, tree) {
  const gl = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' })
  gl.outputColorSpace = THREE.SRGBColorSpace
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(FOV, 1, 1, 220), V = new THREE.Vector3(), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), UP = new THREE.Vector3(0, 1, 0), S = new THREE.Vector3()
  const hemi = new THREE.HemisphereLight(), sun = new THREE.DirectionalLight('#fff'), fill = new THREE.DirectionalLight('#fff', .35)
  sun.position.set(-9, 8, 9); fill.position.set(8, 1, 10); scene.add(hemi, sun, fill)

  // One box for the room. Its light is worked out from the window, so there is no lamp to pay for.
  const wallU = { shade: { value: new THREE.Color() }, lit: { value: new THREE.Color() }, fshade: { value: new THREE.Color() }, flit: { value: new THREE.Color() } }
  const walls = new THREE.Mesh(new THREE.BoxGeometry(68, 24, 150), new THREE.ShaderMaterial({
    side: THREE.BackSide, uniforms: wallU, depthWrite: false,
    vertexShader: 'varying vec3 p; varying vec3 n; void main(){ vec4 w = modelMatrix*vec4(position,1.); p = w.xyz; n = -normal; gl_Position = projectionMatrix*viewMatrix*w; }',
    fragmentShader: `varying vec3 p; varying vec3 n; uniform vec3 shade, lit, fshade, flit;
      float win(vec3 w){ vec3 d = w-p; float l = dot(d,d); d /= sqrt(l); return max(dot(n,d),0.)*max(d.x*-1.,0.)*1./(1.+l*.0022); }
      void main(){
        float L = (win(vec3(-33.,9.,-6.)) + win(vec3(-33.,3.,-6.)) + win(vec3(-33.,6.,2.)) + win(vec3(-33.,-2.,-2.)))*.25;
        vec3 a = vec3(34.,12.,75.) - abs(p - vec3(0.,1.6,57.)); // how near an edge of the room
        float e = min(max(a.x,a.y), min(max(a.y,a.z), max(a.x,a.z)));
        float ao = .72 + .28*smoothstep(0., 7., e);
        float k = (1. - exp(-L*3.4))*ao*1.25 + .06; k = min(k, 1.);
        vec3 c = n.y > .5 ? mix(fshade, flit, k) : mix(shade, lit, k);
        c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898,78.233)))*43758.5453)-.5)/200.;
        gl_FragColor = vec4(c,1.); }`,
  }))
  walls.position.set(0, 1.6, 57); walls.renderOrder = -1; scene.add(walls)

  const wire = new THREE.CylinderGeometry(1, 1, 1, 6, 1, true), ball = new THREE.SphereGeometry(1, 12, 8), N = tree.nodes.length
  const wireM = new THREE.MeshBasicMaterial(), jointM = new THREE.MeshStandardMaterial({ roughness: .4 })
  const wires = new THREE.InstancedMesh(wire, wireM, N * 2 + 4), joints = new THREE.InstancedMesh(ball, jointM, N * 4)
  wires.frustumCulled = joints.frustumCulled = false; scene.add(wires, joints)
  const poolM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { k: { value: .2 } }, vertexShader: 'varying vec2 u; void main(){ u = uv*2.-1.; gl_Position = projectionMatrix*viewMatrix*instanceMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 u; uniform float k; void main(){ float d = max(0.,1.-dot(u,u)); gl_FragColor = vec4(0.03,0.07,0.055,d*d*d*k); }' })
  const pools = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), poolM, 2); pools.frustumCulled = false; scene.add(pools)

  const solidWhite = new THREE.Color(), rimC = new THREE.Color(), red = new THREE.Color()
  const make = hollow => tree.nodes.map(n => {
    const bend = .1 / Math.max(1, n.size), sh = n.shape, T = sh.T; let g
    const full = Object.assign([...T], { inset: sh.inset(.016) })
    if (hollow) { const o = sh.inset(-.012), w = clamp(.034 + n.size * .006, .042, .075); g = sheet(o.T, o.B, .085, bend, sh.inset(w)) } else g = sheet(full, sh.B, .06, bend, null)
    const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ roughness: hollow ? .45 : .62, metalness: 0 }))
    m.matrixAutoUpdate = false; m.frustumCulled = false; m.userData.i = n.i; scene.add(m); return m
  })
  const real = make(false), copy = make(true)
  const proxies = copy.map((c, i) => { const m = new THREE.Mesh(real[i].geometry); m.matrixAutoUpdate = false; m.userData.i = i; return m })   // hollow sheets are caught by their whole face

  const turned = new THREE.LatheGeometry([...Array.from({ length: 15 }, (_, i) => { const a = Math.PI / 2 * i / 14; return [.37 * Math.sin(a) ** .9, -.02 - .4 * Math.cos(a) ** .9] }), [.37, .03], [.35, .055], [.08, .075], [.055, .12], [.055, .2], [.095, .235], [.1, .28], [.07, .32], [0, .33]].map(p => new THREE.Vector2(...p)), 36)
  const weightM = new THREE.MeshStandardMaterial({ roughness: .38, metalness: .05 }), weight = new THREE.Mesh(turned, weightM); scene.add(weight)

  // ---- camera --------------------------------------------------------------------------------------------------------
  const c = { x: { x: 1, v: 0 }, y: { x: -3, v: 0 }, d: { x: 24, v: 0 }, yaw: { x: 0, v: 0 }, pitch: { x: 0, v: 0 }, ox: { x: 0, v: 0 }, oy: { x: 0, v: 0 } }
  let W = 1, H = 1, ratio = 1, theme = THEMES.light
  const goal = v => {                                  // v: middle x,y and size w,h of what has to be seen; free: the part of the window it has
    const f = v.free, fw = Math.max(80, W - f.l - f.r), fh = Math.max(80, H - f.t - f.b), k = Math.tan(FOV * Math.PI / 360) * 2
    return { x: v.x, y: v.y, d: Math.max(v.h / k * H / fh, v.w / k * H / fw), yaw: v.yaw, pitch: v.pitch, ox: (f.r - f.l) / 2, oy: (f.b - f.t) / 2 }
  }
  const api = {
    cam: c, gl, weight,
    size(w, h, r) { W = w; H = h; ratio = r; gl.setPixelRatio(r); gl.setSize(w, h, false); cam.aspect = w / h },
    ratio: () => ratio,
    look(v, dt, freq = .55) { const g = goal(v); let e = 0; for (const k in c) { if (dt == null) { c[k].x = g[k]; c[k].v = 0 } else spring(c[k], g[k], dt, k === 'yaw' || k === 'pitch' ? v.turn ?? freq : freq, 1); e = Math.max(e, Math.abs(c[k].x - g[k]) / (k[0] === 'o' ? 400 : 4), Math.abs(c[k].v) / (k[0] === 'o' ? 400 : 4)) } return e },
    theme(name) {
      theme = THEMES[name]; for (const [u, k] of [['shade', 'shade'], ['lit', 'lit'], ['fshade', 'floorShade'], ['flit', 'floorLit']]) wallU[u].value.set(theme[k]).convertLinearToSRGB()
      solidWhite.set(theme.solid); rimC.set(theme.rim); red.set(theme.red); wireM.color.set(theme.wire); jointM.color.set(theme.joint); weightM.color.set(theme.red)
      hemi.color.set(theme.sky); hemi.groundColor.set(theme.ground); hemi.intensity = theme.hemi; sun.intensity = theme.sun; poolM.uniforms.k.value = theme.pool
    },
    // everything that has to be on screen this instant
    draw({ a, b, heatA, heatB, copyOn, dim, fade = 0, weightAt, weightWire, weightTilt, weightOn }) {
      const cy = Math.cos(c.pitch.x), d = c.d.x
      cam.position.set(c.x.x + d * Math.sin(c.yaw.x) * cy, c.y.x + d * Math.sin(c.pitch.x), d * Math.cos(c.yaw.x) * cy); cam.lookAt(c.x.x, c.y.x, 0)
      cam.setViewOffset(W, H, c.ox.x, c.oy.x, W, H); cam.updateMatrixWorld()
      let wi = 0, ji = 0, pi = 0
      const line = (p, q, r) => { V.set(q[0] - p[0], q[1] - p[1], q[2] - p[2]); const l = V.length(); V.divideScalar(l || 1); Q.setFromUnitVectors(UP, V); M.compose(V.set((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2), Q, S.set(r, l, r)); wires.setMatrixAt(wi++, M) }
      const bead = (p, r) => { M.makeScale(r, r, r).setPosition(p[0], p[1], p[2]); joints.setMatrixAt(ji++, M) }
      for (const [mob, mesh, heat, base, on] of [[a, real, heatA, solidWhite, true], [b, copy, heatB, rimC, copyOn]]) for (const n of tree.nodes) {
        const i = n.i, m = mesh[i], P = mob.P[i]; m.visible = on; if (!on) continue
        m.matrix.makeRotationY(mob.yaw[i]).multiply(M.makeRotationZ(mob.x[i])); m.matrix.setPosition(P[0], P[1], P[2]); m.matrixWorldNeedsUpdate = true
        m.material.color.copy(base).lerp(red, heat[i]); { const k = Math.max(dim[i] * .8, mob === a ? fade : 0); if (k) m.material.color.lerp(V2.copy(wallU.shade.value).convertSRGBToLinear(), k) }
        if (n.up < 0) line(P, [P[0], P[1] + 16, P[2]], .017); else { line(mob.A[i], P, .0135); bead(mob.A[i], .034) }
        bead(P, n.up < 0 ? .055 : .042)
        if (i === 0 && W > H) { M.makeScale(13, 1, 5).setPosition(P[0] - 1.4, DOWN + .02, P[2] - 1.5); pools.setMatrixAt(pi++, M) }
      }
      if (weightOn) { weight.visible = true; weight.position.set(...weightAt); weight.rotation.z = weightTilt; weight.scale.setScalar(weightOn); line([weightAt[0], weightAt[1] + .3, weightAt[2]], weightWire, .0135) } else weight.visible = false
      wires.count = wi; joints.count = ji; pools.count = pi; wires.instanceMatrix.needsUpdate = joints.instanceMatrix.needsUpdate = pools.instanceMatrix.needsUpdate = true
      gl.render(scene, cam)
    },
    // room -> window, in css pixels
    screen(p, out = [0, 0]) { V.set(p[0], p[1], p[2]).project(cam); out[0] = (V.x + 1) / 2 * W; out[1] = (1 - V.y) / 2 * H; return out },
    // window -> the upright plane through z, facing the camera's yaw
    plane(x, y, z = 0) { V.set(x / W * 2 - 1, 1 - y / H * 2, .5).unproject(cam).sub(cam.position); const k = (z - cam.position.z) / V.z; return [cam.position.x + V.x * k, cam.position.y + V.y * k, z] },
    pick(x, y, copyOn) {
      ray.setFromCamera(P2.set(x / W * 2 - 1, 1 - y / H * 2), cam); let best = null
      for (const [set, which] of [[real, 'real'], ...(copyOn ? [[proxies, 'copy']] : [])]) for (const m of set) {
        m.matrixWorld.copy(which === 'copy' ? copy[m.userData.i].matrix : m.matrix); const hit = ray.intersectObject(m, false)[0]
        if (hit && (!best || hit.distance < best.distance + (which === 'copy' ? .05 : 0))) best = { which, i: m.userData.i, distance: hit.distance, point: hit.point.toArray(), local: hit.point.clone().applyMatrix4(M.copy(m.matrixWorld).invert()).toArray() }
      }
      return best
    },
    scale: () => H / (2 * Math.tan(FOV * Math.PI / 360) * c.d.x),      // pixels for one unit, at the mobile
  }
  const ray = new THREE.Raycaster(), P2 = new THREE.Vector2(), V2 = new THREE.Color()
  return api
}
