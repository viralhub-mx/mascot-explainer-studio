# 10 LUẬT CỨNG SẢN XUẤT — MASCOT EXPLAINER STUDIO

Mọi tập video xuất từ xưởng đều **BẮT BUỘC tuân thủ cứng 10 thông số đã kiểm chứng thực tế** dưới đây.
Quy trình làm và các cổng tự động kiểm những thông số này: **`docs/QUY_TRINH_CHUAN.md`** (khi mâu thuẫn, tài liệu đó thắng).
Cỡ chữ/màu/vùng lấy từ `remotion-app/src/design_tokens.json`, không viết số trực tiếp.

1. **Tỷ lệ dọc chuẩn Facebook Reels / TikTok (`1080×1920`, 30 fps):**
   - `0% → 15%` trên cùng (`0–285px`): **Trống thoáng hoàn toàn** (nền giấy kem ô ly `#F5F1E8`, lưới mảnh `44×44px`).
   - `15% → 54.5%` (`285–1045px`): Cụm thẻ nội dung **giãn lấp đầy vùng** (thẻ có ảnh chiếm chỗ trống; không còn `flex-start` để trống nửa dưới). Chữ phụ ≥ `28px`, nhãn/pill ≥ `24px`.
   - `55%` (`1058–1223px`): Phụ đề 1–2 dòng **không khung**, chữ đen đậm `46px`, tô màu cam đất `#CC6B49` đúng 1–2 từ khóa nhấn, có crossfade 4 khung khi đổi câu.
   - `64% → 93%` (`1230–1780px`): Linh vật vẽ tay 2D (cao `~525px`) đứng thấp phía dưới.

2. **Thẻ theo giọng, chống trống màn hình:**
   - Mỗi câu một nhịp hình; mọi thẻ/ô/VS hiện đúng lúc giọng đọc tới chữ neo (`"at"`), không còn mốc khung hình cố định. Thẻ không neo hiện ngay đầu câu.
   - Vùng thẻ nên phủ ≥ `35%` nội dung thật (VS lẻ, 1 pill không tính); dưới ngưỡng quá `0.5 giây` thì cổng G1 **cảnh báo** (không chặn — Sếp chốt 17/12/2026), Checker xem và chấm.

3. **Chuyển động bắt mắt (Không hiện cứng cả cụm):**
   - Số liệu quan trọng dùng **Number Counter** chạy động, số kèm đơn vị trong **một khối** (`21%`, `3.000đ`, `7,5%`, `♥ 0 → 1.500`).
   - Nút đối đầu **`VS`** chỉ hiện khi **cả hai vế** đã lên, giáng mạnh kèm rung camera nhẹ (`±7px` trong 8 khung).
   - Các bước tuần tự (`1 · 2 · 3 · 4`) hiện mờ sẵn cả hàng từ đầu (`opacity: 0.34`) rồi sáng nảy lần lượt từng ô theo lời đọc (cấm để khuyết ô lệch hàng).
   - Cảnh kết có ô bình luận gõ từng ký tự thật + con trỏ cam nhấp nháy + nút `GỬI` nhấn lún + dải `+ FOLLOW`, neo theo lời đọc; giữ cảnh cuối ≤ `3s` sau chữ cuối.

4. **Nhép mỏ thật bằng `Rhubarb Lip Sync v1.14.0` (Cấm dán hình giả lên mặt):**
   - Mỗi dáng có **cặp mỏ đóng (`_closed.png`) ↔ mỏ mở (`_open.png`) vẽ thật của chính dáng đó** (vẽ cùng 1 lần trong sheet 2 khung), tạo bằng `scripts/prepare_mascot.py`. Cấm cắt–dán mỏ từ dáng này sang dáng khác. Cặp phải qua kiểm `scripts/mascot_pair_qc.py` (chỉ khác nhau ở vùng mỏ).
   - Công thức khớp âm tiết bắt buộc: **Khép mỏ** ở `X, A, B, G` (nghỉ & phụ âm) · **Mở mỏ** ở `C, D, E, F, H` (nguyên âm) → mỏ đóng mở 4–6 nhịp/giây đúng từng tiếng nói.

5. **Biểu cảm khớp 100% ngữ cảnh câu nói:**
   - CẤM đặt dáng `?` (`curious`) trên câu khẳng định. Chỉ dùng `curious` cho câu hỏi thật sự.

6. **Ảnh minh họa 100% đúng nghĩa & sạch chữ tiếng Anh:**
   - 0% hình người, 0% watermark, 0% chữ tiếng Anh thừa (`FOR LEASE`, `Tax Withholding`...).
   - Mỗi ô ảnh khai báo tỷ lệ khung (`aspect`), ý cần thể hiện (`meaning`) và điều cấm (`forbid`); ảnh lệch tỷ lệ ô tự dùng `contain` trên nền đồng tông.
   - Mọi ảnh phải qua `scripts/image_check.py`: ghép vào ô y như khi dựng rồi AI thị giác riêng chấm đúng ý câu / không bị cắt vật chính.
   - Logo thương hiệu ngang (như Shopee) hiển thị đúng tỷ lệ ngang (`height: 42px; width: auto`), không lặp lại tên thương hiệu bên cạnh.

7. **Luật Âm lượng Nhạc nền Cứng (`= 20%` giọng đọc):**
   - Đo RMS thực tế của giọng đọc và nhạc gốc. Cân nhạc nền thấp hơn giọng đọc đúng **`-14 dB` (`= 20%`)**, **giữ đều xuyên suốt, KHÔNG tự nén nhỏ khi nói**.
   - Lọc ấm chống chói cho nhạc nền: `lowpass=f=2800` + `equalizer=f=1800:t=q:w=1.2:g=-3.5` để nhạc êm tai, không bao giờ chói hay lẫn vào giọng đọc.

8. **Giọng đọc `VieNeu-TTS` (hoặc giọng thu thật):**
   - 48 kHz stereo, **CẤM dùng `silenceremove`** (tránh mất âm cuối tiếng Việt).
   - Từ điển phát âm `config/pronunciation_vi.json`; 3 bản/câu, faster-whisper chọn bản sát kịch bản; WER mỗi câu ≤ `0,20` (cổng G4). Video `45–55s` đo thật.

9. **Đóng gói phát sóng chuẩn mạng xã hội (`FFmpeg`):**
   - Đủ cả 3 thẻ màu **`yuv420p (tv, bt709)`** (`color_space=bt709`, `color_primaries=bt709`, `color_transfer=bt709`).
   - Âm lượng tổng: **`-14.5 LUFS`**, đỉnh **`-2.0 dBFS`**, `AAC 192k 48kHz`, `+faststart`.

10. **Cổng tự động + chấm độc lập (`scripts/run_qa.py`, `docs/RUBRIC_CHECKER.md`):**
    - Cổng G2–G10 (cỡ chữ + chữ cỡ điện thoại, độ dài, WER giọng, mỏ cú, định dạng, LUFS, ảnh đã kiểm, số lạ trên màn hình, hình khớp câu) trượt là **không có FINAL**; G1 (phủ vùng thẻ) chỉ cảnh báo.
    - Checker khác maker xem trọn video + tờ 30 khung `qc/qc_contact_30.jpg` (kèm `qc_closeup_1x1.jpg`, `qc_image_slots.jpg`) và chấm theo rubric. Maker không tự chấm.
