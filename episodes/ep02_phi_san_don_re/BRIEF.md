# ep02 — Món càng rẻ, phí sàn cắn càng sâu (kịch bản **v2.2 Sếp đã duyệt** 17/12/2026 = v2.1 + sửa 2 chữ giọng đọc lệch sau chấm vòng 3; dựng vòng 4)

Kênh: Kiến thức Ecom (KIẾN THỨC ECOM; handle: TODO(Sếp), bỏ handle cũ — đổi tên 17/12/2026). Giọng VieNeu "Hải Đăng", linh vật cú luật sư mặc định.

> Bản cũ (kịch bản A, dựng 17/12, 45,7 s) bị chấm CHƯA ĐẠT: X1* "khách mua ba món lẻ là ba đơn" (sai — nhiều món cùng shop trong 1 lần thanh toán là **1 đơn**), X2 "Gộp" đọc thành "Gục", "sao" nghe thành "sau", "sàn" lệch dấu. Bản v2 sửa theo hướng Sếp duyệt 17/12.

## Khâu 1 — Chủ đề
- **Nỗi đau:** người mới hay bán lẻ đồ rẻ (20–50 nghìn) để dễ ra đơn, rồi thấy tiền về ít hơn dự tính.
- **VS (cùng một đại lượng = tỷ lệ phí trên giá trị đơn):** bán lẻ 1 món 20 nghìn mất **21%** giá bán cho phí; bán combo 3 món 60 nghìn (1 đơn) chỉ mất **11%** giá trị đơn.
- **Lý do:** khoản 3.000đ thu cố định trên mỗi đơn, đơn to hay nhỏ như nhau.
- **Giải pháp:** combo kéo giá trị mỗi đơn lên gấp ba, nên 3.000đ cố định bị chia mỏng (1.000đ mỗi món thay vì 3.000đ cho 1 món).
- **Không nói:** "khách mua ba món lẻ là ba đơn", "giữ lại 6.000đ mỗi khách" (hai ý này giả định khách mua 3 lần riêng — không đúng với cách Shopee/TikTok Shop tạo đơn khi mua nhiều món cùng shop trong 1 lần thanh toán).
- Không chạm thuế/pháp lý. Chỉ dùng 2 khoản phí đã có nguồn; hoa hồng/phí cố định theo ngành **không** đưa số (luôn nói "chưa tính hoa hồng ngành hàng").

## Khâu 2 — Đấu trường kịch bản v2 (script_lint, `config/voice_profile.json`: 4,5 từ/s đo thật, 0,45 s lặng/câu, giữ cuối 2,5 s)
Luật chữ cho VieNeu (Sếp 17/12): không mở câu bằng "Gộp"; không dùng gộp, mổ xẻ, "sao" đứng một mình (dùng "tại sao"), đều, thủ phạm (dùng "lý do nằm ở"); hạn chế "sàn" (bản v2: **0** lần "sàn" trong lời đọc). Mục tiêu 46–52 s.

| Bản | Góc | Điểm | Số từ | Câu | ~Giây (lint) | Hook (từ) | Nhịp giữ chân |
|---|---|---|---|---|---|---|---|
| A2 `scripts/v2_A_noi_dau_ty_le.txt` | Nỗi đau (20K vs 200K → combo) | 100 | 194 | 14 | 52,1 | 14 | 4 |
| **B2 `scripts/v2_B_so_sanh_combo.txt`** | So sánh số liệu trực diện (bán lẻ vs combo) | **100** | **194** | 14 | **52,1** | 15 | 4 |

| **v2.1 `scripts/v2_1_duyet.txt` (Sếp duyệt)** | B2 sửa theo Sếp | 90 (lint báo ít nhịp giữ chân 2 < 4; Sếp đã duyệt nguyên văn) | **182** | 13 | **49,0** | 15 | 2 |

**Vô địch: B2 → Sếp sửa thành v2.1 và DUYỆT** (hook "Bán lẻ món…", bỏ câu "Thực tế, khoản ba nghìn không đổi…", "khoản cố định" → "phí cố định", câu 11 mới "Ba món chung một đơn, mỗi món chỉ gánh một nghìn."). Cùng điểm, cùng độ dài; chọn B2 vì cặp VS mở đầu chính là ý Sếp duyệt (tỷ lệ phí bán lẻ vs combo, cùng một đại lượng), bỏ hẳn nhánh 200 nghìn/7,5% nên ít số hơn, không lặp thẻ 21%/7,5%. A2 giữ lại làm phương án dự phòng.
Bản cũ (`A_noi_dau.txt`, `B_dao_nguoc.txt`, `C_so_sanh.txt`) giữ làm lịch sử, không dùng.

