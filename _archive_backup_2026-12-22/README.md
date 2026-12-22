# Kho lưu 22/12/2026 — dời ra khỏi luồng, KHÔNG xoá

| File | Vì sao dời |
|---|---|
| `bgm/bgm_o3_serious_piano_118bpm_cc0.mp3` | Freesound 707899 (guitarman213) báo "Deleted sound": không kiểm lại được giấy phép. Chưa dùng tới khi Sếp chốt |
| `bgm/bgm_o4_upbeat_april_99bpm_cc0.mp3` | Freesound 608392 (kjartan_abel): metadata ghi CC0 nhưng mô tả tác giả ghi CC BY-SA 4.0, hai bên mâu thuẫn |

Muốn dùng lại: tìm được giấy phép rõ ràng → `git mv` về `remotion-app/public/bgm/`, thêm vào `BGM_APPROVED` (`scripts/make_batch.py`) và `README_MOODS.md`.
