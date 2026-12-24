import * as THREE from './vendor/three.module.js';
import load from './vendor/mujoco.js';
import { Sim, ARENAS } from './sim.js';

const $ = id => document.getElementById(id);
const DOCS = {};
for (const m of await (await fetch('./robots/meta.json')).json()) DOCS[m.id] = m;
function mergeWeapons(d) {  // sim has one weapon joint: fuse coaxial weapon groups into one rigid weapon
  const ws = d.groups.filter(x => x.kind === 'weapon'); if (ws.length < 2) return d;
  if (ws.some(w => w.pivot.some((v, i) => Math.abs(v - ws[0].pivot[i]) > 1e-3))) return d;  // separate spinners (e.g. RBMK) keep their own joints
  const m = ws.reduce((a, w) => a + w.mass, 0), com = [0, 1, 2].map(i => ws.reduce((a, w) => a + w.mass * w.com[i], 0) / m), I = [0, 0, 0, 0, 0, 0];
  for (const w of ws) { const r = [0, 1, 2].map(i => w.com[i] - com[i]), r2 = r[0] ** 2 + r[1] ** 2 + r[2] ** 2;
    [[0, 0], [1, 1], [2, 2], [0, 1], [0, 2], [1, 2]].forEach(([a, b], k) => { I[k] += w.inertia[k] + w.mass * ((a === b ? r2 : 0) - r[a] * r[b]); }); }
  const w0 = ws[0]; d.groups = d.groups.filter(x => x.kind !== 'weapon' || x === w0);
  Object.assign(w0, { mass: m, com, inertia: I, parts: ws.flatMap(w => w.parts) }); return d;
}
async function need(id) { if (!DOCS[id].groups) DOCS[id] = mergeWeapons(await (await fetch(`./robots/${id}.json`)).json()); }
for (const [k, v] of Object.entries(ARENAS)) $('arena').add(new Option(v.name, k));
for (const s of ['r0', 'r1']) for (const [k, v] of Object.entries(DOCS)) $(s).add(new Option(`${v.name} (${v.robot_type.replace('_', ' ')}, ${v.mass_g} g)`, k));
$('r0').value = 'revron'; $('r1').value = 'wedge_2wd';
const modeUI = () => { const m = $('mode').value; $('joinrow').style.display = m === 'local' ? 'none' : 'flex'; $('code').style.display = m === 'join' ? '' : 'none';
  $('c1').disabled = m !== 'local'; if (m !== 'local') $('c1').value = 'human'; $('c0').disabled = m === 'join'; };
$('mode').onchange = modeUI; modeUI();

const mj = await load({ locateFile: f => new URL('./vendor/' + f, import.meta.url).href });

// ---- renderer
const renderer = new THREE.WebGLRenderer({ canvas: $('c'), antialias: true });
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x0b0e14);
const cam = new THREE.PerspectiveCamera(45, 1, 0.01, 10); cam.up.set(0, 0, 1);
scene.add(new THREE.HemisphereLight(0xffffff, 0x334455, 1.1));
const sun = new THREE.DirectionalLight(0xffffff, 1.6); sun.position.set(0.5, -0.8, 1.5); scene.add(sun);
function resize() { renderer.setSize(innerWidth, innerHeight, false); renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); }
addEventListener('resize', resize); resize();

