# Mascot Explainer Studio — bộ DNA làm video linh vật 9:16 "Kiến thức Ecom"

Repo này là **bộ DNA**: code luồng, khung Remotion, linh vật, font, logo, nhạc, cấu hình, rubric và test. Mang sang máy
khác là làm được video **cùng dạng, cùng phong cách**. Repo **không** chứa lịch sử các tập đã làm (thư mục tập, video,
giọng, ảnh đã tải/vẽ, vòng chấm, log, bộ đệm). Các thứ đó sinh ra ở `episodes/<id>/` và `outputs/<id>/`, và đều nằm
ngoài git.

- Dạng video, phong cách, luật viết kịch bản, luồng model: **[`docs/DNA.md`](docs/DNA.md)**
- Quy trình chuẩn dựng 1 tập (thắng khi mâu thuẫn): [`docs/QUY_TRINH_CHUAN.md`](docs/QUY_TRINH_CHUAN.md)
- Một lệnh cả luồng: [`docs/LUONG_MOT_LENH.md`](docs/LUONG_MOT_LENH.md) · Sổ tay cho AI agent: [`AGENTS.md`](AGENTS.md), [`SKILL.md`](SKILL.md)
- Tập mẫu (chỉ kịch bản + storyboard + nguồn, không media): [`examples/tnt04b_ban_etsy_tu_viet_nam/`](examples/tnt04b_ban_etsy_tu_viet_nam/)

## 1. Có gì trong repo

| Thư mục | Nội dung |
|---|---|
| `scripts/` | Luồng: `make_episode.py` (1 lệnh cả tập), `make_batch.py` (cả lô), `build_episode.py` (giọng + ảnh + ghép + render + cổng), `build_audio.py` (VieNeu + chép lời + nhép mỏ), `pixabay_media.py` / `gen_image.py` (ảnh thật → ảnh AI), `run_qa.py` (cổng G1–G20), `neon.py` (Neon qua `agy`), `ai_style.py` (lọc văn phong AI), … |
| `remotion-app/` | Khung dựng: `src/MascotExplainer.tsx`, `design_tokens.json`, `public/mascot/` (cú, 24 ảnh mỏ), `public/fonts/` (Be Vietnam Pro, OFL), `public/logos/` (logo thật + `credits.json`), `public/bgm/` (nhạc piano đã duyệt), `public/sfx/` |
| `config/` | `pronunciation_vi.json`, `tts_lexicon.json`, `vieneu_hard_words.json`, `voice_profile.json`, `ai_style_patterns.json` |
| `docs/` | Luật, quy trình, rubric Neon (`RUBRIC_CHECKER.md`), bảng thẻ cảnh (`BANG_THE_CANH.md`), quy tắc hiệu ứng |
| `assets/` | Sheet gốc của linh vật, `LIBRARY.json` (danh mục kho ảnh; mục nào trỏ tới file không có trên máy thì tự bỏ qua) |
| `tests/` | Test không cần mạng: `.venv/bin/python -m unittest discover -s tests -v` |
| `examples/` | Tập mẫu `tnt04b` (Sếp chấm 9/10) |

## 2. Cài đặt từ đầu trên Mac Apple Silicon

```bash
# 2.1 Công cụ hệ thống (Homebrew)
brew install python@3.12 node ffmpeg sqlite

# 2.2 Python (VieNeu, mlx-whisper, faster-whisper, librosa, OpenCV, …)
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 2.3 Remotion
cd remotion-app && npm install && cd ..

# 2.4 Kiểm môi trường + tạo thư mục active_episode rỗng (repo không chứa dữ liệu tập đang dựng)
.venv/bin/python scripts/setup_tools.py --skip-skills

# 2.5 Biến môi trường
cp .env.example .env        # điền khoá; .env nằm trong .gitignore
set -a; source .env; set +a
```

Dịch vụ ngoài:

| Công cụ | Dùng cho | Cài |
|---|---|---|
| `claude` (Claude Code CLI) | Opus 5.5 Med: viết, lọc văn phong, mọi khâu sửa | `curl -fsSL https://claude.ai/install.sh \| bash`, rồi `claude` để đăng nhập |
| `agy` (Antigravity CLI) | Neon Med: nghiên cứu, C0, chấm K5 | `TODO(Sếp)`: cách cài và tài khoản. `agy` cần Keychain của phiên macOS, nên chỉ chạy trong phiên đăng nhập (không qua SSH hay launchd) |
| 9router | Vẽ ảnh AI (`gpt-image-2.6-sunburst`), nhìn ảnh (`gpt-6.2-sol`) | `npm install -g 9router`, chạy `9router` (cổng 20128). `TODO(Sếp)`: tài khoản nhà cung cấp phía sau 9router. Khoá: `NR_KEY` (xem `.env.example`) |
| Pixabay / Pexels | Ảnh kho thật | Khoá miễn phí: `PIXABAY_API_KEY`, `PEXELS_API_KEY` (Pexels tuỳ chọn) |
| VieNeu | Giọng "Hải Đăng", nhịp tập 3 (4,46 tiếng/giây) | Gói `vieneu` trong `requirements.txt`; model tự tải lần đầu |
| mlx-whisper + faster-whisper | Chép lời 2 mô hình (chọn bản đọc, cổng G4) | Trong `requirements.txt`; model tự tải lần đầu (`HF_TOKEN` cho nhanh hơn) |

