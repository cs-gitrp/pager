// The water itself. Pass 1 adds up every part's rings (real, copy, and real minus copy) into four small float textures.
// Pass 2 looks straight down through the surface: refraction, the light the waves throw on the bottom, glass, shadow.
import * as THREE from 'three'
import { WAVE } from './field.js'
const N = 24, DROPS = 12

const VERT = `in vec3 position; out vec2 uv; void main(){ uv = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }`
const FIELD = `precision highp float; precision highp sampler2D;
in vec2 uv; layout(location=0) out vec4 A; layout(location=1) out vec4 B; layout(location=2) out vec4 C; layout(location=3) out vec4 H;
uniform sampler2D env; uniform vec4 src[${N}]; uniform int count; uniform vec2 size; uniform vec4 clock; /* real t, copy t, first, span */ uniform float phase, cols, back;
uniform vec4 drop[${DROPS}]; uniform vec2 pad; uniform float hand;
void main(){
  vec2 p = (uv * (1. + 2. * pad) - pad) * size, gR = vec2(0.), gC = vec2(0.), gH = vec2(0.); vec3 hR = vec3(0.), hC = vec3(0.), hH = vec3(0.), E = vec3(0.);
  for (int i = 0; i < count; i++) {
    vec4 s = src[i]; vec2 d = p - s.xy; float r = sqrt(dot(d, d) + ${(WAVE.r0 ** 2).toFixed(6)}); vec2 n = d / r;
    float f = exp(-r * ${WAVE.far.toFixed(2)}) / sqrt(1. + r * ${WAVE.near.toFixed(2)}) * s.w, late = r * back, row = (float(i) + .5) / ${N}.;
    vec2 a = texture(env, vec2(((clock.x - late - clock.z) / clock.w * (cols - 1.) + .5) / cols, row)).xy, b = texture(env, vec2(((clock.y - late - clock.z) / clock.w * (cols - 1.) + .5) / cols, row)).zw;
    float q = ${WAVE.k.toFixed(4)} * r - phase - s.z, c = cos(q), z = sin(q), kr = 1. / (${WAVE.k.toFixed(4)} * r);
    vec2 m = vec2(length(a), length(b)) + 1e-5, C1 = vec2(dot(a, vec2(c, z)), dot(b, vec2(c, z))), S1 = vec2(dot(a, vec2(z, -c)), dot(b, vec2(z, -c)));
    // crests of water are sharper than its troughs: a second, tighter wave on top of the first makes the light lines thin
    vec2 hp = -(S1 + .45 * (2. * C1 * S1 / m)) * f, hpp = -(C1 + .9 * (2. * C1 * C1 / m - m)) * f, ac = hp * kr; vec3 nn = vec3(n.x * n.x, n.x * n.y, n.y * n.y), id = vec3(1., 0., 1.) - nn;
    gR += hp.x * n; gC += hp.y * n; hR += hpp.x * nn + ac.x * id; hC += hpp.y * nn + ac.y * id;
    E += f * f * vec3(dot(a, a), dot(b, b), dot(a - b, a - b));
  }
  for (int i = 0; i < ${DROPS}; i++) {
    vec4 s = drop[i]; if (s.w <= 0.) continue; vec2 d = p - s.xy; float r = sqrt(dot(d, d) + .0002), g = r - .42 * s.z, w = g / (.035 + .05 * s.z); vec2 n = d / r;
    float f = s.w * exp(-s.z * 2.6 - w * w), q = 118. * g, hp = -sin(q) * f, hpp = -cos(q) * f; vec3 nn = vec3(n.x * n.x, n.x * n.y, n.y * n.y);
    gH += hp * n; hH += hpp * nn + hp / (118. * r) * (vec3(1., 0., 1.) - nn);
  }
  A = vec4(gR + gH * (1. - hand), gC + gH * hand); B = vec4(hR + hH * (1. - hand), E.x); C = vec4(hC + hH * hand, E.y); H = vec4(E.z, 0., 0., 1.);
}`

