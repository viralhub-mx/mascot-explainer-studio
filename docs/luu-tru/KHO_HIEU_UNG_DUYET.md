> **Lưu trữ 27/12/2026: trang này không còn hiệu lực**, chỉ để tra lịch sử. Quy trình đang dùng: [`docs/QUY_TRINH_CHUAN.md`](../QUY_TRINH_CHUAN.md).

# Kho Hiệu Ứng Đặc Biệt Đã Được Boss Duyệt — Kênh Kiến thức Ecom

> **Ghi chú M4 (item 47, Sếp chốt 21/12/2026):** trên máy M4 màu nhấn là **`#CC6B49`** (mọi số đề mục cùng 1 màu này); nhép mỏ librosa RMS, không Rhubarb. Khi dùng mẫu chỉ lấy logic chuyển động, 2–3 hiệu ứng/video. Quy trình chính: `docs/DNA.md` mục 5.

> Quy chuẩn chung: Giữ nguyên nhận diện **giấy kem (`#F5F1E8`) + mực đen (`#18181B`) + 1 màu nhấn cam đất (`#CC6B49`)**. Sạch, sắc nét, có chiều sâu điện ảnh hoặc cảm giác cơ khí thật — **không** rung lắc khó chịu, **không** nền đen bất ngờ, **không** nét vẽ tay lộn xộn.

---

## Đợt 1 — Đã duyệt (4 hiệu ứng)

| Mã | Tên hiệu ứng | Mô tả ngắn | Dùng khi nào | Nguồn mẫu |
|---|---|---|---|---|
| **FX-01** | **Xé giấy chuyển cảnh (Paper Tear)** | Tờ giấy kem xé toạc ra hai bên với mép răng cưa, để lộ ảnh/sự thật bên dưới | Mở đầu video (Hook) hoặc bẻ lái một hiểu nhầm phổ biến | `SixFxDemo.tsx` (`#1`, 0:00–0:03) |
| **FX-02** | **Lấy nét ống kính điện ảnh (Rack Focus)** | Làm mờ toàn bộ hậu cảnh và chú Cú, chỉ phóng nét căng vào đúng 1 thẻ/con số quan trọng nhất | Nhấn mạnh 1 con số tiền, mức phạt, hoặc luật cốt lõi | `SixFxDemo.tsx` (`#2`, 0:03–0:06) |
| **FX-03** | **Bảng lật số cơ khí sân bay (Split-Flip)** | Từng lá số cơ khí lật `00% → 15%` kèm tiếng tách-tách | Khi đọc tỷ lệ %, số tiền, mốc năm, số ngày | `SixFxDemo.tsx` (`#3`, 0:06–0:09) |
| **FX-04** | **Biến hình mượt giữa các biểu tượng (Shape Morph)** | Biểu tượng cam đất tự uốn dẻo biến hình liên mạch sang khái niệm kế tiếp (VD: Mũ xây dựng → Giỏ hàng → Khiên thuế) | Chuyển ý giữa 2 khái niệm liên quan hoặc ví von dễ hiểu | `SixFxDemo.tsx` (`#6`, 0:15–0:18) |

---

## Đợt 2 — Đã duyệt toàn bộ (6 hiệu ứng)

| Mã | Tên hiệu ứng | Mô tả ngắn | Dùng khi nào | Nguồn mẫu |
|---|---|---|---|---|
| **FX-05** | **Thẻ nghiêng 3D + Ánh sáng lướt (3D Card Tilt & Glare)** | Thẻ số liệu/hóa đơn nghiêng 3D mượt kèm vệt ánh sáng bóng lướt chéo mặt thẻ | Trình bày hóa đơn, mức phí, số liệu tiền quan trọng | `SixFxDemoWave2.tsx` (`#7`, 0:00–0:03) |
| **FX-06** | **Thanh kéo so sánh Trước / Sau (Before–After Curtain)** | Đường kẻ dọc có tay cầm kéo vén trực diện từ trạng thái cũ sang mới (khi dùng thật vén hết qua trái để lộ trọn số mới) | So sánh luật cũ ↔ luật mới, trước ↔ sau thay đổi | `SixFxDemoWave2.tsx` (`#8`, 0:03–0:06) |
| **FX-07** | **Phóng cận văn bản + Bút nhớ dòng (Document Highlighter)** | Phóng nhẹ vào trang thông tư/luật thật, vệt bút nhớ dòng vàng + gạch chân cam đất quét mượt qua câu chốt | Trích dẫn điều luật, thông tư, điều khoản hợp đồng để tăng độ uy tín | `SixFxDemoWave2.tsx` (`#9`, 0:06–0:09) |
| **FX-08** | **Đường nối dòng tiền / quy trình (Red-Thread Flow Line)** | Các mắt xích `01 → 02 → 03` bật lên kèm đường nét đứt cam đất vẽ nối mượt theo đường đi của tiền | Giải thích dòng tiền, quy trình, chuỗi trách nhiệm | `SixFxDemoWave2.tsx` (`#10`, 0:09–0:12) |
| **FX-09** | **Lật thẻ 3D: Hỏi bẫy → Đáp thật (3D Card Flip)** | Tấm thẻ cứng xoay 180 độ dứt khoát từ câu hỏi lầm tưởng sang mặt sau tối màu hiện đáp án thật | Phản biện hiểu nhầm, câu hỏi bẫy ở Hook hoặc giữa bài | `SixFxDemoWave2.tsx` (`#11`, 0:12–0:15) |
| **FX-10** | **Màn trập chuyển cảnh (Kinetic Shutter Wipe)** | 4 dải màn trập đen & cam đất chạy so le cắt mở sang cảnh mới cực sắc | Chuyển chương, chuyển từ tổng quan sang phân tích sâu | `SixFxDemoWave2.tsx` (`#12`, 0:15–0:18) |

