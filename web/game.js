// Khủng long chạy bộ – điều khiển bằng khuôn mặt (MediaPipe Face Landmarker chạy trong trình duyệt)
import { W, H, GROUND_Y, STAGES, stageAssets, drawWorld, drawThumb, makeObstacle, obstacleBoxes, drawObstacle,
  spawnAmbient, updateAmbient, drawAmbient, AMBIENT_RATE, rand, pick } from './stages.js';
import { SKINS, drawDino, dinoBoxes } from './dino.js';
import { face, startCamera } from './face.js';

const LEVELS = [
  { id: 'easy', name: 'Dễ', emoji: '🐣', desc: 'Chậm, chướng ngại thưa', start: 300, max: 700, accel: 4, gap: [460, 860], flyAfter: 500, flyChance: 0.15 },
  { id: 'normal', name: 'Thường', emoji: '🦖', desc: 'Nhanh dần đều', start: 360, max: 900, accel: 7, gap: [380, 760], flyAfter: 250, flyChance: 0.25 },
  { id: 'hard', name: 'Khó', emoji: '🔥', desc: 'Nhanh, nhiều thằn lằn bay', start: 430, max: 1050, accel: 10, gap: [320, 680], flyAfter: 120, flyChance: 0.32 },
  { id: 'insane', name: 'Siêu khó', emoji: '💀', desc: 'Chỉ dành cho cao thủ', start: 520, max: 1250, accel: 14, gap: [280, 600], flyAfter: 0, flyChance: 0.38 },
];
const JOURNEY_EVERY = 800;           // chế độ Hành trình: đổi màn mỗi 800 điểm
const DINO_X = 120, STEP = 1 / 120;

const $ = (id) => document.getElementById(id);
const canvas = $('game'), ctx = canvas.getContext('2d');

// ---------------------------------------------------------------- cài đặt
const saved = JSON.parse(localStorage.getItem('dino-face-settings') || '{}');
const settings = { skin: saved.skin || 'rex', stage: saved.stage || 'meadow', level: saved.level || 'normal' };
const saveSettings = () => localStorage.setItem('dino-face-settings', JSON.stringify(settings));
const level = () => LEVELS.find((l) => l.id === settings.level) || LEVELS[1];
const skin = () => SKINS.find((s) => s.id === settings.skin) || SKINS[0];
const hiKey = () => 'dino-face-hi-' + settings.level;
const getHi = () => +(localStorage.getItem(hiKey()) || 0);

// ---------------------------------------------------------------- độ nét theo màn hình
let dpr = 1, assetScale = 1;
function resize() {
  dpr = Math.max(1, Math.min(3, (canvas.clientWidth || W) * (devicePixelRatio || 1) / W));
  canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
  assetScale = Math.min(2, Math.max(1, Math.round(dpr * 2) / 2));
}
new ResizeObserver(resize).observe(canvas);
resize();

