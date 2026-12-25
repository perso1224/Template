// Blendy sahneleri: 'araba' (virajdaki araba) ve 'dif' (diferansiyelin içi). Hepsi Blendy ağ biçiminde {v,f}.
// x = arabanın solu, y = yukarı, z = ileri. Konik dişlilerin tepe noktası orijinde: dişler gerçekten birbirine oturur.
import * as THREE from 'three';
const T = Math.PI * 2, V = (...a) => new THREE.Vector3(...a);
const Q = (ax, a) => new THREE.Quaternion().setFromAxisAngle(ax, a), X = V(1, 0, 0), Y = V(0, 1, 0), Z = V(0, 0, 1);
const join = (...ms) => { const v = [], f = []; ms.forEach(m => { const n = v.length; v.push(...m.v); m.f.forEach(q => f.push(q.map(i => i + n))); }); return {v, f}; };
const map = (m, fn) => ({v: m.v.map(fn), f: m.f});
const box = (x0, x1, y0, y1, z0, z1) => ({v: [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0]],
  f: [[0, 1, 2, 3], [5, 4, 7, 6], [1, 5, 6, 2], [4, 0, 3, 7], [3, 2, 6, 7], [4, 5, 1, 0]]});
// eşit noktalı halkaları birbirine bağlar; closed: son halka ilkine bağlanır
function loft(rings, closed) { const v = rings.flat(), n = rings[0].length, f = [], R = rings.length;
  for (let j = 0; j < (closed ? R : R - 1); j++) for (let i = 0; i < n; i++) { const a = j * n, b = ((j + 1) % R) * n, k = (i + 1) % n; f.push([a + i, a + k, b + k, b + i]); }
  if (!closed) { f.push([...Array(n).keys()].reverse()); f.push([...Array(n).keys()].map(i => (R - 1) * n + i)); } return {v, f}; }
const circ = (x, r, n) => Array.from({length: n}, (_, i) => [x, r * Math.cos(i / n * T), r * Math.sin(i / n * T)]);
const lathe = (prof, n, closed) => loft(prof.map(([x, r]) => circ(x, r, n)), closed);          // eksen x
const rod = (x0, x1, r, n = 20) => lathe([[x0, r], [x1, r]], n);
const tube = (x0, x1, r0, r1, n = 32) => lathe([[x0, r0], [x0, r1], [x1, r1], [x1, r0]], n, true);
const toZ = m => map(m, p => [-p[2], p[1], p[0]]), toY = m => map(m, p => [-p[1], p[0], p[2]]);
// konik dişli: eksen +x, tepe orijinde, θ=0 (+y yönü) bir dişin ortası
function bevel(Zt, d, L, face, back, bore) {
  const m = 2 * Math.sin(d) / Zt, th = [], ph = [];
  for (let i = 0; i < Zt; i++) for (const [u, a] of [[-.36, -1.15], [-.13, .95], [.13, .95], [.36, -1.15]]) { th.push((i + u) / Zt * T); ph.push(d + a * m); }
  const out = r => th.map((t, i) => [r * Math.cos(ph[i]), r * Math.sin(ph[i]) * Math.cos(t), r * Math.sin(ph[i]) * Math.sin(t)]);
  const c = (x, r) => th.map(t => [x, r * Math.cos(t), r * Math.sin(t)]), x1 = L * Math.cos(d), xs = x1 * face, rr = L * Math.sin(d - 1.2 * m);
  return loft([c(xs + .01, bore), out(L * face), out(L), c(x1 + back, rr), c(x1 + back, bore)], true); }
// dişlinin eksenini ve diş (veya boşluk) yönünü dünyaya yerleştirir
function seat(axis, dir, gap, Zt) { const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(axis, dir, axis.clone().cross(dir)));
  return gap ? Q(axis, Math.PI / Zt).multiply(q) : q; }

