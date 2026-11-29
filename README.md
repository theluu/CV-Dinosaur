# 🦖 Khủng long chạy bộ: điều khiển bằng khuôn mặt

Game chạy vô tận, điều khiển hoàn toàn bằng **khuôn mặt** qua webcam: **há miệng để nhảy, cúi đầu để cúi người**.
AI nhận diện khuôn mặt là [MediaPipe Face Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker) của Google, chạy ngay trên máy của bạn.

Có hai bản với giao diện giống nhau:
- **Bản web**: chạy trên trình duyệt, không cần cài gì.
- **Bản Python**: mở cửa sổ riêng, dùng pygame và pycairo.

### 👉 [Chơi ngay trên trình duyệt](https://theluu.github.io/CV-Dinosaur/)

![Gameplay](docs/screenshots/gameplay.gif)

---

## Ảnh chụp màn hình

**Menu: chọn nhân vật, màn chơi, độ khó**

![Menu](docs/screenshots/web-menu.png)

| | |
|:---:|:---:|
| ![Đồng cỏ](docs/screenshots/web-meadow.png) **🌿 Đồng cỏ** | ![Sa mạc](docs/screenshots/web-desert.png) **🌵 Sa mạc** |
| ![Rừng rậm](docs/screenshots/web-jungle.png) **🌴 Rừng rậm** | ![Núi tuyết](docs/screenshots/web-snow.png) **❄️ Núi tuyết** |
| ![Núi lửa](docs/screenshots/web-volcano.png) **🌋 Núi lửa** | ![Đêm sao](docs/screenshots/web-night.png) **🌙 Đêm sao** |

**Bản Python** (bên phải là hình camera, thanh đo há miệng và cúi đầu, thanh trượt chỉnh ngưỡng):

![Python – menu](docs/screenshots/python-menu.png)
![Python – trong game](docs/screenshots/python-desert.png)

---

## Tính năng

- **Điều khiển bằng khuôn mặt**
  - Há miệng để nhảy, mỗi lần há là một lần nhảy. Giữ miệng mở thì nhảy cao hơn.
  - Cúi đầu để cúi người, luồn dưới thằn lằn bay.
  - Khủng long trong game há miệng theo đúng độ mở miệng của bạn.
- **Tự hiệu chỉnh**: lúc bắt đầu, game đo miệng lúc nghỉ và tư thế đầu của bạn để đặt ngưỡng phù hợp.
- **7 nhân vật**: Rex, Blaze (kính râm), Frost (khăn quàng), Ninja (băng đô), Goldie (vương miện), Rosie (nơ), Bob (mũ lưỡi trai).
- **6 màn chơi**: Đồng cỏ, Sa mạc, Rừng rậm, Núi tuyết, Núi lửa, Đêm sao. Thêm chế độ **Hành trình** đổi màn mỗi 800 điểm.
- **4 độ khó**: Dễ, Thường, Khó, Siêu khó. Kỷ lục lưu riêng cho từng độ khó.
- **Đồ họa**:
  - Nền nhiều lớp trôi với tốc độ khác nhau để tạo chiều sâu.
  - Chướng ngại vật riêng theo màn: xương rồng, đá, gốc cây, khúc gỗ, gai băng, đá dung nham.
  - Hiệu ứng riêng theo màn: tuyết rơi, lá bay, đom đóm, tàn lửa, bụi cát.
  - Màn hình rung khi va chạm, hai màn hòa dần vào nhau khi đổi màn, có âm thanh.
- **Vẫn chơi được bằng bàn phím hoặc cảm ứng** nếu không có camera. Trên điện thoại: chạm để nhảy, vuốt xuống để cúi.

## Cách chơi

| Khuôn mặt | Điện thoại | Bàn phím | Tác dụng |
|---|---|---|---|
| Há miệng | Chạm màn hình | `Space` / `↑` | Nhảy (giữ để nhảy cao hơn) |
| Cúi đầu | Vuốt xuống (giữ ngón tay để cúi tiếp) | `↓` | Cúi người; đang trên không thì rơi nhanh xuống |
| Há miệng ở màn chờ hoặc khi thua | Chạm màn hình | `Space` | Bắt đầu / chơi lại |
| | Nút **Menu** | `P` · `Esc` · `C` | Tạm dừng · về menu · hiệu chỉnh lại mặt |

Nếu khó nhảy, hãy kéo thanh **Ngưỡng há miệng** xuống. Nếu khủng long tự nhảy khi bạn đang nói, hãy kéo lên.

---

## Cách hoạt động

```mermaid
flowchart LR
    A[Webcam] --> B[Thu nhỏ ảnh<br/>320×240]
    B --> C[MediaPipe<br/>Face Landmarker]
    C -->|478 điểm mốc| D[Tỉ lệ mũi–trán–cằm<br/>→ cúi đầu]
    C -->|blendshape jawOpen<br/>+ độ mở môi| E[Há miệng<br/>ngưỡng kép chống rung]
    D --> F[Game]
    E --> F
```

