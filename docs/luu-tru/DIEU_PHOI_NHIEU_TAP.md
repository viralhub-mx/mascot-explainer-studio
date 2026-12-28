> **Lưu trữ 27/12/2026: trang này không còn hiệu lực**, chỉ để tra lịch sử. Quy trình đang dùng: [`docs/QUY_TRINH_CHUAN.md`](../QUY_TRINH_CHUAN.md).

# Điều phối nhiều tập song song — kênh Kiến thức Ecom

Sếp duyệt 17/12/2026. Phần này là lớp điều phối, nằm TRÊN các bước kỹ thuật trong một tập ([`docs/QUY_TRINH_CHUAN.md`](../QUY_TRINH_CHUAN.md)).

> **Lưu ý (Sếp, 17/12/2026):** phần **K0–K2 (chủ đề, nghiên cứu, kịch bản) là TẠM, chưa phải luật** — kịch bản sẽ còn thay đổi.
> Quy trình chuẩn chỉ chốt luồng dựng video từ `episode.json` đã duyệt trở đi (K3–K6).

## 1. Nguyên tắc (rút từ lỗi đã gặp)

| Lỗi đã gặp | Luật |
|---|---|
| Khuôn dựng đóng cứng theo một tập | Bộ máy (`scripts/`, `remotion-app/`) chỉ sửa ở luồng Bộ máy, qua PR. Tập chỉ sửa `episodes/<id>/`. |
| Ảnh AI ngược ý câu, bị cắt mất nội dung | Mỗi câu một hình; kiểm hình SAU khi đặt vào khung, so với câu. |
| Lint đoán 3,3 từ/giây, VieNeu đọc ~4 từ/giây | Độ dài lấy từ âm thanh thật. |
| VieNeu đọc sai (ngành→nành, gộp→gục, thủ→thu) | Từ điển phát âm + 3 bản/câu + Whisper chọn bản đúng. |
| Người làm tự chấm đạt | Checker độc lập (agent khác, rubric riêng); cổng tự động chặn xuất bản. |
| Số tách khỏi dấu % | Cổng tự động kiểm số kèm đơn vị. |
| Mỏ cú cắt dán lệch | Giữ bộ cặp mỏ + `scripts/mascot_pair_qc.py`. |
| Phí sàn lấy từ báo | Thuế/phí/chính sách phải có nguồn cấp 1 (trang chính thức). Thiếu thì `TODO(Sếp)`, tập dừng ở cổng. |

Mặc định Sếp đã chốt: giọng Quoc Thinh, dự phòng Hải Đăng ([`GIONG_DOC.md`](../GIONG_DOC.md)), cú luật sư có sẵn của repo, ảnh AI trước (Pexels sau), lời mời cuối ở bình luận ghim, ảnh chụp có nguồn và không logo sàn.

## 2. Vai trò

- **Sếp:** chọn chủ đề (cổng A) và duyệt đúng 2 lần mỗi tập (chốt 23/12/2026): cổng B duyệt lời theo lô, cổng C duyệt video trước khi đăng.
- **Điều phối (bot Obama - JNT):** chia lô, giao worker, giữ bảng tiến độ, gom câu hỏi, báo cáo. Không tự viết code.
- **Maker:** mỗi worker một làn (nghiên cứu+kịch bản, hoặc tài nguyên+dựng).
- **Checker:** chỉ chấm, không sửa; agent khác Maker (ví dụ Gemini qua `qc`); rubric riêng.
- **Luồng Bộ máy:** một worker duy nhất được sửa khuôn dựng/script; mọi thay đổi qua PR.
- **Tập mức Đỏ** (thuế, pháp lý, dịch vụ/phí JNT): vẫn qua đủ cổng máy và Sếp duyệt trước khi đăng như mọi tập. Không còn bước JNT duyệt riêng (Sếp bỏ 23/12/2026).

## 3. Dòng chảy một tập: 7 khâu, chọn chủ đề + 2 lần duyệt

```
K0 Kho chủ đề ─► [CỔNG A] ─► K1 Nghiên cứu + nguồn ─► K2 Lời ─► [CỔNG B: Sếp duyệt lời]
   ─► K3 Giọng + ảnh ─► K4 Dựng ─► K5 Chấm độc lập ─► K6 Gói đăng ─► [CỔNG C: Sếp duyệt trước khi đăng] ─► Lên lịch
```