// ---------------------------------------------------------------- âm thanh
let actx = null;
function tone(freq, dur = 0.1, type = 'sine', vol = 0.06, slide = 1, delay = 0) {
  try {
    actx = actx || new AudioContext();
    const t0 = actx.currentTime + delay;
    const o = actx.createOscillator(), g = actx.createGain();
    o.type = type; o.frequency.setValueAtTime(freq, t0);
    if (slide !== 1) o.frequency.exponentialRampToValueAtTime(freq * slide, t0 + dur);
    g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(vol, t0 + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    o.connect(g).connect(actx.destination); o.start(t0); o.stop(t0 + dur + 0.02);
  } catch (e) { /* bỏ qua */ }
}
const sfx = {
  jump: () => tone(420, 0.16, 'triangle', 0.08, 2.1),
  land: () => tone(110, 0.08, 'sine', 0.05, 0.6),
  die: () => { tone(300, 0.4, 'sawtooth', 0.06, 0.25); tone(90, 0.3, 'square', 0.04, 0.5, 0.05); },
  point: () => { tone(880, 0.08, 'square', 0.035); tone(1320, 0.12, 'square', 0.035, 1, 0.08); },
  stage: () => [523, 659, 784, 1047].forEach((f, i) => tone(f, 0.16, 'triangle', 0.05, 1, i * 0.09)),
  click: () => tone(660, 0.05, 'triangle', 0.04),
};

// ---------------------------------------------------------------- trạng thái
const S = { mode: 'menu', paused: false, useFace: false, since: 0, time: 0 };
let run, dino;
function stageById(id) { return STAGES.find((s) => s.id === id) || STAGES[0]; }
function stageForScore(score) {
  if (settings.stage !== 'journey') return stageById(settings.stage);
  return STAGES[Math.floor(score / JOURNEY_EVERY) % STAGES.length];
}
function newDino() { return { y: 0, vy: 0, duck: false, phase: 0, squash: 1, mouth: 0, dead: false, blink: 0, blinkT: 2, buffer: 0 }; }
function resetRun() {
  const st = stageForScore(0);
  run = { scroll: run ? run.scroll : 0, speed: level().start, dist: 0, obstacles: [], nextGap: 700, particles: [], ambient: run ? run.ambient : [],
    ambAcc: 0, stage: st, prevStage: null, fade: 1, shake: 0, flash: 0, overT: 0, milestone: 0, toasts: [], newBest: false, hi: getHi() };
  dino = newDino();
}
const score = () => Math.floor(run.dist / 12);
function setMode(m) { S.mode = m; S.since = S.time; S.paused = false; $('btn-menu').classList.toggle('hidden', m === 'menu'); }
function toast(text, color = '#fff') { run.toasts.push({ text, color, t: 0 }); }
resetRun();

// ---------------------------------------------------------------- điều khiển
const keys = { jumpPressed: false, jumpHeld: false, duck: false };
addEventListener('keydown', (e) => {
  if (['Space', 'ArrowUp', 'KeyW'].includes(e.code)) { if (!e.repeat) keys.jumpPressed = true; keys.jumpHeld = true; e.preventDefault(); }
  if (['ArrowDown', 'KeyS'].includes(e.code)) { keys.duck = true; e.preventDefault(); }
  if (e.code === 'KeyP' && S.mode === 'play') S.paused = !S.paused;
  if (e.code === 'KeyC' && face.ready && S.useFace && S.mode !== 'menu') startCalibration();
  if ((e.code === 'Escape' || e.code === 'KeyM') && S.mode !== 'menu') openMenu();
});
addEventListener('keyup', (e) => {
  if (['Space', 'ArrowUp', 'KeyW'].includes(e.code)) keys.jumpHeld = false;
  if (['ArrowDown', 'KeyS'].includes(e.code)) keys.duck = false;
});
// Cảm ứng: chạm = nhảy, vuốt xuống = cúi (giữ ngón tay để cúi tiếp).
// Chờ tối đa TAP_WAIT_MS để phân biệt chạm với vuốt, tránh việc vuốt xuống cũng làm khủng long bật lên.
const IS_TOUCH = matchMedia('(pointer: coarse)').matches;
const SWIPE_PX = 14, TAP_WAIT_MS = 70;
const touch = { id: null, y0: 0, timer: 0, swiped: false, duck: false };
function touchJump() {
  clearTimeout(touch.timer); touch.timer = 0;
  if (!touch.swiped) { keys.jumpPressed = true; keys.jumpHeld = true; }
}
canvas.addEventListener('pointerdown', (e) => {
  if (S.mode === 'menu') return;
  touch.id = e.pointerId; touch.y0 = e.clientY; touch.swiped = false;
  try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* không bắt được con trỏ cũng không sao */ }
  if (e.pointerType === 'mouse') { touchJump(); return; }   // chuột: nhảy ngay
  touch.timer = setTimeout(touchJump, TAP_WAIT_MS);
});
canvas.addEventListener('pointermove', (e) => {
  if (e.pointerId !== touch.id || touch.swiped) return;
  if (e.clientY - touch.y0 > SWIPE_PX) {
    touch.swiped = true; touch.duck = true;
    clearTimeout(touch.timer); touch.timer = 0;
  }
});
const endTouch = (e) => {
  if (e.pointerId !== touch.id) return;
  if (touch.timer) touchJump();           // nhấc tay trước khi hết thời gian chờ: là một lần chạm
  touch.id = null; touch.duck = false; keys.jumpHeld = false;
};
canvas.addEventListener('pointerup', endTouch);
canvas.addEventListener('pointercancel', endTouch);
window.__touch = touch;

