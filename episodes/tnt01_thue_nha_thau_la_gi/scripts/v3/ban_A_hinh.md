# v3 ban_A lượt 4 — gợi ý hình từng câu (20 câu; câu 5, 8, 11 MỚI; tem dập chỉ ở câu 14 và 16; câu chỉ chữ 0/20)
| # | Câu | Gợi ý hình |
|---|---|---|
| 1 | Bán online, nhiều shop đang trả tiền ra nước ngoài. | Động hoạ: điện thoại người bán, nhiều mũi tên tiền bay ra khỏi bản đồ Việt Nam |
| 2 | Quảng cáo Facebook, Google, TikTok, rồi Canva để thiết kế ảnh. | 4 logo thật lần lượt: Facebook, Google, TikTok, Canva |
| 3 | Thuế nhà thầu là thuế mà Việt Nam thu. | Thẻ định nghĩa 'THUẾ NHÀ THẦU' (thẻ chữ 1/4) |
| 4 | Thu trên tiền công ty nước ngoài kiếm ở Việt Nam. | Bản đồ động: công ty nước ngoài → bản đồ Việt Nam, icon tiền, ô 'THUẾ' |
| 5 | **Gồm hai phần: thuế giá trị gia tăng, và thuế thu nhập doanh nghiệp.** | Thẻ `icons` 2 ô bật lần lượt: 🧾 'Thuế giá trị gia tăng' · 🏢 'Thuế thu nhập doanh nghiệp' (không tem, không rung) |
| 6 | Chạy quảng cáo Facebook, tiền đi sang Meta, công ty mẹ của Facebook. | Logo Facebook → mũi tên → logo Meta (nhãn 'công ty mẹ') |
| 7 | Meta kiếm tiền từ bạn, nên Việt Nam thu thuế. | Mũi tên tiền có ô 'THUẾ' cắt ngang, icon cơ quan thuế Việt Nam |
| 8 | **Mua gói Canva cũng vậy, Canva kiếm tiền từ bạn.** | Động hoạ dòng tiền `flow`: shop 🛍️ → logo Canva, xu bay theo cung (không tem) |
| 9 | Họ không ở Việt Nam, vậy ai đi nộp? | Dấu hỏi lớn + 4 logo ở ngoài bản đồ Việt Nam |
| 10 | Các công ty này đã đăng ký nộp thuế ở Việt Nam. | 4 logo có dấu tích + nhãn 'ĐÃ ĐĂNG KÝ NỘP THUẾ Ở VIỆT NAM' |
| 11 | **Những công ty nào? Google, TikTok, Meta, cả Canva.** | Thẻ `logos`: 4 logo thật Google, TikTok, Meta, Canva bay vào đúng lúc đọc tên (không tem) |
| 12 | Thường thì Meta cộng thuế vào hóa đơn quảng cáo. | Hóa đơn mô phỏng Meta: dòng 'Thuế' hiện dần, khoanh đỏ |
| 13 | Bạn trả hóa đơn, rồi Meta nộp thuế đó cho Việt Nam. | Dòng tiền 3 bước icon: Bạn → Meta → Cơ quan thuế Việt Nam |
| 14 | Chạy mười triệu, trả thêm một triệu, tức mười phần trăm. | Phép tính: 10.000.000đ + 1.000.000đ (10%) = 11.000.000đ |
| 15 | Đây mới là một phần của thuế nhà thầu. | Khối 'Thuế nhà thầu' 2 phần: phần trên hóa đơn sáng, phần còn lại mờ |
| 16 | Có trường hợp, doanh nghiệp bán hàng phải nộp thay. | Icon tòa nhà doanh nghiệp bán hàng + mũi tên nộp thay |
| 17 | Trường hợp nào? Tập sau cú kể rõ. | Nhãn 'TẬP SAU' + dấu hỏi |
| 18 | Nhớ nhé: mua dịch vụ nước ngoài, thường kèm thuế nhà thầu. | Thẻ chốt 'MUA DỊCH VỤ NƯỚC NGOÀI → THƯỜNG KÈM THUẾ NHÀ THẦU' (thẻ chữ 2/4) |
| 19 | Shop bạn đang trả tiền cho mấy công ty nước ngoài? | Ảnh thật (Pixabay): bàn làm việc shop online, laptop, hộp hàng |
| 20 | Bình luận số một nếu một, số hai nếu nhiều hơn. | CTA bình luận 1 / 2 |

## Ghi chú dựng v3.9 (episode.json, 18/12/2026)
- Sếp bổ sung: ít rung/giật. Chỉ 2 chỗ có tem dập (kèm rung): **câu 14** (cũ 11) tem "+10%" (lúc đọc "mười phần trăm") và **câu 16** (cũ 13) tem "NỘP THAY". Không dùng VS, strike, bigstat (đều rung). Câu hỏi 9 và 17 (cũ 7, 14) dùng thẻ `stat` có ảnh + khoanh đỏ vẽ dần (mượt). Hiệu ứng vào cảnh do `compose_scene.py` tự xoay vòng (có thể ra `zoom_slam`) — tập này không tự chọn được.
- Logo: facebook, meta, google, tiktok có sẵn trong `remotion-app/public/logos/`. **Canva chưa có** (`fetch_logo.py` chưa có hãng `canva`) — TODO(worker khuôn): thêm `canva` vào `BRANDS` rồi `fetch_logo.py brand canva` trước khi dựng.
- Ảnh thật Pixabay: câu 9 "globe on desk", câu 17 "magnifying glass documents", câu 19 "online shop desk laptop parcels".
- Câu chỉ chữ: 0/20 theo kiểm `compose_scene.py` (chạy thử với mốc giờ giả, ghi ra tmp, không chạm `active_episode`).
- Giọng `voiceTempo` 1,09: 212 từ, 21 câu (tính cả 'Những công ty nào?'); script_lint 54,9 s (PASS, công thức dư); theo nhịp đo thật ep02 ước khoảng 48–50 s.
