// Ví dụ: vì sao tàu sắt nổi được. Thay mô hình và cảnh bằng nội dung của tập, giữ cách tổ chức: mô hình → reset → góc máy → cảnh.
// Mô hình tự thiết kế, giản lược để giải thích, không theo tỉ lệ thật.
import { V, WIDE, lerp, clamp, ease, smooth, pop, settle, rnd, jit, cue, DUR, group, mood, shadowArea, M, bevel, solid, Boxes, pool, put, arrow, THREE,
  water, waveY, view, between, shoot, tag, run } from "./toy-stage.js";

// ---------- mô hình: bể nước cắt lớp, viên bi sắt, tàu hàng ----------
const BED = -2.6, CUT = 2.3, HALF = 17, R = .55;
shadowArea(V(0, -1, 0), 15); water({ width: 2 * HALF, from: -26, to: CUT, bed: BED, tint: .42 });
{ const b = new Boxes(); let x = -HALF;                                                      // đáy: các cột đất so le, mỗi cột nhiều lớp
  while (x < HALF - .01) { const w = Math.min(HALF - x, .9 + rnd()); let y = BED - rnd() * .16; for (const [c, h] of [["#EBC06B", .5], ["#D9983F", .8], ["#B87A3C", 1.4], ["#8F5A2E", 30]]) { b.add(x + w / 2, y - h / 2, (CUT - 26) / 2, w, h, CUT + 26, c); y -= h; } x += w; }
  for (let k = 0; k < 80; k++) { const a = .08 + rnd() * .16; b.add(lerp(-HALF, HALF, rnd()), BED + a / 3, lerp(-7, CUT - .2, rnd()), a * 1.6, a, a, rnd() < .5 ? "#8E7A66" : "#A58C6E"); }
  for (const [px, py, pz, s] of [[-9, 7.4, -30, 1.3], [7, 9, -34, 1.6], [16, 6.4, -30, 1.1]]) for (let k = 0; k < 6; k++) b.add(px + (rnd() - .5) * 5 * s, py + (rnd() - .4) * s, pz + rnd() * 2, (1.6 + rnd() * 2) * s, (.7 + rnd() * .6) * s, 1.6 * s, "#FFFFFF");
  b.mesh(); }
const ball = solid(group(), new THREE.SphereGeometry(R, 40, 28), M("#5B6672", { roughness: .3, metalness: .45 }));
const ship = group();
{ const s = new THREE.Shape(); s.moveTo(-3.1, .95); s.lineTo(3.7, .95); s.lineTo(3.05, -.62); s.lineTo(-2.75, -.62); s.closePath();
  const hull = new THREE.ExtrudeGeometry(s, { depth: 1.7, bevelEnabled: true, bevelThickness: .12, bevelSize: .12, bevelSegments: 3 }); hull.translate(0, 0, -.85); solid(ship, hull, M("#C94F3D", { roughness: .55 }));
  solid(ship, bevel(6.5, .16, 1.96, .05), M("#F7F5EC", { roughness: .5 }), .28, 1.12);
  solid(ship, bevel(1.15, 1.5, 1.4, .08), M("#F7F5EC", { roughness: .5 }), -2.05, 1.95); solid(ship, bevel(1.2, .34, 1.45, .06), M("#2E5F86", { roughness: .3 }), -2.05, 2.2); solid(ship, bevel(.42, .5, .42, .05), M("#FFC83D"), -2.2, 2.85);
  const C = ["#3BA7F0", "#FFC83D", "#2BB673", "#FF9A5C", "#7C8CE0"]; let k = 0;
  for (const x of [-.72, .36, 1.44, 2.52]) for (const z of [-.45, .45]) for (let y = 0; y < (x > 2 ? 1 : 2); y++) solid(ship, bevel(1, .58, .8, .05), M(C[(k++ * 3) % 5], { roughness: .6 }), x, 1.5 + y * .6, z); }
const drops = pool(new THREE.SphereGeometry(1, 12, 8), M("#F2FEFF", { roughness: .4, emissive: "#BFEFFF", emissiveIntensity: .25 }), 60);
const bubbles = pool(new THREE.SphereGeometry(1, 12, 8), M("#DDF7FF", { roughness: .2, transparent: true, opacity: .7 }), 40);