| Khâu | Việc | Đầu ra | Điều kiện qua |
|---|---|---|---|
| K0 | 15–20 chủ đề/tuần từ tin sàn, câu hỏi thật của khách, tập chạy tốt; gắn Xanh/Vàng/Đỏ | Danh sách chủ đề | Cổng A: Sếp duyệt 1 lần/tuần |
| K1 | Tách khẳng định, tìm nguồn cấp 1, ghi link + ngày | nguồn trong `episodes/<id>/BRIEF.md` | Mọi con số có nguồn |
| K2 | Viết lời (`docs/VIET_LOI.md`), C0, đối chiếu nguồn gốc; đọc nháp đo độ dài thật (Quoc Thinh tốn credit mỗi lời mới; đọc xong có bộ đệm) (ưu tiên 45–60 s, dưới 120 s; `config/bang_so.json`) | `episodes/<id>/episode.json` (schema 2) + bản đọc nháp | Lint đạt, độ dài thật trong khung. Cổng B: Sếp duyệt lời cả lô |
| K3 | Giọng: Quoc Thinh đọc một lượt là dùng; Hải Đăng: từ điển, 3 bản/câu, Whisper chọn. Ảnh: 1 hình/câu, kiểm trong khung | `voice.mp3`, `timings.json`, `outputs/<id>/_work/voice_report.json`, ảnh (`scripts/gen_image.py`, kiểm bằng `scripts/image_check.py`) | Hải Đăng: Whisper khớp ≥ ngưỡng; ảnh khớp ý câu |
| K4 | `scripts/build_episode.py` với phiên bản bộ máy đã khoá của lô | `outputs/<id>/<id>-FINAL.mp4` (chỉ khi qua cổng G1–G8), `outputs/<id>/qc/` | bt709, ~-14,5 LUFS, mỏ 6/6 |
| K5 | Checker chấm: sự thật, tuân thủ, hình, tiếng, chữ, thẻ trống, số có đơn vị | `outputs/<id>/qc/qc_report.md` (rubric `docs/RUBRIC_CHECKER.md`) | Tối đa 3 lần; trượt lần 3 → Cần Sếp xử lý |
| K6 | Tiêu đề, caption, hashtag, bình luận ghim (link group FB + Zalo) | `outputs/<id>/PUBLISH.md` | Cổng C: Sếp duyệt trước khi đăng, mọi tập kể cả tập Đỏ |

## 4. Song song: lô và làn

- **Một lô = 5–7 tập = một Ma_viec** (`init-job p02-jnt --nguoi Sep`). Một slot máy chạy được trọn lô. Kết quả ghi `data/p02-jnt/<Ma_viec>/<episode_id>/`, không ghi vào repo.
- Làn trên M4 (10 nhân, 16 GB):

| Làn | Song song | Lý do |
|---|---|---|
| K0–K2 | 3–4 worker | Việc của model, nhẹ CPU |
| K3 giọng Hải Đăng (VieNeu) | 1 (khoá) | CPU nặng |
| K3 giọng Quoc Thinh (ElevenLabs) | 1 (khoá) | tránh trả tiền hai lần cho một bài |
| K3 ảnh AI | 2–3 | Gọi dịch vụ ngoài |
| K4 dựng | 1 (khoá) | Remotion ăn hết CPU |
| K5 chấm | 2 | Nhẹ |

- Dây chuyền gối nhau: tập A dựng, tập B làm giọng, tập C–E viết kịch bản. Một lô 7 tập ~1 ngày làm việc + thời gian chờ duyệt.
- **Chống giẫm chân:** mỗi lô khoá một sha bộ máy; bộ máy đổi thì lô sau mới dùng. Lỗi bộ máy phát hiện giữa lô: không vá tại chỗ, ghi vào hàng chờ luồng Bộ máy; tập đó chờ hoặc dựng lại sau khi bản sửa được duyệt.

## 5. Theo dõi và báo cáo

- Bảng tiến độ: mỗi tập 1 dòng (mã tập, chủ đề, mức, khâu, điểm chấm, số lần trượt, link). Khi dự án active: Sheet, chỉ ghi qua `sheet-set`.
- Mục theo dõi Orca: mỗi lô 1 mục; câu hỏi gom 1 lần, có nút chọn.
- Chỉ báo Sếp khi đến cổng, khi trượt lần 3, hoặc khi lỗi bộ máy.
- Lỗi mới ghi `data/p02-jnt/_lessons-inbox/`; cuối tuần gom thành PR sửa luật/rubric.
- Sếp duyệt mọi video trước khi đăng (chốt 23/12/2026).

## 6. Nhịp tuần

- Thứ 2: Cổng A; lô 1 vào K1–K2.
- Thứ 3: Cổng B lô 1; lô 1 vào K3–K5; lô 2 vào K1–K2.
- Thứ 4–5: Cổng C lô 1, lên lịch; lô 2 tiếp.
- Thứ 6: báo cáo tuần cho JNT, gom bài học.
