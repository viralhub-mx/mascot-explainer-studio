# NGUỒN GỐC — tnt01_thue_nha_thau_la_gi (series "Thuế nhà thầu", tập 1)

Lập 18/12/2026 bởi Claude (Opus 5.5). Người xem: chủ shop / người làm Ecom VN **chưa biết gì** về thuế nhà thầu.

## CẢNH BÁO ĐỘ TIN CẬY (đọc trước)
- Trong 15 phút **chưa mở được văn bản gốc** trên congbao.chinhphu.vn / vbpl.vn / gdt.gov.vn
  (thuvienphapluat trả 403). Mọi dòng dưới đây lấy từ **bài phân tích thứ cấp** (đơn vị tư vấn thuế),
  có dẫn số hiệu + điều khoản. Cột "Độ chắc" ghi số nguồn độc lập khớp nhau.
- **TODO(Sếp):** trước khi dựng (Khâu 3), đối chiếu F1–F6 với văn bản gốc trên congbao/vbpl
  (TT 89/2026/TT-BTC, Luật GTGT 48/2024/QH15) và thông báo gốc của Meta trong Trình quản lý quảng cáo.
- Chỉ dòng **"Dùng: CÓ"** được đưa vào kịch bản.

## Văn bản đang hiệu lực tại 12/2026 (theo nguồn thứ cấp)
| Văn bản | Ngày | Hiệu lực | Ghi chú |
|---|---|---|---|
| Thông tư 103/2014/TT-BTC (thuế nhà thầu cũ) | 06/8/2014 | **HẾT hiệu lực 01/7/2026** | Bị bãi bỏ bởi TT 89/2026 Điều 99 khoản 3 điểm b [S1][S3][S4] |
| Thông tư 89/2026/TT-BTC (quy định chi tiết Luật Quản lý thuế + NĐ 252/2026) | 30/6/2026 | 01/7/2026 | Khai thuế nhà thầu: Điều 30, Phụ lục I [S3][S4] |
| Luật Quản lý thuế 108/2025/QH15 | — | TODO(Sếp) ngày | [S1][S2] |
| Luật Thuế GTGT 48/2024/QH15 | — | 01/7/2025 | Điều 9 khoản 3 (thuế suất 10%) [S1][S2] |
| Nghị định 320/2025/NĐ-CP (thuế TNDN) | — | TODO(Sếp) | Điều 12 khoản 3 (TNDN nhà thầu 5% dịch vụ) [S1] — 1 nguồn |
| Thông tư 69/2025/TT-BTC (GTGT), Thông tư 20/2026/TT-BTC (TNDN) | — | 01/7/2025; 12/3/2026 (TODO) | [S3][S5] — thay phần GTGT/TNDN của TT 103 |
| Nghị định 252/2026/NĐ-CP (quản lý thuế) | — | TODO(Sếp) | Điều 10 thời hạn khai [S1] — 1 nguồn |

