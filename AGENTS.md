# AGENTS.md — Sổ Tay Vận Hành Xưởng Video Linh Vật 2D (v3.5)

> Mọi AI Agent khi tiếp nhận repo này **BẮT BUỘC đọc file này + `docs/PRODUCTION_RULES.md` + `docs/DECISION_MATRIX.md` trước khi làm việc**.

## 1. Quy tắc Cốt lõi
1. **Không vừa làm vừa tự duyệt:** Luôn tách rõ bước **Làm (Maker)** và bước **Kiểm duyệt độc lập (Checker/QA)**.
2. **Mọi tập mới chỉ thay dữ liệu, không phá vỡ khung chuẩn:** Giữ nguyên bố cục 3 tầng tỷ lệ Facebook Reels, bảng màu giấy kem ô ly `#F5F1E8`, màu nhấn cam đất `#CC6B49`, nhạc nền đều `= 20%` giọng đọc, chuẩn màu `bt709` và `-14.5 LUFS`.
3. **Tuyệt đối không dùng ảnh dính chữ tiếng Anh hoặc ảnh lệch ngữ cảnh** (ví dụ: nói "Shop mặt phố" phải là ảnh cửa hàng mặt phố; nói "Sàn online" phải là ảnh điện thoại mở ứng dụng mua sắm, hiển thị trọn khung không cắt mất nút giỏ hàng).

## 2. Quy trình 6 Khâu Chuẩn
- **Khâu 1 — Chốt Chủ đề & Cấu trúc:** Xác định mục tiêu video + chủ đề + khung mở đầu đối lập (`VS`) và `3–4` mảnh ghép cốt lõi. *(Nếu là chủ đề Pháp lý / Thuế: bắt buộc kiểm chứng mọi con số, điều luật & nghị định hiện hành với người dùng trước khi viết kịch bản.)*
- **Khâu 2 — Đấu trường Kịch bản 3 Góc độ:**
  - Dùng kho công thức mở đầu & luật khử văn AI tại `docs/VIRAL_HOOKS_AND_HUMANIZER.md` để viết nhanh **3 phương án** khác đòn tâm lý *(Nỗi đau · Đảo ngược niềm tin · So sánh số liệu trực diện)*.
  - Chạy `python scripts/script_lint.py <file_kich_ban.txt>` kiểm cứng độ dài (`145–185 từ` cho `45–55 giây`), câu ngắn dễ đọc (`≤ 22 từ`), 0 từ sáo mùi văn AI.
  - Chọn **1 bản Vô địch (`≥ 85/100`)** trình người dùng duyệt trước khi dựng.
- **Khâu 3 — Chuẩn bị 100% Tài nguyên (Asset Pack):**
  - Hình ảnh: Chọn theo `docs/DECISION_MATRIX.md` (có thể dùng `scripts/fetch_media.py` lọc ảnh đúng tông màu từ Pexels/Pixabay), đảm bảo 0% hình người, 0% watermark, 0% chữ tiếng Anh thừa, logo thương hiệu đúng tỷ lệ ngang (không lặp chữ).
  - Linh vật: Dùng bộ 6 dáng mặc định trong `remotion-app/public/mascot/` (hoặc chạy `python scripts/prepare_mascot.py --sheets <thư_mục_6_sheet>` nếu đổi linh vật mới — xem `docs/CUSTOM_MASCOT_GUIDE.md`).
  - Biểu cảm linh vật **BẮT BUỘC khớp ngữ cảnh câu nói**:
    - Câu khẳng định mở đầu → `pointing` *(CẤM dùng `curious` dấu `?` trên câu khẳng định!)*.
    - Câu đối lập gây sốc → `shocked` (`!!`).
    - Câu hỏi → `curious` (`?`).
    - Soi số liệu/chi phí → `magnifier`.
    - Đưa giải pháp/đáp án → `eureka` (bóng đèn 💡).
    - Câu kêu gọi bình luận cuối → `sign` (giơ bảng `"Đến lượt bạn!"`).
- **Khâu 4 — Dựng hình & Đóng gói tự động:**
  - Ghi toàn bộ nội dung tập mới vào `episodes/<episode_id>/episode.json`.
  - Chạy `python scripts/build_episode.py episodes/<episode_id>/episode.json` (tự động tạo giọng `VieNeu-TTS`, chạy `Rhubarb Lip Sync`, chạy `librosa`, render Remotion, trộn nhạc nền chuẩn 20% đều, đóng gói `bt709` + `-14.5 LUFS`).
- **Khâu 5 — Kiểm duyệt 2 lớp bắt buộc (QA):**
  - Trực tiếp mở xem **cả 2 ảnh** do `scripts/run_qa.py` xuất ra:
    1. `qc_sheet_9grid.jpg` (lưới 9 khung hình toàn cảnh).
    2. `qc_closeup_1x1.jpg` (ảnh phóng to 1:1 mặt linh vật, mỏ đóng/mở & bảng chữ).
  - Nếu có bất kỳ lỗi nào (trống giữa quá 0.5s, ảnh cắt chủ thể, sai biểu cảm, lệch chữ bảng) → sửa ngay trong `episode.json` rồi chạy lại trước khi gửi người dùng.
- **Khâu 6 — Bàn giao & Gói đăng bài:** Xuất kèm Tiêu đề bìa, Caption, Hashtag và Bình luận ghim.
