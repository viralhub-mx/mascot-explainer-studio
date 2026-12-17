# ep02 — Món càng rẻ, phí sàn cắn càng sâu (Sếp đã duyệt kịch bản A, đã dựng 17/12/2026)

Kênh: Kiến thức Ecom (KIẾN THỨC ECOM; handle: TODO(Sếp), bỏ handle cũ — đổi tên 17/12/2026). Giọng VieNeu "Hải Đăng", linh vật cú luật sư mặc định.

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
| Shopee Phí Xử Lý Giao Dịch 6% (shop thường và Mall, đã gồm GTGT; đổi tên từ "phí thanh toán" 24/04/2026, áp dụng từ 01/05/2026) | Shopee Kênh Người Bán (chính thức, đăng 14/05/2026): https://banhang.shopee.vn/edu/article/25329 ; tham khảo thêm https://banhang.shopee.vn/edu/article/2150 | Đã xác nhận trên trang chính thức. Shopee tính trên (giá + phí ship người mua trả − khuyến mãi người bán…), kịch bản làm tròn là "6% giá bán" |
| Shopee Phí hạ tầng 3.000đ/đơn (đã gồm GTGT, áp dụng từ 01/07/2025) | Shopee Kênh Người Bán (chính thức, đăng 14/05/2026): https://banhang.shopee.vn/edu/article/25329 ; báo: https://znews.vn/shopee-thu-phi-ha-tang-3000-dongdon-hang-tu-17-post1560390.html | Đã xác nhận trên trang chính thức |
| Hoa hồng/phí cố định theo ngành: thay đổi theo ngành, không đưa số | TikTok Seller Center (8858869405370113, file PDF phí suất từ 3/7/2026) | Cố ý không nêu số |
| 20.000 × 6% = 1.200 + 3.000 = 4.200đ = 21%; 200.000 × 6% = 12.000 + 3.000 = 15.000đ = 7,5%; 3 đơn lẻ 12.600đ vs combo 60.000đ: 3.600 + 3.000 = 6.600đ → giữ lại 6.000đ | Tự tính từ 2 khoản trên | 21 / 7,5 = 2,8 → "gần gấp ba" |

## Ảnh minh hoạ (đã tạo)
Nằm ở `remotion-app/public/episodes/ep02_phi_san_don_re/` (JPG 1344px ngang). **Nguồn: AI tạo bằng gpt-image-2.6-sunburst (model `cx/gpt-image-2.6-sunburst`) qua 9router, ngày 17/12/2026**, mỗi ảnh 1 lần tạo, đã mở xem từng ảnh ở độ phân giải gốc: 0 người/tay, 0 watermark, 0 chữ/số/logo (nhãn vận chuyển để trống, màn hình laptop chỉ có biểu đồ, phím máy tính trơn). Không dùng Pexels/Pixabay hay ảnh web.

| File | Cảnh | Prompt (phần riêng) |
|---|---|---|
| `s01_mon_re.jpg` | s01 VS trái | One single inexpensive small item for sale: a pastel hair claw clip lying next to one tiny kraft-paper mailer pouch with a blank white shipping sticker, on a light wooden table. |
| `s02_mon_dat.jpg` | s02 VS phải (contain) | One higher-value product for sale: a pair of white wireless over-ear headphones resting on top of their closed premium matte box, on a light oak table, elegant and tidy. |
| ~~`s04_doi_soat.jpg`~~ | (bỏ 17/12) | AI vẽ thành "dashboard tăng trưởng" — trái nghĩa câu "bị trừ phí". File cũ để nguyên, không còn dùng. |
| `s04_bang_phi.jpg` (2:1) | s04 ảnh dưới | Vẽ lại 17/12 bằng `scripts/gen_image.py` từ `meaning`/`forbid`/`aspect` trong `episode.json` (cấm biểu đồ đi lên, mũi tên tăng trưởng, dashboard tăng trưởng): laptop hiện bảng sao kê, mỗi dòng có dấu trừ cam + đồng xu bị trừ, dòng tổng nhỏ đi, xu trượt khỏi chồng. Prompt đầy đủ: `s04_bang_phi.prompt.txt`. |
| `s05_may_tinh.jpg` | s05 | A beige desktop calculator with blank keys and a blank display next to a small stack of plain receipts with no printing, a pen and a few Vietnamese coins on a cream desk, top-down three-quarter view. |
| `s06_ba_goi_le.jpg` | s06 trái | Three separate small kraft-paper parcels spaced apart in a row on a light wooden table, each parcel sealed and each carrying its own blank white shipping label, clearly three individual shipments. |
| `s06_combo.jpg` | s06 phải | One single neat kraft gift box, lid slightly open, containing three small items packed together side by side: a pastel hair claw clip, a small scrunchie and a tiny hand mirror, with crinkle paper filling, on a light wooden table; one combined package. |

Phần đuôi chung của mọi prompt: _Realistic product photography, soft warm natural daylight, bright airy cream and beige tones that match a #F5F1E8 cream background, shallow depth of field, clean minimal composition, subject fully inside the frame with margin on all sides. Absolutely NO people, NO hands, NO fingers, NO text, NO letters, NO numbers, NO logos, NO brand marks, NO watermark; any label, sticker or tag must be completely blank._

Kích thước yêu cầu `1536x1024`, không ảnh tham chiếu.

Bản dựng schema 2 (17/12): mọi ô ảnh đã qua `scripts/image_check.py` (ghép đúng ô như video, AI thị giác riêng chấm) — 7/7 ô đạt, xem `outputs/ep02_phi_san_don_re/qc/image_check.json`. Ảnh s01/s02 trong ô 2 vế (tỷ lệ ô 6:7) hiển thị kiểu `contain` trên nền cùng tông.

## TODO(Sếp)
1. ~~Xác nhận phí Shopee~~ — ĐÃ XÁC NHẬN trên banhang.shopee.vn/edu/article/25329 (truy cập 17/12/2026). Vẫn nên kiểm lại ngay trước ngày dựng nếu sàn đổi phí.
2. Chốt cách nói "6% giá bán" (đã làm tròn; Shopee tính trên cả phí ship người mua trả trừ khuyến mãi người bán).
3. Thẻ CTA tự chạy số tim `0 → 1.500` (số minh hoạ) — Sếp đã duyệt GIỮ.
4. Từ "combo", "Shopee", "TikTok Shop": đã soát bằng faster-whisper (17/12/2026) — VieNeu đọc đúng cả 3 (Shopee nghe như "Sô-pi"). Xem `outputs/ep02_phi_san_don_re/PUBLISH.md` mục soát giọng.
5. ~~Nhãn bước `four_step_flow` có tràn ô không~~ — đã soi QA: không tràn.
