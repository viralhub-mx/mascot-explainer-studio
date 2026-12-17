# Gói đăng ep02 — Món càng rẻ, phí sàn cắn càng sâu

Kênh: page Facebook **Kiến thức Ecom** (KIẾN THỨC ECOM · handle: TODO(Sếp) — chưa có handle mới, không ghi handle cũ) · Reels 9:16 · 45,7 giây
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
#kienthucecom #banhangonline #shopee #tiktokshop #phisan #nguoimoibanhang #kinhdoanhonline #combo #thuongmaidientu #meobanhang

## Bình luận ghim
📌 Nguồn phí (cập nhật 12/2026): Shopee Kênh Người Bán — Phí Xử Lý Giao Dịch 6% và Phí hạ tầng 3.000đ/đơn (đã gồm GTGT); TikTok Shop Seller Center — Phí giao dịch 6% (từ 09/05/2026) và Phí xử lý đơn hàng 3.000đ/đơn (từ 27/10/2025). Phí sàn có thể đổi theo thời gian, bạn kiểm lại trong trang người bán của mình trước khi đặt giá nhé.
👇 Gõ 1 (dưới 50K) hoặc 2 (trên 50K) để Cú Học Giả làm bảng tính tập sau!

---

## Ghi chú kỹ thuật (nội bộ, không đăng) — bản dựng lại schema 2, 17/12/2026
- Kịch bản giữ nguyên (177 từ, không thêm câu). Video 45,7 s (chữ cuối 43,1 s + giữ cảnh cuối 2,5 s).
- Cổng tự động G1–G8 đều đạt — chi tiết `outputs/ep02_phi_san_don_re/qc/qa_report.json`; tờ 30 khung `qc/qc_contact_30.jpg`.
- Khác bản cũ: thẻ neo theo chữ trong giọng; câu "Thủ phạm…" có thẻ số to 3.000đ; "21%" một khối; ảnh s04 vẽ lại (bảng phí bị trừ); VS chỉ hiện khi đủ 2 vế; cảnh cuối giữ 2,5 s, tim vẫn đếm.
- Giọng: 3 bản/câu, faster-whisper chọn bản sát nhất (`_work/voice_report.json`). WER trên audio cuối: trung bình 0,024, câu tệ nhất 0,077.
  Câu mà cả 3 bản đều lệch ít nhất 1 chữ (cần Checker/Sếp nghe): s01 "sàn" nghe như "san"; s02 "sàn" nghe như "sản"; s03 "sao" nghe như "sau"; s06 **"Gộp" đầu câu nghe như "Gục/Lột/góp" ở mọi bản** (đã thử từ điển phiên âm và thêm ngắt, không sửa được — nếu không chấp nhận thì đổi câu ở Cổng B).
- "Thủ phạm" đã sửa bằng từ điển phát âm (đưa VieNeu "Thủ phạm, là"): cả 3 bản nghe đúng. "ngành hàng" lần này cả 3 bản nghe đúng.
- Cảnh combo (Sếp sửa 17/12): hai vế VS so cùng loại — tổng phí 12.600đ (3 đơn lẻ, gánh 3 lần 3.000đ) vs 6.600đ (1 combo, 1 lần 3.000đ).
- Pose theo câu: pointing → shocked → curious → eureka → pointing → magnifier → shocked → shocked → eureka → eureka → curious → sign. Mỏ cú 6/6 cặp đạt.

### Bản cũ 44,7 s (trước schema 2) — lỗi đã ghi nhận
- Ô trống ~3 s ở s04, "VS" đứng một mình ~3 s ở s06, ảnh s04 trái nghĩa, dưới 45 s, "Thủ phạm/ngành/gộp" đọc lệch — nguyên nhân và cách chặn: `docs/QUY_TRINH_CHUAN.md` mục 7.