let sim = null, meshes = [], root = null;
function buildScene() {
  if (root) { scene.remove(root); root.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); }); }
  root = new THREE.Group(); scene.add(root); meshes = [];
  const m = sim.model;
  for (let g = 0; g < m.ngeom; g++) {
    const t = m.geom_type[g], s = m.geom_size.slice(g * 3, g * 3 + 3), c = m.geom_rgba.slice(g * 4, g * 4 + 4);
    let geo;
    if (t === 6) geo = new THREE.BoxGeometry(s[0] * 2, s[1] * 2, s[2] * 2);
    else if (t === 5) { geo = new THREE.CylinderGeometry(s[0], s[0], s[1] * 2, 28); geo.rotateX(Math.PI / 2); }
    else if (t === 2) geo = new THREE.SphereGeometry(s[0], 12, 8);
    else if (t === 7) {  // convex-hull mesh of a real CAD part
      const id = m.geom_dataid[g], va = m.mesh_vertadr[id], vn = m.mesh_vertnum[id], fa = m.mesh_faceadr[id], fn = m.mesh_facenum[id];
      geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(m.mesh_vert.slice(va * 3, (va + vn) * 3)), 3));
      geo.setIndex(Array.from(m.mesh_face.slice(fa * 3, (fa + fn) * 3)) .map(v => v)); geo.computeVertexNormals();
    } else continue;
    const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color(c[0], c[1], c[2]), roughness: 0.5, metalness: c[0] > 0.7 && c[1] > 0.7 ? 0.8 : 0.1, transparent: c[3] < 1, opacity: c[3] });
    const mesh = new THREE.Mesh(geo, mat); mesh.matrixAutoUpdate = false; root.add(mesh);
    mesh.name = sim.gname[g]; meshes.push({ mesh, g, body: m.geom_bodyid[g], p: m.geom_pos.slice(g * 3, g * 3 + 3), q: m.geom_quat.slice(g * 4, g * 4 + 4) });
  }
}
const _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _v = new THREE.Vector3(), _one = new THREE.Vector3(1, 1, 1);
function syncScene() {
  const d = sim.data;
  for (const { mesh, g, body, p, q } of meshes) {
    mesh.visible = !mesh.name.startsWith('cover') || !(pitsOpen || sim.pitsOpen); if (!sim.visible(g)) mesh.visible = false;
    const bx = d.xpos.slice(body * 3, body * 3 + 3), bq = d.xquat.slice(body * 4, body * 4 + 4);
    _q.set(bq[1], bq[2], bq[3], bq[0]); _v.set(p[0], p[1], p[2]).applyQuaternion(_q).add(new THREE.Vector3(bx[0], bx[1], bx[2]));
    _q2.set(q[1], q[2], q[3], q[0]); _q.multiply(_q2);
    mesh.matrix.compose(_v, _q, _one);
  }
}
function camera(dt) {
  const a = sim.pos(0), b = sim.pos(1), cx = (a[0] + b[0]) / 2, cy = (a[1] + b[1]) / 2;
  const span = Math.max(0.5, Math.hypot(a[0] - b[0], a[1] - b[1]) + 0.35, sim.A.half * 1.2) * (cam.aspect < 1 ? 1.7 : 1);
  cam.position.lerp(_v.set(cx * 0.5, cy * 0.5 - span * 0.3, span * 1.3), 0.08); cam.lookAt(cx * 0.6, cy * 0.6, 0);
}

