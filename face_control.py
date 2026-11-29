"""Đọc khuôn mặt từ webcam bằng MediaPipe Face Landmarker (chạy ở luồng riêng).

Trả về:
  - jaw:   mức há miệng 0..1 (lớn hơn giữa blendshape "jawOpen" và độ mở môi theo hình học)
  - pitch: tỉ lệ (mũi - trán) / (cằm - trán). Tăng lên khi cúi đầu.
  - face:  có thấy mặt hay không
  - preview: ảnh camera nhỏ (đã lật gương, vẽ viền môi) dạng RGB
"""
import math
import os
import threading
import time

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "face_landmarker.task")
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
             "face_landmarker/float16/1/face_landmarker.task")

FOREHEAD, NOSE_TIP, CHIN = 10, 1, 152
LIP_TOP, LIP_BOTTOM = 13, 14
LIPS_OUTER = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291,
              375, 321, 405, 314, 17, 84, 181, 91, 146]


def ensure_model():
    if os.path.exists(MODEL_PATH):
        return
    import urllib.request
    print("Đang tải mô hình face_landmarker.task ...")
    urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)


class FaceController:
    def __init__(self, camera_index=0, preview_size=(248, 186)):
        self.camera_index = camera_index
        self.preview_size = preview_size
        self._lock = threading.Lock()
        self._state = {"face": False, "jaw": 0.0, "pitch": None, "preview": None, "fps": 0.0, "infer_ms": 0.0}
        self._running = False
        self._thread = None
        self.error = None
        self.mouth_open = False   # game đặt cờ này để đổi màu viền môi
        self.ducking = False

    def start(self):
        if self._running:
            return self
        ensure_model()
        # macOS: phải mở camera ở luồng chính, nếu không VideoCapture có thể treo
        self._cap = cv2.VideoCapture(self.camera_index)
        if not self._cap.isOpened():
            self.error = "Không mở được camera (kiểm tra quyền Camera cho Terminal)"
            return self
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)

    def get(self):
        with self._lock:
            return dict(self._state)

    def _loop(self):
        try:
            self._run()
        except Exception as e:  # báo lỗi lên giao diện thay vì chết im lặng
            self.error = f"Lỗi camera: {e}"

    def _run(self):
        cap = self._cap
        options = vision.FaceLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=MODEL_PATH),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=1,
            output_face_blendshapes=True,
        )
        last_ts, t_prev, fps, infer = -1, time.monotonic(), 0.0, 0.0
        with vision.FaceLandmarker.create_from_options(options) as landmarker:
            while self._running:
                ok, frame = cap.read()
                if not ok:
                    time.sleep(0.01)
                    continue
                frame = cv2.flip(frame, 1)
                fh0, fw0 = frame.shape[:2]
                if fw0 * 3 > fh0 * 4:   # cắt về tỉ lệ 4:3 để ảnh không bị méo
                    cw = fh0 * 4 // 3
                    frame = frame[:, (fw0 - cw) // 2:(fw0 - cw) // 2 + cw]
                # thu nhỏ ảnh trước khi nhận diện cho nhanh
                small = cv2.resize(frame, (320, 240), interpolation=cv2.INTER_AREA)
                rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                ts = max(int(time.monotonic() * 1000), last_ts + 1)
                last_ts = ts
                t0 = time.monotonic()
                result = landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts)
                infer = 0.8 * infer + 0.2 * (time.monotonic() - t0) * 1000

                face, jaw, pitch = False, 0.0, None
                h, w = frame.shape[:2]
                if result.face_landmarks:
                    face = True
                    lm = result.face_landmarks[0]
                    blend = 0.0
                    if result.face_blendshapes:
                        for cat in result.face_blendshapes[0]:
                            if cat.category_name == "jawOpen":
                                blend = float(cat.score)
                                break
                    fh = math.hypot(lm[CHIN].x - lm[FOREHEAD].x, lm[CHIN].y - lm[FOREHEAD].y) or 1.0
                    lip = math.hypot(lm[LIP_TOP].x - lm[LIP_BOTTOM].x, lm[LIP_TOP].y - lm[LIP_BOTTOM].y) / fh
                    jaw = max(blend, min(1.0, lip * 5))
                    top, nose, chin = lm[FOREHEAD].y, lm[NOSE_TIP].y, lm[CHIN].y
                    if chin - top > 1e-4:
                        pitch = (nose - top) / (chin - top)
                    pts = np.array([[int(lm[i].x * w), int(lm[i].y * h)] for i in LIPS_OUTER], np.int32)
                    cv2.polylines(frame, [pts], True, (113, 212, 76) if self.mouth_open else (32, 176, 255), 4, cv2.LINE_AA)
                    dot = (80, 80, 255) if self.ducking else (255, 168, 74)
                    for i in (FOREHEAD, NOSE_TIP, CHIN):
                        cv2.circle(frame, (int(lm[i].x * w), int(lm[i].y * h)), 6, dot, -1, cv2.LINE_AA)

                now = time.monotonic()
                fps = 0.9 * fps + 0.1 * (1.0 / max(now - t_prev, 1e-3))
                t_prev = now
                preview = cv2.cvtColor(cv2.resize(frame, self.preview_size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
                with self._lock:
                    self._state = {"face": face, "jaw": jaw, "pitch": pitch, "preview": preview, "fps": fps, "infer_ms": infer}
        cap.release()
