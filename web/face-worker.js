// Chay MediaPipe Face Landmarker trong Web Worker de vong lap game khong bi giat.
let task = null;

self.onmessage = async (e) => {
  const m = e.data;
  if (m.type === 'init') {
    try {
      const vision = await import(m.mpUrl);
      const fileset = await vision.FilesetResolver.forVisionTasks(m.wasmUrl, true);
      const opts = (delegate) => ({
        baseOptions: { modelAssetPath: m.modelUrl, delegate },
        runningMode: 'VIDEO', numFaces: 1, outputFaceBlendshapes: true,
      });
      let delegate = m.prefer || 'GPU';
      try {
        if (delegate === 'CPU') throw new Error('cpu');
        task = await vision.FaceLandmarker.createFromOptions(fileset, { ...opts('GPU'), canvas: new OffscreenCanvas(1, 1) });
      } catch (err) {
        delegate = 'CPU';
        task = await vision.FaceLandmarker.createFromOptions(fileset, opts('CPU'));
      }
      self.postMessage({ type: 'ready', delegate });
    } catch (err) {
      self.postMessage({ type: 'error', message: String((err && err.message) || err) });
    }
  } else if (m.type === 'frame') {
    const t0 = performance.now();
    let out = { landmarks: null, blend: {} };
    try {
      const res = task.detectForVideo(m.bitmap, m.ts);
      if (res.faceLandmarks && res.faceLandmarks[0]) {
        out.landmarks = res.faceLandmarks[0].map((p) => [p.x, p.y]);
        const b = res.faceBlendshapes && res.faceBlendshapes[0];
        if (b) for (const c of b.categories) out.blend[c.categoryName] = c.score;
      }
    } catch (err) {
      out.error = String(err);
    }
    m.bitmap.close();
    self.postMessage({ type: 'result', ms: performance.now() - t0, ...out });
  }
};