Ước lượng thật: bản cũ lint ~47,4 s (theo tốc độ hiện tại) ra video 45,7 s → bản v2.1 (lint 49,0 s) dự kiến ~47–49 s (đo lại sau khi đọc; ngoài 45–55 s thì `build_episode.py` dừng).

### Kịch bản DUYỆT v2.2 (`scripts/v2_2_duyet.txt` — trùng khớp `text` các câu trong `episode.json`)

v2.2 (Sếp duyệt 17/12/2026, sau chấm vòng 3): câu 3 bỏ "một" ("cùng một" bị đọc thành "có/cũng một"); câu 11 "chung" → "trong" ("chung" bị đọc thành "xung"). Bản v2.1 giữ ở `scripts/v2_1_duyet.txt`.
1. Bán lẻ món hai mươi nghìn, bạn mất hai mươi mốt phần trăm cho phí.
2. Bán combo ba món, phí chỉ còn khoảng mười một phần trăm.
3. Tại sao cùng biểu phí mà chênh gần gấp đôi?
4. Lý do nằm ở ba nghìn đồng thu cố định trên mỗi đơn.
5. Shopee và TikTok Shop cùng thu sáu phần trăm phí giao dịch, cộng ba nghìn đồng mỗi đơn.
6. Đơn hai mươi nghìn: sáu phần trăm là một nghìn hai, cộng ba nghìn, thành bốn nghìn hai.
7. Tức là hai mươi mốt phần trăm giá bán bay mất, chưa tính hoa hồng ngành hàng.
8. Combo ba món giá sáu mươi nghìn: sáu phần trăm là ba nghìn sáu.
9. Cộng ba nghìn cố định, tổng phí sáu nghìn sáu, khoảng mười một phần trăm.
10. Giá trị đơn lên gấp ba, phí cố định vẫn ba nghìn.
11. Ba món trong một đơn, mỗi món chỉ gánh một nghìn.
12. Món bạn đang bán giá bao nhiêu?
13. Bình luận số một nếu dưới năm mươi nghìn, số hai nếu từ năm mươi nghìn trở lên nhé!