let prevMouth = false, lastMouthEdge = 0, pendingJump = false, pendingKey = false;
function gatherInput() {
  const mouth = S.useFace && face.present && face.open;
  const now = performance.now();
  // mỗi lần há miệng = 1 lần nhảy; chống rung 300 ms
  if (mouth && !prevMouth && now - lastMouthEdge > 300) { pendingJump = true; lastMouthEdge = now; }
  prevMouth = mouth;
  if (keys.jumpPressed) { pendingJump = true; pendingKey = true; keys.jumpPressed = false; }
  return { holding: mouth || keys.jumpHeld, duck: (S.useFace && face.ducking) || keys.duck || touch.duck, mouth };
}
function botInput() {
  let jump = false, duck = false;
  const lead = run.speed * 0.2;
  for (const o of run.obstacles) {
    const dx = o.x - (DINO_X + 22);
    if (dx < -o.w || dx > lead + 40) continue;
    if (o.kind === 'ptero') { if (o.level === 'mid') duck = true; else if (o.level === 'low' && dx < lead) jump = true; }
    else if (dx < lead && dx > -10) jump = true;
  }
  return { jump, holding: jump, duck, mouth: false };
}

// ---------------------------------------------------------------- hiệu chỉnh mặt
let calib = { pitch: [], jaw: [], t: 0 };
function startCalibration() { calib = { pitch: [], jaw: [], t: 0 }; setMode('calib'); }
const median = (a) => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
function setJawOn(v) { face.jawOn = v; $('th').value = v; $('th-val').textContent = v.toFixed(2); }