const mat = (color, rough = .45, metal = 0, emit = 0) => ({color, rough, metal, emit, alpha: 1, power: 30});
function scene() { const objs = []; return {objs, add(name, m, mt, smooth = false) { objs.push({name, light: false, p: [0, 0, 0], q: [0, 0, 0, 1], s: [1, 1, 1], m, smooth, mod: {subdiv: 0, mirror: false, array: 1, gap: 2.5}, mat: mt, keys: []}); },
  light(name, p, color, power) { objs.push({name, light: true, p, q: [0, 0, 0, 1], s: [1, 1, 1], m: null, smooth: false, mod: {subdiv: 0, mirror: false, array: 1, gap: 2.5}, mat: {...mat(color), power}, keys: []}); }}; }
const GOLD = '#ffb81c', PINK = '#ff2f86', CYAN = '#18d0ff', LIME = '#5cf03c', ORANGE = '#ff5a1f', PURP = '#6a3df0', STEEL = '#c9d4f2', TIRE = '#2b2650';

function wheel(r, w, col) { const t = [], n = 18;
  t.push(lathe([[-w * .5, r * .62], [-w * .5, r * .93], [-w * .38, r], [w * .38, r], [w * .5, r * .93], [w * .5, r * .62]], 40, true));
  const knob = Array.from({length: n}, (_, i) => { const a = i / n * T; return map(box(-w * .46, w * .46, r * .97, r * 1.045, -r * .07, r * .07), p => [p[0], p[1] * Math.cos(a) - p[2] * Math.sin(a), p[1] * Math.sin(a) + p[2] * Math.cos(a)]); });
  const sp = Array.from({length: 5}, (_, i) => { const a = i / 5 * T; return map(box(-w * .32, w * .32, r * .1, r * .6, -r * .1, r * .1), p => [p[0], p[1] * Math.cos(a) - p[2] * Math.sin(a), p[1] * Math.sin(a) + p[2] * Math.cos(a)]); });
  return {tire: join(...t, ...knob), rim: join(tube(-w * .42, w * .42, r * .55, r * .66, 40), rod(-w * .4, w * .4, r * .2), ...sp), mark: join(box(-w * .53, w * .53, r * .68, r * .9, -r * .09, r * .09))}; }

// ---------------------------------------------------------------- diferansiyel
const Zs = 16, Zp = 10, Zr = 40, Zn = 10, WX = 3.5, WR = 1.5, PITCH = 1.0;
export function dif() { const S = scene(), ds = Math.atan2(.8, .5), Ls = Math.hypot(.8, .5), dr = Math.atan2(1.7, .425), Lr = Math.hypot(1.7, .425);
  S.add('Ayna dişli', bevel(Zr, dr, Lr, .77, .33, 1.21), mat(GOLD, .3, .55));
  S.add('Mahruti dişli', bevel(Zn, Math.PI / 2 - dr, Lr, .77, .25, .12), mat(PINK, .35, .25));
  const lob = join(...[0, 1, 2, 3].map(i => map(box(3.3, 3.6, .1, .5, -.16, .16), p => { const a = i * T / 4; return [p[0], p[1] * Math.cos(a) - p[2] * Math.sin(a), p[1] * Math.sin(a) + p[2] * Math.cos(a)]; })));
  S.add('Şaft', join(rod(1.9, 2.5, .33, 24), rod(2.5, 6.2, .22, 24), lob, tube(4.6, 4.75, .2, .4, 24), box(3.7, 6.2, .18, .27, -.06, .06)), mat(PINK, .4, .2));
  S.add('Kafes', join(tube(-.92, -.76, .26, 1.66, 48), box(-.76, .94, 1.0, 1.15, -.27, .27), box(-.76, .94, -1.15, -1.0, -.27, .27), box(.8, .94, .3, 1.0, -.27, .27), box(.8, .94, -1.0, -.3, -.27, .27),
    tube(.8, 1.35, .26, .42, 32), tube(-1.4, -.92, .26, .42, 32), ...Array.from({length: 10}, (_, i) => { const a = i / 10 * T; return map(rod(-1.02, -.92, .09, 6), p => [p[0], p[1] + 1.4 * Math.cos(a), p[2] + 1.4 * Math.sin(a)]); })), mat(PURP, .4, .15));
  S.add('Pim', toY(rod(-1.24, 1.24, .115, 16)), mat(STEEL, .25, .7));
  for (const n of ['üst', 'alt']) { S.add('Ara dişli ' + n, bevel(Zp, Math.PI / 2 - ds, Ls, .6, .12, .13), mat(ORANGE, .4, .1)); S.add('Ara işaret ' + n, map(box(.9, .945, .16, .42, -.05, .05), p => p), mat('#ffffff', .5, 0, .6)); }
  for (const [n, c, s] of [['iç', CYAN, 1], ['dış', LIME, -1]]) { const w = wheel(WR, .95, c);
    S.add('Aks dişlisi ' + n, bevel(Zs, ds, Ls, .6, .16, .2), mat(c, .4, .1));
    S.add('Aks ' + n, join(rod(s * .33, s * 3.2, .2, 20), box(...(s > 0 ? [1.5, 3.0] : [-3.0, -1.5]), .17, .26, -.06, .06)), mat(STEEL, .3, .5));
    S.add('Lastik ' + n, w.tire, mat(TIRE, .8)); S.add('Jant ' + n, w.rim, mat(c, .4, .1)); S.add('İşaret ' + n, w.mark, mat('#ffffff', .5, 0, .7));
    S.add('Yol ' + n, box(-.75, .75, -.2, 0, -3.5, 3.5), mat('#4a4488', .9));
    S.add('Yol çizgisi ' + n, join(...Array.from({length: 7}, (_, i) => box(-.7, .7, -.02, .035, i - 3.45, i - 3.0))), mat('#ffd640', .8, 0, .15)); }
  S.add('Buz', box(-.78, .78, -.1, .06, -3.52, 3.52), mat('#2cb4f5', .15, 0, .05));
  S.light('Işık sıcak', [3, 4, 5], '#ffd9a0', 45); S.light('Işık mor', [-4, 2, 4], '#c070ff', 40);
  return S.objs; }
