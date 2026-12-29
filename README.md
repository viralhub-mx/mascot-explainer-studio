# Mascot Explainer Studio: làm video dọc có linh vật cú luật sư

Từ một chủ đề tới video 9:16 đã chấm điểm, bằng một lệnh: tra nguồn, viết lời, giọng đọc, hình thật, dựng, kiểm, chấm. Kênh "Kiến thức Ecom", tiếng Việt, 45–60 giây.

## 1. Cài (Mac Apple Silicon)

```bash
brew install python@3.12 node ffmpeg && xcode-select --install     # bỏ phần đã có
git clone <địa chỉ repo> mascot && cd mascot
python3.12 -m venv .venv
VH_MODE=run .venv/bin/python scripts/setup_tools.py --cai           # gói Python, Remotion, nhạc, mô hình giọng: khoảng 5 GB
```

Lệnh cuối in bảng: món nào đủ, món nào thiếu và đúng lệnh phải chạy. Chạy lại không có `--cai` thì chỉ soát. Thử máy: `.venv/bin/python -m unittest discover -s tests` (không cần mạng, không tốn tiền).

## 2. Khoá và tài khoản

Chép `.env.example` thành `.env` rồi nạp bằng `set -a; source .env; set +a`, hoặc ghi vào `$VH_HOME/config/secrets.env`. Không đưa khoá vào git, chat hay log.

| Cần | Dùng cho | Không có thì |
|---|---|---|
| `claude` đã đăng nhập | viết lời, viết cảnh, sửa, soát dự phòng | **không chạy được** |
| `ELEVENLABS_API_KEY` | giọng chính Quoc Thinh, tốn credit | đọc bằng Hải Đăng, chạy trên máy, miễn phí |
| `PIXABAY_API_KEY` (miễn phí), `PEXELS_API_KEY` | ảnh chụp thật | ít ảnh thật |
| 9router (`npm install -g 9router`, `NR_KEY`) | vẽ ảnh AI khi không có ảnh thật | cảnh đó phải đổi sang ảnh thật |
| `agy` (Antigravity) đã đăng nhập | tra nguồn, soát lời, nhìn ảnh, chấm bằng Gemini | đặt `VH_TAT_CONG_CU=agy`, Opus 5.6 làm thay |

Hai format hoạt hình cần thêm vài tiếng động có giấy phép cấm phát lại: `.venv/bin/python scripts/khuon_cu_ga.py tieng` in tên và link từng file.

## 3. Làm một tập

```bash
export VH_MODE=run            # edit = chạy thử, dấu vân tay ghi vào kho thử
PY=.venv/bin/python
$PY scripts/make_episode.py --topic '<chủ đề>' --series bh --id bh01_ten_ngan      # tra nguồn, viết lời, rồi dừng
$PY scripts/make_episode.py --id bh01_ten_ngan --approve-narration --by '<tên>'    # sau khi Sếp duyệt lời
$PY scripts/make_episode.py --id bh01_ten_ngan --resume                            # chạy một mạch tới video
```

- Có lời viết sẵn thì thêm `--loi <file.txt>` ở lệnh đầu: máy không đổi chữ nào.
- Dừng giữa chừng: đọc dòng lỗi, sửa đúng chỗ, chạy lại lệnh cuối. Việc đã xong không làm lại, không tốn thêm tiền.
- Video đạt: `outputs/<id>/<id>-FINAL.mp4`. Chưa đạt thì tên file là `<id>-CHUA-DAT-<điểm>.mp4`, đừng đăng; dòng cuối của lệnh ghi `KẾT LUẬN: ĐẠT` hoặc `CHƯA ĐẠT`. Báo cáo điểm, chi phí, thời gian: `outputs/<id>/_make/BAO_CAO.md`.

**Sếp duyệt đúng hai lần:** duyệt lời, và duyệt video trước khi đăng. Ngay trước khi đăng chạy `--kiem-truoc-dang` để mở lại nguồn.

## 4. Sáu format