// ---------------------------------------------------------------- vật lý (bước cố định 1/120 s)
function dust(n, x = DINO_X, power = 1) {
  const st = run.stage, col = st.ground.top[1];
  for (let i = 0; i < n; i++) run.particles.push({ x: x + rand(-14, 20), y: GROUND_Y - 1, vx: rand(-200, -40) * power, vy: rand(-170, -40) * power, r: rand(1.5, 3.5), life: rand(0.3, 0.6), max: 0.6, col });
}
function doJump() {
  dino.vy = -900; dino.squash = 1.2; dino.buffer = 0;
  dust(8); sfx.jump();
}
function tick(dt, inp) {
  S.time += dt;
  const L = level();
  const demo = S.mode === 'menu';
  const playing = S.mode === 'play' && !S.paused;
  if (S.paused) return;

  let jumpNow = false;
  if (pendingJump) { jumpNow = true; pendingJump = false; }
  const keyNow = pendingKey; pendingKey = false;

  if (S.mode === 'calib') {
    if (face.present && face.pitch !== null && face.jaw < 0.35) { calib.pitch.push(face.pitch); calib.jaw.push(face.jaw); calib.t += dt; }
    if (calib.t >= 1.5 || keyNow) {
      if (calib.pitch.length) {
        face.neutral = median(calib.pitch); face.jawBase = median(calib.jaw);
        setJawOn(Math.min(0.6, Math.max(0.3, face.jawBase + 0.25)));
      }
      setMode('ready'); sfx.stage();
    }
    jumpNow = false;
  } else if (S.mode === 'ready') {
    if (jumpNow) { setMode('play'); }
  } else if (S.mode === 'over') {
    run.overT += dt;
    if (jumpNow && run.overT > 0.7) { resetRun(); setMode('play'); } else jumpNow = false;
  }

  if (demo) { const b = botInput(); jumpNow = b.jump; inp = b; }
  const moving = demo || playing;
  if (moving) {
    run.speed = demo ? 400 : Math.min(L.max, run.speed + L.accel * dt);
    run.scroll += run.speed * dt;
    if (!demo) run.dist += run.speed * dt;
  } else if (S.mode !== 'over') {
    run.scroll += 30 * dt;   // nền vẫn trôi nhẹ khi chờ
  }

  // khủng long
  const onGround = dino.y <= 0 && dino.vy >= 0;
  if (!dino.dead && (S.mode === 'play' || demo)) {
    if (jumpNow) { if (onGround) doJump(); else dino.buffer = 0.12; }
    dino.duck = inp.duck && onGround;
    if (dino.y > 0 || dino.vy < 0) {
      const g = inp.duck ? 6000 : (inp.holding && dino.vy < 0 ? 1900 : 2600);
      dino.vy += g * dt; dino.y -= dino.vy * dt;
      if (dino.y <= 0) {
        dino.y = 0; dino.vy = 0; dino.squash = 0.8; dust(6, DINO_X, 0.6); sfx.land();
        if (dino.buffer > 0) doJump();
      }
    }
    dino.buffer = Math.max(0, dino.buffer - dt);
    if (dino.y <= 0) dino.phase += dt * (7 + run.speed / 45);
  } else if (!dino.dead) {
    dino.duck = false;
  }
  dino.squash += (1 - dino.squash) * Math.min(1, dt * 14);
  dino.blinkT -= dt;
  if (dino.blinkT < 0) { dino.blink = 0.12; dino.blinkT = rand(2, 5); }
  dino.blink = Math.max(0, dino.blink - dt);
  const mouthTarget = dino.dead ? 0.7 : S.useFace && face.present ? Math.min(1, Math.max(0, (face.jaw - 0.05) * 1.4))
    : (dino.y > 0 && dino.vy < 0 ? 0.8 : 0);
  dino.mouth += (mouthTarget - dino.mouth) * Math.min(1, dt * 20);

  // chướng ngại vật
  if (moving) {
    run.nextGap -= run.speed * dt;
    if (run.nextGap <= 0) {
      const sc = score(), st = run.stage;
      const fly = (demo ? Math.random() < 0.2 : sc >= L.flyAfter && Math.random() < L.flyChance);
      const o = makeObstacle(fly ? 'ptero' : pick(st.obstacles), W + 60, st);
      run.obstacles.push(o);
      run.nextGap = rand(L.gap[0], L.gap[1]) + run.speed * 0.35 + o.w;
    }
    for (const o of run.obstacles) o.x -= (run.speed + (o.bonus || 0)) * dt;
    run.obstacles = run.obstacles.filter((o) => o.x + o.w > -80);

    if (!demo) {
      const db = dinoBoxes(DINO_X, GROUND_Y - dino.y, dino.duck);
      const hit = run.obstacles.some((o) => obstacleBoxes(o).some((b) => db.some((d) => d[0] < b[2] && d[2] > b[0] && d[1] < b[3] && d[3] > b[1])));
      if (hit) die();
      const ms = Math.floor(score() / 100);
      if (ms > run.milestone) { run.milestone = ms; sfx.point(); toast(`${ms * 100}!`, '#ffd24d'); }
    }
    // đổi màn (Hành trình)
    const want = stageForScore(score());
    if (want !== run.stage) {
      run.prevStage = run.stage; run.stage = want; run.fade = 0;
      if (!demo) { sfx.stage(); toast(`${want.emoji} ${want.name}`, '#8ff0a4'); }
    }
    if (settings.stage === 'journey' && !demo) {
      const next = stageForScore(score() + 150);
      if (next !== run.stage && !next._warm) { next._warm = true; setTimeout(() => stageAssets(next, assetScale), 0); }
    }
  }
  run.fade = Math.min(1, run.fade + dt / 1.4);

  // hạt
  const ak = run.stage.particles;
  run.ambAcc += (AMBIENT_RATE[ak] || 0) * dt;
  while (run.ambAcc >= 1) { run.ambAcc -= 1; const p = spawnAmbient(ak); if (p) run.ambient.push(p); }
  for (const p of run.ambient) updateAmbient(p, dt, S.time);
  run.ambient = run.ambient.filter((p) => p.life > 0 && p.x > -40 && p.y < H + 20 && p.y > -40);
  if (run.ambient.length > 260) run.ambient.splice(0, run.ambient.length - 260);
  for (const p of run.particles) { p.x += p.vx * dt - (moving ? run.speed * dt * 0.3 : 0); p.y += p.vy * dt; p.vy += 700 * dt; p.life -= dt; if (p.y > GROUND_Y) { p.y = GROUND_Y; p.vy *= -0.3; } }
  run.particles = run.particles.filter((p) => p.life > 0);
  run.shake = Math.max(0, run.shake - dt * 30);
  run.flash = Math.max(0, run.flash - dt * 2.5);
  for (const t of run.toasts) t.t += dt;
  run.toasts = run.toasts.filter((t) => t.t < 1.6);
}

