# Kho lưu 22/12/2026 — dời ra khỏi luồng, KHÔNG xoá

| File | Vì sao dời |
|---|---|
| `bgm/bgm_o3_serious_piano_118bpm_cc0.mp3` | Freesound 707899 (guitarman213) báo "Deleted sound": không kiểm lại được giấy phép. Chưa dùng tới khi Sếp chốt |
| `bgm/bgm_o4_upbeat_april_99bpm_cc0.mp3` | Freesound 608392 (kjartan_abel): metadata ghi CC0 nhưng mô tả tác giả ghi CC BY-SA 4.0, hai bên mâu thuẫn |

Muốn dùng lại: tìm được giấy phép rõ ràng → `git mv` về `remotion-app/public/bgm/`, thêm vào `BGM_APPROVED` (`scripts/make_batch.py`) và `README_MOODS.md`.

## Đợt 3 (khuôn v6), dời ngày 22/12/2026

| File | Vì sao dời |
|---|---|
| `khuon6/Tap3.tsx` | Bản tách nháp viết riêng cho tập 3; đã thay bằng `remotion-app/src/khuon6/Khuon6.tsx` dùng chung |
| `anh_thu/` (chỉ ở máy, không đưa lên git) | Ảnh thử của tập thử, trùng ảnh tập 3 hoặc không hợp câu |
| `giong_thu/` (chỉ ở máy, không đưa lên git) | Giọng thử của tập thử, đã thay bằng lượt đọc rõ hơn |
| `anh_thu/vong2/` (chỉ ở máy, không đưa lên git) | Ảnh bị loại ở tập thử: quả địa cầu có Biển Đông, lịch 2016, logo Twitter cũ, toà nhà có cờ |
