// Màn chơi: bầu trời, các lớp nền trôi (parallax), mặt đất, chướng ngại vật, hạt hiệu ứng.
export const W = 960, H = 400, GROUND_Y = 330, TW = 1920, LH = GROUND_Y + 6;
const TAU = Math.PI * 2;

export function rng(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6D2B79F5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export const rand = (a, b) => a + Math.random() * (b - a);
export const randi = (a, b) => Math.floor(rand(a, b + 1));
export const pick = (arr, r = Math.random) => arr[Math.floor(r() * arr.length)];

function canvasOf(w, h, scale) {
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.ceil(w * scale)); c.height = Math.max(1, Math.ceil(h * scale));
  const x = c.getContext('2d');
  x.scale(scale, scale);
  return [c, x];
}
function vgrad(c, y0, y1, stops) {
  const g = c.createLinearGradient(0, y0, 0, y1);
  stops.forEach((s, i) => g.addColorStop(Array.isArray(s) ? s[0] : i / (stops.length - 1), Array.isArray(s) ? s[1] : s));
  return g;
}

// ------------------------------------------------------------------ danh sách màn
export const STAGES = [
  { id: 'meadow', name: 'Đồng cỏ', emoji: '🌿',
    sky: ['#4ea6e8', '#9fd4f7', '#e6f6ff'], body: 'sun', bodyColor: '#fff6c4', bodyPos: [760, 78], bodyR: 30,
    cloud: '#ffffff', clouds: 7,
    far: { kind: 'mountains', colors: ['#7fa3c8', '#a9c3dd'], snow: true, base: 236, amp: 110, peaky: 0.7 },
    mid: { kind: 'hills', colors: ['#5fa84d', '#86c768'], base: 292, amp: 26, trees: 'round', treeColors: ['#2f7d32', '#4f9f3f'], treeN: 26 },
    ground: { kind: 'grass', top: ['#86cf5f', '#5c9e3c'], soil: ['#a47a4a', '#6f4d2c'] },
    haze: 'rgba(225,240,250,0.55)', obstacles: ['rock', 'stump', 'bush', 'log'], flyer: ['#7d5ba6', '#4e3477'], particles: 'leaves' },
  { id: 'desert', name: 'Sa mạc', emoji: '🌵',
    sky: ['#f39a4f', '#fbc97f', '#fff0cf'], body: 'sun', bodyColor: '#fff2b0', bodyPos: [700, 96], bodyR: 40,
    cloud: '#fff3e0', clouds: 3,
    far: { kind: 'mesas', colors: ['#c96f45', '#e09468'], base: 250, amp: 90 },
    mid: { kind: 'dunes', colors: ['#dca464', '#efc583'], base: 296, amp: 22, trees: 'cactus', treeColors: ['#5f8a3c', '#4b7330'], treeN: 10 },
    ground: { kind: 'sand', top: ['#f3d08f', '#e2b26b'], soil: ['#e0ae68', '#c48c4b'] },
    haze: 'rgba(255,225,180,0.5)', obstacles: ['cactus', 'cactus', 'cactus', 'rock'], flyer: ['#a0522d', '#6b3317'], particles: 'dust' },
  { id: 'jungle', name: 'Rừng rậm', emoji: '🌴',
    sky: ['#5fb7a0', '#a7dcc4', '#e5f7ec'], body: 'sun', bodyColor: '#fffbe0', bodyPos: [620, 70], bodyR: 26,
    cloud: '#f2fff8', clouds: 5,
    far: { kind: 'mountains', colors: ['#4f8f7c', '#77ad99'], base: 240, amp: 120, peaky: 0.35 },
    mid: { kind: 'hills', colors: ['#2e6b3a', '#3f8a48'], base: 290, amp: 30, trees: 'palm', treeColors: ['#1f5c2c', '#3d8b3d'], treeN: 22 },
    ground: { kind: 'moss', top: ['#4f9a3a', '#2f6e26'], soil: ['#5a3d26', '#38261a'] },
    haze: 'rgba(210,240,225,0.5)', obstacles: ['log', 'stump', 'bush', 'rock'], flyer: ['#3b7a8c', '#1e4d5a'], particles: 'fireflies' },
  { id: 'snow', name: 'Núi tuyết', emoji: '❄️',
    sky: ['#7fa8d8', '#bcd3ef', '#f1f6ff'], body: 'sun', bodyColor: '#ffffff', bodyPos: [740, 86], bodyR: 24,
    cloud: '#ffffff', clouds: 6,
    far: { kind: 'mountains', colors: ['#8ea6c4', '#b7c8de'], snow: true, snowLine: 0.25, base: 236, amp: 140, peaky: 0.85 },
    mid: { kind: 'hills', colors: ['#dce8f5', '#f4f8fd'], base: 294, amp: 24, trees: 'pine', treeColors: ['#2f5d4a', '#3e7560'], treeN: 30, snowTrees: true },
    ground: { kind: 'snow', top: ['#ffffff', '#dfeaf6'], soil: ['#c9d9ea', '#9fb5cf'] },
    haze: 'rgba(240,246,255,0.6)', obstacles: ['ice', 'ice', 'rock', 'stump'], snowCap: true, flyer: ['#5b6f8c', '#33435a'], particles: 'snow' },
  { id: 'volcano', name: 'Núi lửa', emoji: '🌋',
    sky: ['#1c0b16', '#5a1a22', '#c2412d'], body: 'moon', bodyColor: '#ffb27a', bodyPos: [760, 70], bodyR: 22, stars: true,
    cloud: '#4a2a2e', clouds: 5,
    far: { kind: 'volcano', colors: ['#2d1a1e', '#4a2a2c'], base: 250, amp: 80, peaky: 0.6 },
    mid: { kind: 'hills', colors: ['#1d1214', '#2e1c1e'], base: 296, amp: 22, trees: 'dead', treeColors: ['#120a0b', '#1b1012'], treeN: 12 },
    ground: { kind: 'lava', top: ['#3a2a2a', '#241a1b'], soil: ['#1d1415', '#0e0a0a'] },
    haze: 'rgba(230,90,40,0.35)', obstacles: ['lavarock', 'lavarock', 'obsidian'], flyer: ['#2a1a1a', '#120808'], particles: 'embers', dark: true },
  { id: 'night', name: 'Đêm sao', emoji: '🌙',
    sky: ['#070d24', '#18285a', '#3c4f8c'], body: 'moon', bodyColor: '#f4f1e1', bodyPos: [740, 80], bodyR: 26, stars: true,
    cloud: '#3a4775', clouds: 4,
    far: { kind: 'mountains', colors: ['#1d2a52', '#2a3a6a'], base: 240, amp: 110, peaky: 0.6 },
    mid: { kind: 'hills', colors: ['#14213f', '#1d2d52'], base: 292, amp: 26, trees: 'pine', treeColors: ['#0c1630', '#132044'], treeN: 24 },
    ground: { kind: 'grass', top: ['#2e4a5a', '#1d3340'], soil: ['#1b2431', '#10161f'] },
    haze: 'rgba(80,100,170,0.35)', obstacles: ['cactus', 'rock', 'bush', 'stump'], flyer: ['#0f1730', '#05080f'], particles: 'fireflies', dark: true },
];