// ---------- trạng thái gốc, gọi trước mỗi khung ----------
const SHIP = V(2.1, 0, 0), BALL = -3.7;
const float = (t) => { ship.position.set(SHIP.x, .1 + .05 * Math.sin(t * 1.9), 0); ship.rotation.set(0, 0, .018 * Math.sin(t * 1.5)); };
function reset(t) { mood("day"); float(t); ball.position.set(BALL, BED + R, 0); }

// ---------- góc máy: mỗi cảnh một hàm, hai khổ hình hai cách đặt ----------
const view01 = (t) => view(WIDE
  ? { at: V(.7, -.2, 0), yaw: lerp(-20, -14, smooth(t, 0, 5)), el: 7, span: [V(-4.4, 0, 0), V(5.9, 0, 0), .52], pin: [V(.7, 0, 0), .5, .5] }
  : { at: V(.7, -.2, 0), yaw: lerp(-24, -17, smooth(t, 0, 5)), el: 9, span: [V(-4.4, 0, 0), V(6, 0, 0), .86], pin: [V(.7, 0, 0), .49, .5] });
const view02 = (t) => view(WIDE
  ? { at: V(2.3, -.2, 0), yaw: lerp(12, 18, smooth(t, 0, 5)), el: 5, span: [V(-1.1, 0, 0), V(5.9, 0, 0), .42], pin: [V(2.3, 0, 0), .52, .51], blur: .03 }
  : { at: V(2.3, -.2, 0), yaw: lerp(12, 18, smooth(t, 0, 5)), el: 6, span: [V(-1.1, 0, 0), V(5.9, 0, 0), .74], pin: [V(2.3, 0, 0), .5, .465], blur: .03 });

// ---------- cảnh ----------
const scenes = {
  "01"(t) {      // bi sắt rơi xuống chìm nghỉm, tàu vẫn nổi
    const hit = cue("01", "chìm") - .25, fall = .62, q = t - hit;
    const y = q < 0 ? .3 + 5.2 * (1 - clamp((t - hit + fall) / fall) ** 2) : lerp(.3, BED + R, ease(q / 1.1) ** .8) + settle(q, 1.1, .1);
    ball.position.set(BALL, y, 0); ball.visible = t > hit - fall - .1;
    if (q > 0 && q < .9) for (let k = 0; k < 40; k++) { const a = jit(k) * 6.283, v = 2.6 + 3 * jit(k + 9), h = v * q - 4.6 * q * q; if (h > -.05) put(drops, V(BALL + Math.cos(a) * (.3 + q * 1.5 * jit(k + 20)), h, Math.sin(a) * q * 1.4), .11 * (1 - q * .7)); }
    if (q > .05) for (let k = 0; k < 24; k++) { const u = (q * .8 + jit(k)) % 1, r = .07 * (1 - u) * clamp(q * 3) * Math.exp(-q * .5); if (r > .008) put(bubbles, V(BALL + (jit(k + 3) - .5) * .8, lerp(y + .4, -.1, u), .7 + (jit(k + 7) - .5) * .5), r); }
    shoot(view01(t), q > 0 && q < .3 ? [0, 5 * Math.exp(-q * 10) * Math.sin(q * 80)] : [0, 0]);
  },
  "02"(t) {      // phần nước bị chiếm chỗ đẩy ngược con tàu lên. Mũi tên đặt trước mặt cắt để nước không làm nhạt màu
    float(t + DUR("01")); const up = cue("02", "đẩy");
    for (let k = 0; k < 4; k++) { const s = pop(t, up + k * .1, .4) * (1 + .06 * Math.sin(t * 7 + k)); arrow(V(SHIP.x - 1.9 + k * 1.35, -1.1 + .08 * Math.sin(t * 5 - k * .5), CUT + .3), V(0, 1, 0), .5 * s, 1.3); }
    shoot(between(view01(DUR("01")), view02(t), smooth(t, 0, .9))); tag("day", V(SHIP.x - 1.9 + (WIDE ? 3 * 1.35 : 0), -1.5, CUT + .5));
  },
};
run({ reset, scenes });
