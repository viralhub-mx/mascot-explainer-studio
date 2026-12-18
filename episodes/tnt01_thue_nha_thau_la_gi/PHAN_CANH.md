# PHÂN CẢNH — tnt01_thue_nha_thau_la_gi (bản C v2, chờ Cổng Boss 1)

Mỗi câu = 1 nhịp hình. Khái niệm trừu tượng (thuế, nộp thay, mốc ngày) → **thẻ dữ liệu / biểu đồ / icon**;
ảnh chỉ cho **đồ vật cụ thể**, 0 người, 0 chữ tiếng Anh, mỗi ảnh dùng 1 lần (3 ảnh). `curious` chỉ trên câu hỏi (câu 16).

| # | Lời đọc | Thẻ / biểu đồ / icon | Ảnh (nếu có) | Dáng cú |
|---|---|---|---|---|
| 1 | Mười triệu tiền quảng cáo, cộng thêm một triệu tiền thuế. | `calc`: "10.000.000đ" + "1.000.000đ thuế" = "11.000.000đ" (số hiện theo chữ) | — | `magnifier` |
| 2 | Khoản thuế một triệu này nay có thể đổi người nộp. | `bigstat` "1 TRIỆU" + mũi tên đổi chiều Meta → Bạn, nhãn "ĐỔI NGƯỜI NỘP?" | — | `shocked` |
| 3 | Nó nằm trong thuế nhà thầu, nghe lạ nhưng rất gần. | `header` "THUẾ NHÀ THẦU" + 2 ô: "Thuế GTGT" (sáng) · "Thuế TNDN" (mờ, để tập sau) | — | `book` |
| 4 | Bạn trả tiền cho công ty nước ngoài, ví dụ Meta. | `flow` icon ví tiền (VN) → icon địa cầu "Công ty nước ngoài" + logo Meta thật (`scripts/fetch_logo.py`) | — | `pointing` |
| 5 | Nhà nước thu thuế trên khoản tiền họ kiếm từ Việt Nam. | Mũi tên tiền từ VN → nước ngoài, giữa đường có ô "THUẾ" chặn lại (icon tòa nhà cơ quan thuế trung tính) | — | `gavel` |
| 6 | Họ không ở đây, nên bên Việt Nam trả tiền nộp thay. | `split` "Bên nước ngoài: ở xa" │ "Bên Việt Nam trả tiền: NỘP THAY" + pill "TT 89/2026 · Điều 30" | — | `pointing` |
| 7 | Trước đây, hóa đơn Facebook đã cộng sẵn phần thuế này. | ô ảnh, nhãn "TRƯỚC 12/10/2026" | IMG1 tờ hóa đơn giấy/hóa đơn trên màn hình laptop, chữ không đọc được, không chữ tiếng Anh | `book` |
| 8 | Meta thu của bạn, rồi Meta tự nộp. | `flow` 3 bước: Bạn → Meta → Cơ quan thuế (icon) | — | `pointing` |
| 9 | Từ mười hai tháng mười năm hai không hai sáu, đã khác. | `bigstat` "12/10/2026" + nhãn "MỐC THAY ĐỔI" | — | `warning` |
| 10 | Doanh nghiệp xác thực mã số thuế với Meta, trả mười triệu. | `beforeafter`: "11.000.000đ" gạch → "10.000.000đ", nhãn "Doanh nghiệp đã xác thực mã số thuế" | — | `magnifier` |
| 11 | Nhìn thì rẻ hơn, nhưng khoản thuế đó không biến mất. | `strike`: "RẺ HƠN" bị gạch → "THUẾ VẪN CÒN" | — | `shocked` |
| 12 | Doanh nghiệp phải tự khai và nộp phần thuế này thay Meta. | ô ảnh + nhãn "TỰ KHAI · TỰ NỘP" | IMG2 laptop mở màn hình kê khai (giao diện trống/mờ, không chữ tiếng Anh) trên bàn làm việc, có con dấu | `gavel` |
| 13 | Khai từng lần trả, trả nhiều lần trong tháng khai theo tháng. | `steps` 2 ô: "Mỗi lần trả → khai 1 lần" · "Trả nhiều lần/tháng → khai theo tháng" + pill "TT 89/2026 · Điều 30" | — | `thumbsup` |
| 14 | Chưa xác thực mã số thuế, vẫn trả mười một triệu. | `bigstat` "11.000.000đ" + nhãn "CHƯA XÁC THỰC = META VẪN CỘNG THUẾ" | — | `pointing` |
| 15 | Thuế nhà thầu còn một phần nữa, cú để tập sau. | Lại ô "Thuế TNDN" mờ từ câu 3, dấu "?" + nhãn "TẬP 2" | IMG3 bìa hồ sơ/tập tài liệu đóng, gắn nhãn trống | `eureka` |
| 16 | Shop bạn trả tiền quảng cáo đứng tên doanh nghiệp không? | `question` + `boxes` "Doanh nghiệp = 1" · "Không = 2" | — | `curious` |
| 17 | Bình luận số một nếu có, số hai nếu không. | `cta` ô bình luận gõ "1" + 2 nút "1 = Có" · "2 = Không" | — | `sign` |

## Khác ep01–ep03 (anti_repetition_log.json)
- **Hook:** phép cộng hóa đơn (CALC_INVOICE 10 + 1 = 11 triệu) — gần kiểu PAIN_NUMBER của ep02 nhưng ở dạng phép tính, không phải % phí; khác câu hỏi gọi đích danh của ep03. Sếp xem có đủ khác chưa.
- **Chuỗi cảnh:** calc → bigstat → header → flow → flow → split → ảnh → flow → bigstat → beforeafter → strike → ảnh → steps → bigstat → ảnh → question → cta.
- **Dáng cú:** 10 dáng (`magnifier`, `shocked`, `book`, `pointing`, `gavel`, `warning`, `thumbsup`, `eureka`, `curious`, `sign`); `curious` chỉ câu 16 (câu hỏi).

## Rủi ro cần thử ở bước 3
- "Meta" (câu 4, 7, 8, 10, 12, 14) — VieNeu đọc chưa có bằng chứng → `pron_test.py`.
- Năm đọc bằng chữ ("hai không hai sáu") — thử 3 bản, Whisper phải nghe đúng.
- Logo Meta thật + nhãn "TT 89/2026" chỉ để làm nhãn hình, không đọc.
