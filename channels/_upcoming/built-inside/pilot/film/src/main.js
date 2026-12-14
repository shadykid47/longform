// Built Inside look pilot: the page. One procedural escapement (model.js), driven by the corrected kinematics (kin.js)
// on the hero or Short timeline (timeline.js), drawn in one of two looks:
//   look=teardown   PBR steel, gilt and ruby on a deep blueprint-blue seamless, studio environment light, soft shadows
//   look=blueprint  cel fills a step lighter than the #0E3B66 ground, grid-white ink outlines, grid on the ground
// Both looks share the labels: orange two-digit index, name in Barlow Condensed, spec line in JetBrains Mono.
// The edge test of the blueprint ink pass is adapted from Lemo-Opuscar styles/precise-mechanism/demo/film-outline.js
// (MIT licence, LemoLab).
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { makeKin, D2R } from './kin.js';
import { buildModel } from './model.js';
import { heroTimeline, shortTimeline, camPose, seg, ss } from './timeline.js';

const Q = new URLSearchParams(location.search);
const LOOK = Q.get('look') === 'blueprint' ? 'blueprint' : 'teardown';
const MODE = Q.get('mode') === 'short' ? 'short' : 'hero';
const W = innerWidth, H = innerHeight, U = Math.min(W, H) / 1080;      // U: type scale (1 at 1080 px)
document.body.classList.add(LOOK, MODE);
const PAL = { ground: '#0E3B66', ink: '#DCE8F5', accent: '#FF7A1A', grey: '#8A99A8' };

const kin = makeKin();
const TL = MODE === 'short' ? shortTimeline(kin, (Q.get('cues') || '').split(',').filter(Boolean).map(Number)) : heroTimeline(kin);
window.DUR = TL.DUR;