- **Mô hình AI**: Face Landmarker là mạng nơ-ron học sâu đã huấn luyện sẵn (học có giám sát). Mô hình làm ba việc:
  1. phát hiện khuôn mặt;
  2. dự đoán 478 điểm mốc trên mặt;
  3. chấm điểm 52 biểu cảm (*blendshapes*).
- **Há miệng**: lấy giá trị lớn hơn giữa điểm `jawOpen` và độ mở môi (khoảng cách môi trên–dưới chia cho chiều cao mặt). Có hai ngưỡng: vượt ngưỡng trên thì tính là "mở", xuống dưới ngưỡng dưới mới tính là "đóng". Nhờ vậy rung nhẹ không làm khủng long nhảy liên tục.
- **Cúi đầu**: tính tỉ lệ (mũi − trán) / (cằm − trán) từ các điểm mốc 10, 1, 152. Khi cúi đầu, tỉ lệ này tăng so với lúc hiệu chỉnh.
- **Hiệu năng**:
  - Bản web chạy mô hình trong *Web Worker* (ưu tiên GPU) để game không bị giật. Đo được khoảng 30 khung/s, trễ khoảng 20 ms.
  - Bản Python chạy mô hình ở một luồng riêng.
- **Riêng tư**: ảnh camera chỉ xử lý trên máy của bạn, không gửi đi đâu.

---

## Chạy bản web trên máy

```bash
cd web
python3 -m http.server 8020
```

Mở http://localhost:8020 bằng Chrome, Edge hoặc Safari.
- Trang phải mở qua `localhost` hoặc https. Mở thẳng file `index.html` thì camera không chạy.
- Lần đầu cần có mạng để tải thư viện `@mediapipe/tasks-vision` từ CDN. Mô hình `face_landmarker.task` đã có sẵn trong `web/`.
- Thêm `?ai=cpu` vào cuối link để chạy mô hình bằng CPU thay vì GPU.

Trang GitHub Pages được đăng tự động từ thư mục `web/` (xem `.github/workflows/pages.yml`).

## Chạy bản Python

Cần Python 3.9–3.12, vì MediaPipe chưa hỗ trợ bản mới hơn.

```bash
conda create -n dino-face python=3.11 -y
conda activate dino-face
conda install -c conda-forge pycairo -y   # cài qua conda cho dễ, có sẵn thư viện cairo
pip install -r requirements.txt

python dino_game.py               # webcam mặc định
python dino_game.py --camera 1    # chọn webcam khác
python dino_game.py --scale 1.3   # phóng to cửa sổ
```

Ở menu, bấm `F` để chơi bằng khuôn mặt, `K` để chơi bằng bàn phím, hoặc bấm chuột vào lựa chọn.

Trên macOS cần cho **Terminal** (hoặc VS Code) quyền dùng camera: *System Settings → Privacy & Security → Camera*.

Lựa chọn và kỷ lục lưu trong `settings.json`.

Kiểm tra nhanh không cần mở cửa sổ: `python dino_game.py --selftest thu_muc_anh`. Lệnh này cho bot tự chơi từng màn và lưu ảnh chụp vào thư mục đã cho.

---

## Cấu trúc thư mục

```
├── web/                    # bản trình duyệt
│   ├── index.html, style.css
│   ├── game.js             # vòng lặp game, menu, HUD, âm thanh
│   ├── stages.js           # 6 màn chơi, nền parallax, chướng ngại vật, hiệu ứng
│   ├── dino.js             # vẽ khủng long và 7 bộ trang phục
│   ├── face.js             # điều khiển bằng mặt (há miệng, cúi đầu, hiệu chỉnh)
│   ├── face-worker.js      # chạy MediaPipe trong Web Worker
│   └── face_landmarker.task
├── dino_game.py            # bản Python: vòng lặp, menu, HUD, thanh bên, âm thanh
├── stages.py, dino.py      # màn chơi và nhân vật (cùng thiết kế với bản web)
├── gfx.py                  # các hàm vẽ cairo kiểu Canvas 2D
├── face_control.py         # luồng đọc webcam + MediaPipe
├── face_landmarker.task    # mô hình cho bản Python
└── docs/screenshots/       # ảnh trong README
```

## Công nghệ

| | Bản web | Bản Python |
|---|---|---|
| AI | `@mediapipe/tasks-vision` (WebAssembly + WebGL) | `mediapipe` (Tasks API) |
| Đồ họa | Canvas 2D | pycairo |
| Cửa sổ, âm thanh | HTML, Web Audio | pygame |
| Camera | `getUserMedia` | OpenCV |
