# Tonne Studio 🌿

> **Tonne Studio** là ứng dụng Desktop đa năng giúp tải video từ nhiều nền tảng (TikTok, Douyin, Xiaohongshu, Instagram, Facebook), tự động phiên dịch phụ đề (SRT) và lồng tiếng (Dubbing) bằng AI.

---

## 🌟 Tính Năng Nổi Bật

### 1. 📥 Tải Video Đa Nền Tảng (Multi-Platform Downloader)
- **TikTok**: Tải video không watermark, thông tin tác giả, lượt xem, thả tim, bình luận.
- **Douyin (抖音)**: Hỗ trợ link rút gọn share, giải mã URL gốc và tải video chất lượng cao.
- **Xiaohongshu (小红书 / RedNote)**: Phân tích bài viết, tải video/hình ảnh gốc không watermark.
- **Instagram**: Tải Reels, Posts, IGTV với chất lượng tối đa.
- **Facebook**: Tải Facebook Watch, Reels, video công khai/riêng tư.
- **Quick Download**: Tự động nhận diện nền tảng từ bất kỳ URL nào được dán vào.

### 2. 🎙️ Phiên Dịch & Lồng Tiếng AI (Transcribe, Translate & Dub)
- **Speech-to-Text (Whisper AI)**: Tự động trích xuất âm thanh từ video và tạo file phụ đề chuẩn `.srt` với timestamp theo từng mili-giây.
- **Auto-Translate**: Dịch phụ đề đa ngôn ngữ (Tiếng Việt, Tiếng Anh, Tiếng Trung, Nhật, Hàn...).
- **AI Dubbing (Edge TTS)**: Tạo giọng đọc thuyết minh tự nhiên (giọng Việt Nam, Anh, Trung) và tự động trộn (audio mixing) đè lên bản nhạc nền của video cũ bằng FFmpeg.
- **Subtitle Burn-in**: Tùy chọn ép trực tiếp phụ đề dịch vào khung hình video xuất ra.

### 3. 🎨 Giao Diện Sage Green Minimalist
- Thiết kế chuẩn **Sage Green Pastel System**: Nền `#E8EEE0`, card `#DCE5D0`, accent cream `#F3ECD2`.
- **Bo góc mềm mại**: Card 16-24px, Button/Input 14px.
- **Nested Card Depth**: Phân tầng độ sâu bằng màu nền pastel (không border, không shadow, không gradient gắt).
- **Hỗ trợ Dark/Light Theme**: Tự động thích ứng môi trường làm việc, tông màu tối dạng Forest Green dịu mắt.
- **Đa ngôn ngữ (i18n)**: Chuyển đổi tức thì giữa Tiếng Việt và Tiếng Anh.

---

## 🏗️ Kiến Trúc Hệ Thống

```mermaid
graph TB
    subgraph Frontend ["Frontend (HTML5 / Vanilla CSS / JS)"]
        UI[index.html - SPA Shell]
        CSS[CSS Design Tokens & Pages Layout]
        JS[Downloader & Transcriber Controllers]
    end

    subgraph Bridge ["Python pywebview Bridge"]
        API[api/bridge.py - StudioAPI]
    end

    subgraph CoreServices ["Backend Engine (Python 3.9+)"]
        DL[Downloader Services: yt-dlp & requests]
        CK[CookieManager: Netscape & JSON]
        WH[Transcriber: faster-whisper]
        TR[Translator: deep-translator]
        DB[Dubber: edge-tts & FFmpeg]
    end

    Frontend <-->|pywebview JS API| API
    API --> DL & WH & TR & DB
    DL --> CK
```

---

## 🛠️ Cấu Trúc Thư Mục Dự Án

```
Reup_DaNenTang/
├── main.py                   # Entry point ứng dụng pywebview & setup FFmpeg
├── requirements.txt          # Danh sách thư viện Python phụ thuộc
├── README.md                 # Tài liệu hướng dẫn sử dụng & tổng quan dự án
├── DESIGN.md                 # Tài liệu hệ thống thiết kế (Design System Spec)
├── api/
│   └── bridge.py             # Cầu nối giữa Frontend JS và Backend Python (StudioAPI)
├── services/
│   ├── base_downloader.py    # Class cơ sở cho các downloader
│   ├── tiktok_downloader.py  # Xử lý bóc tách & tải TikTok
│   ├── douyin_downloader.py  # Xử lý bóc tách & tải Douyin
│   ├── rednote_downloader.py # Xử lý bóc tách & tải Xiaohongshu
│   ├── instagram_downloader.py# Xử lý bóc tách & tải Instagram
│   ├── facebook_downloader.py # Xử lý bóc tách & tải Facebook
│   ├── cookie_manager.py     # Quản lý & chuyển đổi cookie JSON / Netscape
│   ├── transcriber.py        # Trích xuất âm thanh & nhận diện giọng nói (Whisper)
│   ├── translator.py         # Dịch file phụ đề SRT
│   └── dubber.py             # Tạo giọng đọc TTS & trộn âm thanh với FFmpeg
├── cookies/                  # Thư mục lưu trữ cookie theo từng nền tảng
│   ├── tiktok.json
│   ├── douyin.json
│   └── ...
└── web/                      # Giao diện người dùng (Single Page Application)
    ├── index.html            # Cấu trúc UI chính
    ├── css/
    │   ├── variables.css     # Design tokens (màu sắc, font, spacing)
    │   ├── base.css          # Reset CSS & typography
    │   ├── components.css    # Buttons, Inputs, Cards, Progress Bar, Toast
    │   └── pages.css         # Sidebar, Topbar, Dashboard, Form layout
    └── js/
        ├── app.js            # Khởi tạo ứng dụng & lắng nghe sự kiện
        ├── downloader.js     # Điều khiển luồng tải video & render kết quả
        ├── transcriber.js    # Điều khiển luồng phiên dịch & lồng tiếng
        ├── router.js         # Quản lý chuyển đổi các Tab
        ├── i18n.js           # Xử lý đa ngôn ngữ Việt / Anh
        ├── theme.js          # Xử lý đổi giao diện Sáng / Tối
        └── utils.js          # Các hàm tiện ích (Toast, Format Size, Time...)
```