// ------------------------------------------------------------------ các hàm vẽ dựng nền
function wave(r, base, amp, ns, peaky = 0) {
  const comps = ns.map((n) => ({ n, a: 0.4 + r(), p: r() * TAU }));
  const tot = comps.reduce((s, c) => s + c.a, 0);
  return (x) => {
    let v = 0;
    for (const c of comps) {
      const sm = Math.sin(TAU * c.n * x / TW + c.p);
      const pk = 1 - 2 * Math.abs(Math.sin(Math.PI * c.n * x / TW + c.p / 2));
      v += c.a * ((1 - peaky) * sm + peaky * pk);
    }
    return base - amp * v / tot;
  };
}
function silPath(c, f, bottom = LH, step = 3) {
  c.beginPath(); c.moveTo(0, bottom);
  for (let x = 0; x <= TW; x += step) c.lineTo(x, f(x));
  c.lineTo(TW, bottom); c.closePath();
}
function mesaFn(r, base, amp) {
  const step = 4, n = TW / step, hs = new Float32Array(n + 1);
  const segs = []; let x = 0;
  while (x < TW) { const w = 140 + r() * 260; segs.push({ x, w, h: r() < 0.35 ? 0 : 0.35 + r() * 0.65 }); x += w; }
  segs[segs.length - 1].w = TW - segs[segs.length - 1].x;
  for (let i = 0; i <= n; i++) {
    const px = i * step;
    const k = segs.findIndex((s) => px >= s.x && px < s.x + s.w);
    const s = segs[k < 0 ? segs.length - 1 : k], nx = segs[(k + 1) % segs.length] || segs[0];
    const local = px - s.x, edge = 36;
    let h = s.h;
    if (local > s.w - edge) h = s.h + (nx.h - s.h) * (local - (s.w - edge)) / edge;
    hs[i] = base - amp * h;
  }
  return (x) => hs[Math.max(0, Math.min(n, Math.round(x / step)))];
}

function drawTree(c, kind, x, y, s, cols, snowy) {
  c.save(); c.translate(x, y); c.scale(s, s);
  if (kind === 'round') {
    c.fillStyle = '#6b4a2b'; c.fillRect(-2, -16, 4, 18);
    const g = c.createRadialGradient(-4, -30, 2, 0, -24, 16);
    g.addColorStop(0, cols[1]); g.addColorStop(1, cols[0]);
    c.fillStyle = g;
    for (const [dx, dy, rr] of [[0, -28, 12], [-8, -22, 9], [8, -22, 9], [0, -36, 8]]) { c.beginPath(); c.arc(dx, dy, rr, 0, TAU); c.fill(); }
  } else if (kind === 'pine') {
    c.fillStyle = '#4a3423'; c.fillRect(-1.5, -8, 3, 10);
    for (let i = 0; i < 3; i++) {
      const w = 13 - i * 3, top = -18 - i * 9, bot = -6 - i * 9;
      c.fillStyle = i % 2 ? cols[1] : cols[0];
      c.beginPath(); c.moveTo(-w, bot); c.lineTo(0, top - 6); c.lineTo(w, bot); c.closePath(); c.fill();
      if (snowy) { c.fillStyle = '#f7fbff'; c.beginPath(); c.moveTo(-w * 0.45, top + 3); c.lineTo(0, top - 6); c.lineTo(w * 0.45, top + 3); c.quadraticCurveTo(0, top, -w * 0.45, top + 3); c.fill(); }
    }
  } else if (kind === 'palm') {
    c.strokeStyle = '#6a4b2c'; c.lineWidth = 3; c.lineCap = 'round';
    c.beginPath(); c.moveTo(0, 2); c.quadraticCurveTo(4, -20, -2, -42); c.stroke();
    c.strokeStyle = cols[1]; c.lineWidth = 4;
    for (const [dx, dy] of [[-20, -36], [18, -38], [-16, -50], [16, -52], [0, -56], [-24, -44], [24, -46]]) {
      c.beginPath(); c.moveTo(-2, -42); c.quadraticCurveTo((dx - 2) / 2, dy - 8, dx, dy); c.stroke();
    }
    c.fillStyle = cols[0]; c.beginPath(); c.arc(-2, -42, 4, 0, TAU); c.fill();
  } else if (kind === 'cactus') {
    c.strokeStyle = cols[0]; c.lineCap = 'round'; c.lineWidth = 6;
    c.beginPath(); c.moveTo(0, 2); c.lineTo(0, -34); c.stroke();
    c.lineWidth = 4;
    c.beginPath(); c.moveTo(0, -14); c.lineTo(-8, -14); c.lineTo(-8, -24); c.stroke();
    c.beginPath(); c.moveTo(0, -20); c.lineTo(7, -20); c.lineTo(7, -30); c.stroke();
  } else if (kind === 'dead') {
    c.strokeStyle = cols[0]; c.lineCap = 'round'; c.lineWidth = 3;
    c.beginPath(); c.moveTo(0, 2); c.lineTo(1, -30); c.moveTo(0, -14); c.lineTo(-10, -24); c.moveTo(1, -22); c.lineTo(9, -32); c.moveTo(-6, -20); c.lineTo(-8, -30); c.stroke();
  }
  c.restore();
}