const SEE = `precision highp float; precision highp sampler2D;
in vec2 uv; out vec4 o; uniform sampler2D A, B, C, H, ink; uniform vec2 view, pad; uniform float dpr, depth, night, copyOn, glass, wipe, look; uniform vec4 real, sheet; /* px */
uniform vec3 table, water, deep, light, absorb, thin, inkCol, onDye; uniform vec2 inkPad, tones[24];
float box(vec2 p, vec2 c, vec2 h, float r){ vec2 q = abs(p - c) - h + r; return length(max(q, 0.)) + min(max(q.x, q.y), 0.) - r; }
float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
vec2 T(vec2 u){ return (u + pad) / (1. + 2. * pad); }
float shade(vec3 h, float D){ float d = (1. + D * h.x) * (1. + D * h.z) - D * D * h.y * h.y; return inversesqrt(d * d + .035); }
// One look at the bottom. u: place in the tray 0..1; w: how much of real, copy and the difference is here.
vec3 bottom(vec2 u, vec2 wh, vec2 w, float isCopy, out vec2 slope){
  vec2 toUv = 1. / wh; float unit = sqrt(wh.x * wh.y);
  vec4 a = texture(A, T(u)); slope = a.xy * w.x + a.zw * w.y;
  float bend = depth * unit / ${WAVE.k.toFixed(3)};
  vec2 x = u + slope * bend * .55 * toUv; a = texture(A, T(x)); vec2 g = a.xy * w.x + a.zw * w.y; x = u + g * bend * .8 * toUv;
  vec4 b = texture(B, T(x)), c = texture(C, T(x)), h = texture(H, T(x)); vec3 hh = b.xyz * w.x + c.xyz * w.y;
  float e = w.x == 0. ? c.w : mix(b.w, h.x, -w.y);
  float L = shade(hh, depth), Lr = shade(hh, depth * .93), Lb = shade(hh, depth * 1.07);
  vec2 iu = (u + slope * bend * .3 * toUv) ; vec4 t = texture(ink, (iu + inkPad) / (1. + 2. * inkPad));
  vec3 lum = mix(vec3(Lr, L, Lb), vec3(1.), t.g * .7);
  // Light, not paint: the water takes a little out of it, trouble dyes it, and where the waves gather it, it burns out.
  float d = pow(max(e - .0044, 0.), 1.3); d = d / (d + .0072) * 1.15; vec3 dye = exp(-absorb * pow(vec3(d), thin)), clear = -log(1. - water * .985);
  float day = dot(x - .5, vec2(-.6, -.75)); clear *= 1. + day * mix(.6, .55, night);
  vec2 q = abs(x * wh - vec2(9., 12.) - wh * .5) - wh * .5 + 26.; float ws = length(max(q, 0.)) + min(max(q.x, q.y), 0.) - 26.;
  clear *= 1. - .3 * smoothstep(-9., 3., ws);
  vec3 gain = pow(lum, vec3(1.12)); vec3 rad = clear * gain * dye * (1. + t.g * .8 * smoothstep(.2, .7, d)); // names lie in quieter, brighter water
  float hot = max(L - 1.35, 0.) * (1. - t.g * .8); rad += light * (hot * mix(.1, .2, d) + hot * hot * .06);
  vec3 col = 1. - exp(-rad);
  int id = int(t.b * 255. / 8. + .5) - 1; float tone = id >= 0 && id < 24 ? tones[id][isCopy > .5 ? 1 : 0] : 0.;
  col = mix(col, mix(col + (1. - col) * .22, col * .5, night), t.g * mix(.42, .6, night) * smoothstep(.7, .2, d));
  col = mix(col, mix(inkCol, onDye, tone), smoothstep(.0, mix(.95, .62, tone), t.r) * .96);
  return col;
}
void main(){
  vec2 p = vec2(uv.x, 1. - uv.y) * view; vec3 col = table; float grain = hash(floor(p * dpr)) - .5;
  vec2 rc = real.xy + real.zw * .5, sc = sheet.xy + sheet.zw * .5; float R = 22.;
  float dr = box(p, rc, real.zw * .5, R), ds = copyOn > 0. ? box(p, sc, sheet.zw * .5, R) : 1e5;
  if (wipe > .5) ds = max(ds, dr);
  // table: soft daylight, the shadow of each tray, and the light its rim lets through
  col *= 1. + .035 * dot(p / view - .5, vec2(-.6, -.9));
  float sh = mix(.34, .55, night);
  { float s1 = box(p - vec2(10., 20.), rc, real.zw * .5, R + 4.), s2 = box(p - vec2(3., 5.), rc, real.zw * .5, R); col *= 1. - sh * (.55 * exp(-max(s1, 0.) / 26.) + .45 * exp(-max(s2, 0.) / 7.)) * step(0., dr); }
  if (copyOn > 0. && wipe < .5) { float s1 = box(p - vec2(12., 26.), sc, sheet.zw * .5, R + 4.); col *= 1. - sh * copyOn * .6 * exp(-max(s1, 0.) / 30.) * step(0., ds); }
  const float WALL = 7.;
  if (dr < 0. || (ds < 0. && copyOn > 0.)) {
    bool inR = dr < 0., inS = ds < 0. && copyOn > 0.;
    vec2 slope; vec3 w; float edge = 1e5;
    if (inR) {
      vec2 u = (p - real.xy) / real.zw; float push = max(0., 30. - (sheet.x - real.x)), pushY = max(0., 30. - (sheet.y - real.y));
      float m = inS ? smoothstep(3., 17., p.x - sheet.x + push) * smoothstep(3., 17., p.y - sheet.y + pushY) * copyOn : 0.;
      w = bottom(u, real.zw, vec2(1., -m), 0., slope);
    } else { vec2 u = (p - sheet.xy) / sheet.zw; w = mix(col, bottom(u, sheet.zw, vec2(0., 1.), 1., slope), copyOn); }
    // glass walls: bright where the light leaves, dark where it enters
    float d = inR ? dr : ds; vec2 c = inR ? rc : sc, h = inR ? real.zw * .5 : sheet.zw * .5; vec2 q = (p - c) / h; float side = clamp(dot(q, vec2(.55, .8)), -1., 1.);
    float inner = exp((d + WALL) / 9.) ; w *= 1. - .18 * inner * smoothstep(.15, -1., side) ; w = mix(w, light, .55 * exp(-abs(d + WALL + 3.) / 2.6) * smoothstep(.0, 1., side));
    float wall = smoothstep(-WALL - .7, -WALL + .7, d); vec3 gl = mix(mix(water, table, .55), light, .35 + .4 * side); gl = mix(gl, light, .8 * exp(-abs(d + 1.4) / .8)); gl = mix(gl, deep, .35 * exp(-abs(d + WALL) / .9));
    w = mix(w, gl, wall);
    // the edge of the copy lying on the real one
    if (inR && copyOn > 0.) {
      float se = wipe > .5 ? p.x - sheet.x : -box(p, sc, sheet.zw * .5, R); float on = copyOn * (wipe > .5 ? smoothstep(1., 0., (real.x + 14. - sheet.x) / 14.) : 1.) * step(dr, -WALL);
      float lip = smoothstep(-.6, .6, se) * smoothstep(WALL + .6, WALL - .6, se);
      w *= 1. - on * .34 * exp(-max(-se, 0.) / 12.) * step(se, 0.);
      w = mix(w, mix(w, light, .5), on * lip); w = mix(w, light, on * .9 * exp(-abs(se - 1.2) / .8)); w = mix(w, deep, on * .28 * exp(-abs(se - WALL) / .9));
      w = mix(w, light, on * .015 * step(WALL, se));
    }
    float aa = smoothstep(.6, -.6, inR ? dr : ds); col = mix(col, w, aa);
  }
  o = vec4(pow(max(col, 0.), vec3(1. / 2.2)) + grain * .008, 1.);
}`