// ---- input
const keys = new Set();
addEventListener('keydown', e => { if (e.repeat) return; keys.add(e.code); if (!['Enter'].includes(e.code) || sim) e.preventDefault?.(); if (e.code === 'KeyR' && sim) rematch(); if (e.code === 'Escape') toMenu(); });
addEventListener('keyup', e => keys.delete(e.code));
const KB = [{ f: 'KeyW', b: 'KeyS', l: 'KeyA', r: 'KeyD', w: 'Space', dn: 'KeyQ', up: 'KeyE' }, { f: 'ArrowUp', b: 'ArrowDown', l: 'ArrowLeft', r: 'ArrowRight', w: 'Enter', dn: 'BracketLeft', up: 'BracketRight' }];
const wthr = [1, 1];  // weapon throttle per player, 0..1 of the robot's declared rpm
const toggled = [false, false], wasDown = [false, false];
function readInput(i, pad, sl = i) {  // i = key map / touch slot, sl = robot slot whose weapon state this drives  // i = player slot 0/1; keyboard default, gamepad optional (pad index = i)
  const k = KB[i], K = c => keys.has(c) ? 1 : 0;
  let thr = K(k.f) - K(k.b), st = K(k.r) - K(k.l), wd = !!K(k.w);
  if (touchSlot === i && (touch.thr || touch.st)) { thr = touch.thr; st = touch.st; }
  const gp = navigator.getGamepads?.()[pad ?? i];  // optional controller; keyboard is the default
  if (gp) {
    const ax = (n, dz = 0.25) => Math.abs(gp.axes[n] || 0) > dz ? gp.axes[n] : 0;
    const gt = -ax(1), gs = ax(0);
    if (gt || gs) { thr = gt; st = gs; }
    wd = wd || gp.buttons[0]?.pressed;
    const rt = gp.buttons[7]?.value || 0;  // right trigger = analog weapon throttle
    if (rt > 0.05) { wthr[sl] = rt; toggled[sl] = true; wasDown[sl] = wd; }
    if (gp.buttons[4]?.pressed) wthr[sl] = Math.max(0, wthr[sl] - 0.01); if (gp.buttons[5]?.pressed) wthr[sl] = Math.min(1, wthr[sl] + 0.01);
  }
  wthr[sl] = Math.max(0, Math.min(1, wthr[sl] + 0.01 * (K(k.up) - K(k.dn))));
  if (touchSlot === i && coarse && document.body.classList.contains('playing')) wthr[sl] = +$('wthr').value / 100;
  if (touchSlot === i && touch.w) wd = true;
  if (sim.docs[sl].lifter) toggled[sl] = wd;
  else { if (wd && !wasDown[sl]) toggled[sl] = !toggled[sl]; }
  wasDown[sl] = wd;
  const n = Math.max(1, Math.abs(thr) + Math.abs(st));
  return { l: (thr + st) / n * Math.min(1, n), r: (thr - st) / n * Math.min(1, n), w: toggled[sl] ? (sim.docs[sl].lifter ? 1 : wthr[sl]) : 0 };
}

// ---- touch (phone) controls: left stick drives, right button fires the weapon
const coarse = matchMedia('(pointer: coarse)').matches || 'ontouchstart' in window;
if (coarse) { document.body.classList.add('coarse'); $('c1').value = 'ai'; }
const touch = { thr: 0, st: 0, w: false }; let touchSlot = 0;
{
  const joy = $('joy'), knob = $('knob'); let pid = null;
  const move = e => { const r = joy.getBoundingClientRect(), R = r.width / 2;
    let dx = (e.clientX - (r.left + R)) / R, dy = (e.clientY - (r.top + R)) / R; const m = Math.hypot(dx, dy); if (m > 1) { dx /= m; dy /= m; }
    touch.st = Math.abs(dx) < 0.12 ? 0 : dx; touch.thr = Math.abs(dy) < 0.12 ? 0 : -dy; knob.style.transform = `translate(${dx * R * 0.8}px,${dy * R * 0.8}px)`; };
  joy.addEventListener('pointerdown', e => { pid = e.pointerId; joy.setPointerCapture(pid); move(e); e.preventDefault(); });
  joy.addEventListener('pointermove', e => { if (e.pointerId === pid) move(e); });
  const end = e => { if (e.pointerId !== pid) return; pid = null; touch.thr = touch.st = 0; knob.style.transform = ''; };
  joy.addEventListener('pointerup', end); joy.addEventListener('pointercancel', end);
  const b = $('wbtn');
  b.addEventListener('pointerdown', e => { touch.w = true; b.classList.add('on'); e.preventDefault(); });
  const up = () => { touch.w = false; b.classList.remove('on'); };
  b.addEventListener('pointerup', up); b.addEventListener('pointercancel', up);
  $('pause').onclick = () => toMenu();
}

