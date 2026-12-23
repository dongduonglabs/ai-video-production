// Khung dựng 3D khối đồ chơi, dùng chung cho mọi tập chọn mẫu toy-3d. Mô hình và cảnh của tập nằm trong canh.js cạnh tệp này.
// Nhận window.__stage từ scripts/hf_kit.py: {W, H, scenes: [[giây bắt đầu, "01"]…], words: {"01": [[giây, dài, từ]…]}, ends: {"01": dài}, voice, data: {samples}}.
// Mỗi khung hình là trung bình của nhiều mẫu, nhờ vậy có khử răng cưa, bóng mềm, nhoè theo chuyển động và xoá phông nhẹ.
// Mọi thứ phải tính từ thời gian t của cảnh. Không dùng Math.random, Date hay trạng thái cộng dồn, vì khung hình được dựng không theo thứ tự.
import * as THREE from "./three.module.min.js";
export { THREE };

const CFG = window.__stage, PI = Math.PI;
export const W = CFG.W, H = CFG.H, WIDE = W > H, DATA = CFG.data || {};
const SAMPLES = DATA.samples || 24;

// ---------- số và nhịp ----------
export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const lerp = (a, b, t) => a + (b - a) * t;
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const ease = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
export const back = (x) => { x = clamp(x); const c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2; };
export const smooth = (t, from, long) => ease((t - from) / long);                       // 0 → 1 êm
export const pop = (t, from, long = .35) => (t < from ? 0 : back((t - from) / long));      // 0 → 1, hơi vượt rồi về
export const settle = (t, from, size = .06) => { const h = t - from; return h > 0 ? size * Math.exp(-h * 8) * Math.sin(h * 24) : 0; };   // rung nhẹ khi vừa chạm
let seed = 7;                                                                         // số ngẫu nhiên lặp lại được, chỉ dùng lúc dựng mô hình
export const rnd = () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
export const jit = (k) => { const x = Math.sin((k + 1) * 12.9898) * 43758.5453; return x - Math.floor(x); };      // số riêng của vật thứ k, dùng được trong cảnh

// ---------- mốc theo lời đọc ----------
const plain = (x) => x.toLowerCase().replace(/[^\p{L}\p{N} ]/gu, "");
export const DUR = (id) => (CFG.ends || {})[id] || 5;
/** Giây bắt đầu (hoặc kết thúc, end = true) của một cụm từ trong lời đọc của cảnh. */
export function cue(id, phrase, end = false) {
  const words = CFG.words[id] || [], want = plain(phrase).split(" ");
  for (let i = 0; i <= words.length - want.length; i++) if (want.every((x, k) => plain(words[i + k][2]) === x)) { const last = words[i + want.length - 1]; return (CFG.voice ?? .05) + (end ? last[0] + last[1] : words[i][0]); }
  throw new Error(`Cảnh ${id}: lời đọc không có "${phrase}"`);
}

// ---------- khung dựng ----------
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById("stage"), antialias: false, preserveDrawingBuffer: true, powerPreference: "high-performance" });
renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.autoClear = false;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.shadowMap.autoUpdate = false;
export const scene = new THREE.Scene();
export const group = (parent = scene) => { const g = new THREE.Group(); parent.add(g); return g; };