// ---- renderer, scene, camera ---------------------------------------------------------------------------------------
const renderer = new THREE.WebGLRenderer({ antialias: LOOK === 'teardown', alpha: LOOK === 'teardown', preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = LOOK === 'teardown' ? THREE.ACESFilmicToneMapping : THREE.NoToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.setClearColor(0x000000, 0);
document.body.insertBefore(renderer.domElement, document.getElementById('vig'));
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(26, W / H, 0.4, 900);
camera.layers.enableAll();
const model = buildModel(THREE, kin, { bevel: LOOK === 'teardown' });
scene.add(model.root);

// ---- materials per look --------------------------------------------------------------------------------------------
const ROLES = ['steel', 'plate', 'bridge', 'chaton', 'ruby', 'gold', 'bronze', 'spring', 'screw', 'mark'];
const MAT = {}, ACC = {};
if (LOOK === 'teardown') {
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.5;
  const key = new THREE.DirectionalLight(0xfff4e8, 2.3);
  key.position.set(-28, 70, 34); key.target.position.set(-2, 4, -3);
  key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, near: 10, far: 180 });
  key.shadow.bias = -0.0003; key.shadow.normalBias = 0.015; key.shadow.radius = 3;
  const rim = new THREE.DirectionalLight(0xbcd6ff, 1.3); rim.position.set(36, 26, -48);
  scene.add(key, key.target, rim, new THREE.HemisphereLight(0xcfe0ff, 0x0b2440, 0.25));
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMappingExposure = 0.92;
  const P = (o) => new THREE.MeshPhysicalMaterial(o);
  Object.assign(MAT, {
    steel: P({ color: 0xc3cbd4, metalness: 1, roughness: 0.2 }),
    plate: P({ color: 0x4a5562, metalness: 0.75, roughness: 0.5 }),
    bridge: P({ color: 0x6f7a86, metalness: 0.9, roughness: 0.36 }),
    chaton: P({ color: 0xc9a14a, metalness: 1, roughness: 0.3 }),
    ruby: P({ color: 0xa3142a, metalness: 0, roughness: 0.08, clearcoat: 1, clearcoatRoughness: 0.03, ior: 1.77, specularIntensity: 1, emissive: 0x3a0008 }),
    gold: P({ color: 0xcfa448, metalness: 1, roughness: 0.28 }),
    bronze: P({ color: 0xbf955a, metalness: 1, roughness: 0.28 }),
    spring: P({ color: 0xe3e8ee, metalness: 1, roughness: 0.25, side: THREE.DoubleSide }),
    screw: P({ color: 0x2b4f9a, metalness: 1, roughness: 0.26 }),
    mark: P({ color: 0xff7a1a, metalness: 0.1, roughness: 0.5, emissive: 0xff7a1a, emissiveIntensity: 0.35 }),
  });
  for (const r of ROLES) {
    const m = MAT[r].clone();
    m.color.set(PAL.accent); m.emissive = new THREE.Color(PAL.accent); m.emissiveIntensity = 0.22;
    m.metalness = 0.25; m.roughness = 0.42; if (m.clearcoat !== undefined && r !== 'ruby') m.clearcoat = 0.3;
    ACC[r] = m;
  }
} else {
  const g = new THREE.DataTexture(new Uint8Array([150, 205, 255]), 3, 1, THREE.RedFormat);
  g.minFilter = g.magFilter = THREE.NearestFilter; g.needsUpdate = true;
  const T = (c, o = {}) => new THREE.MeshToonMaterial({ color: c, gradientMap: g, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1, ...o });
  Object.assign(MAT, {
    steel: T('#2a6aa8'), plate: T('#154675'), bridge: T('#1b5288'), chaton: T('#1b5288'), ruby: T('#c0394d'),
    gold: T('#2f74b1'), bronze: T('#2f74b1'), spring: T('#a9c6e4', { side: THREE.DoubleSide }), screw: T('#154675'), mark: T(PAL.accent),
  });
  for (const r of ROLES) ACC[r] = T(PAL.accent, r === 'spring' ? { side: THREE.DoubleSide } : {});
  scene.background = new THREE.Color(PAL.ground);
  scene.add(new THREE.AmbientLight(0xffffff, 0.42));
  const d = new THREE.DirectionalLight(0xffffff, 0.78); d.position.set(-20, 60, 30); scene.add(d);
  // the drafting ground: grid lines (1 mm, 5 mm) on the #0E3B66 ground, fading out with distance
  const gm = new THREE.ShaderMaterial({
    uniforms: { bg: { value: new THREE.Color(PAL.ground) }, ink: { value: new THREE.Color(PAL.ink) } },
    vertexShader: 'varying vec3 vP; void main(){ vec4 p = modelMatrix * vec4(position,1.); vP = p.xyz; gl_Position = projectionMatrix * viewMatrix * p; }',
    fragmentShader: `uniform vec3 bg, ink; varying vec3 vP;
      float grid(vec2 p, float s){ vec2 q = abs(fract(p / s - .5) - .5) / fwidth(p / s); return 1. - min(min(q.x, q.y), 1.); }
      void main(){ float r = length(vP.xz); float f = 1. - smoothstep(26., 70., r);
        float a = (grid(vP.xz, 1.) * .055 + grid(vP.xz, 5.) * .11) * f;
        gl_FragColor = vec4(mix(bg, ink, a), 1.); }`,
  });
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(600, 600), gm);
  ground.rotation.x = -Math.PI / 2; ground.position.y = -1.6; ground.layers.set(1);
  scene.add(ground);
}
for (const m of model.meshes) { m.material = MAT[m.userData.role] || MAT.steel; m.userData.base = m.material; if (LOOK === 'blueprint') { m.castShadow = m.receiveShadow = false; } }

// ---- ghost outlines (check E1) and the exploded balance axis: fat dashed lines on layer 1 (never outlined) ----------
const lineMats = [];
function dashed(points, { color = PAL.ink, width = 1.6, dash = 0.18, gap = 0.12, opacity = 0.75 } = {}) {
  const g = new LineSegmentsGeometry(); g.setPositions(points);
  const m = new LineMaterial({ color, linewidth: width * U, dashed: true, dashSize: dash, gapSize: gap, transparent: true, opacity, depthWrite: false });
  m.resolution.set(W, H); lineMats.push(m);
  const l = new LineSegments2(g, m); l.computeLineDistances(); l.layers.set(1); l.renderOrder = 5;
  return l;
}
const ring = (r, y, n = 120) => { const p = []; for (let i = 0; i < n; i++) { const a = i / n * 2 * Math.PI, b = (i + 1) / n * 2 * Math.PI; p.push(r * Math.cos(a), y, -r * Math.sin(a), r * Math.cos(b), y, -r * Math.sin(b)); } return p; };
const ghosts = [
  dashed([...ring(4.75, 2.0), ...ring(4.35, 2.0)], { dash: 0.22, gap: 0.16, opacity: 0.55 }),
  dashed(ring(0.875, 1.34, 72), { dash: 0.08, gap: 0.06, opacity: 0.8 }),
];
model.parts.balX.add(ghosts[0]); model.parts.balX.add(ghosts[1]);
const axisLine = dashed([0, -0.5, 0, 0, 15.5, 0], { dash: 0.42, gap: 0.3, opacity: 0.6, width: 1.3 });
scene.add(axisLine);