const lin = hex => new THREE.Color(hex)
export function makeWater(canvas) {
  const gl = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance', depth: false, stencil: false })
  gl.outputColorSpace = THREE.LinearSRGBColorSpace; gl.autoClear = false
  const cam = new THREE.Camera(), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); quad.frustumCulled = false
  const scene = new THREE.Scene(); scene.add(quad)
  const rt = new THREE.WebGLRenderTarget(704, 416, { count: 4, type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, generateMipmaps: false })
  const vec4s = n => Array.from({ length: n }, () => new THREE.Vector4())
  const f = { env: { value: null }, src: { value: vec4s(N) }, count: { value: 0 }, size: { value: new THREE.Vector2(1, 1) }, clock: { value: new THREE.Vector4() }, phase: { value: 0 }, cols: { value: 2 }, drop: { value: vec4s(DROPS) }, pad: { value: new THREE.Vector2(.02, .03) }, hand: { value: 0 }, back: { value: 34 } }
  const s = { A: { value: rt.textures[0] }, B: { value: rt.textures[1] }, C: { value: rt.textures[2] }, H: { value: rt.textures[3] }, ink: { value: null }, view: { value: new THREE.Vector2() }, pad: f.pad, dpr: { value: 1 }, depth: { value: WAVE.depth }, night: { value: 0 }, copyOn: { value: 0 }, glass: { value: 1 }, wipe: { value: 0 }, look: { value: 1 },
    real: { value: new THREE.Vector4() }, sheet: { value: new THREE.Vector4() }, inkPad: { value: new THREE.Vector2() }, table: { value: lin('#E6ECE9') }, water: { value: lin('#A9CCC0') }, deep: { value: lin('#4E8478') }, light: { value: lin('#FFFEF4') }, absorb: { value: new THREE.Vector3(-1, 1, 4) }, thin: { value: new THREE.Vector3(1, 1, 1) }, tones: { value: Array.from({ length: 24 }, () => new THREE.Vector2()) }, inkCol: { value: lin('#0F2E30') }, onDye: { value: lin('#2C1800') } }
  const field = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: FIELD, uniforms: f, depthTest: false, depthWrite: false })
  const see = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VERT, fragmentShader: SEE, uniforms: s, depthTest: false, depthWrite: false })
  const envData = {}
  return {
    gl, f, s, N, DROPS,
    // rows: for each part [[a,b] per reading] of the real run and of the copy
    setEnv(real, copy) {
      const cols = real[0].length, d = envData.d?.length === cols * N * 4 ? envData.d : (envData.d = new Uint16Array(cols * N * 4)), H = THREE.DataUtils.toHalfFloat
      real.forEach((row, i) => { for (let x = 0; x < cols; x++) { const o = (i * cols + x) * 4, c = copy?.[i]?.[x]; d[o] = H(row[x][0]); d[o + 1] = H(row[x][1]); d[o + 2] = H(c ? c[0] : 0); d[o + 3] = H(c ? c[1] : 0) } })
      if (f.env.value?.image.width !== cols) { f.env.value?.dispose(); const t = f.env.value = new THREE.DataTexture(d, cols, N, THREE.RGBAFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; f.cols.value = cols }
      f.env.value.needsUpdate = true
    },
    setInk(cv) { s.ink.value?.dispose(); const t = s.ink.value = new THREE.CanvasTexture(cv); t.colorSpace = THREE.NoColorSpace; t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.flipY = false },
    colors(c) { for (const k in c) if (s[k]) Array.isArray(c[k]) ? s[k].value.set(...c[k]) : s[k].value.set(c[k]) },
    size(w, h, ratio) { gl.setPixelRatio(ratio); gl.setSize(w, h, false); s.view.value.set(w, h); s.dpr.value = ratio },
    draw() {
      const w = s.real.value, u = Math.sqrt(w.z / w.w); f.size.value.set(u, 1 / u)
      quad.material = field; gl.setRenderTarget(rt); gl.render(scene, cam); quad.material = see; gl.setRenderTarget(null); gl.render(scene, cam)
    },
  }
}
