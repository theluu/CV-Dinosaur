// Khủng long T-Rex vẽ bằng canvas: chân có khớp, đuôi đung đưa, hàm há theo miệng người chơi.
const TAU = Math.PI * 2;

export const SKINS = [
  { id: 'rex', name: 'Rex', body: '#4caf50', dark: '#2e7d32', belly: '#d4ecb4', pattern: 'spots', acc: null },
  { id: 'blaze', name: 'Blaze', body: '#ef6c3a', dark: '#a8381a', belly: '#ffd9b0', pattern: 'stripes', acc: 'sunglasses' },
  { id: 'frost', name: 'Frost', body: '#5aa9e6', dark: '#2c6aa3', belly: '#e6f3ff', pattern: 'spots', acc: 'scarf' },
  { id: 'ninja', name: 'Ninja', body: '#454d5c', dark: '#1f242d', belly: '#9aa3b5', pattern: 'none', acc: 'headband' },
  { id: 'goldie', name: 'Goldie', body: '#f2b632', dark: '#b07a14', belly: '#fff3c9', pattern: 'spots', acc: 'crown' },
  { id: 'rosie', name: 'Rosie', body: '#e77fae', dark: '#ad4a7b', belly: '#ffe3ef', pattern: 'stripes', acc: 'bow' },
  { id: 'bob', name: 'Bob', body: '#9b7b62', dark: '#5e4633', belly: '#ecd9c4', pattern: 'stripes', acc: 'cap' },
];

function line(c, x1, y1, x2, y2) { c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke(); }

function drawLeg(c, hx, hy, a1, a2, col, claw) {
  const L1 = 13, L2 = 13;
  const kx = hx + Math.sin(a1) * L1, ky = hy + Math.cos(a1) * L1;
  const ax = kx + Math.sin(a2) * L2, ay = ky + Math.cos(a2) * L2;
  c.fillStyle = col;
  c.beginPath(); c.ellipse((hx + kx) / 2, (hy + ky) / 2, 7, L1 / 2 + 4, -a1, 0, TAU); c.fill();
  c.strokeStyle = col; c.lineCap = 'round';
  c.lineWidth = 5.5; line(c, kx, ky, ax, ay);
  c.lineWidth = 4; line(c, ax - 3, ay, ax + 7, ay);
  c.strokeStyle = claw; c.lineWidth = 1.5; line(c, ax + 7, ay, ax + 10, ay + 1);
}