// Short only: orange arcs drawn segment by segment (instanceCount): the balance's swing at its rim, the wheel's 12 deg
function arc(r, y, n, width) {
  const p = []; for (let i = 0; i < n; i++) { const a = i * D2R, b = (i + 1) * D2R; p.push(r * Math.cos(a), y, -r * Math.sin(a), r * Math.cos(b), y, -r * Math.sin(b)); }
  const g = new LineSegmentsGeometry(); g.setPositions(p);
  const m = new LineMaterial({ color: PAL.accent, linewidth: width * U, transparent: true, depthTest: false });
  m.resolution.set(W, H);
  const l = new LineSegments2(g, m); l.layers.set(1); l.renderOrder = 9; l.visible = false; return l;
}
const balArc = arc(4.98, 2.0, 360, 5), wheelArc = arc(2.78, 0.95, 24, 6);
model.parts.balX.add(balArc); model.parts.escape.x.add(wheelArc);

// ---- blueprint ink pass: colour (MSAA) + view normals/depth, composited with grid-white lines ------------------------
let ink = null;
if (LOOK === 'blueprint') {
  const rtC = new THREE.WebGLRenderTarget(W, H, { samples: 4, type: THREE.HalfFloatType });
  const rtN = new THREE.WebGLRenderTarget(W, H, { depthTexture: new THREE.DepthTexture(W, H, THREE.FloatType) });
  const nMat = new THREE.MeshNormalMaterial({ side: THREE.DoubleSide });
  const q = new FullScreenQuad(new THREE.ShaderMaterial({
    uniforms: { tCol: { value: rtC.texture }, tN: { value: rtN.texture }, tD: { value: rtN.depthTexture }, px: { value: new THREE.Vector2(1 / W, 1 / H) },
      near: { value: camera.near }, far: { value: camera.far }, rD: { value: 2.2 * Math.max(1, U) }, rN: { value: 1.4 * Math.max(1, U) }, kD: { value: 0.0026 }, ink: { value: new THREE.Color(PAL.ink) } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }',
    fragmentShader: `#include <packing>
      varying vec2 vUv; uniform sampler2D tCol, tN, tD; uniform vec2 px; uniform float near, far, rD, rN, kD; uniform vec3 ink;
      float lz(vec2 uv){ return -perspectiveDepthToViewZ(texture2D(tD, uv).x, near, far); }
      vec3 nn(vec2 uv){ return texture2D(tN, uv).xyz * 2. - 1.; }
      void main(){
        vec3 col = texture2D(tCol, vUv).rgb;
        float zc = lz(vUv);
        float e = 0.;
        if (zc < far * .98) {
          vec3 nc = nn(vUv);
          vec2 dirs[4]; dirs[0] = vec2(1., 0.); dirs[1] = vec2(0., 1.); dirs[2] = vec2(.7071, .7071); dirs[3] = vec2(.7071, -.7071);
          float thr = kD * zc;
          for (int i = 0; i < 4; i++) {
            vec2 o = dirs[i] * px * rD;
            float za = lz(vUv + o), zb = lz(vUv - o);
            float lap = min(za, far) + min(zb, far) - 2. * zc;
            e = max(e, smoothstep(thr, thr * 2.2, lap));
            vec2 on = dirs[i] * px * rN;
            float dn = max(1. - dot(nc, nn(vUv + on)), 1. - dot(nc, nn(vUv - on)));
            float zn = abs(lz(vUv + on) - zc);
            e = max(e, smoothstep(.22, .45, dn) * (1. - smoothstep(thr, thr * 3., zn)) * .9);
          }
        }
        gl_FragColor = linearToOutputTexel(vec4(mix(col, ink, e * .92), 1.));
      }`,
    depthTest: false, depthWrite: false,
  }));
  ink = {
    render() {
      camera.layers.enableAll();
      renderer.setRenderTarget(rtC); renderer.setClearColor(new THREE.Color(PAL.ground), 1); renderer.clear(); renderer.render(scene, camera);
      camera.layers.set(0);
      const bg = scene.background; scene.background = null; scene.overrideMaterial = nMat;
      renderer.setClearColor(0x8080ff, 1); renderer.setRenderTarget(rtN); renderer.clear(); renderer.render(scene, camera);
      scene.overrideMaterial = null; scene.background = bg;
      camera.layers.enableAll();
      renderer.setRenderTarget(null); q.render(renderer);
    },
  };
}

