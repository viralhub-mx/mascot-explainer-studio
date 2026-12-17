# Gói đăng ep02 — Món càng rẻ, phí sàn cắn càng sâu

Kênh: page Facebook **Học viện Ecom** (HỌC VIỆN ECOMMERCE · @hocvienecom) · Reels 9:16 · 44,7 giây
Video: `outputs/ep02_phi_san_don_re/ep02_phi_san_don_re-FINAL.mp4`

## Tiêu đề bìa (chọn 1, chữ to trên ảnh bìa)
1. **BÁN MÓN 20K, SÀN CẮN 21%** *(đề xuất)*
2. Món càng rẻ, phí sàn càng đau
3. 3.000đ mỗi đơn đang ăn lãi của bạn

## Caption
Bán món 20 nghìn trên sàn, bạn mất hơn 4 nghìn tiền phí mỗi đơn 😳
Còn món 200 nghìn thì chỉ mất chưa tới 8%.

Vì sao? Shopee và TikTok Shop đều thu **6% phí giao dịch + 3.000đ cố định mỗi đơn thành công**. Khoản 3.000đ đơn to hay nhỏ đều thu, nên hàng giá rẻ bị cắn sâu nhất:
👉 Món 20.000đ: 1.200đ + 3.000đ = 4.200đ (21% giá bán)
👉 Món 200.000đ: 12.000đ + 3.000đ = 15.000đ (7,5%)
*(Chưa tính hoa hồng/phí cố định theo ngành hàng.)*

Cách gỡ đơn giản: **gộp combo**. Ba món 20 nghìn bán lẻ mất 12.600đ phí, gộp thành 1 combo 60 nghìn chỉ mất 6.600đ. Cùng 3 món, bạn giữ lại 6.000đ mỗi khách mà không cần tăng giá.

Shop bạn đang bán món giá bao nhiêu? Bình luận **1** nếu dưới 50 nghìn, **2** nếu trên 50 nghìn. Nhóm nào đông hơn, Cú Học Giả làm bảng tính riêng cho nhóm đó nhé! 🦉

## Hashtag
#hocvienecom #banhangonline #shopee #tiktokshop #phisan #nguoimoibanhang #kinhdoanhonline #combo #thuongmaidientu #meobanhang

## Bình luận ghim
📌 Nguồn phí (cập nhật 12/2026): Shopee Kênh Người Bán — Phí Xử Lý Giao Dịch 6% và Phí hạ tầng 3.000đ/đơn (đã gồm GTGT); TikTok Shop Seller Center — Phí giao dịch 6% (từ 09/05/2026) và Phí xử lý đơn hàng 3.000đ/đơn (từ 27/10/2025). Phí sàn có thể đổi theo thời gian, bạn kiểm lại trong trang người bán của mình trước khi đặt giá nhé.
👇 Gõ 1 (dưới 50K) hoặc 2 (trên 50K) để Cú Học Giả làm bảng tính tập sau!

---

## Ghi chú kỹ thuật (nội bộ, không đăng)
- ffprobe: h264 1080x1920 30fps, yuv420p tv, bt709/bt709/bt709; AAC 48 kHz stereo; 44,7s.
- Loudness: -14,6 LUFS, true peak -1,9 dBFS. Nhạc nền 20% (-14 dB dưới giọng).
- Vùng thẻ giữa không trống quá 0,23s (đo từng khung). Thẻ thứ 2 của cảnh s04 (TikTok Shop) và s06 (2 ảnh gói hàng) bật theo mốc cố định của template (2,8s / 2–3,2s sau đầu cảnh), cùng cách với ep01.
- Pose theo câu: pointing → shocked → curious → eureka → pointing → magnifier → shocked → shocked → eureka → eureka → curious → sign. Mỏ cú (bộ mới) đạt kiểm cặp 6/6.

### Soát giọng VieNeu (faster-whisper medium, chép từng câu)
- **Shopee:** đọc đúng, nghe "Sô-pi" (whisper chép "Shopee"/"Sopi").
- **TikTok Shop:** đúng.
- **combo:** đúng.
- **"Shop bạn":** vòng 1 nghe lẫn thành "Shopee bạn" khi chép cả bài; chép riêng câu thì là "Sóp bạn". Vòng 2: đúng "Shop bạn".
- **Lỗi đã sửa bằng dựng lại:** vòng 1 câu "hai mươi mốt phần trăm" bị đọc lướt (whisper ra "20%"/"28%"), "giá bán" nghe như "ra bán". VieNeu ngẫu nhiên (temperature 0,8, không có seed) nên dựng lại vòng 2: cả hai đọc đúng.
- **Còn hơi lệch (vòng 2, bản cuối):** "ngành hàng" nghe như "nành hàng" (cả 2 vòng, có thể do giọng Hải Đăng nhẹ âm "ng"); "gộp" nghe như "gục"; "Thủ phạm" nghe như "Thu phạm". Người nghe vẫn hiểu; cần Sếp nghe lại 3 chỗ này.
- VieNeu mặc định chèn watermark âm thanh (`apply_watermark=True`) — không nghe thấy, chỉ để biết.