// st: {c: kafes açısı, l: iç teker, r: dış teker, ice: 0..1} -> {ad: [p, q, s]}
export function difPose(st) { const P = {}, C = Q(X, st.c), rho = st.l - st.c, k = Zs / Zp, put = (n, q, p = [0, 0, 0], s = [1, 1, 1]) => P[n] = [p, q.toArray(), s];
  const NX = V(-1, 0, 0), NY = V(0, -1, 0);
  put('Ayna dişli', C.clone().multiply(seat(NX, Z, false, Zr))); put('Kafes', C); put('Pim', C);
  const b = Q(Z, st.c * Zr / Zn); put('Mahruti dişli', b.clone().multiply(seat(Z, NX, true, Zn))); put('Şaft', b.clone().multiply(seat(Z, Y, false, 1)));
  const u = C.clone().multiply(Q(Y, -rho * k)).multiply(seat(Y, X, false, Zp)), a = C.clone().multiply(Q(Y, rho * k)).multiply(seat(NY, X, false, Zp));
  put('Ara dişli üst', u); put('Ara işaret üst', u); put('Ara dişli alt', a); put('Ara işaret alt', a);
  for (const [n, an, s] of [['iç', st.l, 1], ['dış', st.r, -1]]) { const q = Q(X, an), go = ((-an * WR) % PITCH + PITCH) % PITCH;
    put('Aks dişlisi ' + n, q.clone().multiply(seat(s > 0 ? X : NX, Y, true, Zs))); put('Aks ' + n, q);
    for (const o of ['Lastik ', 'Jant ', 'İşaret ']) put(o + n, q, [s * WX, 0, 0]);
    put('Yol ' + n, Q(X, 0), [s * WX, -WR * 1.045, 0]); put('Yol çizgisi ' + n, Q(X, 0), [s * WX, -WR * 1.045, go - .5]); }
  put('Buz', Q(X, 0), [-WX, -WR * 1.045 - .3 * (1 - st.ice), 0], [1, 1, Math.max(.001, st.ice)]);
  return P; }