// ---- game state / modes
let mode = 'local', net = null, role = 'local', cfg = null, running = false, over = false;
function status(s) { $('status').textContent = s; }
function wsUrl() { const s = $('srv').value.trim(); if (s) return s.replace(/^http/, 'ws').replace(/\/?$/, '/ws').replace(/\/ws\/ws$/, '/ws'); return (location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws'; }

$('go').onclick = async () => {
  mode = $('mode').value;
  cfg = { kinds: [$('r0').value, $('r1').value], arena: $('arena').value, ctl: [$('c0').value, $('c1').value] };
  if (mode === 'local') { role = 'local'; start(cfg); return; }
  status('connecting…');
  net = new WebSocket(wsUrl());
  net.onerror = () => status('cannot reach server (run `node server.js` or set the server field)');
  net.onopen = () => net.send(JSON.stringify(mode === 'host' ? { t: 'host', cfg } : { t: 'join', code: $('code').value }));
  net.onmessage = ev => onNet(JSON.parse(ev.data));
  net.onclose = () => { if (running && role !== 'local') { status('connection lost'); toMenu(); } };
};
let lastSnap = null, guestIn = { l: 0, r: 0, w: 0 };
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const clean = v => typeof v === 'string' ? esc(v) : Array.isArray(v) ? v.map(clean) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [esc(k), clean(x)])) : v;  // peer data is untrusted: escape every string before it can reach innerHTML
let joinedOnce = false, guestInT = 0;
function onNet(m) {
  if (!m || typeof m !== 'object') return;
  if (m.t === 'room' && mode === 'host') status(`Room ${String(m.code).slice(0, 8)} — tell your friend this code (and your URL). Waiting…`);
  else if (m.t === 'err') status(String(m.msg).slice(0, 80));
  else if (m.t === 'peer' && mode === 'host' && role !== 'host') { role = 'host'; start(cfg); }
  else if (m.t === 'joined' && mode === 'join' && !joinedOnce && m.cfg && Array.isArray(m.cfg.kinds) && m.cfg.kinds.every(k => DOCS[k])) { joinedOnce = true; role = 'guest'; cfg = { kinds: m.cfg.kinds.slice(0, 2), arena: ARENAS[m.cfg.arena] ? m.cfg.arena : Object.keys(ARENAS)[0], ctl: ['human', 'human'] }; start(cfg); }
  else if (m.t === 'in' && role === 'host' && m.c) { guestIn = { l: Math.max(-1, Math.min(1, +m.c.l || 0)), r: Math.max(-1, Math.min(1, +m.c.r || 0)), w: Math.max(0, Math.min(1, +m.c.w || 0)) }; guestInT = performance.now(); }
  else if (m.t === 'snap' && role === 'guest') lastSnap = clean(m);
  else if (m.t === 'rematch' && role === 'guest') start(cfg);
  else if (m.t === 'left') { status('opponent left'); toMenu(); }
}
async function start(c) {
  const gb = $('go'), gt = gb.textContent; gb.textContent = 'Loading robots…'; await Promise.all(c.kinds.map(need)); gb.textContent = gt; cfg = c; if (sim) { sim.data.delete(); sim.model.delete(); }
  pitsOpen = false; sim = new Sim(mj, c.kinds.map(k => DOCS[k]), c.arena); sim.docs.forEach((d, i) => { toggled[i] = !!d.weapon && !d.lifter; wasDown[i] = false; wthr[i] = 1; }); try { $('wthr').value = 100; } catch {}; over = false; lastSnap = null; guestIn = { l: 0, r: 0, w: 0 };
  buildScene(); cam.position.set(0, -1, 1.2);
  const ctlName = i => role === 'local' ? (c.ctl[i] === 'ai' ? 'AI' : 'Human') : i === 0 ? (role === 'guest' ? 'host' : 'you (host)') : (role === 'guest' ? 'you' : 'remote player');
  for (const i of [0, 1]) { $('n' + i).textContent = `${DOCS[c.kinds[i]].name} (P${i + 1} · ${ctlName(i)})`; $('n' + i).dataset.w = ''; }
  if (role !== 'guest') for (const i of [0, 1]) sim.setAI(i, role === 'local' && c.ctl[i] === 'ai');
  touchSlot = role === 'local' ? (c.ctl[0] === 'human' ? 0 : 1) : 0; document.body.classList.add('playing');
  $('menu').style.display = 'none'; $('end').style.display = 'none'; running = true;
  $('help').textContent = role === 'local' ? [0, 1].map(i => c.ctl[i] === 'ai' ? `P${i + 1}: AI` : i === 0 ? 'P1: WASD, Space weapon, Q/E throttle' : 'P2: arrows, Enter weapon, [ ] throttle').join(' · ') + ' · R rematch · Esc menu' : 'WASD (or pad) drive · Space weapon · online';
}
function toMenu() { document.body.classList.remove('playing'); running = false; if (sim) { sim.data.delete(); sim.model.delete(); } sim = null; joinedOnce = false; if (net) { net.onclose = null; net.close(); net = null; } $('menu').style.display = 'flex'; $('end').style.display = 'none'; }
function rematch() { if (role === 'guest') return; if (net?.readyState === 1) net.send(JSON.stringify({ t: 'rematch' })); start(cfg); }
$('again').onclick = rematch; $('tomenu').onclick = toMenu;

