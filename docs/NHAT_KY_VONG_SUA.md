# NHẬT KÝ VÒNG SỬA — 1 video (ep02) sửa dần, mỗi vòng tối ưu quy trình

Sếp chốt 17/12/2026: dựng **1 video (ep02)** theo `docs/QUY_TRINH_CHUAN.md`, sửa qua nhiều vòng tới khi tốt nhất;
mỗi vòng đồng thời sửa quy trình để tập sau không lặp lỗi.

Mỗi vòng ghi: (1) lỗi phát hiện + ai phát hiện (cổng tự động · chấm độc lập · Sếp), (2) gốc lỗi,
(3) đã chặn ở đâu (mẫu dựng · cổng kiểm · luật viết kịch bản · tài liệu), (4) thời gian từng khâu.
Lỗi chỉ riêng tập ghi **[riêng tập]**; còn lại là lỗi quy trình/mẫu, phải có chỗ chặn.

---

## Vòng 1 — ep02 bản đầu (mẫu ep01 cũ)
| # | Lỗi | Ai phát hiện | Gốc lỗi | Đã chặn ở |
|---|---|---|---|---|
| 1 | Ô đen trống ~3 s, "VS" đứng một mình, câu không có hình, nửa trên trống | Sếp xem video | Khuôn đóng cứng theo ep01, thẻ bật theo khung cố định, hình theo đoạn không theo câu | Mẫu: schema 2 (hình theo từng câu, neo chữ trong giọng), vùng thẻ tự giãn; cổng G1 (cảnh báo) |
| 2 | Ảnh trái nghĩa (dashboard tăng trưởng khi nói bị trừ phí), ảnh bị cắt mất vật chính | Sếp | Prompt ảnh không có ý câu/điều cấm/tỷ lệ ô | Mẫu: ô ảnh khai `aspect/meaning/forbid`; cổng C3 + G8 (AI thị giác kiểm ảnh trong ô) |
| 3 | "21" không có "%" | Sếp | Bộ đếm chỉ nhận số | Mẫu: `value` một khối tiền tố/hậu tố |
| 4 | Video 44,7 s; giọng đọc sai "ngành/gộp/thủ phạm" | Sếp | Lint đoán sai tốc độ đọc; VieNeu ngẫu nhiên | Cổng C2/G3 độ dài thật; 3 bản/câu + Whisper chọn; G4 WER |
| 5 | Lỗi lọt qua QA | Sếp | QA đo pixel bất kỳ, maker tự chấm | Checker độc lập + `RUBRIC_CHECKER.md` |

Thời gian từng khâu: không ghi lại.

## Vòng 2 — mẫu v2 + chấm độc lập (ep02 83/100, ep01 70/100)
Nguồn: `/Users/ViralHub-Universe/tmp/checker-kte/BAO_CAO_CHAM.md`.
| # | Lỗi | Ai phát hiện | Gốc lỗi | Đã chặn ở (vòng 3) |
|---|---|---|---|---|
| 1 | "khách mua ba món lẻ là ba đơn" sai đời thật | Chấm độc lập | Kịch bản không có bước soát logic trước khi dựng | Quy trình: **cổng soát kịch bản C0** (`script_review.py`, người khác người viết; thiếu QUA → không dựng) |
| 2 | "Gộp"→"Gục", "sao"→"sau", "sàn"→"sản", "mổ xẻ"→"màu xe", "đều"→"điệu", "chôn"→"trôn" | Chấm độc lập | Không có danh sách từ VieNeu đọc sai | Luật viết: `docs/VIENEU_TU_KHO.md` + `config/vieneu_hard_words.json`; `script_lint` cảnh báo kèm từ thay; người soát C0 kiểm |
| 3 | Thẻ bước ký hiệu − + = sai logic (20.000 − 1.200 + 3.000) | Chấm độc lập | Ký hiệu viết tay trong dữ liệu, không ai tính lại | Mẫu: bước khai `op` + `value`, compose **tính lại chuỗi và chặn** khi `=` sai (C1b) |
| 4 | Ô số đếm từ 0 hiện giá trị sai ("x2", "20%", "thiếu đúng 3") | Chấm độc lập | `countUpSec` 0,7 s đếm từ 0 cho mọi số | Mẫu: số nhỏ ≤ 20, %, x3, #4 hiện ngay giá trị cuối; chỉ tiền lớn đếm ≤ 0,3 s từ ≥ 85 % |
| 5 | Nửa dưới vùng thẻ trống ở câu hỏi; chỉ còn tiêu đề mờ/thẻ xám khi chuyển cảnh | Chấm độc lập | Thẻ đầu cảnh neo chữ muộn; câu hỏi chỉ có pill nhỏ | Mẫu: thẻ đầu cảnh mới hiện ngay đầu câu; câu hỏi bắt buộc 1 thẻ lớn (C1b) |
| 6 | Vế so sánh thứ hai chỉ hiện ở câu sau; hình nói ý khác câu đang đọc | Chấm độc lập | Neo `+1:` cho vế split | Mẫu: cấm `+N:` trên vế split; cổng **G10** AI xem 2 khung/câu |
| 7 | Số lạ trên màn hình | Chấm độc lập | Không có danh sách số hợp lệ | Cổng **G9** (`validNumbers`) |
| 8 | Chữ nhỏ khó đọc trên điện thoại | Chấm độc lập | Sàn chữ 28/24 px | Mẫu: thân 34 px, nhãn/pill/bước 30 px; cổng **G2b** đo chữ quy về màn 390 px |
| 9 | Thẻ x3 chỉ hiện ~0,4 s; tiêu đề "03" lạ | Chấm độc lập | **[riêng tập]** dữ liệu thẻ ep02 bản 1 | Kịch bản v2.1 bỏ x3 và tiêu đề "03" |
| 10 | Tờ 30 khung bỏ sót lỗi giữa các khung | Chấm độc lập | Tờ thưa (≈1,5 s/khung) | `qc_contact_1s.jpg` (mỗi giây 1 khung) |

