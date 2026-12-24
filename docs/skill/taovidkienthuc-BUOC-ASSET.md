# Đoạn cần có trong skill `taovidkienthuc` (khuôn v6, bước tạo asset)

Skill đang chạy nằm trong thư mục bot của Orca, nên không sửa thẳng từ repo. Người quản lý bot chép đoạn dưới vào `SKILL.md` sau khi PR này được gộp,
**thay cho đoạn "Bước 3c" cũ** (đoạn cũ bảo dừng chờ duyệt tờ asset, Sếp đã bỏ ngày 23/12/2026).

---

## Bước 3c. Tạo asset theo tập (khuôn v6) — máy tự kiểm, không chờ duyệt

Áp dụng cho mọi tập mới. Lệnh làm tập luôn kèm `--khuon v6`. Sếp duyệt đúng 2 lần: duyệt lời, và duyệt trước khi đăng. Tập Đỏ cũng vậy.

1. Sau khi Sếp duyệt lời (`--approve-narration`), chạy `make_episode.py --id <id> --resume`. Máy viết file cảnh, tạo asset (ảnh thật từng câu, logo,
   trò và dáng cú, tiếng động, một bài và một đoạn nhạc đúng không khí trong `assets/kho/nhac.json`), tự kiểm, rồi **chạy tiếp tới FINAL trong cùng một lệnh**.
2. Không gửi tờ asset xin duyệt. Tờ `outputs/<id>/asset/to-asset.jpg` vẫn được tạo để xem lại khi cần.
3. Cổng máy vẫn chặn: ảnh lệch câu, thiếu nguồn, logo sai, ảnh bị cấm, lặp ảnh, quá nửa là ảnh vẽ. Lệnh dừng thì đọc dòng lỗi, sửa đúng chỗ đó trong
   `canh.json` rồi `--resume`. Không lách bằng cách sửa file khoá.
4. Tập cũ đang dừng ở mã 12: chỉ cần `--resume`.
5. Có FINAL thì gửi Sếp xem. **Chỉ đăng khi Sếp nói duyệt.**

Mã thoát cần nhớ: 9 = chờ Sếp duyệt lời · 5 = sắp vượt trần, hỏi Sếp · 7 = asset hoặc dựng lỗi. Mã 12 không còn dùng.
Tập thử để kiểm khuôn: `build_episode.py <episode.json> --thu` dựng được ngay, không ra FINAL.