function buildFar(st, r, c) {
  const f = st.far;
  const back = f.kind === 'mesas' ? mesaFn(r, f.base - 30, f.amp * 0.8) : wave(r, f.base - f.amp * 0.3, f.amp * 0.85, [2, 3, 7, 13], f.peaky);
  const front = f.kind === 'mesas' ? mesaFn(r, f.base + 10, f.amp) : wave(r, f.base, f.amp * 0.7, [3, 5, 11, 19], f.peaky);
  // dãy sau
  silPath(c, back); c.fillStyle = f.colors[1]; c.fill();
  if (f.snow) snowcap(c, back, f.base - f.amp * 0.3 - f.amp * (0.25 + (f.snowLine || 0)), r);
  if (f.kind === 'volcano') drawVolcano(c, r);
  // dãy trước, có đổ bóng nhẹ
  silPath(c, front);
  c.fillStyle = vgrad(c, f.base - f.amp, LH, [f.colors[0], f.colors[0], st.dark ? '#000' : f.colors[0]]);
  c.fill();
  if (f.snow) snowcap(c, front, f.base - f.amp * (0.35 + (f.snowLine || 0)), r);
  if (f.kind === 'mesas') {
    c.save(); silPath(c, front); c.clip();
    c.strokeStyle = 'rgba(120,50,30,0.25)'; c.lineWidth = 3;
    for (let y = f.base - f.amp; y < LH; y += 11) { c.beginPath(); c.moveTo(0, y); c.lineTo(TW, y); c.stroke(); }
    c.restore();
  }
  // sương mù xa
  c.fillStyle = vgrad(c, f.base - f.amp * 0.6, LH, ['rgba(0,0,0,0)', st.haze]);
  c.fillRect(0, 0, TW, LH);
}
function snowcap(c, f, line, r) {
  c.save(); silPath(c, f); c.clip();
  c.beginPath(); c.moveTo(0, 0);
  const a = r() * TAU, b = r() * TAU;
  for (let x = 0; x <= TW; x += 6) c.lineTo(x, line + 9 * Math.sin(TAU * 40 * x / TW + a) + 5 * Math.sin(TAU * 97 * x / TW + b));
  c.lineTo(TW, 0); c.closePath();
  c.fillStyle = vgrad(c, line - 120, line + 10, ['#ffffff', '#e4edf8']);
  c.fill(); c.restore();
}
function drawVolcano(c, r) {
  const cx = TW * 0.32, base = LH, top = 70, half = 380;
  c.fillStyle = vgrad(c, top, base, ['#3a2224', '#1f1214']);
  c.beginPath(); c.moveTo(cx - half, base); c.quadraticCurveTo(cx - 80, top + 40, cx - 46, top); c.lineTo(cx + 46, top);
  c.quadraticCurveTo(cx + 80, top + 40, cx + half, base); c.closePath(); c.fill();
  const g = c.createRadialGradient(cx, top, 4, cx, top, 140);
  g.addColorStop(0, 'rgba(255,170,60,0.95)'); g.addColorStop(0.3, 'rgba(255,90,30,0.45)'); g.addColorStop(1, 'rgba(255,60,20,0)');
  c.fillStyle = g; c.fillRect(cx - 160, top - 140, 320, 280);
  c.strokeStyle = 'rgba(255,110,30,0.8)'; c.lineWidth = 3; c.lineCap = 'round';
  for (const [dx, len] of [[-20, 120], [14, 170], [34, 90]]) {
    c.beginPath(); c.moveTo(cx + dx, top + 2);
    c.quadraticCurveTo(cx + dx * 2.2, top + len * 0.5, cx + dx * 3.2 + (r() - 0.5) * 30, top + len); c.stroke();
  }
}
function buildMid(st, r, c) {
  const m = st.mid;
  const f = wave(r, m.base, m.amp, [3, 4, 9, 15], m.kind === 'dunes' ? 0.25 : 0);
  // cây phía sau đồi (một nửa) và phía trước
  const trees = [];
  for (let i = 0; i < m.treeN; i++) trees.push({ x: r() * TW, s: 0.7 + r() * 0.7, k: r() });
  const drawTrees = (back) => {
    for (const t of trees) {
      if ((t.k < 0.5) !== back) continue;
      for (const ox of [-TW, 0, TW]) {
        const x = t.x + ox;
        if (x < -60 || x > TW + 60) continue;
        drawTree(c, m.trees, x, f(Math.max(0, Math.min(TW, x))) + (back ? 6 : 4), t.s * (back ? 0.85 : 1), m.treeColors, m.snowTrees);
      }
    }
  };
  drawTrees(true);
  silPath(c, f);
  c.fillStyle = vgrad(c, m.base - m.amp, LH, [m.colors[1], m.colors[0]]);
  c.fill();
  if (m.kind === 'dunes') {
    c.save(); silPath(c, f); c.clip();
    c.strokeStyle = 'rgba(255,240,210,0.35)'; c.lineWidth = 1.5;
    for (let i = 0; i < 40; i++) { const x = r() * TW, y = f(x) + 8 + r() * 20; c.beginPath(); c.moveTo(x - 30, y); c.quadraticCurveTo(x, y - 4, x + 30, y); c.stroke(); }
    c.restore();
  }
  drawTrees(false);
  c.fillStyle = vgrad(c, m.base - m.amp, LH, ['rgba(0,0,0,0)', st.haze.replace(/[\d.]+\)$/, '0.25)')]);
  c.fillRect(0, 0, TW, LH);
}
function buildGround(st, r, c) {
  const g = st.ground, GH = H - GROUND_Y;
  c.fillStyle = vgrad(c, 0, GH, g.soil); c.fillRect(0, 0, TW, GH);
  // các lớp đất
  c.strokeStyle = 'rgba(0,0,0,0.08)'; c.lineWidth = 2;
  for (let y = 18; y < GH; y += 14) {
    c.beginPath(); const p = r() * TAU;
    for (let x = 0; x <= TW; x += 12) c.lineTo(x, y + 2.5 * Math.sin(TAU * 12 * x / TW + p));
    c.stroke();
  }
  // đá cuội
  for (let i = 0; i < 160; i++) {
    const x = r() * TW, y = 14 + r() * (GH - 14), rx = 1 + r() * 3.5;
    c.fillStyle = `rgba(${st.dark ? '255,255,255' : '0,0,0'},${0.06 + r() * 0.12})`;
    c.beginPath(); c.ellipse(x, y, rx, rx * 0.6, 0, 0, TAU); c.fill();
    c.fillStyle = 'rgba(255,255,255,0.12)';
    c.beginPath(); c.ellipse(x - rx * 0.3, y - rx * 0.25, rx * 0.4, rx * 0.25, 0, 0, TAU); c.fill();
  }
  // lớp mặt
  const p1 = r() * TAU;
  c.beginPath(); c.moveTo(0, 0);
  c.lineTo(TW, 0);
  for (let x = TW; x >= 0; x -= 8) c.lineTo(x, 9 + 2.5 * Math.sin(TAU * 60 * x / TW + p1));
  c.closePath();
  c.fillStyle = vgrad(c, 0, 12, g.top); c.fill();
  if (g.kind === 'grass' || g.kind === 'moss') {
    for (let i = 0; i < 900; i++) {
      const x = r() * TW, h = 3 + r() * (g.kind === 'moss' ? 6 : 9);
      c.strokeStyle = r() < 0.5 ? g.top[0] : g.top[1]; c.lineWidth = 1.4;
      c.beginPath(); c.moveTo(x, 3); c.quadraticCurveTo(x + 1, 3 - h * 0.5, x + (r() - 0.5) * 5, 3 - h); c.stroke();
    }
    if (g.kind === 'grass' && !st.dark) for (let i = 0; i < 50; i++) {
      const x = r() * TW; c.fillStyle = pick(['#fff', '#ffe066', '#ff8fb1', '#b39dff'], r);
      c.beginPath(); c.arc(x, -2 - r() * 4, 1.6, 0, TAU); c.fill();
    }
  } else if (g.kind === 'sand') {
    c.strokeStyle = 'rgba(160,100,40,0.25)'; c.lineWidth = 1.2;
    for (let i = 0; i < 160; i++) { const x = r() * TW, y = 14 + r() * (GH - 20); c.beginPath(); c.moveTo(x - 14, y); c.quadraticCurveTo(x, y - 3, x + 14, y); c.stroke(); }
  } else if (g.kind === 'snow') {
    for (let i = 0; i < 260; i++) { c.fillStyle = `rgba(255,255,255,${0.5 + r() * 0.5})`; c.fillRect(r() * TW, r() * GH, 1.5, 1.5); }
    c.fillStyle = 'rgba(130,160,200,0.18)';
    for (let i = 0; i < 40; i++) { const x = r() * TW; c.beginPath(); c.ellipse(x, 16 + r() * 40, 30 + r() * 40, 4, 0, 0, TAU); c.fill(); }
  } else if (g.kind === 'lava') {
    c.save();
    c.shadowColor = '#ff6a00'; c.shadowBlur = 8; c.lineCap = 'round';
    for (let i = 0; i < 46; i++) {
      let x = r() * TW, y = 10 + r() * (GH - 16);
      c.strokeStyle = `rgba(255,${100 + Math.floor(r() * 80)},30,${0.6 + r() * 0.4})`; c.lineWidth = 1 + r() * 2;
      c.beginPath(); c.moveTo(x, y);
      for (let k = 0; k < 4; k++) { x += 8 + r() * 16; y += (r() - 0.5) * 10; c.lineTo(x, y); }
      c.stroke();
    }
    c.restore();
  }
  // đường viền mặt đất
  c.fillStyle = 'rgba(0,0,0,0.12)'; c.fillRect(0, 0, TW, 1.5);
}
function buildCloud(color, scale) {
  const [cv, c] = canvasOf(180, 80, scale);
  for (const [x, y, rr] of [[50, 50, 24], [80, 36, 30], [112, 46, 24], [136, 54, 18], [30, 58, 16], [90, 58, 26]]) {
    const g = c.createRadialGradient(x - rr * 0.3, y - rr * 0.4, rr * 0.2, x, y, rr);
    g.addColorStop(0, color); g.addColorStop(0.85, color); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.beginPath(); c.arc(x, y, rr, 0, TAU); c.fill();
  }
  c.globalCompositeOperation = 'source-atop';
  c.fillStyle = vgrad(c, 20, 80, ['rgba(0,0,0,0)', 'rgba(60,80,120,0.18)']);
  c.fillRect(0, 0, 180, 80);
  return cv;
}

