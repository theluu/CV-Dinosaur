// Điều khiển bằng khuôn mặt: MediaPipe Face Landmarker chạy trong Web Worker.
const MP_VERSION = '1.2.3';
const MP_URL = `https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@${MP_VERSION}/vision_bundle.mjs`;
const WASM_URL = `https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@${MP_VERSION}/wasm`;
const MODEL_URL = new URL('face_landmarker.task', location.href).href;
const FOREHEAD = 10, NOSE_TIP = 1, CHIN = 152;
const LIPS_OUTER = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146];
const lerp = (a, b, t) => a + (b - a) * t;

export const face = {
  enabled: false, ready: false, present: false, jaw: 0, lip: 0, pitch: null, neutral: null, jawBase: null,
  jawOn: 0.40, duckDelta: 0.055, open: false, delegate: '', inferMs: 0, latencyMs: 0, results: 0, rate: 0,
  get jawOff() { return Math.max((this.jawBase ?? 0) + 0.05, this.jawOn * 0.4); },
  get ducking() { return this.present && this.neutral !== null && this.pitch !== null && this.pitch - this.neutral > this.duckDelta; },
  version: MP_VERSION,
};
window.__face = face;

let worker = null, landmarker = null, busy = false, lastTs = 0, sentAt = 0, video = null, octx = null;

function initWorker() {
  return new Promise((resolve, reject) => {
    const w = new Worker(new URL('./face-worker.js', import.meta.url), { type: 'module' });
    const timer = setTimeout(() => { w.terminate(); reject(new Error('worker timeout')); }, 60000);
    w.onerror = (e) => { clearTimeout(timer); w.terminate(); reject(new Error(e.message || 'worker error')); };
    w.onmessage = (e) => {
      const m = e.data;
      if (m.type === 'ready') { clearTimeout(timer); face.delegate = m.delegate; w.onmessage = (ev) => onResult(ev.data); resolve(w); }
      else if (m.type === 'error') { clearTimeout(timer); w.terminate(); reject(new Error(m.message)); }
    };
    const prefer = new URLSearchParams(location.search).get('ai') === 'cpu' ? 'CPU' : 'GPU';
    w.postMessage({ type: 'init', mpUrl: MP_URL, wasmUrl: WASM_URL, modelUrl: MODEL_URL, prefer });
  });
}
async function initMainThread() {
  const vision = await import(MP_URL);
  const fileset = await vision.FilesetResolver.forVisionTasks(WASM_URL);
  const make = (delegate) => vision.FaceLandmarker.createFromOptions(fileset, {
    baseOptions: { modelAssetPath: MODEL_URL, delegate }, runningMode: 'VIDEO', numFaces: 1, outputFaceBlendshapes: true,
  });
  try { landmarker = await make('GPU'); face.delegate = 'GPU'; } catch (e) { landmarker = await make('CPU'); face.delegate = 'CPU'; }
}

function onResult(m) {
  busy = false;
  if (m.type && m.type !== 'result') return;
  face.inferMs = lerp(face.inferMs, m.ms || 0, 0.2);
  face.latencyMs = lerp(face.latencyMs, performance.now() - sentAt, 0.2);
  face.results++;
  const lm = m.landmarks;
  face.present = !!lm;
  if (!lm) { face.open = false; drawOverlay(null); return; }
  const fh = Math.hypot(lm[CHIN][0] - lm[FOREHEAD][0], lm[CHIN][1] - lm[FOREHEAD][1]) || 1;
  face.lip = Math.hypot(lm[13][0] - lm[14][0], lm[13][1] - lm[14][1]) / fh;
  face.jaw = Math.max(m.blend.jawOpen || 0, Math.min(1, face.lip * 5));
  face.open = face.open ? face.jaw > face.jawOff : face.jaw > face.jawOn;
  const top = lm[FOREHEAD][1], nose = lm[NOSE_TIP][1], chin = lm[CHIN][1];
  face.pitch = chin - top > 1e-4 ? (nose - top) / (chin - top) : null;
  drawOverlay(lm);
}

function sendFrame() {
  if (!face.ready || busy || video.readyState < 2) return;
  let ts = performance.now();
  if (ts <= lastTs) ts = lastTs + 1;
  lastTs = ts; sentAt = performance.now();
  if (worker) {
    busy = true;
    createImageBitmap(video, { resizeWidth: 320, resizeHeight: 240, resizeQuality: 'low' })
      .then((bitmap) => worker.postMessage({ type: 'frame', bitmap, ts }, [bitmap]))
      .catch(() => { busy = false; });
  } else if (landmarker) {
    const t0 = performance.now();
    const res = landmarker.detectForVideo(video, ts);
    const out = { landmarks: null, blend: {}, ms: performance.now() - t0 };
    if (res.faceLandmarks && res.faceLandmarks[0]) {
      out.landmarks = res.faceLandmarks[0].map((p) => [p.x, p.y]);
      for (const c of (res.faceBlendshapes[0] || { categories: [] }).categories) out.blend[c.categoryName] = c.score;
    }
    busy = true;
    onResult(out);
  }
}

function drawOverlay(lm) {
  const cv = octx.canvas;
  octx.clearRect(0, 0, cv.width, cv.height);
  if (!lm) return;
  const w = cv.width, h = cv.height;
  octx.lineWidth = 4;
  octx.strokeStyle = face.open ? '#4cd471' : '#ffb020';
  octx.beginPath();
  LIPS_OUTER.forEach((i, k) => (k ? octx.lineTo(lm[i][0] * w, lm[i][1] * h) : octx.moveTo(lm[i][0] * w, lm[i][1] * h)));
  octx.closePath(); octx.stroke();
  octx.fillStyle = face.ducking ? '#ff5050' : '#4aa8ff';
  for (const i of [FOREHEAD, NOSE_TIP, CHIN]) { octx.beginPath(); octx.arc(lm[i][0] * w, lm[i][1] * h, 6, 0, Math.PI * 2); octx.fill(); }
}

export async function startCamera(videoEl, overlayEl, setStatus) {
  if (face.ready) return;
  video = videoEl; octx = overlayEl.getContext('2d');
  setStatus('Đang tải mô hình nhận diện khuôn mặt…');
  try { worker = await initWorker(); }
  catch (e) { console.warn('Không dùng được Worker, chạy trên luồng chính', e); await initMainThread(); }
  setStatus('Đang mở camera… (hãy cho phép truy cập camera)');
  const stream = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' }, audio: false });
  video.srcObject = stream;
  await video.play();
  overlayEl.width = video.videoWidth || 640;
  overlayEl.height = video.videoHeight || 480;
  face.enabled = face.ready = true;
  if ('requestVideoFrameCallback' in video) {
    const onFrame = () => { sendFrame(); video.requestVideoFrameCallback(onFrame); };
    video.requestVideoFrameCallback(onFrame);
  } else setInterval(sendFrame, 33);
  setStatus('');
}
