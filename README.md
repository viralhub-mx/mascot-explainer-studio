# Mascot Explainer Studio — bộ DNA làm video linh vật 9:16 "Kiến thức Ecom"

Repo này là **bộ DNA**: code luồng, khung Remotion, linh vật, font, logo, nhạc, cấu hình, rubric và test. Mang sang máy
khác là làm được video **cùng dạng, cùng phong cách**. Repo **không** chứa lịch sử các tập đã làm (thư mục tập, video,
giọng, ảnh đã tải/vẽ, vòng chấm, log, bộ đệm). Các thứ đó sinh ra ở `episodes/<id>/` và `outputs/<id>/`, và đều nằm
ngoài git.

- Dạng video, phong cách, luật viết kịch bản, luồng model: **[`docs/DNA.md`](docs/DNA.md)**
- Quy trình chuẩn dựng 1 tập (thắng khi mâu thuẫn): [`docs/QUY_TRINH_CHUAN.md`](docs/QUY_TRINH_CHUAN.md)
- Một lệnh cả luồng: [`docs/LUONG_MOT_LENH.md`](docs/LUONG_MOT_LENH.md) · Sổ tay cho AI agent: [`AGENTS.md`](AGENTS.md), [`SKILL.md`](SKILL.md)
- Ví dụ mẫu (nội dung bịa, trung tính, không phải tập thật, không media): [`examples/mau_v6_chup_anh/`](examples/mau_v6_chup_anh/),
  [`examples/mau_v6_dong_goi/`](examples/mau_v6_dong_goi/) (khuôn v6), [`examples/mau_khuon_cu/`](examples/mau_khuon_cu/) (khuôn cũ, chỉ để kiểm máy)

## 1. Có gì trong repo

| Thư mục | Nội dung |
|---|---|
| `scripts/` | Luồng: `make_episode.py` (1 lệnh cả tập), `make_batch.py` (cả lô), `build_episode.py` (giọng + ảnh + ghép + render + cổng), `build_audio.py` + `giong_eleven.py` (giọng + chép lời + nhép mỏ), `pixabay_media.py` / `gen_image.py` (ảnh thật → ảnh AI), `run_qa.py` (cổng G1–G20), `neon.py` (Neon qua `agy`), `doi_model.py` (chọn và chuyển model từng bước, bảng `config/model_buoc.json`), `viet_loi.py` (đề viết lời, `docs/VIET_LOI.md`), `chia_cau.py` (câu dài thành cụm phụ đề), … |
| `remotion-app/` | Khung dựng: `src/MascotExplainer.tsx`, `design_tokens.json`, `public/mascot/` (cú, 24 ảnh mỏ), `public/fonts/` (Be Vietnam Pro, OFL), `public/logos/` (logo thật + `credits.json`), `public/sfx/` |
| `config/` | `pronunciation_vi.json`, `tts_lexicon.json`, `vieneu_hard_words.json`, `voice_profile.json`, `ai_style_patterns.json` |
| `docs/` | Luật, quy trình, rubric Neon (`RUBRIC_CHECKER.md`), bảng thẻ cảnh (`BANG_THE_CANH.md`), quy tắc hiệu ứng |
| `assets/` | Sheet gốc của linh vật, `LIBRARY.json` (danh mục logo dùng chung), `kho/` (dáng cú, trò, `nhac.json`: danh mục 10 bài nhạc; file mp3 không ở trong git, máy mới chạy `VH_MODE=run python scripts/nhac.py tai`) |
| `tests/` | Test không cần mạng: `.venv/bin/python -m unittest discover -s tests -v` |
| `examples/` | 3 ví dụ mẫu trung tính, nội dung bịa, chỉ để học cách khai và để test |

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