function die() {
  dino.dead = true; dino.vy = 0; run.shake = 12; run.flash = 1; run.overT = 0;
  sfx.die();
  dust(16, DINO_X + 20, 1.4);
  const sc = score();
  if (sc > run.hi) { run.newBest = true; run.hi = sc; localStorage.setItem(hiKey(), sc); }
  setMode('over');
  refreshLevelCards();
}

// ---------------------------------------------------------------- vẽ
const vignette = (() => {
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const x = c.getContext('2d');
  const g = x.createRadialGradient(W / 2, H * 0.45, H * 0.35, W / 2, H * 0.5, W * 0.62);
  g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,0.32)');
  x.fillStyle = g; x.fillRect(0, 0, W, H);
  return c;
})();
const FONT = '"Baloo 2", system-ui, sans-serif';
const ease = (t) => 1 - Math.pow(1 - Math.min(1, Math.max(0, t)), 3);

function render() {
  const c = ctx;
  c.setTransform(dpr, 0, 0, dpr, 0, 0);
  c.save();
  if (run.shake > 0) c.translate(rand(-run.shake, run.shake), rand(-run.shake, run.shake) * 0.6);
  const st = run.stage;
  if (run.prevStage && run.fade < 1) {
    drawWorld(c, run.prevStage, stageAssets(run.prevStage, assetScale), run.scroll, S.time, 1);
    drawWorld(c, st, stageAssets(st, assetScale), run.scroll, S.time, ease(run.fade));
  } else drawWorld(c, st, stageAssets(st, assetScale), run.scroll, S.time, 1);

  for (const p of run.ambient) if (p.kind === 'fireflies' || p.kind === 'leaves') drawAmbient(c, p, S.time);
  for (const o of run.obstacles) drawObstacle(c, o, st, S.time);

  // bóng khủng long
  const k = Math.max(0.35, 1 - dino.y / 220);
  c.fillStyle = `rgba(0,0,0,${0.25 * k})`;
  c.beginPath(); c.ellipse(DINO_X + (dino.duck ? 8 : 0), GROUND_Y + 2, 30 * k, 4 * k, 0, 0, Math.PI * 2); c.fill();
  drawDino(c, DINO_X, GROUND_Y - dino.y, {
    skin: skin(), phase: dino.phase, air: dino.y > 0, duck: dino.duck, mouth: dino.mouth, dead: dino.dead,
    squash: dino.squash, t: S.time, blink: dino.blink > 0,
  });
  for (const p of run.particles) {
    c.globalAlpha = Math.min(1, p.life / 0.3) * 0.8;
    c.fillStyle = p.col; c.beginPath(); c.arc(p.x, p.y, p.r, 0, Math.PI * 2); c.fill();
  }
  c.globalAlpha = 1;
  for (const p of run.ambient) if (p.kind !== 'fireflies' && p.kind !== 'leaves') drawAmbient(c, p, S.time);
  c.drawImage(vignette, 0, 0, W, H);
  c.restore();
  if (run.flash > 0) { c.fillStyle = `rgba(255,255,255,${run.flash * 0.55})`; c.fillRect(0, 0, W, H); }
  if (S.mode !== 'menu') hud(c);
}

