# PHÂN CẢNH DỰ KIẾN — ep03_xac_thuc_nguoi_ban (bản A, chờ Cổng Boss 1)

Mỗi câu = 1 nhịp hình. Chỉ là **dự kiến** để Sếp duyệt cùng kịch bản; `episode.json` viết ở bước 3 sau khi Sếp duyệt.
Luật hình: khái niệm trừu tượng (luật, mốc ngày, nghĩa vụ) → **thẻ dữ liệu**; ảnh chụp chỉ cho **đồ vật cụ thể**,
0 người, 0 chữ tiếng Anh, **mỗi ảnh dùng 1 lần** (5 ảnh, không trùng). Dáng `curious` chỉ trên câu hỏi (câu 1, 15).

| # | Lời đọc | Thẻ / ô | Ảnh (nếu có) | Dáng cú |
|---|---|---|---|---|
| 1 | Shop bạn đang nhận tiền qua tài khoản người nhà? | `question` "Tiền về tài khoản ai?" + ô ảnh | IMG1 điện thoại hiện thông báo nhận tiền ngân hàng (chữ Việt / không chữ) | `curious` |
| 2 | Vậy là đang trái Luật Thương mại điện tử rồi đấy. | `header` "LUẬT TMĐT 122/2025" + dải đỏ "TRÁI LUẬT" neo "trái" | — | `gavel` |
| 3 | Trên Shopee, TikTok Shop, chỉ dùng tài khoản thanh toán của mình. | `split` có `icon`: ✓ "Tài khoản chính chủ" │ ✗ "Tài khoản người nhà"; logo Shopee + TikTok Shop (`fetch_logo.py`); pill "Điều 21 · khoản 2 · điểm b" | — | `book` |
| 4 | Điều này áp dụng từ tháng bảy năm hai không hai sáu. | `bigstat` "01/7/2026" + nhãn "ĐÃ CÓ HIỆU LỰC" | — | `pointing` |
| 5 | Nhưng từ một tháng một năm hai không hai bảy, gắt hơn. | `bigstat` "01/01/2027" (đếm số) + pill "NĐ 248/2026 · Điều 52 khoản 2" | — | `warning` |
| 6 | Nền tảng bắt đầu xác thực điện tử danh tính người bán. | ô ảnh + nhãn "XÁC THỰC ĐIỆN TỬ" | IMG2 điện thoại hiện khung xác thực danh tính (biểu tượng thẻ căn cước + dấu tích, không chữ tiếng Anh) | `magnifier` |
| 7 | Cá nhân xác thực qua họ tên, ngày sinh, số định danh. | `steps` 3 ô sáng lần lượt: Họ tên · Ngày sinh · Số định danh (neo từng chữ) | — | `pointing` |
| 8 | Người livestream bán hàng cũng phải xác thực trước khi lên sóng. | ô ảnh + pill "Điều 22 · khoản 4" | IMG3 điện thoại trên giá livestream, đèn vòng, bàn hàng — không người | `book` |
| 9 | Chưa xác thực, nền tảng không cho phép bán hàng. | `strike`: nút "ĐĂNG BÁN" bị gạch + ổ khoá | — | `shocked` |
| 10 | Ngoài ra, từ tháng bảy luật đã buộc thêm hai việc. | `header` "+2 VIỆC (từ 01/7/2026)" + `pills` ① ② mờ | — | `pointing` |
| 11 | Hàng có điều kiện nộp giấy cho nền tảng trước khi bán. | pill ① sáng "Giấy tờ hàng có điều kiện → nền tảng" + ô ảnh | IMG4 tập hồ sơ giấy tờ có dấu đỏ (không đọc được chữ) | `gavel` |
| 12 | Hàng có khuyết tật thì phải báo cho nền tảng. | pill ② sáng "Hàng khuyết tật → báo nền tảng" + ô ảnh | IMG5 hộp hàng bị móp, nứt (không nhãn tiếng Anh) | `warning` |
| 13 | Bởi vậy, đổi tài khoản nhận tiền về đúng tên mình ngay. | `beforeafter`: "Người nhà" → "Chính chủ" | — | `eureka` |
| 14 | Rồi chuẩn bị số định danh cá nhân trước mốc năm mới. | `pills` checklist ✓ Tài khoản chính chủ ✓ Giấy tờ ✓ Số định danh + mốc "01/01/2027" | — | `thumbsup` |
| 15 | Tài khoản nhận tiền của shop bạn đứng tên ai? | `question` | — | `curious` |
| 16 | Bình luận số một nếu chính chủ, số hai nếu chưa. | `cta` ô bình luận gõ "1" + 2 nút: "1 = Chính chủ" · "2 = Chưa" | — | `sign` |

## Khác ep01/ep02 (anti_repetition_log.json)
- **Hook:** gọi đích danh nỗi đau bằng câu hỏi (DIRECT_CALLOUT) — không phải PAIN_NUMBER hay VS số như ep01/ep02.
- **Chuỗi cảnh:** question+ảnh → header → split → bigstat → bigstat → ảnh → steps → ảnh → strike → header+pills → pills+ảnh ×2 → beforeafter → pills → question → cta (ep02: stat → split → question+bigstat → …).
- **Dáng cú:** dùng 10/12 dáng, có 4 dáng chưa dùng ở ep01/ep02 (`gavel`, `book`, `warning`, `thumbsup`) — ep01/ep02 cùng dùng đúng 6 dáng cũ.
- **CTA:** vẫn "bình luận số 1 hoặc 2" như ep02 (kiểu CTA dễ nhất) — **TODO(Sếp):** có muốn đổi kiểu CTA (vd gõ 1 chữ) để khỏi lặp không.

## Rủi ro cần thử ở bước 3
- "Shopee", "TikTok Shop" trong câu 3: chưa có bằng chứng VieNeu đọc đúng (ep02 ghi "Sốp pi" viết lại làm tệ hơn) → `pron_test.py` trước khi dựng.
- Năm đọc bằng chữ ("hai không hai bảy") — thử 3 bản, Whisper phải nghe đúng.
- IMG2 (màn hình xác thực) dễ dính chữ tiếng Anh → `forbid` rõ trong `episode.json`, qua `image_check.py`.