# 2.6 Nhạc nền, mô hình nghe lại, mô hình giọng dự phòng (khoảng 4 GB), rồi in bảng còn thiếu gì
VH_MODE=run .venv/bin/python scripts/kiem_tieng.py --tai
```

Dịch vụ ngoài:

| Công cụ | Dùng cho | Cài |
|---|---|---|
| `claude` (Claude Code CLI) | Opus 5.6 Med: viết, mọi khâu sửa; thay Gemini khi hết hạn mức | `curl -fsSL https://claude.ai/install.sh \| bash`, rồi `claude` để đăng nhập |
| `agy` (Antigravity CLI) | Neon Med: nghiên cứu, C0, kiểm ảnh, chấm K5; Opus 5.5 và công cụ vẽ (dự phòng) | `TODO(Sếp)`: cách cài và tài khoản. `agy` cần Keychain của phiên macOS, nên chỉ chạy trong phiên đăng nhập (không qua SSH hay launchd) |
| 9router | Vẽ ảnh AI (`gpt-image-2.6-sunburst`), soát lời dự phòng (`gpt-6.2-sol`) | `npm install -g 9router`, chạy `9router` (cổng 20128). `TODO(Sếp)`: tài khoản nhà cung cấp phía sau 9router. Khoá: `NR_KEY` (xem `.env.example`) |
| `grok` (Grok CLI), **không bắt buộc** | Phần thêm, đứng cuối danh sách dự phòng. Không có thì máy bỏ qua | `TODO(Sếp)`: cách cài và tài khoản |
| Pixabay / Pexels | Ảnh kho thật | Khoá miễn phí: `PIXABAY_API_KEY`, `PEXELS_API_KEY` (Pexels tuỳ chọn) |
| ElevenLabs | Giọng chính "Quoc Thinh", đọc cả bài một lượt ([`docs/GIONG_DOC.md`](docs/GIONG_DOC.md)) | Khoá `ELEVENLABS_API_KEY` trong biến môi trường hoặc `$VH_HOME/config/secrets.env`; thiếu thì máy dùng giọng dự phòng |
| VieNeu | Giọng dự phòng "Hải Đăng", nhịp chuẩn (4,46 tiếng/giây) | Gói `vieneu` trong `requirements.txt`; model tự tải lần đầu |
| mlx-whisper + faster-whisper | Chép lời 2 mô hình (chọn bản đọc, cổng G4) | Trong `requirements.txt`; model tự tải lần đầu (`HF_TOKEN` cho nhanh hơn) |

Kiểm nhanh sau khi cài:

```bash
.venv/bin/python -m unittest discover -s tests -v
VH_MODE=edit .venv/bin/python scripts/make_episode.py --validate examples/mau_v6_dong_goi/episode.json   # phải thoát 0, chỉ có dòng "cảnh báo"
```

## 3. Làm 1 tập từ chủ đề đến FINAL

Tập mới luôn thêm `--khuon v6` ở lệnh đầu (lần sau luồng tự nhớ). Bỏ cờ này là rơi về khuôn cũ, luật chống lặp R6 chặn tập mới của khuôn đó.

```bash
export VH_MODE=run
ID=bh01_ten_ngan          # <mã series><số>_<tên ngắn>
# (tuỳ) tìm chủ đề: gom ~30 chuyện, qua 7 cửa, chấm 100, trình tối đa 5 -> Sếp chọn
.venv/bin/python scripts/topics.py
# 1. nghiên cứu, máy mở từng link kiểm trích dẫn -> viết lời một mạch (docs/VIET_LOI.md) -> C0 cùng lúc Opus tự tra lại số liệu ở nguồn gốc
#    -> một lượt nghe thử như người xem -> episodes/<id>/narration.md, rồi DỪNG (mã 9) chờ Sếp duyệt lời
#    có lời viết sẵn thì thêm --loi <file.txt>: nạp nguyên văn, không đổi chữ
.venv/bin/python scripts/make_episode.py --topic '<chủ đề>' --series bh --id $ID --khuon v6
.venv/bin/python scripts/make_episode.py --id $ID --approve-narration --by '<tên người duyệt>'
# 2. kịch bản cảnh từ lời đã khoá (máy so khớp chữ 100 %) -> TẠO ASSET, máy tự kiểm (tờ asset để xem lại: outputs/<id>/asset/to-asset.jpg)
#    -> giọng -> dựng -> cổng máy -> Neon chấm -> FINAL. Không dừng chờ duyệt; cổng máy trượt thì mới dừng
.venv/bin/python scripts/make_episode.py --id $ID --resume
# 3. Sếp xem FINAL và duyệt trước khi đăng; ngay trước khi đăng kiểm lại nguồn (ĐẠT / CÓ THAY ĐỔI, không sửa lời)
.venv/bin/python scripts/make_episode.py --id $ID --kiem-truoc-dang
# 4. sau 48 giờ, người đăng gõ số (số không có thì bỏ trống)
.venv/bin/python scripts/so_lieu.py ghi $ID --xem-qua-3s 41.5 --luot-xem 5200 --vao-nhom 9
# dừng giữa chừng (Opus/Neon lỗi, hết số vòng) -> sửa theo hướng dẫn in ra rồi chạy lại lệnh --resume
```