const cache = new Map();
export function stageAssets(st, scale = 1) {
  const key = st.id + '@' + scale;
  if (cache.has(key)) return cache.get(key);
  const r = rng([...st.id].reduce((s, ch) => s * 31 + ch.charCodeAt(0), 7));
  const [far, fc] = canvasOf(TW, LH, scale); buildFar(st, r, fc);
  const [mid, mc] = canvasOf(TW, LH, scale); buildMid(st, r, mc);
  const [ground, gc] = canvasOf(TW, H - GROUND_Y, scale); buildGround(st, r, gc);
  const A = {
    far, mid, ground, cloud: buildCloud(st.cloud, scale),
    clouds: Array.from({ length: st.clouds }, () => ({ x: r() * (W + 300), y: 20 + r() * 140, s: 0.6 + r() * 0.8, a: 0.7 + r() * 0.3 })),
    stars: st.stars ? Array.from({ length: 90 }, () => ({ x: r() * W, y: r() * 230, r: 0.4 + r() * 1.3, p: r() * TAU })) : [],
  };
  cache.set(key, A);
  return A;
}

export function drawWorld(c, st, A, scroll, time, alpha = 1) {
  c.save();
  c.globalAlpha = alpha;
  c.fillStyle = vgrad(c, 0, GROUND_Y, st.sky); c.fillRect(0, 0, W, GROUND_Y + 2);
  for (const s of A.stars) {
    c.globalAlpha = alpha * (0.45 + 0.55 * Math.sin(time * 2 + s.p) ** 2);
    c.fillStyle = '#fff'; c.beginPath(); c.arc(s.x, s.y, s.r, 0, TAU); c.fill();
  }
  c.globalAlpha = alpha;
  const [bx, by] = st.bodyPos, br = st.bodyR;
  const glow = c.createRadialGradient(bx, by, br * 0.6, bx, by, br * 5);
  glow.addColorStop(0, st.body === 'sun' ? 'rgba(255,240,190,0.75)' : 'rgba(255,240,220,0.35)');
  glow.addColorStop(1, 'rgba(255,240,200,0)');
  c.fillStyle = glow; c.fillRect(bx - br * 5, by - br * 5, br * 10, br * 10);
  c.fillStyle = st.bodyColor; c.beginPath(); c.arc(bx, by, br, 0, TAU); c.fill();
  if (st.body === 'moon') {
    c.fillStyle = 'rgba(0,0,0,0.08)';
    for (const [dx, dy, rr] of [[-8, -6, 5], [7, 5, 4], [-2, 10, 3], [9, -9, 2.5]]) { c.beginPath(); c.arc(bx + dx, by + dy, rr * br / 26, 0, TAU); c.fill(); }
  }
  const span = W + 300;
  for (const cl of A.clouds) {
    const x = (((cl.x - scroll * 0.03 * cl.s - time * 8 * cl.s) % span) + span) % span - 200;
    c.globalAlpha = alpha * cl.a;
    c.drawImage(A.cloud, x, cl.y, 180 * cl.s, 80 * cl.s);
  }
  c.globalAlpha = alpha;
  const layer = (img, k, y, h) => {
    const off = ((scroll * k) % TW + TW) % TW;
    c.drawImage(img, -off, y, TW, h);
    if (TW - off < W) c.drawImage(img, TW - off, y, TW, h);
  };
  layer(A.far, 0.12, 0, LH);
  layer(A.mid, 0.38, 0, LH);
  layer(A.ground, 1, GROUND_Y, H - GROUND_Y);
  c.restore();
}

