# AGENTS.md — Sổ Tay Vận Hành Xưởng Video Linh Vật 2D (v3.5)

> Sếp duyệt đúng 2 lần: **duyệt lời** (khoá lời) và **duyệt trước khi đăng** (chốt 23/12/2026); giữa hai lần đó máy tự chạy, cổng máy vẫn chặn.
> Quy trình 6 bước + 6 cổng ĐẠT/LOẠI (v3.8 repo gốc `467b343`, Sếp giao 18/12/2026): `docs/QUY_TRINH_CHUAN.md` mục 1. Lịch sử chống lặp do máy đọc và ghi ngoài git (`docs/CHONG_LAP_VA_KHO.md`; không lặp hook/chuỗi cảnh/dáng cú); docs trong repo không ghi tên hay mã tập; logo thật: `scripts/fetch_logo.py`.
> **Tập mới dùng khuôn v6** (`--khuon v6`, [`docs/KHUON_V6.md`](docs/KHUON_V6.md), Sếp duyệt 22/12/2026): gõ búa cuối là signature, 18 % đáy sạch, thêm **bước tạo asset theo tập**: máy tự kiểm đạt thì chạy tiếp sang dựng, không chờ duyệt; tờ asset để xem lại; trượt thì dừng.
> Mọi AI Agent khi tiếp nhận repo này **BẮT BUỘC đọc file này + [`docs/QUY_TRINH_CHUAN.md`](docs/QUY_TRINH_CHUAN.md) (quy trình chuẩn dựng 1 tập — tài liệu thắng khi có mâu thuẫn) trước khi làm việc**.
> Chấm độc lập: [`docs/RUBRIC_CHECKER.md`](docs/RUBRIC_CHECKER.md). Điều phối nhiều tập song song (lô, làn, cổng Sếp): [`docs/DIEU_PHOI_NHIEU_TAP.md`](docs/DIEU_PHOI_NHIEU_TAP.md).
> Tham khảo thêm: `docs/PRODUCTION_RULES.md`, `docs/DECISION_MATRIX.md`.

## 1. Quy tắc Cốt lõi
1. **Không vừa làm vừa tự duyệt:** Luôn tách rõ bước **Làm (Maker)** và bước **Kiểm duyệt độc lập (Checker/QA)**.
2. **Mọi tập mới chỉ thay dữ liệu, không phá vỡ khung chuẩn:** Giữ nguyên bố cục 3 tầng tỷ lệ Facebook Reels, bảng màu giấy kem ô ly `#F5F1E8`, màu nhấn cam đất `#CC6B49`, chuẩn màu `bt709`.
   - **Luật nhạc chung, mọi khuôn (Sếp chốt 24/12/2026, `docs/PRODUCTION_RULES.md` mục 7; số ở `config/bang_so.json`; cổng `scripts/qa_nhac.py` chặn FINAL):** chỉ dùng 10 bài trong `assets/kho/nhac.json` (mp3 ngoài git: `scripts/nhac.py`) · mỗi tập một bài đúng không khí, khác 3 tập gần nhất, và một đoạn phù hợp · giọng là mốc: riêng giọng `-14.5 LUFS`, nhạc `= 20%` giọng (`-14 dB`), đều cả bài · nhạc lặng đúng lúc búa gõ, theo vị trí búa thực tế.
3. **Tuyệt đối không dùng ảnh dính chữ tiếng Anh hoặc ảnh lệch ngữ cảnh** (ví dụ: nói "Shop mặt phố" phải là ảnh cửa hàng mặt phố; nói "Sàn online" phải là ảnh điện thoại mở ứng dụng mua sắm, hiển thị trọn khung không cắt mất nút giỏ hàng).

## 2. Quy trình 6 Khâu Chuẩn
> Khâu 1–2 (chủ đề, kịch bản) là phần **TẠM**, chưa phải luật — Sếp sẽ còn thay đổi. Từ `episode.json` đã duyệt trở đi (Khâu 3–6) làm **đúng theo `docs/QUY_TRINH_CHUAN.md`** (K3–K6).

