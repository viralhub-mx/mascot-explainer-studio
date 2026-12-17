# ep02 — Món càng rẻ, phí sàn cắn càng sâu (NHÁP, chưa dựng)

Kênh: Học viện Ecom (HỌC VIỆN ECOMMERCE · @hocvienecom). Giọng VieNeu "Hải Đăng", linh vật cú luật sư mặc định.

## Khâu 1 — Chủ đề
- **Nỗi đau:** người mới hay bán đồ rẻ (20–50 nghìn) để dễ ra đơn, rồi thấy tiền về ít hơn dự tính.
- **VS:** cùng biểu phí, món 20 nghìn mất 21% còn món 200 nghìn chỉ mất 7,5% → do phí cố định 3.000đ/đơn.
- **Giải pháp:** gộp combo để 1 đơn chỉ chịu 1 lần phí cố định.
- Không chạm thuế/pháp lý. Chỉ dùng 2 khoản phí đã có nguồn; hoa hồng/phí cố định theo ngành **không** đưa số (luôn nói "chưa tính hoa hồng ngành hàng").

## Khâu 2 — Đấu trường 3 kịch bản (script_lint)
| Bản | Góc | Điểm | Số từ | ~Giây | Hook (từ) |
|---|---|---|---|---|---|
| A `scripts/A_noi_dau.txt` | Nỗi đau | 100 | 177 | 53,6 | 14 |
| B `scripts/B_dao_nguoc.txt` | Đảo ngược niềm tin | 100 | 184 | 55,8 | 17 |
| C `scripts/C_so_sanh.txt` | So sánh số liệu | 100 | 182 | 55,2 | 18 |

**Vô địch: A.** Cả 3 cùng 100 điểm lint nên chọn theo: hook cụ thể nhất (số tiền mất trên 1 đơn), ngắn nhất (gần 45–55s nhất), mở bằng cặp VS khớp sẵn khung `vs_first/vs_second` của template.

## Bảng nguồn (truy cập 2026-12-17)
| Con số trong kịch bản | Nguồn | Ghi chú |
|---|---|---|
| TikTok Shop phí giao dịch 6% (đơn từ 00:00 09/05/2026, đã gồm thuế) | TikTok Shop Seller Center (chính thức): https://seller-vn.tiktok.com/university/essay?knowledge_id=753295858337537 và https://seller-vn.tiktok.com/university/essay?knowledge_id=8858869405370113 (cập nhật 04/08/2026) | Đã mở trực tiếp và đọc được nội dung |
| TikTok Shop phí xử lý đơn 3.000đ/đơn giao thành công (từ 27/10/2025, đã gồm thuế) | Seller Center: https://seller-vn.tiktok.com/university/essay?knowledge_id=2968734088120080 | Đã mở trực tiếp; đơn trả hàng sau khi giao vẫn bị thu |
| Shopee phí xử lý giao dịch 6% (đổi tên từ "phí thanh toán" ngày 24/04/2026, áp dụng từ 01/05/2026) | Shopee Kênh Người Bán: https://banhang.shopee.vn/edu/article/2150 và https://banhang.shopee.vn/edu/article/25329 ; báo: https://znews.vn/shopee-tang-phi-gap-doi-sau-3-nam-post1653055.html , https://tuoitre.vn/nld/nguoi-ban-hang-tren-shopee-vua-nhan-thong-bao-quan-trong-19626042414065608.htm | Trang Shopee là SPA, curl không đọc được; số 6% lấy từ bản trích của công cụ tìm kiếm + báo. **Cần người mở trình duyệt xác nhận.** Công thức Shopee tính trên (giá + phí ship người mua trả − khuyến mãi người bán…), kịch bản làm tròn là "6% giá bán" |
| Shopee phí hạ tầng 3.000đ/đơn (từ 01/07/2025) | https://znews.vn/shopee-thu-phi-ha-tang-3000-dongdon-hang-tu-17-post1560390.html , https://cafef.vn/shopee-ly-giai-muc-dich-thu-phi-ha-tang-3000-dong-moi-don-hang-188250614090626828.chn , https://tuoitre.vn/shopee-them-phi-moi-tu-dong-cat-truc-tiep-tu-doanh-thu-cua-tieu-thuong-online-20250612165346621.htm | Nguồn báo 06/2025; bảng thuế suất trên phí Shopee (article 25329) vẫn liệt kê 3.000đ/đơn đến 12/2026 theo bản trích tìm kiếm. **Cần xác nhận còn hiệu lực** |
| Hoa hồng/phí cố định theo ngành: thay đổi theo ngành, không đưa số | TikTok Seller Center (8858869405370113, file PDF phí suất từ 3/7/2026) | Cố ý không nêu số |
| 20.000 × 6% = 1.200 + 3.000 = 4.200đ = 21%; 200.000 × 6% = 12.000 + 3.000 = 15.000đ = 7,5%; 3 đơn lẻ 12.600đ vs combo 60.000đ: 3.600 + 3.000 = 6.600đ → giữ lại 6.000đ | Tự tính từ 2 khoản trên | 21 / 7,5 = 2,8 → "gần gấp ba" |