// ---------------------------------------------------------------- virajdaki araba
const R0 = 13.6, HW = 1.7, CWR = .95;
export function araba() { const S = scene(), n = 120;
  const arc = (r0, r1, y, a0, a1, k) => { const v = [], f = []; for (let i = 0; i <= k; i++) { const a = a0 + (a1 - a0) * i / k; v.push([r0 * Math.cos(a), y, r0 * Math.sin(a)], [r1 * Math.cos(a), y, r1 * Math.sin(a)]); if (i) { const q = i * 2; f.push([q - 2, q, q + 1, q - 1]); } } return {v, f}; };
  const many = (N, fn) => join(...Array.from({length: N}, (_, i) => fn(i / N * T, i)));
  const at = (m, a, r) => map(m, p => [(p[0] + r) * Math.cos(a) - p[2] * Math.sin(a), p[1], (p[0] + r) * Math.sin(a) + p[2] * Math.cos(a)]);
  S.add('Çim', arc(.01, 60, -.12, 0, T, n), mat('#27c46b', .95)); S.add('Çim koyu', many(12, a => arc(.01, 60, -.09, a, a + T / 24, 5)), mat('#1fae66', .95));
  S.add('Asfalt', arc(R0 - 3.7, R0 + 3.7, 0, 0, T, n), mat('#4b4690', .9));
  S.add('Şerit', many(24, a => arc(R0 - .11, R0 + .11, .02, a, a + T / 48, 3)), mat('#fff2b0', .7, 0, .2));
  const kb = o => many(48, (a, i) => join(arc(R0 - 4.2, R0 - 3.7, .1, a + o, a + o + T / 96, 2), arc(R0 + 3.7, R0 + 4.2, .1, a + o, a + o + T / 96, 2)));
  S.add('Bordür kırmızı', kb(0), mat('#ff3b4e', .7)); S.add('Bordür beyaz', kb(T / 96), mat('#ffffff', .7));
  const spots = Array.from({length: 26}, (_, i) => [i / 26 * T + .07 * (i % 3), i % 2 ? R0 + 6 + (i * 7 % 5) : R0 - 6 - (i * 5 % 4), 1 + .25 * (i % 3)]);
  const tree = (s, p, k = 8) => map(lathe(p, k), q => [q[1] * s, q[0] * s, q[2] * s]);
  S.add('Gövde', join(...spots.map(([a, r, s]) => at(tree(s, [[-.1, .22], [1, .2]]), a, r))), mat('#8a4b2c', .9));
  S.add('Ağaç', join(...spots.map(([a, r, s]) => at(join(tree(s, [[.8, 1.15], [2.2, .25]]), tree(s, [[1.7, .85], [3.1, .02]])), a, r))), mat('#0fa36b', .9));
  // araba (kendi ekseninde sabit, dünya döner)
  S.add('Kasa', join(box(-1.0, 1.0, .75, 1.35, -1.25, 1.3), box(-.8, .8, .75, 1.2, 1.3, 3.1), box(-1.9, 1.9, .65, .8, 2.95, 3.35), box(-1.0, 1.0, 1.35, 1.75, -1.25, -.95), box(-1.5, 1.5, 2.15, 2.27, -1.75, -1.1), box(-.9, -.75, 1.6, 2.2, -1.5, -1.2), box(.75, .9, 1.6, 2.2, -1.5, -1.2)), mat('#ff3d6e', .35, .1));
  S.add('Şerit kasa', join(box(-.25, .25, 1.2, 1.24, 1.3, 3.12), box(-1.52, 1.52, 2.27, 2.31, -1.75, -1.55)), mat('#ffffff', .5));
  S.add('Koltuk', join(box(-.75, .75, 1.35, 1.45, -.9, .7), box(-.6, .6, 1.4, 2.1, -.85, -.6)), mat('#2b2650', .8));
  S.add('Sürücü', join(box(-.42, .42, 1.45, 2.15, -.5, 0), box(-.5, -.32, 1.7, 1.9, 0, .6), box(.32, .5, 1.7, 1.9, 0, .6)), mat('#2f9bff', .6));
  S.add('Kask', join(box(-.42, .42, 2.15, 2.9, -.6, .2)), mat('#ffd21f', .3)); S.add('Kask şeridi', box(-.13, .13, 2.3, 2.94, -.64, .1), mat('#ff3d6e', .4)); S.add('Vizör', box(-.36, .36, 2.35, 2.65, .18, .24), mat('#1b1740', .1));
  S.add('Direksiyon', box(-.35, .35, 1.75, 2.05, .6, .68), mat('#2b2650', .5));
  S.add('Aks', join(rod(-1.5, 1.5, .13, 12)), mat(STEEL, .3, .5));
  S.add('Şasi', join(box(-.12, .12, .8, 1.0, -1.7, -1.2), box(-1.4, 1.4, .85, 1.0, 1.9, 2.1)), mat('#8d7bff', .5));
  S.add('Diferansiyel', map(lathe([[-.5, .15], [-.42, .4], [-.15, .52], [.15, .52], [.42, .4], [.5, .15]], 20), p => p), mat(GOLD, .25, .5, .25));
  for (const [n, s] of [['iç', 1], ['dış', -1]]) for (const [m, z] of [['ön', 2], ['arka', -2]]) { const w = wheel(CWR, .75, s > 0 ? CYAN : LIME);
    S.add(`Lastik ${m} ${n}`, w.tire, mat(TIRE, .8)); S.add(`Jant ${m} ${n}`, w.rim, mat(s > 0 ? CYAN : LIME, .4, .1)); S.add(`İşaret ${m} ${n}`, w.mark, mat('#ffffff', .5, 0, .7)); }
  for (const [n, s, c] of [['iç', 1, CYAN], ['dış', -1, LIME]]) { const r = R0 - s * HW, a0 = Math.asin(2 / r);
    S.add('İz ' + n, arc(r - .2, r + .2, .05, Math.PI + a0, Math.PI + a0 + 1.1, 24), mat(s > 0 ? '#00a8ff' : '#3fe000', .6, 0, .12)); }
  S.light('Işık', [2, 7, -5], '#ffe0b0', 60);
  return S.objs; }