| Tên | Cờ | Kể bằng |
|---|---|---|
| Cú Diễn | mặc định, `--khuon v6` | thẻ và ảnh lớn, cú làm trò với thẻ |
| Cú Kể Chuyện | `--khuon cu_ke` | hoạt hình, một mình cú |
| Cú và Gà | `--khuon cu_ga` | hoạt hình, gà gặp chuyện, cú chốt |
| Cú Soi Ảnh | `--khuon v5` | ảnh chụp lớn (chưa chiếu được đoạn phim) |
| Phong cách 6 | `--khuon the_ke` | thẻ thông tin và ảnh thật lớn, không có cú, đổi màu theo kênh (`--kenh`) |
| Cú Giảng Bài | không có | chỉ để dựng lại tập cũ, không nhận tập mới |

Tên nhóm, link nhóm hiện ở cuối video và bộ màu từng kênh: `config/kenh.json`. Bài mẫu bịa để học cách khai: `examples/`.

**Dựng thử ảnh tĩnh**, một lệnh cho cả sáu format, không cần giọng, nhạc, ảnh hay duyệt lời:

| Format | Lệnh |
|---|---|
| Cú Diễn | `VH_MODE=edit .venv/bin/python scripts/anh_thu.py examples/mau_v6_dong_goi/episode.json` |
| Cú Kể Chuyện | `VH_MODE=edit .venv/bin/python scripts/anh_thu.py examples/mau_cu_ke_anh_mien_phi/episode.json` |
| Cú và Gà | `VH_MODE=edit .venv/bin/python scripts/anh_thu.py examples/mau_cu_ga_gio_qua/episode.json` |
| Cú Soi Ảnh | `VH_MODE=edit .venv/bin/python scripts/anh_thu.py examples/mau_v5_xep_ke/episode.json` |
| Phong cách 6 | `VH_MODE=edit .venv/bin/python scripts/anh_thu.py examples/mau_the_ke_ten_anh/episode.json` |
| Cú Giảng Bài | `VH_MODE=edit .venv/bin/python scripts/anh_thu.py examples/mau_khuon_cu/episode.json` |

Mỗi câu một khung, gộp ở `outputs/_anh_thu/<id>/to.jpg`; chỉ vài câu thì thêm `--cau 3,7`. Ảnh chưa có hiện ô xám "ẢNH CHƯA CÓ"; giây là ước theo lời, chưa phải giọng thật.
`examples/` chỉ để đọc: lệnh nào cần ghi thì tự làm trên bản chép ở `outputs/_mau/<id>/`. Bài mẫu không so trùng và không ghi vào kho dấu vân tay chung.

## 5. Dữ liệu nằm ở đâu

Repo chỉ có code, linh vật, phông, logo, cấu hình và test. Không có dữ liệu tập nào, không có file nhạc, không có khoá.

| Ở đâu | Có gì |
|---|---|
| `episodes/<id>/`, `outputs/<id>/` (git bỏ qua) | lời, cảnh, nguồn; video, giọng, báo cáo |
| `$VH_HOME`, mặc định `~/mascot-explainer-data`. Dùng chỗ khác thì chạy một lần `VH_HOME=<thư mục> .venv/bin/python scripts/setup_tools.py`, máy tự nhớ cho mọi bản clone | khoá API, nhạc, tiếng động, ảnh đã duyệt, dấu vân tay chống lặp, khoá xếp hàng giữa các bản clone |

## 6. Đọc tiếp

[Quy trình, mã lỗi, cổng, nhiều tập cùng lúc](docs/QUY_TRINH_CHUAN.md) · [Viết lời](docs/VIET_LOI.md) · [Hình thật](docs/DOAN_PHIM.md) · [Giọng](docs/GIONG_DOC.md) · [Chấm điểm](docs/RUBRIC_CHECKER.md) · [Model dự phòng](docs/MODEL_DU_PHONG.md) · Agent đọc thêm [AGENTS.md](AGENTS.md)
Nhạc nền chỉ lấy trong kho `assets/kho/nhac.json`. Trang cũ ở `docs/luu-tru/` không còn hiệu lực.