---

## Đợt 3 — Đã duyệt (6 hiệu ứng cấp độ WOW)

| Mã | Tên hiệu ứng | Mô tả ngắn | Dùng khi nào | Nguồn mẫu |
|---|---|---|---|---|
| **FX-11** | **Bay xuyên qua lỗ số `0` (Zoom-Through Text Portal)** | Camera lao thẳng xuyên qua lỗ tròn của con số `10%` mở ra cảnh mới bên trong | Hook mở đầu hoặc chuyển sang con số chấn động | `SixFxDemoWave3.tsx` (`#13`, 0:00–0:03) |
| **FX-12** | **Sách nổi 3D bật dựng trên mặt giấy (3D Pop-Up Book)** | 3 lớp mô hình bật dựng 90° từ mặt bàn giấy kem kèm bóng đổ (đặt chú Cú lệch nhẹ để không che số) | Trình bày tổng quan nhiều lớp hoặc mở chương mới | `SixFxDemoWave3.tsx` (`#14`, 0:03–0:06) |
| **FX-13** | **Camera bay trên bàn điều tra vô tận (Infinite Editorial Desk)** | 1 góc máy duy nhất lướt liền mạch qua 3 hồ sơ nối dây đỏ trên mặt bàn rộng | Kể chuỗi nhân quả 3 bước không cắt cảnh | `SixFxDemoWave3.tsx` (`#15`, 0:06–0:09) |
| **FX-14** | **Gấp mở giấy 3D Origami (3D Accordion Fold)** | Tấm thẻ gập 3 nếp giấy 3D có sáng–tối thật rồi bung ra poster mới | Đập bỏ hiểu nhầm cũ → mở ra sự thật mới | `SixFxDemoWave3.tsx` (`#16`, 0:09–0:12) |
| **FX-15** | **Lao xuyên khung vô tận (Infinite PiP Zoom)** | Zoom liền mạch từ điện thoại → hóa đơn → con số chốt không 1 vết cắt | Kéo người xem đi sâu từ bức tranh lớn vào chi tiết số tiền | `SixFxDemoWave3.tsx` (`#17`, 0:12–0:15) |
| **FX-16** | **Vòng lặp vô tận không vết nối (Seamless Loop)** | Khung cuối xoay khớp 100% vào khung mở đầu video | 1 giây cuối mỗi tập để kéo tỷ lệ xem lại | `SixFxDemoWave3.tsx` (`#18`, 0:15–0:18) |

---

## Âm thanh / Nhịp đặc sản đã duyệt
- **Đối đáp 2 giọng (`VieNeu-TTS`, chưa có với giọng chính Quoc Thinh):** Giọng nữ miền Bắc (`Trúc Ly`, vai chủ shop hỏi vặn) ↔ Giọng nam (`Hải Đăng`, vai Cú Luật Sư đáp chốt). Dùng 1 nhịp ngắn ở Hook hoặc giữa video để cắt đơn điệu.

---

## Danh sách đã loại (KHÔNG dùng lại)
- Cọ mực quét lộ ảnh (Ink Brush Reveal)
- Nhịp 12fps + nét rung vẽ tay (Hand-Drawn Boil)
- Tiền xu rơi vật lý (`Matter.js`), kính lúp soi hóa đơn, búa gỗ emoji
- Đổi nền đen đột ngột (`darkBg`), nhiều màu cho số đề mục (`01, 02, 03, 04` phải cùng 1 màu `#CC6B49`)
