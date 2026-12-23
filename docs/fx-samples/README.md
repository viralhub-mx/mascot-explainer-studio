# Thư mục Mã Mẫu Hiệu Ứng Remotion (`docs/fx-samples/`)

> **Ghi chú M4 (item 47, Sếp chốt 21/12/2026):** trên máy M4 màu nhấn là **`#CC6B49`** (mọi số đề mục cùng 1 màu này), không phải `#E0532C` ghi bên dưới; nhép mỏ librosa RMS, không Rhubarb. Khi dùng mẫu chỉ lấy logic chuyển động, 2–3 hiệu ứng/video. Quy trình chính: `docs/DNA.md` mục 5.

> **Cách dùng:** Đây là các file mẫu tham khảo thuần React/Remotion (không ảnh hưởng tới build chính trong `remotion-app/src/`). Khi đưa vào tập thật trên máy M4, **giữ nguyên phong cách & bảng màu của kênh (`docs/DNA.md`)**, chỉ bê phần logic chuyển động (interpolate / spring / CSS 3D / SVG mask) và ghép vào cảnh phù hợp.

## Bản đồ file ↔ mã hiệu ứng trong `docs/KHO_HIEU_UNG_DUYET.md`

| File mẫu | Hiệu ứng **ĐÃ DUYỆT** được phép dùng | Hiệu ứng **KHÔNG DÙNG** |
| :--- | :--- | :--- |
| `SixFxDemo.tsx` | `FX-01` (`#1` Xé giấy) · `FX-02` (`#2` Lấy nét ống kính) · `FX-03` (`#3` Bảng lật số sân bay) · `FX-04` (`#6` Biến hình biểu tượng) | **Bỏ `#4` (Cọ mực)** và **Bỏ `#5` (Rung vẽ tay 12fps)** |
| `SixFxDemoWave2.tsx` | `FX-05` (`#7` Thẻ nghiêng 3D + vệt sáng) · `FX-06` (`#8` Thanh kéo Trước/Sau) · `FX-07` (`#9` Phóng cận văn bản + bút nhớ dòng) · `FX-08` (`#10` Đường nối dòng tiền) · `FX-09` (`#11` Lật thẻ 3D) · `FX-10` (`#12` Màn trập chuyển cảnh) | — |
| `SixFxDemoWave3.tsx` | `FX-11` (`#13` Bay xuyên lỗ số `0`) · `FX-12` (`#14` Sách nổi 3D) · `FX-13` (`#15` Bàn điều tra vô tận) · `FX-14` (`#16` Gấp giấy Origami 3D) · `FX-15` (`#17` Lao xuyên khung vô tận) · `FX-16` (`#18` Vòng lặp không vết nối) | — |
| `SixFxDemoWave4.tsx` | *(Tham khảo thêm, chỉ dùng khi Boss yêu cầu)* `#19` Quét X-Quang · `#20` Khóa chữ chớp báo chí · `#21` Máy in hóa đơn nhiệt · `#22` Quả địa cầu 3D đường bay tiền · `#23` Đồng hồ đo rủi ro · `#24` Chú Cú tương tác đẩy/kéo thẻ | — |