// thumbnail cho menu
export function drawThumb(canvas, stageList) {
  const dpr = Math.min(2, devicePixelRatio || 1);
  const w = canvas.clientWidth || 200, h = canvas.clientHeight || 84;
  canvas.width = w * dpr; canvas.height = h * dpr;
  const c = canvas.getContext('2d');
  const sc = h / H * dpr;
  stageList.forEach((st, i) => {
    const A = stageAssets(st, 0.3);
    c.save();
    const x0 = (w * dpr) * i / stageList.length, x1 = (w * dpr) * (i + 1) / stageList.length;
    c.beginPath(); c.rect(x0, 0, x1 - x0, h * dpr); c.clip();
    c.translate((w * dpr - W * sc) / 2, 0);
    c.scale(sc, sc);
    drawWorld(c, st, A, 300, 0);
    c.restore();
  });
}

// ------------------------------------------------------------------ chướng ngại vật
function rr(c, x, y, w, h, r) { c.beginPath(); c.roundRect(x, y, w, h, r); }

export function makeObstacle(kind, x, st) {
  const o = { kind, x, seed: Math.random() * 1e9, snow: !!st.snowCap };
  if (kind === 'cactus') {
    o.parts = []; let off = 0;
    const n = pick([1, 1, 2, 2, 3]);
    for (let i = 0; i < n; i++) {
      const big = Math.random() < 0.35;
      const w = big ? randi(28, 34) : randi(20, 26), h = big ? randi(62, 78) : randi(40, 54);
      o.parts.push({ off, w, h, la: Math.random() < 0.6, ra: Math.random() < 0.6, lh: rand(0.3, 0.5), rh: rand(0.4, 0.6) });
      off += w + randi(0, 6);
    }
    o.w = off; o.h = Math.max(...o.parts.map((p) => p.h));
  } else if (kind === 'rock' || kind === 'lavarock') {
    o.w = randi(36, 58); o.h = randi(26, 44);
    const r = rng(o.seed), n = 9;
    o.pts = Array.from({ length: n + 1 }, (_, i) => {
      const a = Math.PI + Math.PI * i / n;
      const k = i === 0 || i === n ? 1 : 0.78 + r() * 0.32;
      return [o.w / 2 + Math.cos(a) * o.w / 2 * k, -Math.max(0, -Math.sin(a)) * o.h * k];
    });
  } else if (kind === 'stump') { o.w = randi(30, 38); o.h = randi(34, 50); }
  else if (kind === 'log') { o.w = randi(66, 86); o.h = randi(26, 30); }
  else if (kind === 'bush') { o.w = randi(42, 58); o.h = randi(30, 40); }
  else if (kind === 'ice' || kind === 'obsidian') {
    const n = randi(2, 4); o.spikes = []; let off = 0;
    for (let i = 0; i < n; i++) { const w = randi(14, 22), h = randi(34, 66); o.spikes.push({ off, w, h }); off += w * 0.65; }
    o.w = off + o.spikes[n - 1].w * 0.35; o.h = Math.max(...o.spikes.map((s) => s.h));
  } else if (kind === 'ptero') {
    o.w = 56; o.h = 24; o.flap = Math.random() * TAU;
    o.level = pick(['low', 'mid', 'mid', 'high']);
    o.bottom = GROUND_Y - { low: 14, mid: 50, high: 82 }[o.level];
    o.bonus = pick([0, 0, 50, 90]);
  }
  return o;
}

