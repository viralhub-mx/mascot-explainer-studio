# RUBRIC CHẤM ĐỘC LẬP (Checker) — video linh vật 9:16

Dùng ở **K5** của `docs/QUY_TRINH_CHUAN.md`. Người chấm (Checker) phải là agent/người **khác maker**, chỉ chấm, **không sửa**.
Không đọc lời tự đánh giá của maker; chỉ dùng: video FINAL, kịch bản đã duyệt (`episode.json`), nguồn (`BRIEF.md`) và các tờ kiểm.

**Chia model (Sếp duyệt 18/12/2026, `docs/QUY_TRINH_CHUAN.md` mục 1c):** maker = Claude; **người chấm thứ hai cả MP4 = Neon**
(`gemini-4-neon-medium`, gọi bằng `scripts/neon.py`, chấm mù — không đưa điểm/nhận xét của bên kia) theo rubric này: hình, bố cục,
số liệu, tiếng vấp. **Soát từng chữ giọng vẫn là 2 mô hình Whisper trên M4** (cổng 6). Claude checker chỉ để **phân xử** khi cần.
Lỗi chặn chỉ cần 1 bên bắt là sửa; điểm thẩm mỹ lệch → Sếp quyết.

## Đầu vào Checker phải mở
1. `outputs/<id>/<id>-FINAL.mp4` — **xem và nghe trọn video ít nhất 1 lần** (không chỉ nhìn ảnh tĩnh).
2. `outputs/<id>/qc/qc_contact_1s.jpg` — **mỗi giây 1 khung**, có ghi giây (tờ chính); `qc_contact_30.jpg` (30 khung); `qc_phone_390.jpg` (cỡ điện thoại).
3. `outputs/<id>/qc/qa_report.json` — kết quả cổng tự động: G2–G13 (gồm G2b chữ điện thoại, G2c phông, G2d dải follow, G5b nhép mỏ, G5c dáng, G9 số lạ, G10 hình khớp câu, G11 thứ tự hiện, G12 chuyển cảnh — tờ `qc/qc_transitions.jpg`, G13 âm đuôi — chi tiết `qc/g10_visual.json`) phải `pass: true` (nếu không có FINAL thì không chấm); G1 và W_ (chữ lẻ, trùng ảnh) là cảnh báo, xem mục `warnings`.
4. `outputs/<id>/qc/qc_image_slots.jpg` + `image_check.json`, `outputs/<id>/qc/qc_coverage.png`, `qc_closeup_1x1.jpg`, `qc_mascot_pairs.jpg`.
5. `outputs/<id>/_work/voice_report.json` (câu nào cả 3 bản đều lệch), `episodes/<id>/episode.json`, `episodes/<id>/BRIEF.md`, `episodes/<id>/script_review.json` (phiếu soát kịch bản), `docs/VIENEU_TU_KHO.md`.

Mọi ngưỡng (đáy sạch, tốc độ đọc, độ dài, cỡ chữ…) lấy ở `config/bang_so.json`; máy đo sẵn ở các cổng `S1`–`S12` trong `qa_report.json` (`docs/KHUON_V5.md` mục 3).

## A. Lỗi chặn (có 1 lỗi = TRƯỢT, bất kể điểm)
| Mã | Lỗi chặn |
|---|---|
| X1 | Con số/phí/luật sai so với nguồn trong `BRIEF.md`, hoặc con số không có nguồn cấp 1 |
| X2 | Giọng đọc sai chữ làm đổi nghĩa (ví dụ số sai "20%" thay "21%", "thu phạm", tên sàn sai) |
| X3 | Hình trái nghĩa câu đang đọc (ví dụ biểu đồ tăng khi nói bị trừ phí), có người/bàn tay, watermark, chữ tiếng Anh đọc được trong ảnh |
| X4 | VS hiện khi chưa đủ 2 vế, hoặc hai vế so sánh khác loại đại lượng (ví dụ phí cố định một bên, tổng phí một bên) |
| X5 | Chữ trên màn hình sai chính tả / số không kèm đơn vị khiến hiểu sai ("21" thay vì "21%") / chữ bị cắt, tràn khung |
| X6 | Mỏ cú không nhép theo tiếng, hoặc lộ lỗi ghép hình (mỏ ma, viền lệch) |
| X7 | Độ dài ngoài 45–60 s (tập khuôn v6 có mục `ngoaiLe` hợp lệ trong `episode.json`: theo khoảng khai ở đó, tối đa 120 s khi người viết tự khai lý do), hoặc cảnh cuối đứng yên > 3 s |
| X12 | **18 % đáy khung (y ≥ 1574) có bất cứ thứ gì** ngoài nền giấy: cú, bảng, chữ, thẻ, ảnh (chỉ chấm tập khai `"khuon": "v5"`) |
| X8 | Một cổng **chặn** (G2–G13) trong `qa_report.json` không `pass` (G1 và mục W_ chỉ là cảnh báo) |
| X9 | Ô số hiện giá trị sai dù chỉ thoáng qua (đếm từ 0 qua "x2", "20%", "thiếu đúng 3"…), hoặc phép tính trên thẻ sai dấu/sai kết quả |
| X10 | Hình đang nói ý **khác** câu đang đọc (vd câu "test bằng lô hàng nhỏ" mà hình chỉ có "Ôm kho lớn"), hoặc vế so sánh thứ hai chỉ hiện ở câu sau |
| X11 | Hiệu ứng trái nghĩa câu (`docs/QUY_TAC_HIEU_UNG.md`): VS khi câu không so sánh A với B; gạch/X đỏ trên thông tin đúng hoặc khi lời chưa phủ định; nhãn/tiêu đề lộ đáp án trước khi giọng nói tới — kể cả **pill và phụ đề của tiêu đề phần** (vd pill "KHÔNG PHẢI NHÀ ĐẤT" từ câu "nhiều người tưởng…", phụ đề định nghĩa ngay câu hiểu lầm, pill "ĐÃ ĐĂNG KÝ" ngay câu hỏi "ai đi nộp?"); tiêu đề phần chỉ nêu chủ đề/câu hỏi trung tính |