function textShadow(c, text, x, y, color = '#fff') {
  c.fillStyle = 'rgba(0,0,0,0.35)'; c.fillText(text, x + 1.5, y + 2);
  c.fillStyle = color; c.fillText(text, x, y);
}
function chip(c, x, y, text, bg = 'rgba(10,16,30,0.55)') {
  c.font = `600 15px ${FONT}`;
  const w = c.measureText(text).width + 22;
  c.fillStyle = bg; c.beginPath(); c.roundRect(x, y, w, 26, 13); c.fill();
  c.fillStyle = '#fff'; c.textAlign = 'left'; c.fillText(text, x + 11, y + 18.5);
  return x + w + 8;
}
function hud(c) {
  const L = level(), st = run.stage;
  let x = chip(c, 14, 12, `${L.emoji} ${L.name}`);
  x = chip(c, x, 12, `${st.emoji} ${st.name}`);
  if (S.useFace) {
    const s = !face.present ? ['⚠️ Không thấy mặt', 'rgba(200,40,40,0.75)'] : face.open ? ['😮 Nhảy!', 'rgba(40,160,80,0.8)']
      : face.ducking ? ['⬇️ Cúi', 'rgba(40,110,200,0.8)'] : ['🙂 Sẵn sàng', 'rgba(10,16,30,0.55)'];
    chip(c, x, 12, s[0], s[1]);
  }
  c.textAlign = 'right';
  c.font = `800 34px ${FONT}`;
  textShadow(c, String(score()).padStart(5, '0'), W - 18, 42);
  c.font = `700 16px ${FONT}`;
  textShadow(c, `KỶ LỤC ${String(run.hi).padStart(5, '0')}`, W - 18, 64, 'rgba(255,255,255,0.85)');
  c.textAlign = 'center';
  for (const t of run.toasts) {
    const a = t.t < 0.2 ? t.t / 0.2 : Math.max(0, 1 - (t.t - 1.1) / 0.5);
    c.globalAlpha = a; c.font = `800 ${30 + 8 * ease(t.t * 4)}px ${FONT}`;
    textShadow(c, t.text, W / 2, 92 - t.t * 14, t.color);
  }
  c.globalAlpha = 1;

  const since = S.time - S.since;
  if (S.mode === 'calib') panel(c, since, '🎯 Hiệu chỉnh', ['Nhìn thẳng vào camera và ngậm miệng…'], calib.t / 1.5, 'Space để bỏ qua');
  else if (S.mode === 'ready') panel(c, since, 'Sẵn sàng!', [S.useFace ? 'Há miệng để nhảy · Cúi đầu để cúi'
    : IS_TOUCH ? 'Chạm để nhảy · Vuốt xuống để cúi' : 'Space / ↑ để nhảy · ↓ để cúi'],
    null, S.useFace ? '😮 Há miệng (hoặc chạm) để bắt đầu' : IS_TOUCH ? 'Chạm màn hình để bắt đầu' : 'Bấm Space để bắt đầu', true);
  else if (S.mode === 'over') panel(c, since, run.newBest ? '🏆 Kỷ lục mới!' : '💥 Ối, va rồi!', [`Điểm: ${score()}     Kỷ lục: ${run.hi}`],
    null, IS_TOUCH ? (S.useFace ? 'Há miệng hoặc chạm để chơi lại' : 'Chạm để chơi lại') : (S.useFace ? 'Há miệng / Space: chơi lại' : 'Space: chơi lại') + ' · Esc: menu', run.overT > 0.7);
  else if (S.paused) panel(c, since, '⏸ Tạm dừng', ['Bấm P để chơi tiếp'], null, 'Esc: về menu');
}
function panel(c, since, title, lines, progress, hint, pulse) {
  const k = ease(since * 3.5), pw = 480, ph = 92 + lines.length * 30 + (progress !== null ? 26 : 0);
  const x0 = (W - pw) / 2, y0 = 92;
  c.save();
  c.globalAlpha = k;
  c.translate(W / 2, y0 + ph / 2); c.scale(0.92 + 0.08 * k, 0.92 + 0.08 * k); c.translate(-W / 2, -(y0 + ph / 2));
  c.shadowColor = 'rgba(0,0,0,0.4)'; c.shadowBlur = 30; c.shadowOffsetY = 10;
  const g = c.createLinearGradient(0, y0, 0, y0 + ph); g.addColorStop(0, 'rgba(28,38,60,0.92)'); g.addColorStop(1, 'rgba(16,22,38,0.92)');
  c.fillStyle = g; c.beginPath(); c.roundRect(x0, y0, pw, ph, 22); c.fill();
  c.shadowColor = 'transparent';
  c.strokeStyle = 'rgba(255,255,255,0.12)'; c.lineWidth = 1; c.stroke();
  c.textAlign = 'center';
  c.font = `800 32px ${FONT}`; c.fillStyle = '#8ff0a4'; c.fillText(title, W / 2, y0 + 44);
  c.font = `600 19px ${FONT}`; c.fillStyle = '#e9eef7';
  lines.forEach((s, i) => c.fillText(s, W / 2, y0 + 76 + i * 30));
  let y = y0 + 76 + lines.length * 30 - 6;
  if (progress !== null) {
    c.fillStyle = 'rgba(255,255,255,0.12)'; c.beginPath(); c.roundRect(x0 + 60, y, pw - 120, 10, 5); c.fill();
    c.fillStyle = '#4cd471'; c.beginPath(); c.roundRect(x0 + 60, y, (pw - 120) * Math.min(1, progress), 10, 5); c.fill();
    y += 26;
  }
  c.font = `600 16px ${FONT}`;
  c.fillStyle = pulse ? `rgba(255,210,90,${0.55 + 0.45 * Math.sin(S.time * 5) ** 2})` : 'rgba(200,210,230,0.8)';
  c.fillText(hint, W / 2, y + 10);
  c.restore();
}