export function obstacleBoxes(o) {
  const b = GROUND_Y;
  if (o.kind === 'cactus') return o.parts.map((p) => [o.x + p.off + 4, b - p.h + 4, o.x + p.off + p.w - 4, b]);
  if (o.kind === 'ptero') return [[o.x + 8, o.bottom - o.h + 4, o.x + o.w - 6, o.bottom - 3]];
  if (o.kind === 'ice' || o.kind === 'obsidian') return o.spikes.map((s) => [o.x + s.off + s.w * 0.25, b - s.h * 0.8, o.x + s.off + s.w * 0.75, b]);
  if (o.kind === 'rock' || o.kind === 'lavarock') return [[o.x + 5, b - o.h + 5, o.x + o.w - 5, b]];
  return [[o.x + 4, b - o.h + 4, o.x + o.w - 4, b]];
}

export function drawObstacle(c, o, st, t) {
  const b = GROUND_Y, x = o.x;
  c.save();
  if (o.kind !== 'ptero') {
    c.fillStyle = 'rgba(0,0,0,0.18)';
    c.beginPath(); c.ellipse(x + o.w / 2 + 3, b + 2, o.w / 2 + 2, 3.5, 0, 0, TAU); c.fill();
  }
  if (o.kind === 'cactus') {
    for (const p of o.parts) {
      const x0 = x + p.off, sw = Math.round(p.w * 0.46), sx = x0 + (p.w - sw) / 2, top = b - p.h, aw = Math.max(7, sw * 0.62);
      const g = c.createLinearGradient(sx, 0, sx + sw, 0);
      g.addColorStop(0, '#2f6b2a'); g.addColorStop(0.45, '#6cbf4f'); g.addColorStop(1, '#2a5d25');
      c.fillStyle = g; c.strokeStyle = '#25521f'; c.lineWidth = 1;
      const arm = (side, hr) => {
        const ay = top + p.h * hr, ax = side < 0 ? x0 : x0 + p.w - aw, up = p.h * 0.28;
        const ga = c.createLinearGradient(ax, 0, ax + aw, 0);
        ga.addColorStop(0, '#2f6b2a'); ga.addColorStop(0.5, '#62b548'); ga.addColorStop(1, '#2a5d25');
        c.fillStyle = ga;
        rr(c, ax, ay - up, aw, up + aw, aw / 2); c.fill(); c.stroke();
        rr(c, side < 0 ? ax + aw / 2 : sx + sw - 2, ay + aw * 0.1, side < 0 ? sx - ax - aw / 2 + 2 : ax + aw / 2 - sx - sw + 2, aw * 0.8, aw * 0.4); c.fill();
      };
      if (p.la) arm(-1, p.lh);
      if (p.ra) arm(1, p.rh);
      c.fillStyle = g;
      rr(c, sx, top, sw, p.h + 1, [sw / 2, sw / 2, 2, 2]); c.fill(); c.stroke();
      c.strokeStyle = 'rgba(20,60,20,0.35)';
      for (const k of [0.3, 0.7]) { c.beginPath(); c.moveTo(sx + sw * k, top + 5); c.lineTo(sx + sw * k, b - 2); c.stroke(); }
      c.fillStyle = 'rgba(255,255,230,0.8)';
      for (let yy = top + 8; yy < b - 4; yy += 9) { c.fillRect(sx - 1.5, yy, 2, 1); c.fillRect(sx + sw - 0.5, yy + 4, 2, 1); }
      if (o.snow) { c.fillStyle = '#fff'; c.beginPath(); c.ellipse(sx + sw / 2, top + 3, sw / 2 + 1, 4, 0, 0, TAU); c.fill(); }
    }
  } else if (o.kind === 'rock' || o.kind === 'lavarock') {
    const lava = o.kind === 'lavarock';
    c.beginPath(); o.pts.forEach(([px, py], i) => (i ? c.lineTo(x + px, b + py) : c.moveTo(x + px, b + py))); c.closePath();
    c.fillStyle = vgrad(c, b - o.h, b, lava ? ['#4a3a3a', '#1c1414'] : st.dark ? ['#6b7280', '#2f3440'] : ['#b8b2a6', '#6f685d']);
    c.fill();
    c.strokeStyle = 'rgba(0,0,0,0.3)'; c.lineWidth = 1.2; c.stroke();
    c.save(); c.clip();
    c.fillStyle = 'rgba(0,0,0,0.18)';
    c.beginPath(); c.moveTo(x + o.w * 0.55, b - o.h); c.lineTo(x + o.w + 4, b - o.h * 0.4); c.lineTo(x + o.w, b); c.lineTo(x + o.w * 0.5, b); c.closePath(); c.fill();
    c.fillStyle = 'rgba(255,255,255,0.18)';
    c.beginPath(); c.ellipse(x + o.w * 0.35, b - o.h * 0.75, o.w * 0.2, o.h * 0.12, -0.3, 0, TAU); c.fill();
    if (lava) {
      const pulse = 0.6 + 0.4 * Math.sin(t * 4 + o.seed);
      c.shadowColor = '#ff7a00'; c.shadowBlur = 10;
      c.strokeStyle = `rgba(255,${120 + 60 * pulse},40,${0.7 + 0.3 * pulse})`; c.lineWidth = 2;
      c.beginPath(); c.moveTo(x + o.w * 0.2, b - o.h * 0.3); c.lineTo(x + o.w * 0.4, b - o.h * 0.6); c.lineTo(x + o.w * 0.6, b - o.h * 0.45); c.lineTo(x + o.w * 0.8, b - o.h * 0.7); c.stroke();
      c.beginPath(); c.moveTo(x + o.w * 0.4, b - o.h * 0.6); c.lineTo(x + o.w * 0.45, b - 2); c.stroke();
    }
    if (o.snow) { c.fillStyle = '#fbfdff'; c.fillRect(x, b - o.h - 2, o.w, o.h * 0.28); }
    c.restore();
  } else if (o.kind === 'stump') {
    const g = c.createLinearGradient(x, 0, x + o.w, 0);
    g.addColorStop(0, '#5a3b22'); g.addColorStop(0.4, '#8b5e3a'); g.addColorStop(1, '#4a2f1b');
    c.fillStyle = g;
    c.beginPath(); c.moveTo(x - 5, b); c.quadraticCurveTo(x + 2, b - 6, x + 3, b - o.h + 6); c.lineTo(x + o.w - 3, b - o.h + 6);
    c.quadraticCurveTo(x + o.w - 2, b - 6, x + o.w + 5, b); c.closePath(); c.fill();
    c.strokeStyle = 'rgba(30,15,5,0.4)'; c.lineWidth = 1;
    for (let k = 1; k < 5; k++) { const xx = x + o.w * k / 5; c.beginPath(); c.moveTo(xx, b - o.h + 9); c.lineTo(xx + 1, b - 3); c.stroke(); }
    c.fillStyle = '#d9b382'; c.beginPath(); c.ellipse(x + o.w / 2, b - o.h + 6, o.w / 2 - 3, 5, 0, 0, TAU); c.fill();
    c.strokeStyle = '#a07a4c';
    for (const k of [0.6, 0.3]) { c.beginPath(); c.ellipse(x + o.w / 2, b - o.h + 6, (o.w / 2 - 3) * k, 5 * k, 0, 0, TAU); c.stroke(); }
    if (o.snow) { c.fillStyle = '#fff'; c.beginPath(); c.ellipse(x + o.w / 2, b - o.h + 4, o.w / 2 - 1, 5, 0, 0, TAU); c.fill(); }
  } else if (o.kind === 'log') {
    const g = vgrad(c, b - o.h, b, ['#9a6a40', '#6b4526', '#4a2f1b']);
    c.fillStyle = g; rr(c, x, b - o.h, o.w - o.h / 2, o.h, o.h / 2); c.fill();
    c.strokeStyle = 'rgba(40,20,5,0.4)'; c.lineWidth = 1.2;
    for (let k = 0; k < 3; k++) { const yy = b - o.h + 7 + k * 7; c.beginPath(); c.moveTo(x + 8, yy); c.lineTo(x + o.w - o.h, yy + 1); c.stroke(); }
    c.fillStyle = '#d9b382'; c.beginPath(); c.ellipse(x + o.w - o.h / 2, b - o.h / 2, o.h / 2.6, o.h / 2, 0, 0, TAU); c.fill();
    c.strokeStyle = '#a07a4c'; c.beginPath(); c.ellipse(x + o.w - o.h / 2, b - o.h / 2, o.h / 5, o.h / 4, 0, 0, TAU); c.stroke();
    c.fillStyle = '#4f9a3a'; c.beginPath(); c.ellipse(x + o.w * 0.3, b - o.h + 1, 10, 3, 0, 0, TAU); c.fill();
  } else if (o.kind === 'bush') {
    const r = rng(o.seed);
    for (let i = 0; i < 7; i++) {
      const bx = x + 8 + r() * (o.w - 16), by = b - 8 - r() * (o.h - 16), rad = 9 + r() * 7;
      const g = c.createRadialGradient(bx - 3, by - 4, 1, bx, by, rad);
      g.addColorStop(0, st.dark ? '#3d6b55' : '#7cc35a'); g.addColorStop(1, st.dark ? '#16302a' : '#2e6b2a');
      c.fillStyle = g; c.beginPath(); c.arc(bx, by, rad, 0, TAU); c.fill();
    }
    c.fillStyle = '#d63a3a';
    for (let i = 0; i < 6; i++) { c.beginPath(); c.arc(x + 8 + r() * (o.w - 16), b - 6 - r() * (o.h - 12), 2, 0, TAU); c.fill(); }
  } else if (o.kind === 'ice' || o.kind === 'obsidian') {
    const ice = o.kind === 'ice';
    for (const s of o.spikes) {
      const sx = x + s.off;
      const g = c.createLinearGradient(sx, 0, sx + s.w, 0);
      if (ice) { g.addColorStop(0, 'rgba(180,225,255,0.95)'); g.addColorStop(0.5, 'rgba(240,250,255,0.98)'); g.addColorStop(1, 'rgba(120,180,230,0.95)'); }
      else { g.addColorStop(0, '#1a1024'); g.addColorStop(0.5, '#4a3360'); g.addColorStop(1, '#0d0812'); }
      c.fillStyle = g;
      c.beginPath(); c.moveTo(sx, b); c.lineTo(sx + s.w * 0.5, b - s.h); c.lineTo(sx + s.w, b); c.closePath(); c.fill();
      c.strokeStyle = ice ? 'rgba(90,150,210,0.7)' : 'rgba(200,120,255,0.5)'; c.lineWidth = 1; c.stroke();
      c.strokeStyle = ice ? 'rgba(255,255,255,0.9)' : 'rgba(255,150,80,0.6)';
      c.beginPath(); c.moveTo(sx + s.w * 0.45, b - s.h * 0.9); c.lineTo(sx + s.w * 0.3, b - 3); c.stroke();
    }
  } else if (o.kind === 'ptero') {
    drawPtero(c, x + 28, o.bottom - 12, o.flap + t * 9, st.flyer);
  }
  c.restore();
}