## B. Thang điểm 100

| Phần | Điểm | Chấm gì | Trừ điểm |
|---|---|---|---|
| 1. Đúng sự thật & nguồn | 15 | Mọi con số khớp `BRIEF.md`, phép tính đúng (ví dụ 6 % × 20.000 = 1.200) | −5 mỗi chỗ diễn đạt dễ hiểu lầm (lỗi sai số = X1) |
| 2. Giọng đọc | 15 | Rõ, đúng chữ, ngắt nghỉ tự nhiên, không méo | −3 mỗi chữ đọc lệch không đổi nghĩa; −5 nếu nhịp gấp/vấp rõ hoặc có câu > 4,5 tiếng/giây; −3 nếu sang mục mà không nghỉ rõ hơn giữa câu (0,52 s so với 0,22 s) |
| 3. Hình khớp câu | 20 | Mỗi câu có hình/thẻ riêng nói đúng ý câu; thẻ, số, bước hiện **đúng lúc** giọng đọc tới | −4 mỗi câu thiếu hình riêng; −3 mỗi thẻ hiện lệch > 0,7 s so với chữ |
| 4. Bố cục & dễ đọc | 15 | Vùng thẻ đầy đặn, không khoảng trống lớn giữa thẻ và phụ đề; câu hỏi/twist có một thẻ lớn giữa vùng; chuyển cảnh không có khung chỉ còn tiêu đề mờ/thẻ xám; chữ đủ lớn đọc được trên điện thoại (xem `qc_phone_390.jpg`); tô cam đúng từ khoá | −3 mỗi khung lộn xộn/chồng chữ; −3 nếu cỡ chữ khó đọc; −3 mỗi đoạn vùng thẻ trống/chỉ còn mảnh lẻ > 0,5 s (cảnh báo G1 — khung viền đỏ trên `qc_contact_30.jpg`; không còn là lỗi chặn theo Sếp 17/12/2026, Checker tự xem và chấm) |
| 5. Ảnh | 10 | Ảnh đúng ý, vật chính trọn trong ô, cùng tông kem, không chữ | −3 mỗi ảnh yếu ý hoặc bị cắt nhẹ |
| 6. Linh vật | 10 | Dáng khớp ý câu (khẳng định → chỉ tay, hỏi → "?", sốc → "!!", soi số → kính lúp, giải pháp → bóng đèn, CTA → bảng hoặc khung cuối); nhép mỏ theo tiếng | −3 mỗi câu sai dáng (dùng "?" cho câu khẳng định = −5) |
| 7. Chuyển động & nhịp — hiệu ứng hợp nghĩa câu | 5 | Mỗi nhấn mạnh đúng nghĩa và đúng lúc từ khoá (highlight/khoanh = chỉ vào chi tiết đúng; X/gạch = phủ định; dòng tiền = tiền đi đúng chiều; tích = xác nhận; tem + rung ≤ 2 lần ở ý chốt); trong một phần chỉ dựng dần, giữa phần đổi tiêu đề số; morph chỉ cho cùng đối tượng; không cảnh đứng yên | −2 mỗi hiệu ứng lệch nghĩa nhẹ hoặc lệch > 0,5 s so với từ khoá; −2 mỗi đoạn đứng yên > 2 s; trái nghĩa = X11 |
| 8. Âm thanh tổng | 5 | Nhạc trong kho `assets/kho/nhac.json`, đúng không khí, 20 % giọng (−14 dB), đều cả bài, không lấn giọng, lặng đúng lúc búa gõ rồi vào lại êm (số đo: cổng `G23_nhac_va_giong`); SFX theo **nghĩa** (cùng nghĩa = cùng họ tiếng cả video, chuỗi liệt kê cao độ tăng dần), không quá 1 tiếng khác loại trong 0,8 s, chuyển động phụ im lặng; to đều | −2 mỗi lỗi nghe thấy (tiếng sai họ, boom cho gạch/X, tiếng dồn) |
| 9. Mở đầu & CTA | 5 | 3 giây đầu có hình + số gây chú ý; CTA rõ cách bình luận | −2 mỗi điểm yếu |

**ĐẠT** = ≥ 85 điểm **và** 0 lỗi chặn. Dưới 85 hoặc có lỗi chặn = **TRƯỢT** (maker sửa, tối đa 3 lần; lần 3 trượt → "Cần Sếp xử lý").

## C. Mẫu báo cáo `outputs/<id>/qc/qc_report.md`

```markdown
# QC <id> — lần <n> — Checker: <tên agent/người>, <ngày>
Video: <đường dẫn FINAL>  sha1: <từ qa_report.json>
Kết luận: ĐẠT | TRƯỢT   Điểm: <x>/100   Lỗi chặn: <không | X?: mô tả @ giây>

| Phần | Điểm | Ghi chú (kèm giây) |
|---|---|---|
| 1 Sự thật | /15 | |
| ... | | |

## Lỗi cần sửa (theo thứ tự ưu tiên)
1. @12.4s — <lỗi> — đề xuất sửa ở <episode.json / ảnh / từ điển phát âm>
```

Checker ghi rõ **giây** cho mọi lỗi để maker tìm lại được trên `qc_contact_1s.jpg`.
Tập mẫu nội bộ (`"internalSample": true`): số ví dụ không cần nguồn nhưng thẻ phải ghi "VÍ DỤ"; không chấm X1 cho số đó. Checker không ghi vào cột duyệt của Sếp.