// ---------------------------------------------------------------- thanh bên
function updateSidebar() {
  const jb = $('jaw-bar');
  jb.style.width = `${(face.present ? Math.min(1, face.jaw) : 0) * 100}%`;
  jb.classList.toggle('on', face.open);
  $('jaw-val').textContent = face.present ? face.jaw.toFixed(2) : '–';
  $('jaw-th').style.left = `${face.jawOn * 100}%`;
  const range = 0.15;
  const d = face.pitch !== null && face.neutral !== null ? face.pitch - face.neutral : null;
  const pb = $('pitch-bar');
  pb.style.width = d === null ? '0%' : `${Math.max(0, Math.min(1, d / range)) * 100}%`;
  pb.classList.toggle('on', face.ducking);
  $('pitch-val').textContent = d === null ? '–' : (d >= 0 ? '+' : '') + d.toFixed(3);
  $('pitch-th').style.left = `${(face.duckDelta / range) * 100}%`;
  $('noface').classList.toggle('hidden', !face.ready || face.present);
  $('camoff').classList.toggle('hidden', face.ready);
  const now = performance.now();
  if (face.ready && (!updateSidebar.t || now - updateSidebar.t > 1000)) {
    face.rate = (face.results - (updateSidebar.n || 0)) * 1000 / (now - (updateSidebar.t || now - 1000));
    updateSidebar.t = now; updateSidebar.n = face.results;
    $('ai-info').textContent = `MediaPipe ${face.version} · ${face.delegate} · ${face.rate.toFixed(0)} khung/s · trễ ${face.latencyMs.toFixed(0)} ms`;
  }
}
$('th').addEventListener('input', (e) => { face.jawOn = +e.target.value; $('th-val').textContent = face.jawOn.toFixed(2); });
$('dk').addEventListener('input', (e) => { face.duckDelta = +e.target.value; $('dk-val').textContent = face.duckDelta.toFixed(3); });
$('btn-calib').addEventListener('click', (e) => { e.currentTarget.blur(); if (face.ready && S.useFace && S.mode !== 'menu') startCalibration(); });