---

## 🚀 Hướng Dẫn Cài Đặt & Chạy App

### 1. Yêu cầu hệ thống
- **Python**: phiên bản 3.9 trở lên.
- **FFmpeg**: Đã được tự động tích hợp thông qua gói `imageio-ffmpeg` (ứng dụng sẽ tự động tạo symlink binary chuẩn khi khởi động).

### 2. Cài đặt các thư viện phụ thuộc
Mở Terminal tại thư mục dự án và chạy:

```bash
pip install -r requirements.txt
```

Các thư viện chính bao gồm:
- `pywebview`: Tạo cửa sổ ứng dụng desktop bằng web technology.
- `yt-dlp`: Bóc tách và tải video từ hàng nghìn website.
- `faster-whisper`: Nhận dạng giọng nói siêu nhanh bằng AI.
- `deep-translator`: Dịch thuật văn bản.
- `edge-tts`: Tạo giọng đọc truyền cảm từ Microsoft Edge TTS.
- `imageio-ffmpeg`: Cung cấp file thực thi FFmpeg cho việc cắt/ghép video và âm thanh.

### 3. Khởi chạy ứng dụng

```bash
python3 main.py
```

### 4. Đóng gói native với Nuitka

```bash
# macOS → dist/TonneStudio.app
./build.sh
```

```bat
:: Windows → dist\TonneStudio.dist\TonneStudio.exe
build.bat
```

Hai bản build đóng kèm pywebview, frontend, FFmpeg và các dependency runtime.
Cookie thật không được đưa vào artifact; bản đóng gói lưu cookie trong thư mục
dữ liệu riêng của người dùng. Xem [BUILDING.md](BUILDING.md) để biết yêu cầu
compiler, kiến trúc CPU và quy trình ký/notarize.

---

## 📖 Hướng Dẫn Sử Dụng Chi Tiết

### 1. Tải Video
1. Chọn tab nền tảng tương ứng (TikTok, Douyin, Xiaohongshu, Instagram, Facebook) hoặc tab **Tổng quan (Quick Download)**.
2. Dán đường dẫn (URL) video hoặc bài viết vào ô tìm kiếm.
3. Bấm **Phân tích (Fetch)**: App sẽ thu thập thumbnail, tiêu đề, tác giả, chỉ số tương tác.
4. Bấm **Tải xuống**: Video sẽ được lưu mặc định vào thư mục `~/Downloads/StudioDownloader/{platform}/`.

### 2. Phiên Dịch & Lồng Tiếng AI
1. Chuyển sang tab **Phiên dịch & Lồng tiếng**.
2. **Bước 1**: Bấm nút **Chọn video** để chọn file video trên máy của bạn.
3. **Bước 2**: Chọn **Ngôn ngữ gốc** (ví dụ: Chinese / English) và **Ngôn ngữ đích** (ví dụ: Tiếng Việt).
4. **Bước 3**: 
   - Bấm **Chỉ phiên dịch (SRT)**: Xuất ra file phụ đề dịch `.srt`.
   - Bấm **Phiên dịch + Lồng tiếng**: Xuất ra video hoàn chỉnh với giọng đọc thuyết minh tiếng Việt và phụ đề ép trên màn hình.

### 3. Cài Đặt (Settings)
- Thay đổi thư mục lưu video tải xuống.
- Tùy chỉnh mô hình Whisper (`tiny`, `base`, `small`, `medium`) tùy theo cấu hình máy tính.
- Tùy chỉnh số lượng luồng tải đồng thời.
- Kiểm tra trạng thái cookie riêng cho TikTok, Douyin, Xiaohongshu, Instagram
  và Facebook.
- Nhập trực tiếp cookie dạng JSON (browser export) hoặc Netscape TXT cho từng
  nền tảng. Ứng dụng kiểm tra định dạng, hạn dùng và tên miền trước khi lưu,
  đồng thời nạp lại downloader mà không cần khởi động lại.

> Kiểm tra cookie trong Cài đặt là kiểm tra cục bộ về cấu trúc, tên miền và hạn
> dùng. Trạng thái đăng nhập thực tế vẫn được nền tảng xác nhận khi bạn phân tích
> hoặc tải nội dung.

---

## 🛡️ Giấy Phép & Tuyên Bố Miễn Trừ
Dự án được xây dựng cho mục đích học tập và phục vụ công việc sáng tạo nội dung cá nhân. Vui lòng tuân thủ điều khoản dịch vụ và bản quyền của từng nền tảng khi tải xuống nội dung.
