# Đoạn cần có trong skill `taovidkienthuc` (cổng người xem)

Skill đang chạy nằm trong thư mục bot của Orca, nên không sửa thẳng từ repo. Người quản lý bot chép đoạn dưới vào `SKILL.md` sau khi PR này được gộp,
**thay cho cách chạy tay bằng `cong-nguoi-xem.md`**.

---

## Bước 1c. Cổng người xem — máy tự chạy, sau C0, trước khi trình lời

Sếp chốt 24/12/2026: mọi lời đưa Sếp phải qua cổng đóng vai người xem, "cả 2 phải 9/10 trở lên".

1. Không chạy tay. `make_episode.py` và `make_batch.py` tự chấm sau C0: vai A là người lướt giải trí, vai B là khán giả của tập (`khan_gia` trong `research.json`).
2. Mỗi bản mở đầu chấm riêng. Có ít nhất 1 bản qua là trình. Gửi Sếp thì ghi điểm của cả 3 bản, nói rõ bản nào trượt.
3. Không bản nào qua thì máy tự sửa, soát C0 lại, chấm lại, tối đa 3 vòng.
4. Mã thoát 14 = hết vòng vẫn trượt. Báo Sếp điểm thật từng vòng và lý do người xem bỏ. Không xoá `nguoi_xem.json`, không chạy lại cùng lời để kiếm điểm. Sếp muốn dùng thì duyệt như thường.
5. Mã thoát 6 ở bước 6c = chưa chấm được. Đó là lỗi, không phải qua. Hạn mức mở lại thì `--resume`.
6. Lời Sếp đã khoá: máy chỉ ghi nhận xét. Sếp dặn giữ y lời thì ghi `"giu_nguyen_van": "<nguyên văn lời Sếp dặn>"` vào `narration.json` trước khi `--resume`.
7. Lời viết ngoài luồng (không có `narration.json`) thì đưa vào luồng rồi chạy, đừng chấm bằng lệnh riêng: chấm riêng không lưu phiếu, không đếm vòng.