Kiểm nhanh sau khi cài:

```bash
.venv/bin/python -m unittest discover -s tests -v
VH_MODE=edit .venv/bin/python scripts/make_episode.py --validate examples/tnt04b_ban_etsy_tu_viet_nam/episode.json
```

## 3. Làm 1 tập từ chủ đề đến FINAL

```bash
export VH_MODE=run
# (tuỳ) tìm chủ đề: gom ~30 chuyện, qua 7 cửa, chấm 100, trình tối đa 5 -> Sếp chọn
.venv/bin/python scripts/topics.py
# bước 1: nghiên cứu -> LỜI THUYẾT MINH (Opus) -> lọc văn phong AI -> C0 trên lời (Neon) -> episodes/<id>/narration.md
#         rồi DỪNG (mã 9) chờ Sếp duyệt lời — cổng Sếp duy nhất
.venv/bin/python scripts/make_episode.py --topic '<chủ đề>' --series tnt --id tnt05_<ten_ngan>
# Sếp đồng ý lời -> khoá sha của lời, rồi chạy tiếp tự động: kịch bản (chia cảnh, thẻ, ảnh; máy so khớp chữ 100 % với lời
# khoá) -> giọng + ảnh -> kiểm trước render -> render + cổng -> Neon chấm
.venv/bin/python scripts/make_episode.py --id tnt05_<ten_ngan> --approve-narration --by '<tên người duyệt>'
.venv/bin/python scripts/make_episode.py --id tnt05_<ten_ngan> --resume
# dừng giữa chừng (Opus/Neon lỗi, vượt trần) -> sửa theo hướng dẫn in ra rồi chạy tiếp
.venv/bin/python scripts/make_episode.py --id tnt05_<ten_ngan> --resume
```

- **Lời thuyết minh trước, kịch bản sau** (item 37, Sếp chốt 20/12/2026): `narration.md` có lời đọc liền, từng câu, nguồn của
  từng số liệu, thời lượng ước tính, kết quả C0 và chi phí. Muốn sửa lời: sửa khối lời trong `narration.md` rồi `--resume`
  (lời qua lọc văn phong + C0 lại, Sếp duyệt lại). Sửa lời sau khi đã khoá cũng vậy: khoá cũ mất hiệu lực.
- Sau khi khoá lời không có cổng duyệt kịch bản. Kịch bản lệch lời khoá dù 1 chữ là luồng dừng (mã 11), không ai tự sửa lời.
- Tuỳ chọn dừng thêm: `--until narration` (tới khi lời khoá), `--until c0` (sau kịch bản), `--until stills` (ảnh tĩnh + MP3).
- Kết quả: `outputs/<id>/<id>-FINAL.mp4`, tờ soát `outputs/<id>/qc/qc_contact_30.jpg`, báo cáo `outputs/<id>/_make/BAO_CAO.md`.
- Bắt đầu tập mới từ tập mẫu: chép `examples/tnt04b_ban_etsy_tu_viet_nam/` thành `episodes/<id_moi>/`, đổi `"id"` cho khớp
  tên thư mục, viết lại lời và nguồn.
- Cả lô nhiều tập: `scripts/make_batch.py` (xem `docs/LUONG_MOT_LENH.md`).

## 4. Thời gian và chi phí tham khảo (tập chuẩn tnt04b, 20/12/2026, M4 16 GB)

| | Số đo |
|---|---|
| Thời gian luồng | **34 phút** (dùng lại nghiên cứu + lời đã duyệt). Tập làm từ đầu: cộng thêm nghiên cứu và viết, khoảng 10–15 phút |
| Bước lời (tới cổng duyệt lời) | **7,7 phút**, Opus ~2,1 USD (8 lượt), Neon 3 lượt C0 — chạy thật 20/12/2026, chủ đề sales tax (`docs/LUONG_MOT_LENH.md`) |
| Claude (Opus 5.5 Med) | **2,4 USD** cho 5 lượt sửa. Tập làm từ đầu ước **5,3–5,7 USD** (trần 7 USD) |
| Neon | 4 lượt (C0 2 vòng, QC 2 lần), chấm 96/100 |
| Giọng | ~3 phút lần đầu, các lần sau dùng bộ đệm |
| Ảnh AI | 8 ảnh: ~1 phút với 6 luồng song song (~4 phút nếu vẽ lần lượt) |
| Mỗi lần render + cổng máy | ~2 phút (render 22 s, cổng QA 70–90 s) |

## 5. Luật vận hành

- Mọi script cần `VH_MODE` (`run` hoặc `edit`). Không đưa khoá vào repo, log hay báo cáo.
- Repo không chứa lịch sử tập: `episodes/*` (trừ `.gitkeep`), `outputs/`, `remotion-app/public/episodes/`, `active_episode/` đều nằm trong `.gitignore`.
- Logo thật phải được commit vào `remotion-app/public/logos/` cùng `credits.json`.
- Thay linh vật: `docs/CUSTOM_MASCOT_GUIDE.md`.