// ---- overlay ---------------------------------------------------------------------------------------------------------
const $ = id => document.getElementById(id);
const svg = $('svg'); svg.setAttribute('width', W); svg.setAttribute('height', H);
const NS = 'http://www.w3.org/2000/svg';
const sv = (tag, attrs = {}) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); svg.appendChild(e); return e; };
const css = (el, o) => Object.assign(el.style, o);
// hero layout
const LBL = {};
if (MODE === 'hero') {
  for (const L of TL.LABELS) {
    const d = document.createElement('div'); d.className = 'lab';
    d.innerHTML = `<span class="no">${L.no}</span><span class="nm">${L.name}</span><span class="sp">${L.spec}</span>`;
    css(d, { fontSize: 40 * U + 'px' }); d.querySelector('.sp').style.fontSize = 22 * U + 'px';
    $('labels').appendChild(d);
    const line = sv('line', { stroke: PAL.ink, 'stroke-width': 1.6 * U, 'stroke-linecap': 'round' });
    const dot = sv('circle', { r: 4.2 * U, fill: PAL.accent, stroke: '#071b30', 'stroke-width': 1.2 * U });
    LBL[L.no] = { d, line, dot, L };
  }
}
const dim = { line: sv('line', { stroke: PAL.ink, 'stroke-width': 1.6 * U }), a: sv('path', { fill: PAL.ink }), b: sv('path', { fill: PAL.ink }),
  e1: sv('line', { stroke: PAL.ink, 'stroke-width': 1.1 * U }), e2: sv('line', { stroke: PAL.ink, 'stroke-width': 1.1 * U }), txt: sv('text', { fill: PAL.ink, 'font-family': 'JetBrains Mono', 'font-size': 22 * U, 'text-anchor': 'middle' }) };
dim.txt.textContent = 'Ø ≈ 5 mm';
css($('tag'), { left: 54 * U + 'px', top: 48 * U + 'px', fontSize: 24 * U + 'px' });
css($('strip'), { left: 54 * U + 'px', top: 104 * U + 'px', fontSize: 46 * U + 'px' });
css($('counter'), { left: 56 * U + 'px', top: 166 * U + 'px', fontSize: 34 * U + 'px' });
css($('caption'), { bottom: (MODE === 'hero' ? 74 : 520) * U + 'px', fontSize: 46 * U + 'px' });
css($('disc'), { left: 54 * U + 'px', bottom: 30 * U + 'px', fontSize: 17 * U + 'px' });
css($('src'), { left: 54 * U + 'px', bottom: 62 * U + 'px', fontSize: 17 * U + 'px' });   // above the disclaimer, never beside it
css($('title'), { left: 54 * U + 'px', bottom: 66 * U + 'px', fontSize: 40 * U + 'px' });
if (MODE === 'short') {
  css($('tag'), { left: 54 + 'px', top: 214 + 'px', fontSize: 30 + 'px' });
  // two short lines in the top-left corner: one long line ran through the roller in the opening (hook) shot
  css($('disc'), { left: 56 + 'px', top: 268 + 'px', bottom: 'auto', fontSize: 20 + 'px', whiteSpace: 'pre', lineHeight: 1.3 });
  css($('cap'), { top: 0.615 * H + 'px', left: 0.06 * W + 'px', right: 0.16 * W + 'px', fontSize: 92 + 'px' });
  const bar = $('bar');
  css(bar, { left: 0.08 * W + 'px', top: 0.38 * H + 'px', width: 0.74 * W + 'px', fontFamily: 'JetBrains Mono', fontSize: 30 + 'px', color: PAL.ink });
  const sl = (kin.R.tRE - kin.R.tUS) / 125;
  bar.innerHTML = `<div style="position:relative;height:46px;border:3px solid ${PAL.ink};background:rgba(7,25,45,.55)">
      <div style="position:absolute;left:0;top:0;bottom:0;width:${(sl * 100).toFixed(2)}%;background:${PAL.accent}"></div></div>
    <div style="display:flex;justify-content:space-between;margin-top:14px"><span style="color:${PAL.accent}">≈ 7 ms</span><span>one tick = 125 ms</span></div>`;
}
$('disc').textContent = MODE === 'short' ? 'MODEL · typical 4 Hz watch\nnot a specific brand' : "MODEL · typical 11½''' 4 Hz movement · not a specific brand · simplified layout, regulator omitted";
$('src').textContent = 'Sources: ETA 2824-2 technical communication · Witschi training course · Playtner 1910 · Horopedia';
$('title').textContent = 'FIG. 1 · SWISS LEVER ESCAPEMENT · 28,800 vph';
$('strip').innerHTML = ['UNLOCK', 'IMPULSE', 'DROP', 'LOCK'].map(w => `<span>${w}</span>`).join('<i>·</i>');