## Bảng sự thật
| Mã | Sự thật (lời thường) | Căn cứ (văn bản · điều/khoản · ngày) | Nguồn | Độ chắc | Dùng |
|---|---|---|---|---|---|
| F1 | Thuế nhà thầu = thuế GTGT và TNDN đánh vào tiền mà tổ chức, cá nhân **nước ngoài** kiếm được từ Việt Nam (theo hợp đồng với bên Việt Nam). | TT 103/2014 Điều 1 (khái niệm giữ nguyên; TT 89/2026 không định nghĩa lại — theo Luật GTGT, Luật TNDN) | [S4] | 1 nguồn + kiến thức nền khớp | CÓ |
| F2 | Bên Việt Nam ký hợp đồng / trả tiền cho nhà thầu nước ngoài **khấu trừ và nộp thay** thuế cho bên nước ngoài. | TT 89/2026 Điều 30 khoản 2 | [S3][S4] | 2 nguồn | CÓ |
| F3 | TT 103/2014 hết hiệu lực từ 01/7/2026, thay bằng TT 89/2026 (ký 30/6/2026). | TT 89/2026 Điều 99 khoản 3 điểm b | [S1][S3][S4] | 3 nguồn | CÓ (chỉ nhãn hình, không đọc) |
| F4 | Từ **12/10/2026**, Meta (Facebook) **không tính VAT** trên quảng cáo cho **doanh nghiệp Việt Nam đã xác thực mã số thuế** với Meta → doanh nghiệp **tự kê khai, nộp** thay. | Thông báo của Meta (mục Lập hóa đơn & thanh toán); căn cứ: TT 89/2026, Luật QLT 108/2025 | [S1][S2][S3] | 3 nguồn | CÓ |
| F5 | Không cung cấp mã số thuế (chưa xác thực) → vẫn chạy quảng cáo được, **Meta vẫn tính VAT** vào hóa đơn và tự nộp. | Thông báo của Meta | [S1][S2][S3] | 3 nguồn | CÓ |
| F6 | Thuế suất GTGT dịch vụ quảng cáo = **10%** (từ 01/7/2025, trước là 5%). Ví dụ 10 triệu quảng cáo → 1 triệu VAT. | Luật GTGT 48/2024 Điều 9 khoản 3; TT 69/2025 Điều 9 khoản 6 điểm a | [S1][S2][S3] | 3 nguồn, **1 cơ quan thuế cơ sở trả lời 5%** (S1 dẫn) | CÓ (kèm TODO) |
| F7 | "Thuế 10% không biến mất": hóa đơn Meta giảm tương ứng, nhưng khoản thuế chuyển sang doanh nghiệp tự nộp. | Hệ quả F4+F6 | [S3] nguyên văn; [S1] | 2 nguồn | CÓ |
| F8 | Khai theo **từng lần thanh toán**; trả nhiều lần trong tháng có thể khai **theo tháng**. | TT 89/2026 Điều 30 / Phụ lục I; NĐ 252/2026 Điều 10 | [S1][S2][S4] | 3 nguồn | CÓ |
| F9 | Hạn: chậm nhất ngày thứ 10 sau ngày thanh toán; khai tháng chậm nhất ngày 20 tháng sau. | NĐ 252/2026 Điều 10 | [S1] (+ ví dụ 20/11 ở [S3]) | 1–2 nguồn | **KHÔNG — TODO(Sếp)** |
| F10 | TNDN nhà thầu 5% trên doanh thu quảng cáo phải nộp thêm. | NĐ 320/2025 Điều 12 khoản 3 | [S1][S2] | **mâu thuẫn**: có Thuế cơ sở trả lời không phải nộp nếu Meta đã nộp TNDN | **KHÔNG — TODO(Sếp)** |
| F11 | Hộ/cá nhân không áp dụng phương pháp khấu trừ: không nộp thay, "thuế do Meta nộp". | Trả lời của Thuế cơ sở 2 TP.HCM (10/2026) | [S1] | 1 nguồn, trả lời riêng | **KHÔNG — TODO(Sếp)** |
| F12 | TikTok Shop: nhà bán đã xác minh MST tự nộp VAT 10% + TNDN 5% trên phí sàn. | Thông báo TikTok | [S1] (phần tóm tắt tự động) | yếu | **KHÔNG** |
| F13 | Google, phần mềm nước ngoài (Canva, ChatGPT…) | — | không nguồn nào nói về Google/phần mềm sau 12/10/2026 | — | **KHÔNG — TODO(Sếp)** |

## Nguồn
- [S1] Manalab (Manabox VN), "Chi phí quảng cáo Facebook (Meta), TikTok và thuế nhà thầu nước ngoài: từ ngày 12/10/2026…", cập nhật 08/12/2026 — https://manalab.manabox-global.com/vi/blog/vn-meta-tiktok-ads-fct-2026
- [S2] NGV, "Thuế nhà thầu quảng cáo Facebook từ 12/10/2026", đăng 14/10/2026, sửa 10/11/2026 — https://ngv.vn/thue-nha-thau-quang-cao-facebook-12-10-2026/
- [S3] MAN Kế toán, "Meta thay đổi chính sách tính thuế từ 12/10/2026", cập nhật 20/10/2026 — https://ketoan.man.net.vn/meta-thay-doi-chinh-sach-tinh-thue/
- [S4] MAN Thuế, "So sánh thuế nhà thầu Thông tư 89/2026 và 103/2014" — https://thue.man.net.vn/so-sanh-thue-nha-thau-thong-tu-89-2026-va-103-2014/ ; hồ sơ khai: https://thue.man.net.vn/ho-so-khai-thue-nha-thau-nuoc-ngoai/
- [S5] Thư viện pháp luật (chỉ tham khảo, 403 khi đọc) — tiêu đề "Bỏ quy định về thuế TNDN đối với nhà thầu nước ngoài tại TT 103/2014 từ 12/03/2026"; a-c.com.vn "Thông tư 20/2026/TT-BTC hướng dẫn Thuế TNDN".

