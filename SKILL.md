---
name: mascot-explainer-studio
description: Làm video dọc 9:16 tiếng Việt có linh vật cú luật sư, hoặc thẻ thông tin không có cú (Facebook Reels, TikTok, Shorts) từ một chủ đề tới video đã chấm điểm, bằng một lệnh. Dùng khi cần làm tập mới, làm lại tập cũ, hoặc chạy cả lô.
---

# Mascot Explainer Studio

1. Đọc `AGENTS.md`, rồi `docs/QUY_TRINH_CHUAN.md` (trang quy trình duy nhất) và trang của format sẽ dùng (`docs/KHUON_*.md`).
2. Máy mới: `.venv/bin/python scripts/setup_tools.py` in món còn thiếu kèm lệnh.
3. Làm tập: `make_episode.py --topic … --id … [--khuon …] [--kenh …]`, dừng chờ Sếp duyệt lời; `--approve-narration --by '<tên>'`; `--resume` tới FINAL. Không tự duyệt lời thay Sếp.
4. Lệnh dừng thì đọc dòng lỗi, sửa đúng chỗ trong `episodes/<id>/`, chạy lại `--resume`. Không sửa code, không lách cổng, không đổi chữ của lời đã khoá.
5. Người làm không tự chấm. Có FINAL thì gửi Sếp xem kèm mục "Model đã dùng" trong `BAO_CAO.md`; chỉ đăng khi Sếp nói duyệt.