const v3 = new THREE.Vector3();
function project(p) { v3.copy(p).project(camera); return [(v3.x * 0.5 + 0.5) * W, (-v3.y * 0.5 + 0.5) * H, v3.z]; }
function specWorld(x, y, z) { return new THREE.Vector3(x, z, -y); }

// ---- frame -----------------------------------------------------------------------------------------------------------
// accents name roles, not stones: 'acting' = the stone (and tooth) that unlocks and gives impulse in this beat,
// 'landing' = the stone the next tooth drops onto (and that tooth). Entry beats act on the entry stone.
const toothOf = (s, role) => {
  const rotDeg = -(s.phi - s.rel) + model.ESC_PHASE / D2R;            // wheel turn at this beat's start (deg, CCW +)
  const R = kin.R;
  const target = s.entry ? (role === 'acting' ? R.aRestE : R.aRestE - 48) : (role === 'acting' ? R.aRestX : R.aRestX + 72);
  let best = 0, bd = 1e9;
  for (let k = 0; k < 15; k++) { let a = (k * 24 + rotDeg - target) % 360; if (a > 180) a -= 360; if (a < -180) a += 360; if (Math.abs(a) < bd) { bd = Math.abs(a); best = k; } }
  return best;
};
function applyAccents(a, s) {
  const teeth = new Set([...a.teeth].map(r => toothOf(s, r)));
  const stoneOf = r => (r === 'acting') === s.entry ? 'e' : 'x';
  const stones = new Set([...a.stones].map(stoneOf));
  for (const m of model.meshes) {
    const u = m.userData;
    let on = a.parts.has(u.part);
    if (u.part === 'roller' && !on) on = a.jewel && !!u.impulseJewel;
    if (u.part === 'fork' && !on) on = u.stone ? stones.has(u.stone) : a.parts.has('lever');
    if (u.tooth !== undefined && !on) on = teeth.has(u.tooth);
    if (u.pinion && !on) on = a.parts.has('escPinion');
    m.material = on ? (ACC[u.role] || ACC.steel) : u.base;
  }
}
function render(t) {
  t = Math.max(0, Math.min(TL.DUR - 1e-6, t));
  const w = TL.W(t), s = kin.state(w), ex = TL.explode(t);
  model.pose(s, ex);
  applyAccents(TL.accents(t, s), s);
  // ghosts (E1): hide hairspring, outline balance and impulse roller
  const gh = TL.ghost(t);
  for (const m of model.meshes) {
    const u = m.userData;
    if (u.part === 'hairspring') m.visible = !gh;
    else if (u.ghostable) m.visible = !gh;
  }
  ghosts.forEach(g => { g.visible = gh; });
  if (TL.hideBridges) model.parts.bridges.group.visible = false;
  if (TL.hideMark) for (const m of model.meshes) if (m.userData.role === 'mark') m.visible = false;
  if (MODE === 'short') shortArcs(t, s);
  axisLine.visible = (ex.balance || 0) > 0.02 && !gh;
  if (axisLine.visible) { const b = model.parts.balX.position; axisLine.position.set(b.x, 0, b.z); axisLine.material.opacity = 0.6 * Math.min(1, ex.balance * 1.5); }
  // camera
  const c = TL.camera(t), p = camPose(c);
  camera.fov = c.fov; camera.position.set(...p.pos); camera.up.set(0, 1, 0); camera.lookAt(...p.tg);
  if (c.vx) camera.setViewOffset(W, H, c.vx * W, 0, W, H); else camera.clearViewOffset();
  camera.updateProjectionMatrix(); camera.updateMatrixWorld(true);
  scene.updateMatrixWorld(true);
  if (ink) ink.render(); else renderer.render(scene, camera);
  overlay(t, s, ex);
}