// skin, phase (chu kỳ chạy), air, duck, mouth 0..1, dead, squash, t (thời gian), blink
export function drawDino(c, x, gy, o) {
  const s = o.skin, ph = o.phase || 0, m = Math.max(0, Math.min(1, o.mouth || 0)), t = o.t || 0;
  c.save();
  c.translate(x, gy);
  if (o.scale) c.scale(o.scale, o.scale);
  const sq = o.squash || 1;
  if (o.duck) c.scale(1.15, 0.64); else c.scale(1 / Math.sqrt(sq), sq);
  const run = !o.air && !o.dead;
  const bob = run ? -Math.abs(Math.sin(ph)) * 2.4 : 0;
  const hipY = -24 + bob;

  // góc chân
  let n1, n2, f1, f2;
  if (o.dead) { n1 = 0.3; n2 = 0.1; f1 = -0.2; f2 = -0.3; }
  else if (o.air) { n1 = 0.6; n2 = -0.5; f1 = 0.15; f2 = -0.8; }
  else {
    n1 = 0.62 * Math.sin(ph); n2 = n1 - 0.15 - 0.85 * Math.max(0, Math.cos(ph));
    f1 = 0.62 * Math.sin(ph + Math.PI); f2 = f1 - 0.15 - 0.85 * Math.max(0, Math.cos(ph + Math.PI));
  }
  drawLeg(c, -1, hipY, f1, f2, s.dark, '#f5f0e0');

  c.translate(0, bob);
  const ts = Math.sin(t * 3 + ph * 0.25) * 3 + (o.air ? -3 : 0);
  // thân + đuôi + cổ (một khối liền)
  const body = new Path2D();
  body.moveTo(-50, -36 + ts);
  body.quadraticCurveTo(-28, -46, -6, -45);
  body.bezierCurveTo(6, -47, 10, -51, 12, -56);
  body.lineTo(22, -52);
  body.bezierCurveTo(21, -44, 22, -34, 17, -24);
  body.bezierCurveTo(12, -14, -6, -13, -13, -20);
  body.quadraticCurveTo(-28, -29, -50, -33 + ts);
  body.closePath();
  const g = c.createLinearGradient(0, -56, 0, -14);
  g.addColorStop(0, s.body); g.addColorStop(1, s.dark);
  c.fillStyle = g; c.fill(body);
  c.save(); c.clip(body);
  c.fillStyle = s.belly;
  c.beginPath(); c.ellipse(10, -26, 10, 12, -0.3, 0, TAU); c.fill();
  c.fillStyle = 'rgba(0,0,0,0.22)';
  if (s.pattern === 'spots') for (const [sx, sy, rx, ry] of [[-6, -42, 4, 2.4], [3, -44, 3, 2], [-20, -40, 3, 1.8], [-33, -38, 2.4, 1.5], [8, -48, 2.2, 1.6]]) { c.beginPath(); c.ellipse(sx, sy, rx, ry, 0, 0, TAU); c.fill(); }
  if (s.pattern === 'stripes') { c.strokeStyle = 'rgba(0,0,0,0.22)'; c.lineWidth = 2.5; for (const sx of [-34, -24, -14, -4, 6]) line(c, sx, -48, sx - 3, -36); }
  c.fillStyle = 'rgba(255,255,255,0.18)';
  c.beginPath(); c.ellipse(-8, -43, 14, 2.5, -0.05, 0, TAU); c.fill();
  c.restore();
  c.strokeStyle = 'rgba(0,0,0,0.35)'; c.lineWidth = 1.1; c.stroke(body);

  // tay
  c.strokeStyle = s.dark; c.lineCap = 'round'; c.lineWidth = 3.5;
  const arm = o.air ? -0.4 : Math.sin(ph) * 0.3;
  c.beginPath(); c.moveTo(15, -36); c.lineTo(21, -31 + arm * 4); c.lineTo(25, -34 + arm * 4); c.stroke();

  // khăn quàng (sau đầu)
  if (s.acc === 'scarf') {
    c.fillStyle = '#e53935';
    c.beginPath(); c.ellipse(16, -49, 7, 4, -0.5, 0, TAU); c.fill();
    c.beginPath(); c.moveTo(12, -48); c.quadraticCurveTo(2, -46 + Math.sin(t * 10) * 3, -8, -44 + Math.sin(t * 12) * 4);
    c.lineTo(-6, -40); c.quadraticCurveTo(2, -42, 12, -44); c.fill();
  }

  // đầu: hàm dưới xoay quanh khớp (16,-52)
  const ang = m * 0.6 + (o.dead ? 0.35 : 0);
  const hx = 16, hy = -52;
  const rot = (px, py) => [hx + (px - hx) * Math.cos(ang) - (py - hy) * Math.sin(ang), hy + (px - hx) * Math.sin(ang) + (py - hy) * Math.cos(ang)];
  if (ang > 0.04) {
    const [x1, y1] = rot(38, -50), [x2, y2] = rot(18, -48);
    c.fillStyle = '#6b1a24';
    c.beginPath(); c.moveTo(hx, hy); c.lineTo(40, -54); c.lineTo(x1, y1); c.lineTo(x2, y2); c.closePath(); c.fill();
    c.fillStyle = '#e07a8a';
    const [tx, ty] = rot(30, -51);
    c.beginPath(); c.ellipse((tx + 22) / 2, (ty - 51) / 2 + 1, 6, 2, ang / 2, 0, TAU); c.fill();
  }
  c.save();
  c.translate(hx, hy); c.rotate(ang); c.translate(-hx, -hy);
  const jaw = new Path2D();
  jaw.moveTo(14, -53); jaw.lineTo(39, -54); jaw.quadraticCurveTo(41, -49, 36, -47.5); jaw.lineTo(18, -46); jaw.quadraticCurveTo(13, -47, 14, -53);
  c.fillStyle = s.dark; c.fill(jaw);
  c.fillStyle = s.belly; c.beginPath(); c.ellipse(26, -47.6, 9, 1.4, 0, 0, TAU); c.fill();
  if (ang > 0.04) { c.fillStyle = '#fffbea'; for (let tx = 22; tx <= 36; tx += 4.5) { c.beginPath(); c.moveTo(tx, -53.5); c.lineTo(tx + 1.5, -56.5); c.lineTo(tx + 3, -53.5); c.fill(); } }
  c.restore();
  const skull = new Path2D();
  skull.moveTo(9, -56); skull.bezierCurveTo(9, -66, 20, -70, 30, -68); skull.lineTo(38, -65);
  skull.quadraticCurveTo(43, -63, 42, -57); skull.lineTo(41, -54); skull.lineTo(16, -51.5); skull.closePath();
  const hg = c.createLinearGradient(0, -70, 0, -51);
  hg.addColorStop(0, s.body); hg.addColorStop(1, s.dark);
  c.fillStyle = hg; c.fill(skull);
  c.strokeStyle = 'rgba(0,0,0,0.35)'; c.lineWidth = 1; c.stroke(skull);
  if (ang > 0.04) { c.fillStyle = '#fffbea'; for (let tx = 22; tx <= 38; tx += 4.5) { c.beginPath(); c.moveTo(tx, -54); c.lineTo(tx + 1.5, -50.5); c.lineTo(tx + 3, -54); c.fill(); } }
  c.fillStyle = 'rgba(255,255,255,0.22)'; c.beginPath(); c.ellipse(26, -66, 9, 1.8, 0.1, 0, TAU); c.fill();
  c.fillStyle = 'rgba(0,0,0,0.5)'; c.beginPath(); c.ellipse(39, -63, 1.4, 0.9, 0, 0, TAU); c.fill();
  // mắt
  if (o.dead) {
    c.strokeStyle = '#1b1b1b'; c.lineWidth = 2; line(c, 23, -64, 29, -58); line(c, 29, -64, 23, -58);
  } else if (o.blink) {
    c.strokeStyle = '#1b1b1b'; c.lineWidth = 1.6; line(c, 23, -61, 30, -61);
  } else {
    c.fillStyle = '#fff'; c.beginPath(); c.ellipse(26.5, -61, 3.6, 3.3, 0, 0, TAU); c.fill();
    c.fillStyle = '#1b1b1b'; c.beginPath(); c.arc(27.6, -61, 2, 0, TAU); c.fill();
    c.fillStyle = '#fff'; c.beginPath(); c.arc(28.3, -61.8, 0.7, 0, TAU); c.fill();
  }
  c.strokeStyle = 'rgba(0,0,0,0.45)'; c.lineWidth = 1.6; c.beginPath(); c.moveTo(22, -65); c.quadraticCurveTo(27, -67, 31, -65); c.stroke();

  // phụ kiện
  if (s.acc === 'sunglasses') {
    c.fillStyle = '#111'; c.beginPath(); c.roundRect(21, -64, 13, 6, 2.5); c.fill();
    c.strokeStyle = '#111'; c.lineWidth = 1.5; line(c, 21, -62, 11, -60);
    c.fillStyle = 'rgba(255,255,255,0.5)'; c.fillRect(24, -63, 4, 1.2);
  } else if (s.acc === 'headband') {
    c.fillStyle = '#e53935'; c.beginPath(); c.moveTo(11, -64); c.quadraticCurveTo(22, -71, 33, -67.5); c.lineTo(33, -64.5); c.quadraticCurveTo(22, -68, 11, -61); c.fill();
    c.beginPath(); c.moveTo(11, -63); c.quadraticCurveTo(2, -66 + Math.sin(t * 11) * 3, -6, -62 + Math.sin(t * 13) * 3); c.lineTo(-5, -59); c.quadraticCurveTo(2, -61, 11, -61); c.fill();
  } else if (s.acc === 'crown') {
    const cg = c.createLinearGradient(0, -80, 0, -67); cg.addColorStop(0, '#fff3a0'); cg.addColorStop(1, '#e0a800');
    c.fillStyle = cg; c.beginPath(); c.moveTo(17, -67); c.lineTo(17, -77); c.lineTo(21, -72); c.lineTo(24.5, -79); c.lineTo(28, -72); c.lineTo(32, -77); c.lineTo(32, -67); c.closePath(); c.fill();
    c.fillStyle = '#e53935'; c.beginPath(); c.arc(24.5, -70.5, 1.6, 0, TAU); c.fill();
  } else if (s.acc === 'bow') {
    c.fillStyle = '#ff4f9a';
    c.beginPath(); c.moveTo(20, -68); c.lineTo(13, -74); c.lineTo(13, -64); c.closePath(); c.fill();
    c.beginPath(); c.moveTo(20, -68); c.lineTo(27, -74); c.lineTo(27, -64); c.closePath(); c.fill();
    c.fillStyle = '#d6337a'; c.beginPath(); c.arc(20, -68.5, 2.4, 0, TAU); c.fill();
  } else if (s.acc === 'cap') {
    c.fillStyle = '#1e6fd9'; c.beginPath(); c.ellipse(22, -67, 11, 6, 0, Math.PI, 0); c.fill();
    c.fillRect(11, -67.5, 22, 2.5);
    c.fillStyle = '#1557ad'; c.beginPath(); c.ellipse(36, -66.5, 8, 2, 0.1, 0, TAU); c.fill();
    c.fillStyle = '#fff'; c.beginPath(); c.arc(22, -73, 1.4, 0, TAU); c.fill();
  }
  c.restore();

  // chân gần (vẽ sau cùng)
  c.save();
  c.translate(x, gy);
  if (o.scale) c.scale(o.scale, o.scale);
  if (o.duck) c.scale(1.15, 0.64); else c.scale(1 / Math.sqrt(sq), sq);
  drawLeg(c, 3, hipY, n1, n2, s.body, '#f5f0e0');
  c.restore();
}

// hộp va chạm (toạ độ thế giới); dễ dãi vài px cho công bằng
export function dinoBoxes(x, gy, duck) {
  if (duck) return [[x - 14, gy - 29, x + 20, gy - 2], [x + 12, gy - 42, x + 44, gy - 31]];
  return [[x - 11, gy - 45, x + 18, gy - 2], [x + 11, gy - 66, x + 38, gy - 49]];
}