- **Khâu 1 — Chốt Chủ đề & Cấu trúc:** Xác định mục tiêu video + chủ đề + khung mở đầu đối lập (`VS`) và `3–4` mảnh ghép cốt lõi. *(Nếu là chủ đề Pháp lý / Thuế: bắt buộc kiểm chứng mọi con số, điều luật & nghị định hiện hành với người dùng trước khi viết kịch bản.)*
- **Khâu 2 — Lời thuyết minh (mỗi tập 1 lời):**
  - Dùng kho công thức mở đầu & luật khử văn AI tại `docs/VIRAL_HOOKS_AND_HUMANIZER.md` để viết **1 lời thuyết minh**. Làm **3 bản hook** khác đòn tâm lý *(Nỗi đau · Đảo ngược niềm tin · So sánh số liệu trực diện)*, chỉ khác nhau ở 3 giây đầu.
  - Chạy `python scripts/script_lint.py <file_kich_ban.txt>` ước lượng độ dài video theo tốc độ đọc **đo thật** của giọng VieNeu (`config/voice_profile.json`, 4,46 tiếng/giây; mục tiêu `45–60 giây` — độ dài thật được đo lại sau khi đọc, ngoài khung thì dừng, trừ tập có `ngoaiLe` theo `docs/LUONG_MOT_LENH.md`), câu ngắn dễ đọc (`7–12 từ`, câu cuối `≤ 14`; `15–20 câu`), 0 từ sáo mùi văn AI.
  - Lời phải đạt lint `≥ 85/100` và qua C0 rồi mới trình Sếp duyệt.
  - Luồng một lệnh (item 37, Sếp chốt 20/12/2026): `make_episode.py` viết **lời thuyết minh** trước (Opus Med → lọc văn phong → C0 Neon trên lời) → `episodes/<id>/narration.md` → dừng chờ Sếp duyệt lời (`--approve-narration`, khoá sha) — lần duyệt 1/2, lần 2 là trước khi đăng; kịch bản (cảnh, thẻ, ảnh) chạy tự động từ lời khoá, lệch 1 chữ là chặn. Chi tiết `docs/LUONG_MOT_LENH.md`.
- **Khâu 3–5 — Giọng, ảnh, dựng, cổng tự động, chấm độc lập:** làm theo `docs/QUY_TRINH_CHUAN.md` (mục 1–6):
  - `episode.json` **schema 2**: hình theo **từng câu**, mọi thẻ/ô/VS neo vào **chữ trong giọng** (`"at"`), ô ảnh khai báo `aspect` + `meaning` + `forbid`.
  - Ảnh: `scripts/gen_image.py` (ảnh AI theo ý câu + điều cấm + tỷ lệ ô); 0% người, 0% watermark, 0% chữ tiếng Anh. Linh vật: `remotion-app/public/mascot*` (dáng dùng được ở khuôn v6: `python scripts/khuon6.py bang`) (đổi linh vật: `docs/CUSTOM_MASCOT_GUIDE.md`).
  - Biểu cảm linh vật **BẮT BUỘC khớp ngữ cảnh câu nói** (cổng G5c). **Khuôn v6:** chọn dáng trong bảng tra `python scripts/khuon6.py bang`; 6 dáng `curious, pointing, shocked, magnifier, eureka, sign` **đã ẩn ở khuôn v6** (Sếp chốt 23/12/2026; ảnh vẫn giữ, chỉ khuôn cũ dùng), `--validate` chặn. **Khuôn cũ:** khẳng định → `pointing` *(CẤM `curious` trên câu khẳng định)*; đối lập gây sốc → `shocked`; câu hỏi → `curious`; soi số → `magnifier`; giải pháp → `eureka`; kêu gọi bình luận → `sign`.
    Kho cú 12/12 của repo gốc v3.8 (khuôn cũ) (24 ảnh mỏ vẽ tay, thêm `warning` cảnh báo rủi ro, `gavel` chốt luật, `book` trích luật, `thumbsup` khuyên làm, `sad` lỗ vốn, `celebrate` thành công): 12/12 cặp mỏ đạt.
  - Chạy `python scripts/build_episode.py episodes/<episode_id>/episode.json` — giọng 1 phiên, từng câu 3 bản (2 mô hình Whisper chọn bản đúng 100 % chữ), nhép mỏ librosa RMS (bỏ Rhubarb), ghép cảnh theo giọng, render Full HD 1 lần, trộn nhạc, **6 cổng ĐẠT/LOẠI chặn FINAL** (kỹ thuật phát sóng · nhép mỏ · cặp mỏ · dáng khớp câu · không trùng ảnh · giọng đúng chữ) + cổng nhạc và mức giọng; mọi kiểm khác chỉ cảnh báo (`docs/QUY_TRINH_CHUAN.md` mục 3). Trước khi dựng Full HD: `--stills` ra ảnh tĩnh mỗi câu + MP3 để người làm soát, không phải lần duyệt của Sếp. Trước khi dựng: **soát kịch bản C0** bởi 1 worker độc lập (`scripts/script_review.py`, `docs/VIENEU_TU_KHO.md`) — chưa QUA thì không dựng.
  - Maker **không tự chấm**; Checker khác chấm theo `docs/RUBRIC_CHECKER.md` (mở `qc/qc_contact_30.jpg` + xem trọn video).
- **Khâu 6 — Bàn giao & Gói đăng bài:** Xuất kèm Tiêu đề bìa, Caption, Hashtag và Bình luận ghim. **Sếp duyệt video trước khi đăng** (lần duyệt 2/2, mọi tập kể cả tập Đỏ).