const SHOW = (el, a) => { el.style.opacity = a; el.style.display = a > 0.001 ? '' : 'none'; };
function overlay(t, s, ex) {
  const o = TL.overlays(t, s);
  // labels and leader lines
  for (const k in LBL) { const { d, line, dot } = LBL[k]; d.style.display = 'none'; line.style.display = dot.style.display = 'none'; }
  const rows = MODE === 'hero' ? { '01': 0.79, '02': 0.67, '03': 0.55, '04': 0.43, '05': 0.31, '06': 0.19 } : {};
  for (const L of o.labels) {
    const it = LBL[L.no]; if (!it) continue;
    const { d, line, dot } = it;
    const anc = model.anchorWorld(L.part); if (!anc) continue;
    const [ax, ay] = project(anc);
    const lx = 0.70 * W, ly = rows[L.no] * H;
    d.style.display = ''; d.className = 'lab' + (L.primary ? '' : ' sec');
    const sc = L.primary ? 1 : 0.74;
    css(d, { left: lx + 'px', top: ly + 'px', opacity: L.a, transform: `translateY(-50%) scale(${sc})` });
    line.style.display = dot.style.display = '';
    line.setAttribute('x1', ax); line.setAttribute('y1', ay); line.setAttribute('x2', lx - 14 * U); line.setAttribute('y2', ly);
    line.setAttribute('stroke', L.primary ? PAL.ink : PAL.grey); line.setAttribute('opacity', L.a * (L.primary ? 0.95 : 0.6));
    dot.setAttribute('cx', ax); dot.setAttribute('cy', ay); dot.setAttribute('opacity', L.a); dot.setAttribute('fill', L.primary ? PAL.accent : PAL.grey);
  }
  // the dimension line: escape wheel outside diameter, drawn across the exploded wheel at its top face
  const dimOn = o.dim > 0.001;
  for (const e of Object.values(dim)) e.style.display = dimOn ? '' : 'none';
  if (dimOn) {
    const g = model.parts.escape.x; g.updateWorldMatrix(true, false);
    const R = kin.K.RH, zt = 0.95;
    const camR = new THREE.Vector3().subVectors(camera.position, g.getWorldPosition(new THREE.Vector3())); camR.y = 0; camR.normalize();
    const side = new THREE.Vector3(camR.z, 0, -camR.x);                         // horizontal, across the view
    const c0 = g.getWorldPosition(new THREE.Vector3()); c0.y += zt;
    const A = project(c0.clone().addScaledVector(side, -R)), B = project(c0.clone().addScaledVector(side, R));
    const nx = -(B[1] - A[1]), ny = B[0] - A[0], nl = Math.hypot(nx, ny) || 1, off = -46 * U;   // lift the line above the wheel
    const a = [A[0] + nx / nl * off, A[1] + ny / nl * off], b = [B[0] + nx / nl * off, B[1] + ny / nl * off];
    dim.line.setAttribute('x1', a[0]); dim.line.setAttribute('y1', a[1]); dim.line.setAttribute('x2', b[0]); dim.line.setAttribute('y2', b[1]);
    dim.e1.setAttribute('x1', A[0]); dim.e1.setAttribute('y1', A[1]); dim.e1.setAttribute('x2', a[0] + nx / nl * -8 * U); dim.e1.setAttribute('y2', a[1] + ny / nl * -8 * U);
    dim.e2.setAttribute('x1', B[0]); dim.e2.setAttribute('y1', B[1]); dim.e2.setAttribute('x2', b[0] + nx / nl * -8 * U); dim.e2.setAttribute('y2', b[1] + ny / nl * -8 * U);
    const ux = (b[0] - a[0]) / Math.hypot(b[0] - a[0], b[1] - a[1]), uy = (b[1] - a[1]) / Math.hypot(b[0] - a[0], b[1] - a[1]), k = 12 * U, h = 4.5 * U;
    dim.a.setAttribute('d', `M${a[0]},${a[1]} L${a[0] + ux * k - uy * h},${a[1] + uy * k + ux * h} L${a[0] + ux * k + uy * h},${a[1] + uy * k - ux * h}Z`);
    dim.b.setAttribute('d', `M${b[0]},${b[1]} L${b[0] - ux * k - uy * h},${b[1] - uy * k + ux * h} L${b[0] - ux * k + uy * h},${b[1] - uy * k - ux * h}Z`);
    const mx = (a[0] + b[0]) / 2 + nx / nl * -14 * U, my = (a[1] + b[1]) / 2 + ny / nl * -14 * U;
    dim.txt.setAttribute('x', mx); dim.txt.setAttribute('y', my);
    for (const e of Object.values(dim)) e.setAttribute('opacity', o.dim);
  }
  // tag, strip, counter, caption, fine print, title
  $('tag').textContent = o.tag || ''; SHOW($('tag'), o.tag ? 1 : 0);
  if (o.strip) { SHOW($('strip'), o.strip.a); [...$('strip').querySelectorAll('span')].forEach((e, i) => e.classList.toggle('on', i === o.strip.active)); } else SHOW($('strip'), 0);
  if (o.counter) { $('counter').textContent = o.counter.text; SHOW($('counter'), o.counter.a); } else SHOW($('counter'), 0);
  if (o.caption) { $('caption').textContent = o.caption.text; SHOW($('caption'), o.caption.a); } else SHOW($('caption'), 0);
  SHOW($('disc'), o.disclaimer || 0); SHOW($('src'), o.source || 0); SHOW($('title'), o.title || 0);
  if (MODE === 'short') shortOverlay(t);
}

