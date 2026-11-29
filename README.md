# Khủng long chạy bộ – điều khiển bằng khuôn mặt

Game chạy vô tận có hai bản: **web** (chạy trên trình duyệt) và **Python** (cửa sổ riêng), giống nhau về giao diện. Điều khiển bằng webcam qua
[MediaPipe Face Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker).

| Khuôn mặt | Tác dụng |
|---|---|
| **Há miệng** | Nhảy. Mỗi lần há là một lần nhảy, giữ miệng mở thì nhảy cao hơn |
| **Cúi đầu** | Cúi người để luồn dưới chim bay ngang (khi đang trên không thì rơi nhanh xuống) |
| Há miệng ở màn hình chờ / game over | Bắt đầu / chơi lại |

Phím: `SPACE`/`↑` nhảy · `↓` cúi · `C` hiệu chỉnh lại tư thế đầu · `[` `]` giảm/tăng ngưỡng há miệng · `P` tạm dừng · `ESC`/`Q` thoát.

## Bản web (chạy trên trình duyệt)

Chơi ngay: **https://theluu.github.io/CV-Dinosaur/** (tự cập nhật mỗi khi đẩy thay đổi trong `web/` lên nhánh `main`).

Hoặc chạy trên máy:

```bash
cd web
python3 -m http.server 8020
```

Mở http://localhost:8020 bằng Chrome, Edge hoặc Safari, chọn nhân vật, màn chơi, độ khó rồi bấm **Chơi bằng khuôn mặt** và cho phép camera.
Trang phải được mở qua `localhost` (hoặc https); mở thẳng file `index.html` thì camera không chạy.
Lần đầu cần có mạng để tải thư viện MediaPipe (`@mediapipe/tasks-vision`) từ CDN. Mô hình `face_landmarker.task` nằm sẵn trong `web/`.
Mô hình chạy trong Web Worker (ưu tiên GPU, thêm `?ai=cpu` vào link để chạy bằng CPU). Ảnh camera được thu nhỏ còn 320×240 trước khi nhận diện cho nhanh.

Menu cho chọn:
- **Nhân vật**: Rex, Blaze, Frost, Ninja, Goldie, Rosie, Bob (màu, hoa văn, phụ kiện khác nhau)
- **Màn chơi**: Đồng cỏ, Sa mạc, Rừng rậm, Núi tuyết, Núi lửa, Đêm sao, hoặc **Hành trình** (đổi màn mỗi 800 điểm)
- **Độ khó**: Dễ, Thường, Khó, Siêu khó (kỷ lục lưu riêng từng độ khó)

Mã nguồn: `game.js` (vòng lặp, menu, HUD), `stages.js` (nền parallax, chướng ngại vật, hiệu ứng), `dino.js` (vẽ khủng long), `face.js` + `face-worker.js` (MediaPipe).

## Bản Python (cửa sổ riêng, giống bản web)

Cùng menu nhân vật / màn chơi / độ khó, nền parallax, hiệu ứng và âm thanh như bản web.
Vẽ bằng **pycairo** (gradient, đường cong, khử răng cưa), cửa sổ + bàn phím + chuột + âm thanh bằng **pygame**.

```bash
conda create -n dino-face python=3.11 -y
conda activate dino-face
conda install -c conda-forge pycairo -y   # pycairo cài qua conda cho dễ (có sẵn thư viện cairo)
pip install -r requirements.txt
python dino_game.py              # webcam mặc định
python dino_game.py --camera 1   # webcam khác
python dino_game.py --scale 1.3  # phóng to cửa sổ
```

Trên macOS cần cho phép **Terminal** (hoặc VS Code) truy cập Camera trong
*System Settings → Privacy & Security → Camera*.

| Thao tác | Tác dụng |
|---|---|
| Há miệng | Nhảy (mỗi lần há = 1 lần nhảy, giữ miệng mở thì nhảy cao hơn) |
| Cúi đầu | Cúi người |
| `Space` / `↑` · `↓` | Nhảy · cúi bằng bàn phím |
| `F` / `K` (ở menu) | Chơi bằng khuôn mặt / bàn phím |
| `P` · `Esc` · `C` · `Q` | Tạm dừng · về menu · hiệu chỉnh mặt · thoát |
| `[` `]` hoặc kéo thanh trượt | Ngưỡng há miệng |

Chọn lựa và kỷ lục (riêng từng độ khó) lưu trong `settings.json`.

Mã nguồn:
- `dino_game.py`: vòng lặp, menu, HUD, thanh bên, âm thanh
- `stages.py`: 6 màn chơi, nền parallax, chướng ngại vật, hạt hiệu ứng
- `dino.py`: vẽ khủng long và 7 bộ trang phục
- `gfx.py`: các hàm vẽ cairo kiểu Canvas 2D
- `face_control.py`: luồng đọc webcam và chạy `FaceLandmarker` (blendshape `jawOpen` + độ mở môi; cúi đầu theo điểm mốc 10, 1, 152)

Kiểm tra nhanh không cần cửa sổ: `python dino_game.py --selftest thu_muc_anh` (bot tự chơi từng màn và lưu ảnh chụp).