## Bảng nguồn (truy cập 2026-12-17)
| Khoản phí | Nguồn | Ghi chú |
|---|---|---|
| TikTok Shop phí giao dịch 6% (đơn từ 00:00 09/05/2026, đã gồm thuế) | TikTok Shop Seller Center (chính thức): https://seller-vn.tiktok.com/university/essay?knowledge_id=753295858337537 và https://seller-vn.tiktok.com/university/essay?knowledge_id=8858869405370113 (cập nhật 04/08/2026) | Đã mở trực tiếp và đọc được nội dung |
| TikTok Shop phí xử lý đơn 3.000đ/**đơn giao thành công** (từ 27/10/2025, đã gồm thuế) | Seller Center: https://seller-vn.tiktok.com/university/essay?knowledge_id=2968734088120080 | Đơn trả hàng sau khi giao vẫn bị thu |
| Shopee Phí Xử Lý Giao Dịch 6% (shop thường và Mall, đã gồm GTGT; đổi tên từ "phí thanh toán" 24/04/2026, áp dụng từ 01/05/2026) | Shopee Kênh Người Bán (chính thức, đăng 14/05/2026): https://banhang.shopee.vn/edu/article/25329 ; tham khảo thêm https://banhang.shopee.vn/edu/article/2150 | Shopee tính trên (giá + phí ship người mua trả − khuyến mãi người bán…); kịch bản làm tròn là "6% giá bán" |
| Shopee Phí hạ tầng 3.000đ/**đơn** (đã gồm GTGT, áp dụng từ 01/07/2025) | Shopee Kênh Người Bán: https://banhang.shopee.vn/edu/article/25329 ; báo: https://znews.vn/shopee-thu-phi-ha-tang-3000-dongdon-hang-tu-17-post1560390.html | Nguồn chỉ ghi "/đơn" (không ghi "thành công") → lời đọc và thẻ dùng "ba nghìn đồng mỗi đơn", đúng cho cả hai nền tảng. Chữ "đơn giao thành công" chỉ đặt ở mô tả TikTok Shop. |
| Hoa hồng/phí cố định theo ngành: thay đổi theo ngành, không đưa số | TikTok Seller Center (8858869405370113, file PDF phí suất từ 3/7/2026) | Cố ý không nêu số; câu 7 + thẻ "CHƯA GỒM HOA HỒNG NGÀNH HÀNG" |
| 1 đơn = mọi món cùng shop trong 1 lần thanh toán | Hiểu biết chung về cách tạo đơn (checker nêu, Sếp duyệt hướng sửa 17/12) | Kịch bản v2 **không** cần giả định số đơn: chỉ so 1 đơn lẻ 1 món vs 1 đơn combo 3 món. |

## Phép tính (tự tính từ 2 khoản phí trên: phí = 6% × giá trị đơn + 3.000đ)
| Trường hợp | 6% | + cố định | Tổng phí | Tỷ lệ phí / giá trị đơn |
|---|---|---|---|---|
| Bán lẻ 1 món 20.000đ (1 đơn) | 20.000 × 6% = 1.200đ | 3.000đ | **4.200đ** | 4.200 / 20.000 = **21%** |
| Combo 3 món × 20.000đ = 60.000đ (1 đơn) | 60.000 × 6% = 3.600đ | 3.000đ | **6.600đ** | 6.600 / 60.000 = **11%** (đúng 11%, lời đọc nói "khoảng" vì 6% là làm tròn cách Shopee tính) |

- Chênh tỷ lệ: 21 / 11 = 1,909… → lời đọc "gần gấp đôi"; thẻ ghi chữ "GẦN GẤP ĐÔI" + 2 ô 21% / 11% (không dùng số "x1,9" để thẻ khớp lời đọc).
- Giá trị đơn: 60.000 / 20.000 = **gấp ba**; phí cố định vẫn 3.000đ.
- Phí cố định chia cho mỗi món trong combo: **3.000 / 3 = 1.000đ** (câu 11 "mỗi món chỉ gánh một nghìn"; bán lẻ: 1 món gánh trọn 3.000đ).
- Ý đúng: combo kéo giá trị mỗi đơn lên nên khoản 3.000đ cố định bị chia mỏng. **Không** suy ra "tiết kiệm X đồng mỗi khách".

### Danh sách số hợp lệ của tập (chỉ được xuất hiện các số này trên thẻ/lời đọc/caption)
20.000đ (20K, hai mươi nghìn) · 60.000đ (60K, sáu mươi nghìn) · 3 món · 6% · 1.200đ · 3.600đ · 3.000đ · 4.200đ · 6.600đ · 21% · 11% · gần gấp đôi (chữ, không ghi số) · gấp ba · 1.000đ/món · mốc CTA 50 nghìn (dưới 50 nghìn / từ 50 nghìn trở lên) · số tim CTA 1.500 (số minh hoạ, Sếp đã duyệt giữ) · ngày hiệu lực phí trong bảng nguồn.
**Đã bỏ khỏi tập:** x1,9, 200.000đ, 15.000đ, 7,5%, "gần gấp ba"/x3, 12.600đ, 6.000đ, "ba đơn".

## Khác bản cũ
- Bỏ lập luận "3 món lẻ = 3 đơn" + "giữ lại 6.000đ mỗi khách"; thay bằng so tỷ lệ phí 21% (lẻ) vs 11% (combo).
- Bỏ nhánh món 200 nghìn (7,5%) và thẻ câu hỏi + 2 ô lặp 21%/7,5%.
- Chữ: 0 "Gộp", 0 "thủ phạm" (→ "Lý do nằm ở"), "sao" → "Tại sao", 0 "đều", 0 "sàn" trong lời đọc.
- "ba nghìn đồng mỗi đơn thành công" → "ba nghìn đồng mỗi đơn" (đúng cả Shopee lẫn TikTok).
- Thẻ bước bỏ dấu "−" gây hiểu nhầm (checker mục 3): "1 GIÁ BÁN · 2 6% → 1.200Đ · + PHÍ ĐƠN 3.000Đ · = TỔNG PHÍ 4.200Đ".
- Tiêu đề "03 Gộp combo" bỏ.
- CTA: mốc "dưới 50 nghìn / từ 50 nghìn trở lên" (không bỏ sót đúng 50 nghìn); bỏ lời hứa "nhóm đông hơn → Cú Học Giả làm bảng tính riêng" (`heartNote` bỏ trống).

## Ảnh minh hoạ (đã tạo)
Nằm ở `remotion-app/public/episodes/ep02_phi_san_don_re/` (JPG 1344px ngang). **Nguồn: AI tạo bằng gpt-image-2.6-sunburst (model `cx/gpt-image-2.6-sunburst`) qua 9router, ngày 17/12/2026**, mỗi ảnh 1 lần tạo, đã mở xem từng ảnh ở độ phân giải gốc: 0 người/tay, 0 watermark, 0 chữ/số/logo (nhãn vận chuyển để trống, màn hình laptop chỉ có biểu đồ, phím máy tính trơn). Không dùng Pexels/Pixabay hay ảnh web.

| File | Cảnh | Prompt (phần riêng) |
|---|---|---|
| `s01_mon_re.jpg` | s01 VS trái | One single inexpensive small item for sale: a pastel hair claw clip lying next to one tiny kraft-paper mailer pouch with a blank white shipping sticker, on a light wooden table. |
| `s02_mon_dat.jpg` | (bản v2 không dùng — đã bỏ nhánh 200 nghìn) | One higher-value product for sale: a pair of white wireless over-ear headphones resting on top of their closed premium matte box, on a light oak table, elegant and tidy. |
| ~~`s04_doi_soat.jpg`~~ | (bỏ 17/12) | AI vẽ thành "dashboard tăng trưởng" — trái nghĩa câu "bị trừ phí". File cũ để nguyên, không còn dùng. |
| `s04_bang_phi.jpg` (2:1) | s04 ảnh dưới | Vẽ lại 17/12 bằng `scripts/gen_image.py` từ `meaning`/`forbid`/`aspect` trong `episode.json` (cấm biểu đồ đi lên, mũi tên tăng trưởng, dashboard tăng trưởng): laptop hiện bảng sao kê, mỗi dòng có dấu trừ cam + đồng xu bị trừ, dòng tổng nhỏ đi, xu trượt khỏi chồng. Prompt đầy đủ: `s04_bang_phi.prompt.txt`. |
| `s05_may_tinh.jpg` | s05 | A beige desktop calculator with blank keys and a blank display next to a small stack of plain receipts with no printing, a pen and a few Vietnamese coins on a cream desk, top-down three-quarter view. |
| `s06_ba_goi_le.jpg` | (bản v2 không dùng — ba gói lẻ gợi ý "ba đơn" đã bỏ) | Three separate small kraft-paper parcels spaced apart in a row on a light wooden table, each parcel sealed and each carrying its own blank white shipping label, clearly three individual shipments. |
| `s06_combo.jpg` | s06 phải | One single neat kraft gift box, lid slightly open, containing three small items packed together side by side: a pastel hair claw clip, a small scrunchie and a tiny hand mirror, with crinkle paper filling, on a light wooden table; one combined package. |

Phần đuôi chung của mọi prompt: _Realistic product photography, soft warm natural daylight, bright airy cream and beige tones that match a #F5F1E8 cream background, shallow depth of field, clean minimal composition, subject fully inside the frame with margin on all sides. Absolutely NO people, NO hands, NO fingers, NO text, NO letters, NO numbers, NO logos, NO brand marks, NO watermark; any label, sticker or tag must be completely blank._

Kích thước yêu cầu `1536x1024`, không ảnh tham chiếu.

Bản dựng cũ schema 2 (17/12): mọi ô ảnh đã qua `scripts/image_check.py` (ghép đúng ô như video, AI thị giác riêng chấm) — 7/7 ô đạt, xem `outputs/ep02_phi_san_don_re/qc/image_check.json`. Ảnh s01/s02 trong ô 2 vế (tỷ lệ ô 6:7) hiển thị kiểu `contain` trên nền cùng tông.

Bản v2 dùng lại ảnh có sẵn, không vẽ mới: `s01_mon_re.jpg` (s01, s08 trái), `s06_combo.jpg` (s01 phải, s07, s08 phải), `s04_bang_phi.jpg` (s03), `s05_may_tinh.jpg` (s05). Ô ảnh đổi tỷ lệ (s06_combo ở ô 6:7, 16:9, 7:6) → khi dựng phải qua lại `image_check.py`.

## TODO(Sếp)
1. ~~Duyệt kịch bản~~ — Sếp đã duyệt v2.1 (17/12/2026).
2. Phí Shopee/TikTok: đã xác nhận trên trang chính thức 17/12/2026; kiểm lại ngay trước ngày dựng nếu nền tảng đổi phí.
3. Chốt cách nói "6% giá bán" (đã làm tròn; Shopee tính trên cả phí ship người mua trả trừ khuyến mãi người bán).
4. Thẻ CTA tự chạy số tim `0 → 1.500` (số minh hoạ) — Sếp đã duyệt GIỮ.
5. ~~PUBLISH.md~~ — đã viết lại theo v2.1 (17/12/2026); thời lượng video điền sau khi dựng.
6. Chữ mới cần nghe lại khi dựng (VieNeu chưa thử): "chênh", "chia mỏng", "mười một phần trăm", "chung một đơn", "gánh".
7. Nếu worker sửa mẫu dựng đổi schema/kiểu thẻ: `episode.json` v2 chỉ dùng các kiểu thẻ đã có (stat, split, question, bigstat, image, pills, steps, boxes, cta); cần khớp lại tên trường nếu schema đổi. Ký hiệu "÷" trên thẻ bước câu 11 cần soát hiển thị.
