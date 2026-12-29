# AGENTS.md: sổ tay cho agent làm việc trong repo này

Đọc trang này và [`docs/QUY_TRINH_CHUAN.md`](docs/QUY_TRINH_CHUAN.md) trước khi làm. Hai trang nói khác nhau thì theo quy trình chuẩn.

## 1. Đọc gì khi nào

| Việc | Trang |
|---|---|
| Các bước, lệnh, mã thoát, cổng, nhạc, hình, chống lặp, chạy nhiều tập, độ dài, đăng | [`docs/QUY_TRINH_CHUAN.md`](docs/QUY_TRINH_CHUAN.md) |
| Viết lời (trang duy nhất về cách viết) | [`docs/VIET_LOI.md`](docs/VIET_LOI.md) |
| Cú Diễn (`v6`, mặc định) · Cú Kể Chuyện (`cu_ke`) · Cú và Gà (`cu_ga`) · Cú Soi Ảnh (`v5`) · Phong cách 6, không có cú (`the_ke`) | [`KHUON_V6`](docs/KHUON_V6.md) · [`KHUON_CU_KE`](docs/KHUON_CU_KE.md) · [`KHUON_CU_GA`](docs/KHUON_CU_GA.md) · [`KHUON_V5`](docs/KHUON_V5.md) · [`KHUON_THE_KE`](docs/KHUON_THE_KE.md) |
| Cú Giảng Bài: chỉ dựng lại tập cũ | [`docs/BANG_THE_CANH.md`](docs/BANG_THE_CANH.md) |
| Ảnh màn hình, đoạn phim | [`docs/DOAN_PHIM.md`](docs/DOAN_PHIM.md) |
| Hiệu ứng và tiếng động theo nghĩa câu | [`docs/QUY_TAC_HIEU_UNG.md`](docs/QUY_TAC_HIEU_UNG.md) |
| Giọng, từ khó đọc | [`docs/GIONG_DOC.md`](docs/GIONG_DOC.md) |
| Chấm video | [`docs/RUBRIC_CHECKER.md`](docs/RUBRIC_CHECKER.md) |
| Model từng bước, hết hạn mức thì sao | [`docs/MODEL_DU_PHONG.md`](docs/MODEL_DU_PHONG.md) |

`docs/luu-tru/` là trang cũ, không còn hiệu lực. Đừng làm theo.

## 2. Luật không được phá

1. Sếp duyệt đúng 2 lần: **duyệt lời** (khoá lời) và **duyệt trước khi đăng**. Agent không duyệt thay. Giữa hai lần đó máy tự chạy, cổng máy vẫn chặn.
2. Lời đã khoá thì không đổi một chữ.
3. Người làm không tự chấm. Điểm trượt không đổi người chấm.
4. Không bịa số, nguồn, link, trải nghiệm. Tin, luật, thuế phải có link cụ thể máy mở được.
5. 18 % đáy sạch. Không mờ chồng. Cú là ảnh nguyên con. Nền giấy kem `#F5F1E8`, màu nhấn `#CC6B49`; riêng `the_ke` không có cú, màu theo bộ nhận diện của kênh.
6. Búa mở màn trong 1 giây đầu, bằng 120 % giọng (trừ `the_ke`: không có búa, vào lời ngay). Nhạc trong kho `assets/kho/nhac.json`, bằng 20 % giọng. Chữ `AI` đọc "ây-ai". Quoc Thinh đọc một lượt là dùng, máy không chấm chữ; Hải Đăng vẫn kiểm.
7. Ảnh thật được có bàn tay, hoặc người không rõ mặt (từ sau lưng, cắt trên vai); thấy rõ mặt thì cấm. Ảnh AI không vẽ người, không vẽ tay. Không bản đồ, cờ, watermark, ảnh dính chữ tiếng Anh, ảnh lệch câu.
8. Mọi con số nằm ở `config/bang_so.json`; kênh, nhóm và màu theo kênh ở `config/kenh.json`; model ở `config/model_buoc.json`. Không ghi số hay tên model rải trong code.

## 3. Khi sửa code

- Repo công khai: không tên, mã, lời, ảnh, dữ liệu của tập nào trong code, test, tài liệu, commit. Dữ liệu mẫu tự bịa. Không đưa mp3 nhạc hay khoá vào git.
- Tập đã dựng phải dựng lại y như cũ: thứ mới là lựa chọn thêm, tập cũ không khai thì không đổi.
- Mỗi thay đổi có test. Chạy: `.venv/bin/python -m unittest discover -s tests` và `(cd remotion-app && npx tsc --noEmit)`.
- Mọi script cần `VH_MODE`. Đường dẫn dữ liệu chung lấy từ `vh_paths.vh_home()`, không viết cứng.
- Thay đổi đi qua PR, không push thẳng `main`.