// ---- main loop
let prev = performance.now(), acc = 0, netT = 0, snapT = 0;
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.05, (now - prev) / 1000); prev = now;
  if (running && sim) {
    if (role === 'guest') {
      const inp = readInput(0, 0, 1);  // guest drives robot B with the "P1" keys
      netT += dt; if (netT > 1 / 40) { netT = 0; net.send(JSON.stringify({ t: 'in', c: inp })); }
      if (lastSnap) applySnap(lastSnap);
    } else {
      if (!over) {
        const in0 = readInput(0, 0);
        const in1 = role === 'host' ? (performance.now() - guestInT < 250 ? guestIn : { l: 0, r: 0, w: guestIn.w }) : readInput(1, 1);
        sim.setInput(0, in0); sim.setInput(1, in1);
        acc += dt; const ticks = Math.min(24, Math.floor(acc / 0.0008)); acc = Math.min(acc - ticks * 0.0008, 0.0008 * 24);
        // step in chunks so AI/inputs stay fresh
        for (let k = 0; k < ticks; k += 10) sim.step(Math.min(10, ticks - k));
        const r = sim.result(180);
        if (r) finish(r);
      }
      if (role === 'host' && net?.readyState === 1) { snapT += dt; if (snapT > 1 / 30) { snapT = 0; net.send(JSON.stringify({ t: 'snap', ...sim.snapshot(), over, res: over ? lastRes : null })); } }
    }
    if (role !== 'guest' || lastSnap) { syncScene(); camera(dt); }
    hud();
  }
  renderer.render(scene, cam);
}
let lastRes = null, pitsOpen = false;
function finish(r) {
  over = true; lastRes = r; const names = cfg.kinds.map(k => DOCS[k].name);
  $('endtxt').textContent = r.winner < 0 ? `Draw — ${r.why}` : `${names[r.winner]} wins — ${r.why}`;
  $('end').style.display = 'flex'; $('again').style.display = role === 'guest' ? 'none' : '';
}
function applySnap(s) {
  const d = sim.data, p = s.p;
  for (let i = 0; i < sim.model.nbody; i++) { d.xpos.set(p.slice(i * 7, i * 7 + 3), i * 3); d.xipos.set(p.slice(i * 7, i * 7 + 3), i * 3); d.xquat.set(p.slice(i * 7 + 3, i * 7 + 7), i * 4); }
  sim.t = s.st;
  if (s.br) s.br.forEach((a, r) => a.forEach((b, k) => { const L = sim.R[r].loose[k]; if (b && L.broken == null) L.broken = s.st; }));
  if (s.g && !pitsOpen) { pitsOpen = true; for (const { mesh } of meshes) if (mesh.name.startsWith('cover')) mesh.visible = false; }
  if (s.over && !over) finish(s.res);
  if (!s.over && over) { over = false; $('end').style.display = 'none'; }
}
const bar = (lb, frac, val, col) => `<div class="row"><span class="lb">${lb}</span><span class="bar2"><i style="width:${Math.max(0, Math.min(100, frac * 100)).toFixed(0)}%;background:${col}"></i></span><span class="vv">${val}</span></div>`;
const heat = (t) => t > 110 ? '#ff4d4d' : t > 80 ? '#ffb347' : '#56d364';
let _hw = 0, _ht = 0, speedX = 1;
function hud() {
  const _n = performance.now(); if (_hw && sim.t > _ht && role !== 'guest') speedX = 0.9 * speedX + 0.1 * ((sim.t - _ht) / ((_n - _hw) / 1000)); _hw = _n; _ht = sim.t;
  const tel = role === 'guest' ? lastSnap?.tel : sim.telemetry(), evs = role === 'guest' ? lastSnap?.ev : sim.events.slice(-6);
  const tt = Math.max(0, 180 - sim.t); $('tm').textContent = `${Math.floor(tt / 60)}:${String(Math.floor(tt % 60)).padStart(2, '0')}` + (role !== 'guest' && speedX < 0.9 ? ` · ${Math.round(speedX * 100)}% speed` : '');
  if (!tel) return;
  tel.forEach((T, i) => {
    let h = bar('Battery', T.soc / 100, `${T.v.toFixed(2)} V`, T.soc > 30 ? '#56d364' : '#ffb347') + bar('Draw', T.amps / 40, `${T.amps.toFixed(1)} A`, '#9aa7ff');
    if (T.rpm !== null) h += bar('Weapon', T.rpm / (T.rpmMax || 1), `${(T.rpm / 1000).toFixed(1)}k rpm`, T.wDead ? '#ff4d4d' : '#e6e9ef') + bar('W temp', (T.wT - 25) / 105, `${T.wT} °C`, heat(T.wT));
    h += bar('Drive T', (T.dT - 25) / 105, `${T.dT} °C`, heat(T.dT)) + bar('Armour', T.armour / 100, `${T.armour}%`, T.armour > 60 ? '#56d364' : T.armour > 30 ? '#ffb347' : '#ff4d4d') + bar('Tyres', 1 - T.tyre / 100, `${100 - T.tyre}%`, T.tyre < 40 ? '#56d364' : '#ffb347');
    h += `<div class="row"><span class="lb">Dealt</span><span>${T.hits} hits</span><span class="vv">${T.dealt.toFixed(1)} J</span></div>`;
    const st = T.dead ? `DEAD: ${T.dead}` : T.out ? 'OUT' : T.flip > 0 ? `Upside down ${T.flip.toFixed(1)}/10 s` : (T.dDead ? `${T.dDead}/${T.wheels} drive motors dead` : T.wDead ? 'Weapon motor dead' : T.lifter && !T.lifterOk ? 'Flipper dead' : 'OK');
    h += `<div class="st ${st === 'OK' ? 'ok' : 'bad'}">${st}${T.cut.length ? ' · wires cut: ' + T.cut.join(', ') : ''}</div>`;
    if (T.lost.length) h += `<div class="lost">Lost: ${T.lost.join(', ')}</div>`;
    const d = sim.docs[i]; if ((d.weapon || d.lifter) && role !== 'guest') h = `<div class="row"><span class="lb">Weapon</span><span>${sim.brains[i] ? 'ON (AI)' : toggled[i] ? 'ON' : 'OFF'}</span><span class="vv">${d.lifter || sim.brains[i] ? '' : Math.round(wthr[i] * 100) + '% thr'}</span></div>` + h;
    $('m' + i).innerHTML = h;
  });
  if (evs) $('ev').innerHTML = evs.slice(-5).map(e => `<div>${e.t.toFixed(1)} s · ${e.text}</div>`).join('');
}
requestAnimationFrame(frame);
window.__game = { get sim() { return sim; }, start, keys, toMenu, get heap() { try { return (mj.wasmMemory || mj.asm?.memory || mj.asm?.$a)?.buffer.byteLength; } catch { return null; } }, get role() { return role; }, get snap() { return lastSnap; } };

document.getElementById('ld')?.remove();