export function drawPtero(c, x, y, ph, cols) {
  const tip = Math.sin(ph) * 20;
  c.save(); c.translate(x, y);
  const wing = (dx, col, k) => {
    c.fillStyle = col;
    c.beginPath(); c.moveTo(-6 + dx, -1);
    c.quadraticCurveTo(2 + dx, -2 - tip * 0.5 * k, 14 + dx, -tip * k - 2);
    c.quadraticCurveTo(10 + dx, -tip * 0.3 * k + 2, 10 + dx, 3);
    c.closePath(); c.fill();
  };
  wing(4, cols[1], 0.8);
  c.fillStyle = cols[0];
  c.beginPath(); c.ellipse(2, 0, 13, 5, 0, 0, TAU); c.fill();
  c.beginPath(); c.moveTo(14, -1); c.lineTo(26, -3); c.lineTo(14, 3); c.fill();
  c.beginPath(); c.arc(-12, -3, 6, 0, TAU); c.fill();
  c.beginPath(); c.moveTo(-14, -2); c.lineTo(-32, 1); c.lineTo(-14, 1); c.closePath(); c.fill();
  c.beginPath(); c.moveTo(-10, -6); c.lineTo(-2, -14); c.lineTo(-6, -5); c.closePath(); c.fill();
  c.fillStyle = '#ffd34d'; c.beginPath(); c.arc(-13, -4, 1.6, 0, TAU); c.fill();
  wing(0, cols[0], 1);
  c.restore();
}