- Sếp duyệt đúng 2 lần: **duyệt lời** (khoá lời) và **duyệt trước khi đăng** (chốt 23/12/2026). Áp cho mọi tập, kể cả tập Đỏ.
- **Lời thuyết minh trước, kịch bản sau** (Sếp chốt 20/12/2026): `narration.md` có lời đọc liền, từng câu, nguồn của
  từng số liệu, kết quả đối chiếu kèm link, thời lượng ước tính, kết quả C0 và chi phí. Muốn sửa lời: sửa khối lời trong `narration.md` rồi `--resume`
  (lời qua C0 + đối chiếu lại, Sếp duyệt lại). Sửa lời sau khi đã khoá cũng vậy: khoá cũ mất hiệu lực.
- Kịch bản lệch lời khoá dù 1 chữ là luồng dừng (mã 11), không ai tự sửa lời. Đổi ảnh, trò, dáng, nhạc sau khi asset đã khoá thì máy tự kiểm và khoá lại.
- Tuỳ chọn dừng thêm: `--until narration` (tới khi lời khoá), `--until c0` (sau kịch bản), `--until stills` (ảnh tĩnh + MP3).
- Không có trần tiền (Sếp bỏ 24/12/2026), báo cáo ghi đủ chi phí từng bước. Muốn có trần thì đặt `VH_CAP_USD`.
- Không gọi AI trả phí để viết: `VH_WRITER=manual`. Luồng in việc cần viết ra `outputs/<id>/_make/VIEC_CAN_VIET_*.md`, người viết xong thì `--resume`.
- Kết quả: `outputs/<id>/<id>-FINAL.mp4`, tờ soát `outputs/<id>/qc/qc_contact_30.jpg`, báo cáo `outputs/<id>/_make/BAO_CAO.md`.
- Cách khai file cảnh: xem `examples/mau_v6_*/` và `docs/KHUON_V6.md`.
- Cả lô nhiều tập: `scripts/make_batch.py` (xem `docs/LUONG_MOT_LENH.md`).

## 4. Thời gian và chi phí tham khảo (đo 20/12/2026, M4 16 GB, khuôn cũ, lúc đó dùng Opus 5.5)

| | Số đo |
|---|---|
| Thời gian luồng | **34 phút** (dùng lại nghiên cứu + lời đã duyệt). Tập làm từ đầu: cộng thêm nghiên cứu và viết, khoảng 10–15 phút |
| Bước lời (tới cổng duyệt lời) | **7,7 phút**, Opus ~2,1 USD (8 lượt), Neon 3 lượt C0 |
| Claude (Opus Med) | **2,4 USD** cho 5 lượt sửa. Tập làm từ đầu ước **5,3–5,7 USD** |
| Neon | 4 lượt (C0 2 vòng, QC 2 lần) |
| Giọng | ~3 phút lần đầu, các lần sau dùng bộ đệm |
| Ảnh AI | 8 ảnh: ~1 phút với 6 luồng song song (~4 phút nếu vẽ lần lượt) |
| Mỗi lần render + cổng máy | ~2 phút (render 22 s, cổng QA 70–90 s) |

## 5. Luật vận hành

- Mọi script cần `VH_MODE` (`run` hoặc `edit`). Không đưa khoá vào repo, log hay báo cáo.
- Repo không chứa lịch sử tập. Mọi thứ sinh ra khi làm tập nằm trong `.gitignore`: `episodes/*` (trừ `.gitkeep`), `outputs/`,
  `remotion-app/public/episodes/`, `public/active/`, `active_episode/`, `anti_repetition_log.local.json`, `assets/LIBRARY.local.json`.
  Dấu vân tay chống lặp và kho ảnh đã duyệt nằm ngoài repo (`docs/CHONG_LAP_VA_KHO.md` mục 1).
- Viết luật hay bài học vào docs thì viết thành luật chung, không ghi tên hay mã tập.
- Logo thật phải được commit vào `remotion-app/public/logos/` cùng `credits.json`.
- Thay linh vật: `docs/CUSTOM_MASCOT_GUIDE.md`.
