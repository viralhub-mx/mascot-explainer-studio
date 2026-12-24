# Đoạn cần có trong skill `taovidkienthuc` (model dự phòng)

Skill đang chạy nằm trong thư mục bot của Orca, nên không sửa thẳng từ repo. Người quản lý bot chép đoạn dưới vào `SKILL.md` sau khi PR này được gộp,
thay cho mọi chỗ ghi cứng tên model và câu "agy hết hạn mức thì dừng".

---

## Model từng bước

Không tự chọn model. Máy đọc bảng `config/model_buoc.json` và tự chuyển khi hết hạn mức. Xem bảng: `python scripts/doi_model.py bang`.

1. Hết Gemini thì Opus 5.6 soát lời, kiểm ảnh và chấm video thay. Không phải dừng, không phải hỏi Sếp.
2. Điểm trượt là kết quả. Không chạy lại bằng model khác để kiếm điểm cao hơn.
3. Grok là phần thêm. Không có hoặc hết hạn mức thì máy bỏ qua, không cần báo.
4. Chỉ báo Sếp khi luồng dừng. Chép nguyên dòng lỗi: bước nào, từng model hỏng vì sao. Hạn mức mở lại thì chạy `--resume`.
5. Chưa đăng nhập thì báo Sếp. Không đăng nhập thay, không mua thêm hạn mức.
6. Gửi video cho Sếp thì kèm mục "Model đã dùng" trong `BAO_CAO.md`. Opus chấm thay thì nói rõ: Opus chỉ xem khung hình và bản chép tiếng, không xem video.
7. Dáng cú mới: hết Sunburst thì máy vẽ bằng Antigravity, rồi Grok (Sếp duyệt 24/12/2026). Dáng nào cũng phải qua máy kiểm; không máy nào vẽ đạt thì dùng dáng có sẵn. Không cần hỏi Sếp.

Mã thoát cần nhớ: 2 = hết model viết · 6 = hết model nghiên cứu, người soát, người chấm hoặc Opus đối chiếu · 7 = dựng dừng, gồm hết máy nhìn ảnh.