// ------------------------------------------------------------------ hạt hiệu ứng theo màn
export function spawnAmbient(kind) {
  if (kind === 'snow') return { kind, x: rand(0, W + 200), y: -10, vx: rand(-90, -40), vy: rand(30, 70), r: rand(1, 3), life: 12, p: rand(0, TAU) };
  if (kind === 'leaves') return { kind, x: W + 10, y: rand(40, 250), vx: rand(-140, -70), vy: rand(10, 40), r: rand(3, 5), life: 12, p: rand(0, TAU), col: pick(['#7cbf4a', '#e8b23a', '#d9773a']) };
  if (kind === 'dust') return { kind, x: W + 10, y: rand(GROUND_Y - 60, GROUND_Y - 2), vx: rand(-420, -260), vy: rand(-10, 10), r: rand(0.8, 2), life: 4, p: 0 };
  if (kind === 'embers') return { kind, x: rand(0, W), y: GROUND_Y + rand(0, 20), vx: rand(-60, -20), vy: rand(-90, -40), r: rand(1, 2.6), life: rand(2.5, 5), p: rand(0, TAU) };
  if (kind === 'fireflies') return { kind, x: rand(0, W), y: rand(150, GROUND_Y - 10), vx: rand(-40, -15), vy: rand(-10, 10), r: rand(1.5, 2.5), life: rand(4, 8), p: rand(0, TAU) };
  return null;
}
export const AMBIENT_RATE = { snow: 40, leaves: 3, dust: 12, embers: 16, fireflies: 4 };
export function updateAmbient(p, dt, t) {
  p.x += p.vx * dt; p.y += p.vy * dt; p.life -= dt;
  if (p.kind === 'snow' || p.kind === 'leaves') p.x += Math.sin(t * 2 + p.p) * 20 * dt;
  if (p.kind === 'fireflies') p.vy += Math.sin(t * 3 + p.p) * 20 * dt;
}
export function drawAmbient(c, p, t) {
  c.save();
  if (p.kind === 'snow') { c.fillStyle = 'rgba(255,255,255,0.9)'; c.beginPath(); c.arc(p.x, p.y, p.r, 0, TAU); c.fill(); }
  else if (p.kind === 'leaves') {
    c.translate(p.x, p.y); c.rotate(t * 3 + p.p); c.scale(1, Math.cos(t * 4 + p.p));
    c.fillStyle = p.col; c.beginPath(); c.ellipse(0, 0, p.r * 1.6, p.r * 0.8, 0, 0, TAU); c.fill();
  } else if (p.kind === 'dust') { c.fillStyle = 'rgba(200,150,90,0.55)'; c.fillRect(p.x, p.y, p.r * 6, p.r * 0.7); }
  else {
    const a = p.kind === 'fireflies' ? 0.4 + 0.6 * Math.sin(t * 5 + p.p) ** 2 : Math.min(1, p.life);
    const col = p.kind === 'embers' ? '255,140,40' : '210,255,120';
    const g = c.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r * 4);
    g.addColorStop(0, `rgba(${col},${a})`); g.addColorStop(1, `rgba(${col},0)`);
    c.fillStyle = g; c.fillRect(p.x - p.r * 4, p.y - p.r * 4, p.r * 8, p.r * 8);
  }
  c.restore();
}