export function arabaPose(st) { const P = {}, put = (n, q, p = [0, 0, 0], s = [1, 1, 1]) => P[n] = [p, q.toArray(), s];
  for (const n of ['Çim', 'Çim koyu', 'Asfalt', 'Şerit', 'Bordür kırmızı', 'Bordür beyaz', 'Gövde', 'Ağaç']) put(n, Q(Y, -st.w), [R0, 0, 0]);
  for (const n of ['iç', 'dış']) put('İz ' + n, Q(Y, 0), [R0, 0, 0]);
  const hop = [0, st.hop || 0, 0]; for (const n of ['Kasa', 'Şerit kasa', 'Koltuk', 'Sürücü', 'Kask', 'Kask şeridi', 'Vizör', 'Direksiyon']) put(n, Q(Z, -.03), hop);
  put('Şasi', Q(X, 0)); put('Aks', Q(X, st.w * R0 / CWR), [0, CWR, -2]); put('Diferansiyel', Q(X, st.w * R0 / CWR), [0, CWR, -2]);
  for (const [n, s] of [['iç', 1], ['dış', -1]]) { const an = Q(X, st.w * (R0 - s * HW) / CWR), str = Q(Y, 4 / (R0 - s * HW));
    for (const o of ['Lastik', 'Jant', 'İşaret']) { put(`${o} arka ${n}`, an, [s * HW, CWR, -2]); put(`${o} ön ${n}`, str.clone().multiply(an), [s * HW, CWR, 2]); } }
  return P; }
// Blendy'de oynatılacak 120 karelik döngü: önce düz yol, sonra viraj
export function bakeDif(objs) { for (let f = 1; f <= 120; f++) { const x = (f - 1) / 119, y = Math.max(0, (x - .35) / .65), e = y * y * (3 - 2 * y), c = 2 * T * x, P = difPose({c, l: c - T * e, r: c + T * e, ice: 0}); bakeKey(objs, P, f); } }
export function bakeAraba(objs) { for (let f = 1; f <= 120; f++) bakeKey(objs, arabaPose({w: (f - 1) / 119 * T / 6}), f); }
const r4 = a => a.map(x => +x.toFixed(4));
function bakeKey(objs, P, f) { objs.forEach(o => { const q = P[o.name]; if (!q) return; const k = {f, p: r4(q[0]), q: r4(q[1]), s: r4(q[2])}, l = o.keys.at(-1); if (f == 1) [o.p, o.q, o.s] = [k.p, k.q, k.s];
  if (!l || f == 1 || JSON.stringify([l.p, l.q, l.s]) != JSON.stringify([k.p, k.q, k.s])) o.keys.push(k); }); }