Thời gian từng khâu: không ghi lại.

## Vòng 3 — mẫu v3 + kịch bản v2.1 (Sếp duyệt) — 17/12/2026
Kết quả: **FINAL** `outputs/ep02_phi_san_don_re/ep02_phi_san_don_re-FINAL.mp4` (48,3 s), mọi cổng chặn G2–G10 đạt, G1 không cảnh báo.
Tờ soát: `outputs/ep02_phi_san_don_re/qc/qc_contact_1s.jpg`, `qc_phone_390.jpg`, `g10_visual.json`. Chưa chấm độc lập.

| # | Lỗi | Ai phát hiện | Gốc lỗi | Đã chặn ở |
|---|---|---|---|---|
| 1 | 5 ô ảnh lệch tỷ lệ khai báo (chữ to hơn làm ô đổi cỡ) | Cổng C3 (`image_check`) | Đổi cỡ chữ mẫu làm đổi khung ô; `aspect` khai bằng tay | Đã có cổng C3 chặn; sửa `aspect` theo số đo. Ô combo chia phí (2,73:1) dùng `contain` để thấy trọn 3 đồng xu |
| 2 | G2b báo chữ 6,5 px trong pill "6% + 3.000Đ" | Cổng G2b | **Lỗi bộ đo**: lỗ trong chữ "0" (chữ trắng nền cam) bị tính là chữ | Bộ đo: bỏ mảnh nằm trọn trong mảnh khác (`qa_extra.py`); kiểm lại: ep02 qua, ep01 cũ (pill 26 px) vẫn bị bắt |
| 3 | @34,5 s ô số "19.997đ" (đang chạy tới 20.000đ) | Maker xem tờ 1 s (cổng không bắt: G9 chỉ đọc giá trị cuối) | Đếm số ≤ 0,3 s vẫn để lọt khung sai | Mẫu: **bỏ hẳn đếm số** (`countUpSec` 0), mọi số hiện giá trị cuối + nảy |
| 4 | Số tim CTA nhảy 1.262 → 1.516 | Maker xem tờ 1 s | Bộ đếm tim chạy và tăng dần mãi | Mẫu: tim hiện đúng `heartTarget` (1.500, có trong `validNumbers`), chỉ trái tim đập |
| 5 | @13,5–17,5 s thẻ split không ảnh chỉ cao nửa vùng, nửa dưới trống | Maker xem tờ 1 s | `grow` mặc định 0 cho thẻ không ảnh | Mẫu: `split/bars/strike/beforeafter` mặc định giãn đầy vùng |
| 6 | Câu 3 "cùng một" nghe thành "có/cũng một"; câu 11 "chung" thành "xung" (mọi bản) | Whisper (G4 vẫn đạt, WER 0,09) | Giọng VieNeu | Luật viết: thêm 2 từ vào `VIENEU_TU_KHO.md` + `vieneu_hard_words.json`. **Không tự đổi lời** — chờ Sếp |
| 7 | ep02 dữ liệu thẻ còn dạng v2 (`symbol`, câu hỏi chỉ có ô nhỏ) | Cổng C1b (compose) | **[riêng tập]** episode.json viết trước mẫu v3 | Chuyển dữ liệu thẻ sang v3 (không đổi lời): bước có `op`/`value`, câu 3 thêm thẻ `bars` 21%/11%, CTA thêm thẻ lớn "?", câu 11 thêm ảnh chia phí, `validNumbers` |

Còn thấy, chưa sửa (để vòng sau / người chấm): thẻ Shopee/TikTok (@13–17 s) giãn đầy nhưng bên trong nhiều khoảng trắng; @26,5 s ảnh combo vào sau thẻ bước ~0,1 s; @42–44 s khung CTA trống phần tim tới khi đọc "số hai".

Thời gian vòng 3 (17/12/2026):
| Khâu | Thời gian |
|---|---|
| Kịch bản | Sếp duyệt v2.1 trước vòng (không tính); soát kịch bản C0 + thử giọng từ "ngành" ~2 phút |
| Ảnh (1 ảnh mới) | 25 s |
| Giọng (13 câu × 3–6 bản + Whisper) | 2 phút 52 s |
| Ghép cảnh + kiểm ảnh (lần 1 trượt tỷ lệ, lần 2 đạt) | 1 phút 20 s + 1 phút 15 s |
| Render + trộn | ~1 phút |
| Cổng G1–G10 (G10 13 câu ~45 s) | ~1 phút 40 s |
| Sửa mẫu sau tờ 1 s + dựng lại (bỏ qua giọng) | ~3 phút 20 s |
| Chấm độc lập | chưa |