// ---------- ánh sáng và bầu trời ----------
export const sun = new THREE.DirectionalLight("#FFD9A6", 3.3), dome = new THREE.DirectionalLight("#CFE6FF", 2.3);
scene.add(new THREE.HemisphereLight("#DCEBFF", "#E8B98A", .55));
for (const [light, size] of [[sun, 2048], [dome, 1024]]) { light.castShadow = true; light.shadow.mapSize.set(size, size); light.shadow.bias = -.0006; light.shadow.normalBias = .035; light.shadow.radius = 1; scene.add(light, light.target); }
/** Vùng có bóng đổ: tâm và nửa bề rộng, tính bằng đơn vị của mô hình. Càng khít bóng càng nét. */
export function shadowArea(center = V(0, 0, 0), half = 20) { for (const l of [sun, dome]) { l.target.position.copy(center); Object.assign(l.shadow.camera, { left: -half, right: half, top: half, bottom: -half, near: 1, far: 130 }); l.shadow.camera.updateProjectionMatrix(); } }
shadowArea();
const gradient = (stops) => { const c = document.createElement("canvas"); c.width = 4; c.height = 512; const g = c.getContext("2d"), a = g.createLinearGradient(0, 0, 0, 512); for (const [k, v] of stops) a.addColorStop(k, v); g.fillStyle = a; g.fillRect(0, 0, 4, 512); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
/** Không khí của cảnh. Thêm mục mới vào MOODS trong canh.js nếu cần. fog: [màu, gần, xa], sun và dome: [độ mạnh, màu], dir: hướng nắng. */
export const MOODS = {
  day: { sky: [[0, "#3E8FD6"], [.28, "#79BDEB"], [.46, "#F6D9B0"], [1, "#F2C48D"]], fog: ["#EBCFAE", 34, 118], sun: [3.3, "#FFD9A6"], dome: [2.3, "#CFE6FF"] },
  studio: { sky: [[0, "#8FD0F0"], [.45, "#D6EEF6"], [1, "#FBE9CF"]], fog: ["#E8EFEA", 150, 400], sun: [3.0, "#FFE4BE"], dome: [2.5, "#DCEEFF"] },
  deep: { sky: [[0, "#2C9CC4"], [.3, "#14709C"], [.62, "#0B4468"], [1, "#062A45"]], fog: ["#0B4468", 16, 46], sun: [2.6, "#D8F4FF"], dome: [2.2, "#8FD3F2"] },
  eve: { sky: [[0, "#4E6FB0"], [.2, "#9A8FC4"], [.36, "#F3A982"], [.47, "#FFD08A"], [1, "#F2B06C"]], fog: ["#F0B27C", 34, 118], sun: [3.4, "#FFAA62"], dome: [1.35, "#B7B4E6"], dir: [-.8, .36, .48] },
};
scene.fog = new THREE.Fog("#EBCFAE", 34, 118);
const sunDir = V(0, 1, 0), sunX = V(1, 0, 0), sunY = V(0, 0, 1);
export function mood(name) {
  const m = MOODS[name]; m.map = m.map || gradient(m.sky); scene.background = m.map;
  scene.fog.color.set(m.fog[0]); scene.fog.near = m.fog[1]; scene.fog.far = m.fog[2];
  sun.intensity = m.sun[0]; sun.color.set(m.sun[1]); dome.intensity = m.dome[0]; dome.color.set(m.dome[1]);
  sunDir.set(...(m.dir || [-.62, .62, .5])).normalize(); sunX.set(0, 1, 0).cross(sunDir).normalize(); sunY.copy(sunDir).cross(sunX);
}

// ---------- vật liệu và khối ----------
export const CORAL = "#FF6F61";                                                       // màu dành riêng cho lực, hướng đi và phần đang nói tới
export const M = (color, more = {}) => new THREE.MeshStandardMaterial({ color, roughness: .82, metalness: 0, ...more });
/** Hình khối chữ nhật cạnh bo tròn, r là độ bo. */
export function bevel(w, h, d, r = .06) {
  const s = new THREE.Shape(), x = w / 2 - r, y = h / 2 - r; s.moveTo(-x, -y); s.lineTo(x, -y); s.lineTo(x, y); s.lineTo(-x, y); s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth: d - 2 * r, bevelEnabled: true, bevelThickness: r, bevelSize: r, bevelSegments: 2, steps: 1 }); g.translate(0, 0, -(d - 2 * r) / 2); return g;
}
/** Đặt một hình khối vào nhóm, có đổ bóng. */
export function solid(to, geometry, material, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) { const o = new THREE.Mesh(geometry, material); o.position.set(x, y, z); o.rotation.set(rx, ry, rz); o.castShadow = o.receiveShadow = true; to.add(o); return o; }
/** Nhiều hộp màu gộp thành một vật, dùng cho đất, nhà, cây: rẻ hơn hàng nghìn vật rời. */
export class Boxes {
  constructor() { this.p = []; this.n = []; this.c = []; this.i = []; }
  add(cx, cy, cz, w, h, d, color, top = color) {
    const side = new THREE.Color(color), up = new THREE.Color(top);
    for (const n of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) {
      const b = this.p.length / 3, ax = n[0] ? [0, 0, -n[0]] : n[1] ? [1, 0, 0] : [n[2], 0, 0], ay = n[1] ? [0, 0, -n[1]] : [0, 1, 0], k = n[1] ? up : side;
      for (const [s, t] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { this.p.push(cx + (n[0] + ax[0] * s + ay[0] * t) * w / 2, cy + (n[1] + ax[1] * s + ay[1] * t) * h / 2, cz + (n[2] + ax[2] * s + ay[2] * t) * d / 2); this.n.push(...n); this.c.push(k.r, k.g, k.b); }
      this.i.push(b, b + 1, b + 2, b, b + 2, b + 3);
    }
    return this;
  }
  mesh(to = scene, material = M("#FFFFFF", { vertexColors: true, roughness: .9 }), shadow = true) {
    const g = new THREE.BufferGeometry(); for (const [name, list] of [["position", this.p], ["normal", this.n], ["color", this.c]]) g.setAttribute(name, new THREE.Float32BufferAttribute(list, 3)); g.setIndex(this.i);
    const m = new THREE.Mesh(g, material); m.castShadow = shadow; m.receiveShadow = true; to.add(m); return m;
  }
}

// ---------- vật lặp lại: chấm, mũi tên, giọt nước ----------
const pools = [], tmp = new THREE.Object3D();
/** Kho n vật giống nhau. Mỗi khung gọi put() cho từng vật cần hiện, vật không được gọi thì ẩn. */
export function pool(geometry, material, n, to = scene) { const o = new THREE.InstancedMesh(geometry, material, n); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; o.used = 0; to.add(o); pools.push(o); return o; }
export function put(o, p, sx, sy = sx, sz = sx, rx = 0, ry = 0, rz = 0) { if (o.used >= o.instanceMatrix.count) return; tmp.position.copy(p); tmp.rotation.set(rx, ry, rz); tmp.scale.set(...[sx, sy, sz].map((x) => Math.max(x, 1e-4))); tmp.updateMatrix(); o.setMatrixAt(o.used++, tmp.matrix); }
const mForce = M(CORAL, { roughness: .45, emissive: "#FF5A48", emissiveIntensity: .55 });
export const dots = pool(new THREE.SphereGeometry(1, 20, 14), mForce, 400);                 // put(dots, điểm, bán kính): dòng lực chạy
const headG = new THREE.ConeGeometry(.5, .8, 4); headG.rotateY(PI / 4); headG.translate(0, .4, 0); const bodyG = bevel(.42, 1, .42, .04); bodyG.translate(0, -.5, 0);
const heads = pool(headG, mForce, 24), bodies = pool(bodyG, mForce, 24);
/** Mũi tên lực. p: gốc của đầu mũi tên, dir: hướng, long: độ dài thân so với cỡ. */
export function arrow(p, dir, size, long = 1) { if (size < .02 || heads.used >= heads.instanceMatrix.count) return; tmp.quaternion.setFromUnitVectors(V(0, 1, 0), dir.clone().normalize()); for (const [o, sy] of [[heads, size], [bodies, size * long]]) { tmp.position.copy(p); tmp.scale.set(size, sy, size); tmp.updateMatrix(); o.setMatrixAt(o.used++, tmp.matrix); } }

// ---------- nước cắt lớp, mặt nước ở y = 0 ----------
let sea = null;
export const waveY = (x, z, t) => .035 * Math.sin(x * 1.3 + t * 1.7) + .03 * Math.sin(z * 1.1 - t * 1.3 + x * .5) + .018 * Math.sin((x + z) * 2.7 + t * 2.4);
/** Khối nước nhìn thấy cả mặt cắt phía trước. width: bề ngang, from và to: khoảng z (to là mặt cắt), bed: độ sâu đáy, tint: độ đậm của nước ở mặt cắt. Mỗi tập một khối. */
export function water({ width = 24, from = -60, to = 4, bed = -3, tint = .5 } = {}) {
  const g = group(), long = to - from, top = new THREE.PlaneGeometry(width, long, Math.min(120, Math.round(width * 3.6)), Math.min(330, Math.round(long * 2.7))); top.rotateX(-PI / 2); top.translate(0, 0, (from + to) / 2);
  const mirror = new THREE.WebGLRenderTarget(W / 2, H / 2, { type: THREE.HalfFloatType }), uniforms = { tRef: { value: mirror.texture }, vp: { value: new THREE.Matrix4() }, tm: { value: 0 }, bg: { value: new THREE.Vector4(0, 0, 1, 0) }, bh: { value: new THREE.Vector2(0, 0) } };
  const surface = new THREE.MeshStandardMaterial({ color: "#1E9CC0", roughness: .55, transparent: true, opacity: .8, depthWrite: false });
  surface.onBeforeCompile = (s) => { Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vWp;").replace("#include <project_vertex>", "#include <project_vertex>\nvWp=(modelMatrix*vec4(transformed,1.)).xyz;");
    s.fragmentShader = s.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vWp;uniform sampler2D tRef;uniform mat4 vp;uniform float tm;uniform vec4 bg;uniform vec2 bh;").replace("void main() {", "void main() {\nvec2 bq=vWp.xz-bg.xy;bq=vec2(bq.x*bg.z-bq.y*bg.w,bq.x*bg.w+bq.y*bg.z);if(abs(bq.x)<bh.x&&abs(bq.y)<bh.y)discard;")
      .replace("#include <opaque_fragment>", `vec3 nw=inverseTransformDirection(normal,viewMatrix);
      nw.xz+=.05*vec2(sin(vWp.x*5.1+vWp.z*2.3+tm*2.6)+sin(vWp.x*9.7-vWp.z*4.1-tm*3.1)*.6,sin(vWp.z*6.3-vWp.x*1.9+tm*2.2)+sin(vWp.z*11.+vWp.x*3.7+tm*3.7)*.6);nw=normalize(nw);
      vec3 vd=normalize(cameraPosition-vWp);float fr=mix(.1,.86,pow(1.-clamp(dot(nw,vd),0.,1.),3.2));vec4 qq=vp*vec4(vWp.x,0.,vWp.z,1.);
      vec2 uvr=qq.xy/qq.w*.5+.5+nw.xz*vec2(.05,.085);vec3 rf=texture2D(tRef,clamp(uvr,.002,.998)).rgb;outgoingLight=mix(outgoingLight,rf,fr);diffuseColor.a=mix(diffuseColor.a,1.,fr);
      #include <opaque_fragment>`); };
  const sheet = (material, z, order) => { const o = new THREE.Mesh(new THREE.PlaneGeometry(width, 1, 90, 1), material); o.position.z = z; o.renderOrder = order; g.add(o); return o; };
  const plane = new THREE.Mesh(top, surface); plane.receiveShadow = true; plane.renderOrder = 3; g.add(plane);
  const face = sheet(new THREE.MeshBasicMaterial({ transparent: true, opacity: tint, vertexColors: true, depthWrite: false, fog: false }), to, 4), line = sheet(new THREE.MeshBasicMaterial({ color: "#D9F7F5", fog: false }), to + .01, 5);
  { const c = [], y = face.geometry.attributes.position; for (let k = 0; k < y.count; k++) { const q = new THREE.Color(y.getY(k) > 0 ? "#59D0E0" : "#0E5F86"); c.push(q.r, q.g, q.b); } face.geometry.setAttribute("color", new THREE.Float32BufferAttribute(c, 3)); }
  sea = { group: g, face, mirror, uniforms, parts: [plane, face, line],
    /** Khoét mặt nước dưới lòng tàu hoặc sà lan để nước không tràn vào trong. Gọi mỗi khung. */
    hole(x, z, halfW, halfD, turn = 0) { uniforms.bg.value.set(x, z, Math.cos(turn), Math.sin(turn)); uniforms.bh.value.set(halfW, halfD); },
    move(t) { const p = top.attributes.position, f = face.geometry.attributes.position, l = line.geometry.attributes.position, n = f.count / 2; for (let k = 0; k < p.count; k++) p.setY(k, waveY(p.getX(k), p.getZ(k), t)); p.needsUpdate = true; top.computeVertexNormals(); uniforms.tm.value = t;
      for (let k = 0; k < n; k++) { const y = waveY(f.getX(k), to, t); f.setY(k, y); f.setY(k + n, bed); l.setY(k, y + .025); l.setY(k + n, y - .03); } f.needsUpdate = l.needsUpdate = true; } };
  return sea;
}

// ---------- máy quay ----------
const cam = new THREE.PerspectiveCamera(46, W / H, .5, 400), look = V(0, 0, 0), pos = V(0, 0, 0), pj = V(0, 0, 0), mir = new THREE.PerspectiveCamera();
let offX = 0, offY = 0, lens = .05, flash = 0, tags = {};
function aim(m) { const a = m.yaw * PI / 180, e = m.el * PI / 180; cam.fov = m.fov; cam.updateProjectionMatrix(); look.copy(m.at); pos.set(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)).multiplyScalar(m.D).add(look); cam.position.copy(pos); cam.lookAt(look); cam.clearViewOffset(); cam.updateMatrixWorld(); }
/** Góc máy đặt một điểm của mô hình đúng chỗ trên khung.
 *  at: điểm nhìn · yaw, el: xoay ngang và ngẩng (độ) · D: khoảng cách, hoặc span: [điểm A, điểm B, phần bề ngang khung mà AB chiếm]
 *  pin: [điểm, x, y] nơi điểm đó nằm trên khung, 0–1 tính từ góc trên trái · fov: góc ống kính · blur: độ xoá phông */
export function view({ at, yaw = -30, el = 12, fov = 46, D = 30, span, pin, blur = .05 }) {
  const m = { at: at.clone(), yaw, el, fov, D, blur }, target = pin || [at, .5, .5]; aim(m); const x = (p) => pj.copy(p).project(cam).x;
  if (span) for (let k = 0; k < 9; k++) { const w = Math.abs(x(span[1]) - x(span[0])) / 2; m.D *= 1 + (w / span[2] - 1) * .8; aim(m); }
  m.x = .5 + x(target[0]) / 2 - target[1]; m.y = .5 - pj.copy(target[0]).project(cam).y / 2 - target[2]; return m;
}
/** Góc máy giữa hai góc máy, k từ 0 đến 1. Bắt đầu cảnh mới từ góc cuối của cảnh trước để chỗ cắt liền mạch. */
export function between(a, b, k) { const m = { at: a.at.clone().lerp(b.at, k) }; for (const n of ["yaw", "el", "fov", "D", "blur", "x", "y"]) m[n] = lerp(a[n], b[n], k); return m; }
/** Đặt máy cho khung này. shake: rung [x, y] tính bằng điểm ảnh, dùng khi va chạm. */
export function shoot(m, shake = [0, 0]) { aim(m); lens = m.blur; offX = m.x * W + shake[0]; offY = m.y * H + shake[1]; }
/** Báo vị trí trên khung của một điểm để nhãn chữ trong build_hf.py chỉ vào. Gọi sau shoot(). */
export function tag(name, p) { pj.copy(p).project(cam); tags[name] = [(.5 + pj.x / 2) * W - offX, (.5 - pj.y / 2) * H - offY]; }
export const flashWhite = (k) => { flash = k; };                                             // loé sáng cả khung, 0–1

// ---------- cộng dồn mẫu và tô màu cuối ----------
const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, depthBuffer: true }), acc = new THREE.WebGLRenderTarget(W, H, { type: THREE.FloatType, depthBuffer: false });
const vs = "varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}", pass = (uniforms, fragmentShader, more = {}) => new THREE.ShaderMaterial({ uniforms, vertexShader: vs, fragmentShader, depthTest: false, depthWrite: false, ...more });
const addM = pass({ t: { value: rt.texture } }, `uniform sampler2D t;varying vec2 v;void main(){gl_FragColor=vec4(min(texture2D(t,v).rgb,vec3(12.))/${SAMPLES.toFixed(1)},1.);}`, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor });
const outM = pass({ t: { value: acc.texture }, fl: { value: 0 } }, `uniform sampler2D t;uniform float fl;varying vec2 v;
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec3 c=aces(texture2D(t,v).rgb*.74);float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,1.14);vec2 q=v-.5;c*=1.-.42*dot(q,q);c=mix(c*12.92,1.055*pow(max(c,0.),vec3(1./2.4))-.055,step(.0031308,c));
c=mix(c,vec3(1.,.985,.95),fl);c+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5)/255.;gl_FragColor=vec4(c,1.);}`);
const quadS = new THREE.Scene(), quadC = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), addM); quad.frustumCulled = false; quadS.add(quad);
const above = [new THREE.Plane(V(0, 1, 0), .02)], halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };

/** Chạy phim. reset(t): đưa mọi vật về trạng thái gốc, gọi trước mỗi khung. scenes: {"01": (t) => {…}} với t là giây trong cảnh, mỗi cảnh phải gọi shoot(). */
export function run({ reset = () => {}, scenes }) {
  const state = (t, dt = 0) => {
    let k = 0; while (k + 1 < CFG.scenes.length && t >= CFG.scenes[k + 1][0] - 1e-6) k++; const [from, id] = CFG.scenes[k], local = Math.max(0, t - from + dt);
    if (!scenes[id]) throw new Error(`canh.js chưa có cảnh ${id}`);
    flash = 0; tags = {}; if (sea) { sea.hole(0, 0, 0, 0); sea.move(local); } reset(local); scenes[id](local); for (const o of pools) { o.count = o.used; o.visible = o.used > 0; o.instanceMatrix.needsUpdate = true; o.used = 0; }
  };
  const sample = (t, k) => {
    const [h2, h3, h5, h7] = [2, 3, 5, 7].map((b) => halton(k + 1, b)); state(t, ((k + .5) / SAMPLES - .5) / 60);
    const r = .035 * Math.sqrt(h5), a = 2 * PI * h7, cr = Math.sqrt(h2) * .97, ca = 2 * PI * h3, lr = lens * Math.sqrt(h3), la = 2 * PI * h2;
    sun.position.copy(sunDir).addScaledVector(sunX, r * Math.cos(a)).addScaledVector(sunY, r * Math.sin(a)).multiplyScalar(60).add(sun.target.position);
    dome.position.set(cr * Math.cos(ca), Math.sqrt(1 - cr * cr), cr * Math.sin(ca)).multiplyScalar(60).add(dome.target.position);
    cam.position.copy(pos); cam.lookAt(look); cam.translateX(lr * Math.cos(la)); cam.translateY(lr * Math.sin(la)); cam.lookAt(look); cam.setViewOffset(W, H, h2 - .5 + offX, h3 - .5 + offY, W, H); cam.updateMatrixWorld();
    renderer.shadowMap.needsUpdate = true;
    if (sea && sea.group.visible) {
      Object.assign(mir, { fov: cam.fov, aspect: cam.aspect, near: cam.near, far: cam.far }); mir.position.set(cam.position.x, -cam.position.y, cam.position.z); mir.up.set(0, 1, 0).applyQuaternion(cam.quaternion); mir.up.y *= -1; mir.lookAt(look.x, -look.y, look.z); mir.setViewOffset(W, H, -offX, offY, W, H); mir.updateMatrixWorld(); sea.uniforms.vp.value.multiplyMatrices(mir.projectionMatrix, mir.matrixWorldInverse);
      for (const o of sea.parts) o.visible = false; renderer.clippingPlanes = above; renderer.setRenderTarget(sea.mirror); renderer.clear(); renderer.render(scene, mir); renderer.clippingPlanes = []; for (const o of sea.parts) o.visible = true;
    }
    renderer.setRenderTarget(rt); renderer.clear(); renderer.render(scene, cam); quad.material = addM; renderer.setRenderTarget(acc); renderer.render(quadS, quadC);
  };
  const draw = (t) => { renderer.setRenderTarget(acc); renderer.setClearColor(0, 1); renderer.clear(); for (let k = 0; k < SAMPLES; k++) sample(t, k); quad.material = outM; outM.uniforms.fl.value = flash; renderer.setRenderTarget(null); renderer.render(quadS, quadC); };
  let last = -1; const show = (t) => { if (t !== last) { draw(t); last = t; window.dispatchEvent(new CustomEvent("canh-tags", { detail: tags })); } };
  const hf = (window.__hf = window.__hf || {}); hf.buildReady = hf.buildReady || {};
  hf.buildReady.scene = (async () => { state(0); await renderer.compileAsync(scene, cam); show(0); const gl = renderer.getContext(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); })();
  window.addEventListener("hf-seek", (e) => show(e.detail.time));
}