// ---------------------------------------------------------------- menu
const menu = $('menu');
const skinCanvases = [];
function card(parent, html, selected, onClick) {
  const b = document.createElement('button');
  b.className = 'card' + (selected ? ' sel' : '');
  b.innerHTML = html;
  b.addEventListener('click', () => { [...parent.children].forEach((x) => x.classList.remove('sel')); b.classList.add('sel'); sfx.click(); onClick(); });
  parent.appendChild(b);
  return b;
}
function buildMenu() {
  const sk = $('skins');
  SKINS.forEach((s) => {
    const b = card(sk, `<canvas></canvas><span>${s.name}</span>`, s.id === settings.skin, () => { settings.skin = s.id; saveSettings(); });
    skinCanvases.push({ cv: b.querySelector('canvas'), skin: s, btn: b });
  });
  const sg = $('stages');
  const opts = [...STAGES.map((s) => ({ id: s.id, label: `${s.emoji} ${s.name}`, list: [s] })),
    { id: 'journey', label: '🌍 Hành trình', sub: `đổi màn mỗi ${JOURNEY_EVERY} điểm`, list: STAGES }];
  opts.forEach((o) => {
    const b = card(sg, `<canvas></canvas><span>${o.label}</span>${o.sub ? `<span class="sub">${o.sub}</span>` : ''}`, o.id === settings.stage, () => {
      settings.stage = o.id; saveSettings(); run.prevStage = run.stage; run.stage = stageForScore(0); run.fade = 0; run.ambient = [];
    });
    requestAnimationFrame(() => drawThumb(b.querySelector('canvas'), o.list));
  });
  refreshLevelCards();
}
function refreshLevelCards() {
  const lv = $('levels'); lv.innerHTML = '';
  LEVELS.forEach((l) => {
    const hi = +(localStorage.getItem('dino-face-hi-' + l.id) || 0);
    card(lv, `<span class="emo">${l.emoji}</span><span><div>${l.name}</div><div class="sub">${l.desc}${hi ? ` · kỷ lục ${hi}` : ''}</div></span>`,
      l.id === settings.level, () => { settings.level = l.id; saveSettings(); });
  });
}
function drawSkinPreviews() {
  for (const { cv, skin: s, btn } of skinCanvases) {
    const w = cv.clientWidth, h = cv.clientHeight;
    if (!w) continue;
    const r = Math.min(2, devicePixelRatio || 1);
    if (cv.width !== Math.round(w * r)) { cv.width = Math.round(w * r); cv.height = Math.round(h * r); }
    const c = cv.getContext('2d');
    c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, cv.width, cv.height);
    const sc = (h * r) / 92;
    c.setTransform(sc, 0, 0, sc, 0, 0);
    const vw = cv.width / sc, gy = 80;
    c.fillStyle = 'rgba(0,0,0,0.25)'; c.beginPath(); c.ellipse(vw / 2 + 4, gy + 1, 26, 3.5, 0, 0, Math.PI * 2); c.fill();
    const sel = btn.classList.contains('sel');
    const hop = sel ? Math.max(0, Math.sin(S.time * 3)) * 14 : 0;
    drawDino(c, vw / 2 + 4, gy - hop, { skin: s, phase: S.time * (sel ? 11 : 5), air: hop > 1, mouth: sel ? Math.max(0, Math.sin(S.time * 3)) * 0.8 : 0, t: S.time });
  }
}
function openMenu() {
  setMode('menu'); resetRun();
  menu.classList.remove('hidden', 'closing');
  refreshLevelCards();
}
function closeMenu() {
  menu.classList.add('closing');
  setTimeout(() => menu.classList.add('hidden'), 240);
}
function startGame(useFace) {
  S.useFace = useFace;
  closeMenu();
  resetRun();
  if (useFace && face.neutral === null) startCalibration(); else setMode('ready');
}
const status = (s) => { $('status').textContent = s; };
$('btn-cam').addEventListener('click', async () => {
  sfx.click();
  $('btn-cam').disabled = $('btn-kb').disabled = true;
  try {
    await startCamera($('video'), $('overlay'), status);
    startGame(true);
  } catch (err) {
    console.error(err);
    status('Lỗi: ' + (err.message || err) + '. Hãy cho phép camera, hoặc chơi bằng bàn phím.');
  }
  $('btn-cam').disabled = $('btn-kb').disabled = false;
});
$('btn-kb').addEventListener('click', () => { sfx.click(); startGame(false); });
$('btn-menu').addEventListener('click', (e) => { e.currentTarget.blur(); openMenu(); });
window.__game = { S, get run() { return run; }, get dino() { return dino; }, settings, score };

// ---------------------------------------------------------------- vòng lặp
let last = performance.now(), acc = 0;
function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  const inp = gatherInput();
  acc += dt;
  while (acc >= STEP) { tick(STEP, inp); acc -= STEP; }
  render();
  updateSidebar();
  if (S.mode === 'menu') drawSkinPreviews();
  requestAnimationFrame(frame);
}
document.fonts.ready.then(() => { buildMenu(); requestAnimationFrame(frame); });