## Mâu thuẫn ghi nhận
1. GTGT quảng cáo 10% (S1 S2 S3, Luật 48/2024) vs 5% (1 trả lời Thuế cơ sở 6 Hưng Yên, S1 dẫn) → kịch bản dùng 10%, **TODO(Sếp) xác nhận**.
2. NGV nói TT 89/2026 thay TT 80/2021; S1, S4 nói thay TT 103/2014 (S4: TT 80/2021 cũng nằm trong danh sách bãi bỏ). Kịch bản không đọc số thông tư.
3. TNDN 5% có phải nộp thêm hay không → để tập sau, chưa đưa vào.

## Neon đối chiếu bảng sự thật (gemini-4-neon-high, 456 s, 18/12/2026 10:29–10:37)
File: `/Users/ViralHub-Universe/tmp/kte-tnt01/neon/outputs/tnt01/qc/neon/facts_20261218-102922.json`. Neon tra qua vanban.chinhphu.vn / Meta Business Help, **chưa mở toàn văn PDF Công báo**.
- ĐÚNG: F2, F3, F4, F5, F7, F8 (TT 89/2026 **điểm a khoản 2 Điều 30**: chỉ khai theo tháng khi trả **nhiều lần trong tháng**), F9, F11.
- **F1 SAI một ý:** cá nhân nước ngoài chịu GTGT + **TNCN** (không phải TNDN); chỉ tổ chức nước ngoài chịu GTGT + TNDN (NĐ 252/2026 Điều 43 khoản 3). Kịch bản chỉ nói "công ty nước ngoài" → không ảnh hưởng.
- **F6 SAI dẫn chiếu:** TT 69/2025 Điều 9 khoản 6 điểm a là tỷ lệ 5% cho dịch vụ thường và **loại trừ** dịch vụ qua nền tảng số → bỏ dẫn chiếu này; 10% cho quảng cáo nền tảng số giữ theo Luật GTGT 48/2024 Điều 9 khoản 3. Neon lưu ý: ví dụ 10 triệu → 1 triệu là phần VAT Meta cộng (F5); khi doanh nghiệp tự nộp, cách tính có thể khác (quy đổi) → TODO(Sếp).
- F10 chưa đủ căn cứ (5% TNDN đúng theo NĐ 320/2025 Điều 12 k3 điểm a, nhưng thực tiễn có Thuế cơ sở trả lời khác); F12, F13 chưa đủ căn cứ.
- **F11 Neon xác nhận ĐÚNG** (NĐ 252/2026 Điều 43 khoản 3 + CV 13194/TCS2-QLDN2 ngày 20/10/2026): nghĩa vụ khấu trừ, nộp thay áp dụng cho **tổ chức nộp GTGT theo phương pháp khấu trừ** → hộ/cá nhân thường không phải nộp thay. Neon khuyên cân nhắc đưa 1 câu vào video → **Sếp quyết**.
- Neon nêu thêm (chưa kiểm bởi Claude): MST nộp thay riêng (mẫu 04.1-ĐKT), tờ khai 01/NTNN mới; không giảm GTGT 8% cho quảng cáo nền tảng số nước ngoài; doanh thu tính TNDN theo TT 20/2026 có thể gồm GTGT.

## Cập nhật sau đối chiếu văn bản gốc (Sếp quyết 18/12/2026, xem /Users/ViralHub-Universe/tmp/kte-tnt01/DOI_CHIEU_GOC.md)
- Meta là **nhà cung cấp nước ngoài** (TT 89/2026 Điều 31–32; NĐ 252/2026 Điều 43 khoản 3), không phải "nhà thầu nước ngoài" ở Điều 30.
- **F2:** lời đọc câu 6 nói chung "bên Việt Nam nộp thay" (Điều 30 k2 a, KHỚP nguyên văn); **nhãn hình** đổi sang "TT 89/2026 · Điều 32" (nộp thay khi mua dịch vụ của nhà cung cấp nước ngoài; chỉ tổ chức nộp GTGT phương pháp khấu trừ).
- **F8:** BỎ khỏi kịch bản (câu 13 cũ). Kỳ khai cho trường hợp Meta nằm ở Phụ lục I điểm 17 TT 89 — chưa đọc được → TODO(Sếp).
