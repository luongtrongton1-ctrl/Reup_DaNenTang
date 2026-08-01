# Hướng Dẫn Quản Lý & Kiểm Tra Cookie (Cookie Guide) 🍪

> **Tonne Studio** ưu tiên **không dùng cookie** khi lấy dữ liệu video công khai. Tuy nhiên, đối với một số nền tảng có cơ chế anti-scraping mạnh (Douyin, Xiaohongshu, Instagram, Facebook), ứng dụng hỗ trợ cơ chế nạp cookie tự động và chuyển đổi định dạng linh hoạt.

---

## 📋 1. Vị Trí Lưu Trữ Cookie

Tất cả các file cookie được quản lý tại thư mục:
`Reup_DaNenTang/cookies/`

| Nền tảng | File Cookie JSON (Gốc) | File Netscape TXT (yt-dlp) | Trạng thái sử dụng |
|----------|------------------------|---------------------------|-------------------|
| **TikTok** | `cookies/tiktok.json` | `cookies/tiktok_netscape.txt` | Dùng khi api oembed/scraping thất bại |
| **Douyin** | `cookies/douyin.json` | `cookies/douyin_netscape.txt` | Bắt buộc để vượt captcha đăng nhập |
| **Xiaohongshu** | `cookies/rednote.json` | `cookies/rednote_netscape.txt` | Bắt buộc để gọi Web API lấy link HD |
| **Instagram** | `cookies/instagram.json` | `cookies/instagram_netscape.txt` | Bắt buộc cho Reels/Post riêng tư/hạn chế |
| **Facebook** | `cookies/facebook.json` | `cookies/facebook_netscape.txt` | Bắt buộc cho video chất lượng HD/Private |

---

## 🔄 2. Cơ Chế Tự Động Chuyển Đổi (CookieManager)

Module `services/cookie_manager.py` đảm nhận các công việc:

1. **Đọc Cookie JSON (Format từ extension Get cookies.txt / EditThisCookie)**:
   ```json
   [
     {
       "domain": ".douyin.com",
       "name": "sessionid",
       "value": "xxxxxx",
       "path": "/",
       "secure": true,
       "expirationDate": 1780000000
     }
   ]
   ```

2. **Chuyển đổi sang Netscape HTTP Cookie Format (dùng cho yt-dlp)**:
   ```text
   # Netscape HTTP Cookie File
   # This is a generated file! Do not edit.
   .douyin.com	TRUE	/	TRUE	1780000000	sessionid	xxxxxx
   ```

3. **Tạo Header Cookie Dict (dùng cho requests API)**:
   `{'sessionid': 'xxxxxx', ...}`

---

## 🧪 3. Hướng Dẫn Import & Kiểm Tra Cookie Mới

### Cách 1: Nạp thủ công vào thư mục dự án
1. Cài đặt Extension **Get cookies.txt LOCALLY** hoặc **EditThisCookie** trên trình duyệt Chrome/Edge.
2. Đăng nhập tài khoản trên nền tảng mong muốn (ví dụ: `douyin.com`).
3. Export cookie dưới dạng **JSON**.
4. Đổi tên file tương ứng (ví dụ: `douyin.json`) và chép vào thư mục `Reup_DaNenTang/cookies/`.
5. Khi khởi chạy app, `CookieManager` sẽ tự động tạo bản `_netscape.txt` tương ứng.

### Cách 2: Tự động copy từ gốc dự án
Khi ứng dụng khởi động (`main.py`), nó sẽ tự động kiểm tra các file cookie có tên mặc định tại thư mục gốc:
- `tiktok_cookies.JSON` → `cookies/tiktok.json`
- `cookie douyin.txt` → `cookies/douyin.json`
- `cookie instagram.txt` → `cookies/instagram.json`

---

## ⚠️ 4. Các Lỗi Cookie Thường Gặp & Cách Khắc Phục

| Hiện tượng | Nguyên nhân | Cách xử lý |
|------------|-------------|------------|
| `ERROR: Unable to extract webpage video data` | Cookie bị hết hạn / Session invalidated | Đăng nhập lại trên browser và export cookie JSON mới |
| `HTTP Error 403: Forbidden` | IP bị chặn hoặc thiếu cookie `sessionid_ss` / `passport_csrf_token` | Cập nhật cookie mới bao gồm đầy đủ domain cookies |
| Video chỉ tải được bản 360p/480p | Chưa gửi cookie đăng nhập tài khoản HD | Import cookie của tài khoản đã đăng nhập |
