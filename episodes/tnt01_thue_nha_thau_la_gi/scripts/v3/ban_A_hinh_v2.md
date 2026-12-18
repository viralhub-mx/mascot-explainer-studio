# v3 ban_A lượt 2 — gợi ý hình từng câu (thẻ chỉ chữ 2/17)
| # | Câu | Gợi ý hình |
|---|---|---|
| 1 | Bán online, nhiều shop đang trả tiền ra nước ngoài. | Động hoạ: điện thoại người bán, nhiều mũi tên tiền bay ra khỏi bản đồ Việt Nam |
| 2 | Quảng cáo Facebook, Google, TikTok, rồi Canva để thiết kế ảnh. | 4 logo thật lần lượt: Facebook, Google, TikTok, Canva |
| 3 | Thuế nhà thầu là thuế mà Việt Nam thu. | Thẻ định nghĩa 'THUẾ NHÀ THẦU' (thẻ chữ 1/4) |
| 4 | Thu trên tiền công ty nước ngoài kiếm ở Việt Nam. | Bản đồ động: công ty nước ngoài → bản đồ Việt Nam, icon tiền, ô 'THUẾ' |
| 5 | Chạy quảng cáo Facebook, tiền đi sang Meta, công ty mẹ của Facebook. | Logo Facebook → mũi tên → logo Meta (nhãn 'công ty mẹ') |
| 6 | Meta kiếm tiền từ bạn, nên Việt Nam thu thuế. | Mũi tên tiền có ô 'THUẾ' cắt ngang, icon cơ quan thuế Việt Nam |
| 7 | Họ không ở Việt Nam, vậy ai đi nộp? | Dấu hỏi lớn + 4 logo ở ngoài bản đồ Việt Nam |
| 8 | Các công ty này đã đăng ký nộp thuế ở Việt Nam. | 4 logo có dấu tích + nhãn 'ĐÃ ĐĂNG KÝ NỘP THUẾ Ở VIỆT NAM' |
| 9 | Thường thì Meta cộng thuế vào hóa đơn quảng cáo. | Hóa đơn mô phỏng Meta: dòng 'Thuế' hiện dần, khoanh đỏ |
| 10 | Bạn trả hóa đơn, rồi Meta nộp thuế đó cho Việt Nam. | Dòng tiền 3 bước icon: Bạn → Meta → Cơ quan thuế Việt Nam |
| 11 | Chạy mười triệu, trả thêm một triệu, tức mười phần trăm. | Phép tính: 10.000.000đ + 1.000.000đ (10%) = 11.000.000đ |
| 12 | Đây mới là một phần của thuế nhà thầu. | Khối 'Thuế nhà thầu' 2 phần: phần trên hóa đơn sáng, phần còn lại mờ |
| 13 | Có trường hợp, doanh nghiệp bán hàng phải nộp thay. | Icon tòa nhà doanh nghiệp bán hàng + mũi tên nộp thay |
| 14 | Trường hợp nào? Tập sau cú kể rõ. | Nhãn 'TẬP SAU' + dấu hỏi |
| 15 | Nhớ nhé: mua dịch vụ nước ngoài, thường kèm thuế nhà thầu. | Thẻ chốt 'MUA DỊCH VỤ NƯỚC NGOÀI → THƯỜNG KÈM THUẾ NHÀ THẦU' (thẻ chữ 2/4) |
| 16 | Shop bạn đang trả tiền cho mấy công ty nước ngoài? | Ảnh thật (Pixabay): bàn làm việc shop online, laptop, hộp hàng |
| 17 | Bình luận số một nếu một, số hai nếu nhiều hơn. | CTA bình luận 1 / 2 |

## Ghi chú dựng v3.9 (episode.json, 18/12/2026)
- Sếp bổ sung: ít rung/giật. Chỉ 2 chỗ có tem dập (kèm rung): **câu 11** tem "+10%" (lúc đọc "mười phần trăm") và **câu 13** tem "NỘP THAY". Không dùng VS, strike, bigstat (đều rung). Câu hỏi 7 và 14 dùng thẻ `stat` có ảnh + khoanh đỏ vẽ dần (mượt). Hiệu ứng vào cảnh do `compose_scene.py` tự xoay vòng (có thể ra `zoom_slam`) — tập này không tự chọn được.
- Logo: facebook, meta, google, tiktok có sẵn trong `remotion-app/public/logos/`. **Canva chưa có** (`fetch_logo.py` chưa có hãng `canva`) — TODO(worker khuôn): thêm `canva` vào `BRANDS` rồi `fetch_logo.py brand canva` trước khi dựng.
- Ảnh thật Pixabay: câu 7 "globe on desk", câu 14 "magnifying glass documents", câu 16 "online shop desk laptop parcels".
- Câu chỉ chữ: 0/17 theo kiểm `compose_scene.py` (chạy thử với mốc giờ giả, ghi ra tmp, không chạm `active_episode`).
- Giọng `voiceTempo` 1,09: ước 179 từ → khoảng 41–43 s theo nhịp đo thật (ep02 177 từ = 44,0 s ở 0,99); công thức script_lint (0,45 s/câu) ra 46,4 s. Có thể dưới 45 s — chưa thêm câu, chờ Sếp.