function shortArcs(t, s) {
  const A = TL.arcs;
  balArc.visible = t >= A.balance[0] && t < A.balance[1] && Math.abs(s.theta) > 1;
  if (balArc.visible) { const th = s.theta; balArc.rotation.y = th < 0 ? th * D2R : 0; balArc.geometry.instanceCount = Math.min(360, Math.round(Math.abs(th))); }
  wheelArc.visible = t >= A.wheel[0] && t < A.wheel[1] && s.rel > 0.3;
  if (wheelArc.visible) {
    const a0 = s.entry ? kin.R.aRestE : kin.R.aRestX, rel = Math.min(24, s.rel);
    wheelArc.rotation.y = (a0 - rel) * D2R; wheelArc.geometry.instanceCount = Math.max(1, Math.round(rel));
  }
}
function shortOverlay(t) {
  const cp = TL.captionAt(t), el = $('cap');
  if (cp) { if (el.dataset.id !== cp.id) { el.innerHTML = cp.html; el.dataset.id = cp.id; } SHOW(el, cp.a); } else SHOW(el, 0);
  const [b0, b1] = TL.bar, ba = Math.min(seg(t, b0, b0 + 0.25), 1 - seg(t, b1 - 0.2, b1)), bar = $('bar');
  SHOW(bar, t >= b0 && t < b1 ? ba : 0);
}
window.render = render;
window.TEXTS = t => {
  render(t);
  const out = [];
  const add = (id, el, pass = false) => { if (!el || el.style.display === 'none' || +el.style.opacity < 0.5 || !el.textContent.trim()) return; const r = el.getBoundingClientRect(); out.push({ id, text: el.textContent.trim(), x0: r.left, y0: r.top, x1: r.right, y1: r.bottom, pass }); };
  for (const k in LBL) add('label' + k, LBL[k].d);
  add('tag', $('tag'), true); add('strip', $('strip')); add('counter', $('counter'), true); add('caption', $('caption'));
  add('disc', $('disc'), true); add('src', $('src'), true); add('title', $('title')); add('cap', $('cap')); add('bar', $('bar'));
  return out;
};
await document.fonts.load(`700 40px "Barlow Condensed"`);
await document.fonts.load(`500 20px "JetBrains Mono"`);
await document.fonts.ready;
render(0);
window.READY = true;
