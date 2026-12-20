# Chống lặp, kho ảnh/logo, nhạc nền ứng viên (đề xuất KTE mục A–C, Sếp duyệt 18/12/2026)

## 1. Dấu vân tay từng tập + cổng chống lặp — `scripts/anti_repeat.py`

`episodes/<id>/fingerprint.json`: kiểu mở đầu (`hook_type`: `cau_hoi` · `hieu_lam` · `con_so` · `tinh_huong`, lấy từ
`episode.json` → `"hookType"`), bài nhạc, mã cảnh thân bài (`<type>:<variant>`, bỏ phần mở đầu và phần kết), kiểu
chuyển cảnh, ảnh/video/logo đã dùng (định danh = nhà cung cấp:id hoặc sha1, 2 bản cắt của 1 ảnh gốc là 1 ảnh).

| Luật | Ngưỡng |
|---|---|
| R1 kiểu mở đầu | khác 2 tập liền trước (thiếu `hookType` = trượt) |
| R2 bài nhạc | khác 2 tập liền trước; **chỉ cảnh báo** khi `remotion-app/public/bgm` có < 3 bài (hiện 1 bài) |
| R3 trùng cảnh thân bài | ≤ 50 % với từng tập trong 5 tập gần nhất; ≤ 65 % khi thư viện cảnh mẫu < 12 × 2 |
| R4 ảnh/video minh hoạ | không dùng lại trong 10 tập gần nhất (logo, văn bản luật, giao diện được dùng lại) |
| R5 chuyển cảnh | không quá 2 lần liền cùng kiểu; layout `sections`: `slide_left` cố định khi đổi phần **không tính** |

- Trước render (luồng `make_episode`): `from anti_repeat import fingerprint_from, check` → `check(fingerprint_from(ep, scene))`.
- Sau render: `run_qa` cổng **G20_anti_repeat** (hiện **chỉ cảnh báo**; bật chặn: `ANTI_REPEAT_BLOCKING = True` trong
  `scripts/run_qa.py`). Tập ĐẠT mọi cổng chặn → `run_qa` ghi `fingerprint.json`.
- CLI: `python scripts/anti_repeat.py check|write <id> [--scene …] [--hook …]`.
- Đã có: `ep02_phi_san_don_re` (con_so, 17/12) và `tnt01_thue_nha_thau_la_gi` (hieu_lam, 18/12).

## 2. Kho ảnh/video/logo — `assets/LIBRARY.json` + `scripts/asset_library.py`

59 mục từ `remotion-app/public` (ep02_assets, logos, sample_assets, episodes/*): thẻ (Việt không dấu + Anh), nguồn,
giấy phép, định danh, đã dùng ở tập nào. 15 mục **chưa rõ nguồn** (`usable: false`, `TODO(Sếp)`) — không được lấy cho
tập mới tới khi rõ. Ảnh AI ghi `TODO(Sếp)`: quyền thương mại của mô hình vẽ + 9router.

Thứ tự lấy ảnh 1 ô (Sếp chốt 20/12/2026, tự động trong `scripts/pixabay_media.py`): **kho trước** (`find_for_slot(spec, ep_id)`,
bỏ ảnh đã dùng 10 tập gần, bỏ ảnh AI) → Pixabay + Pexels song song (Pexels chỉ khi có `PEXELS_API_KEY`; thiếu → bỏ qua êm)
→ **nguồn thật trên mạng**: `"webSrc"` (trang chính thức, logo thật, ảnh giao diện thật — bắt buộc ghi `license`) rồi
Wikimedia Commons (chỉ CC0/CC-BY, tự ghi tác giả + giấy phép vào `credits.json`; CC-BY ghi nguồn ở caption) → `fallbackSrc`
→ ảnh AI (gen_image.py, prompt hướng ảnh chụp thật, 1 vật chính rõ, không chữ lạ). Mọi ảnh ứng viên qua nhìn AI trên đúng
phần cắt vào ô (test Che Chữ) rồi vẫn qua kiểm ảnh trong ô (G8). Unsplash, Mixkit (chỉ "Free License") **tải tay vào kho**
rồi `asset_library.py build`. Bộ đệm + song song + trần thời gian: đầu file `scripts/pixabay_media.py`.
Luật nguồn đầy đủ: `sources_policy` trong `assets/LIBRARY.json`.

## 3. Nhạc nền piano nhẹ — ỨNG VIÊN (chưa đưa vào kho, chờ Sếp duyệt)

Yêu cầu: dùng thương mại được trên **cả YouTube và TikTok**. Thư viện âm thanh YouTube chỉ an toàn cho YouTube → loại.
Trước khi đưa vào kho: nghe thử, mở trang từng bài kiểm lại giấy phép, lưu bản chụp/chứng nhận giấy phép vào kho.

| # | Bài | Nguồn | Giấy phép | Ghi chú |
|---|---|---|---|---|
| 1 | Maarten Schellekens — "Contemplation" | [FMA](https://freemusicarchive.org/music/maarten-schellekens/free-soft-piano-music/contemplation) | CC BY 4.0 | piano solo nhẹ; ghi công trong mô tả |
| 2 | Maarten Schellekens — "Echoes of Embrace" | [FMA](https://freemusicarchive.org/music/maarten-schellekens/free-soft-piano-music/echoes-of-embrace) | CC BY (album "Free Soft Piano Music"; kiểm trang bài) | piano ấm |
| 3 | Maarten Schellekens — "Autumn Leaves" | [FMA](https://freemusicarchive.org/music/maarten-schellekens/free-soft-piano-music/autumn-leaves) | CC BY (trang bài ghi CC-BY, ghi tên bài + tác giả) | piano chậm; kiểm nhịp có hợp video 50 s |
| 4 | Maarten Schellekens — "Sax and Piano (free track)" | [FMA](https://freemusicarchive.org/music/maarten-schellekens/public-domain-1/sax-and-piano-free-track) | **CC0** (không cần ghi công) | có sax, không thuần piano |
| 5 | Kevin MacLeod — "Clean Soul" | [incompetech / filmmusic.io #3514](https://incompetech.filmmusic.io/song/3514-clean-soul) | CC BY 4.0, ghi "Kevin MacLeod (incompetech.com)" | chưa xác nhận nhạc cụ là piano — nghe thử trước |

Lưu ý:
- **CC BY** bắt buộc ghi công (tên bài, tác giả, link, giấy phép) ở mô tả YouTube **và** TikTok mỗi tập.
- Album "Free Classical Music" của cùng tác giả ghi **CC BY-NC** → **không** dùng (cấm thương mại). Kiểm từng bài.
- **Pixabay Music**: giấy phép cho dùng thương mại nhưng **không chặn Content ID**; tránh bài có biểu tượng khiên
  (đã đăng ký Content ID), lưu chứng nhận giấy phép từng bài. `TODO(Sếp)`: kiểm lại bài đang dùng
  `bgm/bgm_pixabay_chill_piano.mp3` (chưa có id/chứng nhận trong repo).
