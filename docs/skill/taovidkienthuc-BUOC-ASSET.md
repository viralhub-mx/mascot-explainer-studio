# Đoạn cần thêm vào skill `taovidkienthuc` (khuôn v6, bước tạo asset)

Skill đang chạy nằm trong thư mục bot của Orca, nên không sửa thẳng từ repo. Người quản lý bot chép đoạn dưới vào `SKILL.md` sau khi PR này được gộp.

---

## Bước 3c. Tạo asset theo tập (khuôn v6) — DỪNG chờ Sếp duyệt

Áp dụng cho mọi tập mới. Lệnh làm tập luôn kèm `--khuon v6`.

1. Sau khi Sếp duyệt lời (`--approve-narration`), chạy `make_episode.py --id <id> --resume`. Máy viết file cảnh rồi tự tạo asset: ảnh thật từng câu, logo,
   trò và dáng cú, tiếng động, một bài nhạc.
2. Lệnh dừng với **mã 12**. Đây là chỗ chờ Sếp, không phải lỗi. Gửi Sếp **tờ asset** `outputs/<id>/asset/to-asset.jpg` kèm: số ảnh thật / ảnh AI, dáng cú mới,
   bài nhạc, tiền đã tiêu.
3. **Không tự duyệt, không dựng trước.** Chỉ khi Sếp nói duyệt mới chạy `make_episode.py --id <id> --approve-asset --by '<tên Sếp>'`.
4. Sếp chê chỗ nào thì sửa đúng chỗ đó trong `canh.json`, chạy `--resume`, gửi tờ mới. Đổi ảnh, trò, dáng hay nhạc sau khi duyệt thì phải duyệt lại.
5. Duyệt xong chạy `--resume` để dựng tới FINAL.

Mã thoát cần nhớ: 9 = chờ duyệt lời · 12 = chờ duyệt tờ asset · 5 = sắp vượt trần tiền, hỏi Sếp.
Tập thử để kiểm khuôn: `build_episode.py <episode.json> --thu` dựng được ngay, không ra FINAL.