## Danh sách ảnh cần chuẩn bị
Đặt vào `remotion-app/public/episodes/ep02_phi_san_don_re/`. Luật: 0% người, 0% watermark, 0% chữ tiếng Anh, tông sáng ấm hợp nền kem `#F5F1E8`.
| File | Cảnh | Mô tả |
|---|---|---|
| `s01_mon_re.jpg` | s01 VS trái | 1 món đồ rẻ đơn lẻ (vd. kẹp tóc, dây buộc tóc, ốp lưng) trên mặt bàn sáng, kèm 1 gói hàng nhỏ |
| `s02_mon_dat.jpg` | s02 VS phải (`objectFit: contain`) | 1 món giá trị cao hơn (vd. tai nghe, giày) đóng hộp gọn, nền sáng |
| `s04_doi_soat.jpg` | s04 ảnh đáy | Laptop/điện thoại mở bảng đối soát tiền hàng; màn hình không có chữ tiếng Anh đọc được (có thể dùng lại `sample_assets/s1_system_laptop.jpg`) |
| `s05_may_tinh.jpg` | s05 | Máy tính bỏ túi + hoá đơn/sổ ghi chép (có thể dùng lại `sample_assets/profit_calc.jpg`) |
| `s06_ba_goi_le.jpg` | s06 trái | 3 gói hàng nhỏ để rời, mỗi gói 1 nhãn vận chuyển (che/không có chữ) |
| `s06_combo.jpg` | s06 phải | 1 hộp combo chứa 3 món, gói gọn 1 kiện |
Logo dùng lại `sample_assets/logo_shopee.svg`, `logo_tiktok.svg`. Nếu săn ảnh bằng `scripts/fetch_media.py` thì cần khoá Pexels/Pixabay (chưa có).

## TODO(Sếp)
1. Xác nhận lại 2 khoản phí Shopee (6% xử lý giao dịch, 3.000đ hạ tầng) trên Kênh Người Bán ngay trước khi dựng — phí sàn đổi nhiều lần trong 2026.
2. Chốt cách nói "6% giá bán" (đã làm tròn; Shopee tính trên cả phí ship người mua trả trừ khuyến mãi người bán).
3. Thẻ CTA của template tự chạy số tim `0 → 1.500` (giống ep01) — là số minh hoạ, không phải số thật. Giữ hay bỏ?
4. Từ "combo", "Shopee", "TikTok Shop" là tiếng Anh trong lời đọc — nghe thử VieNeu đọc có ổn không.
5. Nhãn bước trong `four_step_flow` ("PHÍ ĐƠN 3.000Đ", "6% = 1.200Đ") dài hơn ep01, cần soi QA xem có tràn ô không.
