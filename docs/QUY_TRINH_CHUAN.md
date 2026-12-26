# QUY TRÌNH CHUẨN — làm 1 tập video linh vật (bản 4 — v3.8 repo gốc `467b343`, Sếp giao 18/12/2026)

Đây là **tài liệu duy nhất** mô tả cách làm một tập, từ chủ đề tới gói đăng bài và chẩn đoán sau 48 h.
**Mọi con số lấy từ `config/bang_so.json`** (6 quyết định của Sếp 22/12/2026); số ở đây lệch thì bảng số thắng. Khuôn cho tập mới: `docs/KHUON_V6.md` (có thêm **bước tạo asset theo tập** giữa kịch bản và dựng, máy tự kiểm, không chờ duyệt; ở mục nào hai tài liệu khác nhau về cảnh, cú, búa, ảnh thì KHUON_V6 thắng với tập khai `"khuon": "v6"`). Khuôn trước: `docs/KHUON_V5.md`.
Khi tài liệu khác (README, SKILL.md, PRODUCTION_RULES.md, DECISION_MATRIX.md) nói khác, **tài liệu này thắng**.
Điều phối nhiều tập song song (lô, làn, nhịp tuần): [`docs/DIEU_PHOI_NHIEU_TAP.md`](DIEU_PHOI_NHIEU_TAP.md).
Sau đợt công cụ v3.8 **khuôn dựng đóng băng** cho các vòng video: vòng video chỉ đổi dữ liệu tập (`episode.json`, ảnh, từ điển).
**Mục tiêu gọn: ~15–20 phút máy + người cho 1 tập** (không tính chờ Sếp): chỉ **6 cổng ĐẠT/LOẠI** chặn FINAL (mục 3); mọi kiểm khác vẫn chạy nhưng **chỉ cảnh báo**.
**Tài liệu tham khảo, không phải khuôn:** `docs/WINNING_STRUCTURES.md` (5 khung xương video triệu view) và phần khung kể chuyện trong `docs/VIRAL_HOOKS_AND_HUMANIZER.md` chỉ để **học nhịp và tư duy giữ chân** — **không bắt chước nội dung, không rập khuôn**; mỗi video tuỳ biến theo chủ đề, cảm xúc, thời lượng riêng.

## 1. Sáu bước, Sếp duyệt hai lần

Sếp duyệt đúng 2 lần: **duyệt lời** (khoá lời) và **duyệt trước khi đăng** (chốt 23/12/2026). Áp cho mọi loại tập, kể cả tập Đỏ. Giữa hai lần đó máy tự chạy;
mọi cổng máy (ảnh, nguồn, logo, ảnh cấm, chống lặp, số vòng sửa, 6 cổng ĐẠT/LOẠI) vẫn chặn. Không có trần tiền (Sếp bỏ 24/12/2026), chi phí vẫn ghi đủ.
Ngay trước khi đăng chạy `make_episode.py --id <id> --kiem-truoc-dang`; sau 48 giờ ghi số bằng `scripts/so_lieu.py`.

| Bước | Việc | Lệnh / người | Ra | Qua khi | Thời gian mục tiêu |
|---|---|---|---|---|---|
| **1. Chủ đề + nguồn** | Chọn chủ đề bằng `scripts/topics.py` (7 cửa, chấm 100, trình tối đa 5; `docs/LUONG_MOT_LENH.md` Bước 0); tham khảo nhịp ở `docs/WINNING_STRUCTURES.md` (**chỉ tham khảo**); kiểm chứng mọi số liệu/điều luật bằng nguồn gốc (ghi `BRIEF.md`); xem lịch sử 5 tập gần nhất (máy tự đưa vào lời dặn; `python scripts/anti_repeat.py`, `anti_repetition_log.local.json`) để không lặp chuỗi cảnh, dáng cú (kiểu mở đầu được trùng, Sếp bỏ luật 24/12/2026) | Maker | `episodes/<id>/BRIEF.md` | Mọi số có nguồn; không trùng log | 5–10 phút |
| **2. Lời thuyết minh** | Viết **1 thân bài + 3 bản mở đầu** khác kiểu (8 kiểu, kho `docs/VIRAL_HOOKS_AND_HUMANIZER.md`), Sếp chọn 1, **15–20 câu ngắn 7–12 từ** cho bài 45–60 s, dài hơn thì thêm câu (`docs/LUONG_MOT_LENH.md`) (mỗi câu 1 nhịp hình) → `tools/humanizer` khử văn AI (tuỳ: 4 mẫu `tools/fabric-patterns/`) → `script_lint.py` (độ dài theo tốc độ giọng đang dùng, văn AI, từ VieNeu khó) → **C0 soát logic/số** (1 worker độc lập, khác người viết, mục 1b), cùng lúc **Opus tự tra nguồn gốc** từng số liệu (`scripts/doi_chieu.py`, không xem kết luận của C0). Tham khảo khi viết: [`docs/THAM_KHAO_VIET_KICH_BAN.md`](THAM_KHAO_VIET_KICH_BAN.md) (10 ý kể chuyện, chọn ý hợp bài; không phải cổng hay tiêu chí chấm, khác luật đang có thì theo luật) | Maker viết; worker khác soát | `narration.json`, `narration.md`, `script_review.json` (`QUA`) | lint ≥ 85, C0 `QUA` | 5–10 phút |
| 🔶 **Sếp duyệt lần 1: lời** | Sếp duyệt **lời thuyết minh** (item 37, Sếp chốt 20/12/2026: lời viết + C0 trước, kịch bản sau; sau khi khoá lời, kịch bản và các bước sau chạy tự động) | Sếp | `episodes/<id>/narration.md` → `make_episode.py --approve-narration` → `narration.lock.json` (sha) | Lời đã khoá; kịch bản khớp lời khoá 100 % chữ | — |
| **3. Tài nguyên → `episode.json`** | Hình theo từng câu (mục 4). **Luật hình:** khái niệm trừu tượng (phí, tỷ lệ, ngưỡng, luật, thuế, hoàn tiền) → **thẻ dữ liệu** `bar_threshold` (cột + vạch ngưỡng đỏ), `calc` (bảng tính), `split` có `icon` (thay `split_compare` của repo gốc), `steps`, `bars`, `bigstat`, `strike` — **không ảnh stock**; ảnh chụp **chỉ cho đồ vật cụ thể**, qua **Bài test Che Chữ** (che phụ đề vẫn đoán đúng ý câu), **mỗi ảnh tối đa 1 lần** (cổng 5); logo thật qua `scripts/fetch_logo.py`, logo tối trên nền đen tự có ô trắng bo góc; mọi khối chữ `textWrap: balance`; ảnh/thẻ hiện dần theo lời đọc, không vội. **Giọng:** mục 3b. **Nhạc:** 1 bài trong kho 10 bài (`assets/kho/nhac.json`), khoá 20 % giọng (−14 dB dưới RMS), giữ đều, không tự nén nhỏ khi nói | Maker; `gen_image.py`, `fetch_logo.py`, `build_episode.py` | `episode.json`, ảnh, `voice.mp3` (bộ đệm) | mốc chữ đúng (C1) | 3–5 phút |
| **4. Ảnh tĩnh + MP3** | `build_episode.py <ep> --stills`: 1 ảnh tĩnh giữa mỗi câu + `voice_mix.mp3` (giọng + nhạc đã trộn chuẩn) + lưới gộp; câu đổi so với lần trước đánh dấu **ĐỔI** | Maker | `outputs/<id>/_review/still_XX.jpg`, `stills_grid.jpg`, `voice_mix.mp3` | — | **< 60 s** (đo: 11 s khi giọng có sẵn) |
| *(soát ảnh tĩnh)* | Người làm xem lưới ảnh + nghe MP3 (sửa hình/chữ lúc này rẻ nhất). Không phải lần duyệt của Sếp | Maker | — | — | — |
| **5. Dựng Full HD + cổng tự động** | `build_episode.py <ep>`: render 1080×1920 30 fps **đúng 1 lần**, trộn nhạc, **6 cổng ĐẠT/LOẠI** (mục 3) + cảnh báo; song song: **kiểm độc lập nhẹ** (Checker khác maker, `docs/RUBRIC_CHECKER.md`, mở `qc_contact_1s.jpg` + `qc_transitions.jpg` + xem trọn video) | Maker chạy; Checker chấm | `<id>-FINAL.mp4` (chỉ khi qua cổng), `qc/` | 6 cổng đạt; Checker ≥ 85, 0 lỗi chặn | ~3 phút dựng + chấm |
| 🔶 **Sếp duyệt lần 2: trước khi đăng** | Sếp xem video; chưa duyệt thì không đăng | Sếp | Sếp ghi duyệt (`OK:v<N>`) | — | — |
| **6. Lưu + đăng + đo** | Lưu kho; `PUBLISH.md` (tiêu đề bìa, caption, hashtag, bình luận ghim); thêm 1 dòng vào `anti_repetition_log.local.json` (file cục bộ, không commit; kiểu hook, chuỗi cảnh, chuyển cảnh, dáng cú, nhạc, CTA); **sau 48 h** điền bảng chẩn đoán (dưới) | Maker | `PUBLISH.md`, log | — | 15 phút + 10 phút sau 48 h |

**Bảng chẩn đoán sau 48 h** (chỉ số yếu → khâu cần sửa ở tập sau):

| Chỉ số yếu | Khâu cần sửa |
|---|---|
| Ít view | Hook 2 giây đầu |
| Ít like | Ý tưởng |
| Ít comment | Cảm xúc |
| Xem ngắn (giữ chân thấp) | Nhịp |
| Ít share | Độ gần gũi |
| Ít save | Giá trị |

**Bộ lõi dùng hằng ngày:** EnrichLabs, `last30days`, `TubeLabHQ`, `script_lint.py`, `humanizer`, `fetch_logo.py`, librosa RMS (nhép mỏ, trong `build_audio.py`), Remotion, `run_qa.py`. Công cụ nặng/nâng cao (`fabric`, GSAP, Rough.js, `asr_bench.py`, `pron_test.py`, `--redraw`, `--preview`) **chỉ lôi ra khi cần**.
4 bộ đã tải vào `./tools/` (ngoài git, mục 2). Nano Banana: chưa có — ảnh dùng **9router** (`gen_image.py`).

**Maker không tự chấm, không tự tuyên bố "đạt".** Maker chỉ báo "đã qua cổng tự động" và chuyển cho Checker.

### 1b. Cổng soát kịch bản (trước khi dựng)

**Cổng C0 (giữ từ quy trình của mình, chặn):** 1 worker **độc lập** soát riêng logic & số liệu/luật **trước khi Sếp duyệt lời**.

1. Người viết xong `episode.json` + `BRIEF.md` (nguồn) → chạy `script_lint.py episodes/<id>/episode.json` (độ dài, câu dài, văn AI, **từ VieNeu hay đọc sai** kèm từ thay).
2. `python scripts/script_review.py episodes/<id>/episode.json --prompt` → in lời giao việc (ghi kèm `_review_prompt.md`) cho **một worker khác người viết**.
3. Người soát kiểm **từng câu**: (1) mỗi con số và khẳng định có nguồn — số chỉ là ví dụ thì trên hình ghi "VÍ DỤ"; (2) lập luận đúng ngoài đời (vd: khách mua 3 món cùng shop thì sàn có gộp 1 đơn không); (3) phép tính đúng dấu, đúng kết quả; (4) lời hứa CTA làm được; (5) không lặp ý; (6) không dùng từ trong `docs/VIENEU_TU_KHO.md` (hoặc có bằng chứng đã thử giọng và Whisper nghe đúng); (7) so sánh cùng loại.
4. Người soát ghi `episodes/<id>/script_review.json` (`verdict` `QUA`/`KHONG_QUA`, `script_sha`, `writer`, `reviewer`, từng câu). Kịch bản sửa sau khi soát → mã đổi → **soát lại**.
5. `build_episode.py` kiểm phiếu trước mọi bước (thoát 6 nếu thiếu/sai mã/trùng người). Tập `"internalSample": true` (mẫu nội bộ, không đăng) chỉ cảnh báo.

### 1c. Chia model — "Claude làm, Neon kiểm" (Sếp duyệt 18/12/2026)

**Model dự phòng** (Sếp chốt 24/12/2026): hết hạn mức thì mỗi bước chuyển sang model khác theo `config/model_buoc.json`; luật, dấu hiệu lỗi và mã thoát ở
[`docs/MODEL_DU_PHONG.md`](MODEL_DU_PHONG.md). Bảng dưới là phân công khi mọi model còn hạn mức. Gemini hết thì Opus 5.6 soát và chấm thay: phiên mới, chấm mù, báo cáo ghi rõ.

**Neon** = `gemini-4-neon-medium` ở mọi bước của luồng video (Sếp chốt 20/12/2026), gọi qua `agy --print`, bọc trong **`scripts/neon.py`** (dùng lại được cho mọi bước):

```bash
.venv/bin/python scripts/neon.py --id <episode_id> --name <viec> --prompt-file p.txt --file a.txt --file BRIEF.md [--timeout 1500]
```

- Neon chỉ thấy **thư mục tạm** `$VH_HOME/tmp/neon/<id>/<viec>_<giờ>/` chứa prompt + đúng các file `--file` (không thấy repo).
- Lưu `outputs/<id>/qc/neon/<viec>_<giờ>.{prompt.txt,raw.json,err.txt,json,meta.json}` (`meta.json`: số giây, token, mã thoát).
- Thoát `0` có JSON · `3` Neon trả lời nhưng không tách được JSON · `4` lỗi đăng nhập, hạn mức hoặc Keychain. Trong luồng: **hết hạn mức → chuyển model dự phòng; chưa đăng nhập → DỪNG, báo Sếp nguyên văn, không lách** · `5` lỗi khác của agy.
- **Chỉ chạy trong phiên Orca trên M4** (agy cần Keychain của phiên macOS) — không qua SSH, không đưa vào `launchd`.
- **Chấm mù:** không đưa kết quả/điểm của bên kia, không nói ai viết; đặt tên bản trung tính (X/Y/Z) và **xáo lại mỗi vòng**, giữ bảng tên thật ở ngoài thư mục Neon.

| Bước | Claude (làm) | Neon (kiểm) |
|---|---|---|
| 1 Chủ đề + nguồn | đọc nguồn chính thức, viết `BRIEF.md` (luật: dẫn **văn bản gốc**, điều/khoản; trang thứ cấp chỉ để tìm) | tìm chủ đề nóng / nguồn tiếng Việt; **đối chiếu số trong BRIEF với nguồn** (đưa kèm PDF gốc) |
| 2 Lời thuyết minh | viết 1 thân bài + 3 bản mở đầu, sửa; một lượt Opus riêng đối chiếu số liệu ở nguồn gốc | **C0** soát logic & số liệu (Neon là người soát độc lập: `script_review.json` `writer=claude`, `reviewer=neon`); rồi **cổng người xem** đọc thử (`docs/LUONG_MOT_LENH.md`) |
| 3 `episode.json` / ảnh / giọng | viết `episode.json`, chạy dựng | kiểm ảnh (quá 85 % hạn mức thì Opus nhìn thay); ảnh AI do gpt-image-2.6-sunburst vẽ |
| 4 `--stills` | xuất ảnh tĩnh + MP3 | xem lưới ảnh tĩnh, ghi lỗi bố cục cho người làm |
| 5 Full HD | dựng + 6 cổng + `run_qa.py` | **người chấm thứ hai** cả MP4 (hình, bố cục, số liệu, tiếng vấp) theo `docs/RUBRIC_CHECKER.md`; **soát từng chữ giọng vẫn là 2 mô hình Whisper trên M4** (Neon "nghe theo kịch bản", yếu ở mức từ); Claude checker chỉ để **phân xử** khi cần |
| 6 Đăng | `PUBLISH.md` | góp ý tiêu đề bìa / hook; sau 48 h đọc số, chẩn đoán |

**Luật bất đồng:** lỗi chặn (sai số, sai logic, sai luật) **chỉ cần 1 bên bắt là sửa**; điểm thẩm mỹ lệch → **Sếp quyết**.

**Thời gian Neon đo thật** (18/12/2026, lúc đó dùng mức High): tìm chủ đề có tìm web ~5 phút; chấm 1 MP4 ~11–14 phút (370–550 nghìn token vào).

**C0 trước khi duyệt lời (chưa có `episode.json`):** `script_review.py episodes/<id>/scripts/<ban>.txt --prompt` — mỗi dòng là 1 câu;
`script_sha` tính y như từ `episode.json` (nối các câu bằng xuống dòng) nên phiếu vẫn khớp nếu `phrases[].text` giữ đúng từng dòng đã duyệt.

## 2. Chuẩn bị (1 lần cho mỗi máy)

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt   # VieNeu, faster-whisper, mlx-whisper, librosa, scipy, PIL
.venv/bin/python scripts/setup_tools.py --skip-skills                 # kiểm ffmpeg/ffprobe/node/npm + gói Python (Rhubarb KHÔNG còn cần)
cd remotion-app && npm install && cd ..
```
4 bộ nghiên cứu/kịch bản vào `./tools/` (thư mục ngoài git). Trên M4 tải bằng `git clone --depth 1` để ghi được commit
(`setup_tools.py` không có `--skip-skills` sẽ tự tải zip nhánh `main`, nhưng nó **tự xoá thư mục tạm** — trái luật không xoá của Viral Hub, nên không dùng phần đó trên M4):

| Bộ | Nguồn | Commit (18/12/2026) | Cần khoá? |
|---|---|---|---|
| `tools/last30days` | https://github.com/mvanhorn/last30days-skill | `736e2ea715d5` | Có: tài liệu nêu `XAI_API_KEY`, `SCRAPECREATORS_API_KEY`, `X_BEARER_TOKEN`, `OPENROUTER/OPENAI/GOOGLE_API_KEY` tuỳ nguồn — **chưa cấp**, TODO(Sếp) |
| `tools/youtube-research-skills` | https://github.com/TubeLabHQ/youtube-research-skills | `9573e36cdaa0` | Có: chạy qua TubeLab MCP (một số kỹ năng cần gói trả phí) — **chưa cấp**, TODO(Sếp) |
| `tools/humanizer` | https://github.com/blader/humanizer | `a7d8ee075f06` | Không (bộ hướng dẫn viết) |
| `tools/fabric-patterns/` (4 mẫu: `extract_wisdom`, `create_micro_summary`, `improve_writing`, `write_micro_essay`) | https://github.com/danielmiessler/fabric `data/patterns/*/system.md` | `fa72c0067985` | Không (chỉ là prompt) |

Mã tải về là mã bên ngoài: chỉ đọc/dùng làm hướng dẫn, **không chạy script trong đó** khi chưa soát.
Khoá ảnh AI (9router) — nạp vào biến môi trường, **không in, không ghi ra file/log/commit/báo cáo**:
```bash
export NR_KEY=$(sqlite3 ~/.9router/db/data.sqlite "select key from apiKeys where name='Default Key' limit 1")
```
(`build_episode.py` tự nạp khoá theo cách này nếu chưa có, và gỡ khoá khỏi môi trường của Remotion.)

## 3. Cổng tự động

### 3a. Sáu cổng ĐẠT/LOẠI — chặn FINAL (`docs/PRODUCTION_RULES.md` §10, `scripts/run_qa.py` `CORE_GATES`)

| # | Cổng | Kiểm gì (khoá trong `qa_report.json`) | Ngưỡng |
|---|---|---|---|
| 1 | Kỹ thuật phát sóng | `G6_format` + `G7_loudness`: 1080×1920, yuv420p tv, 3 thẻ bt709, AAC 48 kHz stereo; EBU R128 | đúng hết; −14,5 LUFS ± 1 |
| 2 | Nhép mỏ | `G5b_lipsync`: `lipsync.json` (librosa RMS) ≥ 2 nhịp đóng/mở mỗi giây tiếng nói; không lần mở nào > 0,28 s (RMS tự giữ ≤ 0,20 s) | 100 % |
| 3 | Cặp mỏ | `G5_beak_pairs`: dáng tập dùng + 6 dáng gốc — mỏ đóng/mở khác nhau ≥ 350 px và **không đổi gì ngoài vùng mỏ** | 100 % |
| 4 | Dáng khớp câu | `G5c_pose_context`: `curious` (dấu ?) chỉ trên câu có "?" | 0 lỗi |
| 5 | Không trùng ảnh | `G14_duplicate_images`: cùng 1 file ảnh ở 2+ cảnh | 0 |
| 6 | Giọng đúng chữ | `G4_voice_wer`: cắt từng câu từ bản trộn cuối, chép bằng 2 mô hình (mlx `whisper-large-v3-turbo` + faster-whisper medium) — **không chữ nào cả 2 mô hình cùng nghe sai** (trừ `g4_accept`); lặng giữa câu ≥ 0,15 s; WER câu ≤ 0,20, trung bình ≤ 0,08 | 100 % |
| 7 | Số đúng từng khung | `G15_number_frames`: OCR (Apple Vision) mọi khung 1 s đầu của mỗi số | 0 số sai |
| 8 | Bố cục v4 (Sếp 18/12/2026, `scripts/qa_v4.py`) | `G16_dark_background` nền tối phẳng > 10 % vùng thẻ liên tục > 0,5 s · `G17_text_only_frame` vùng thẻ chỉ có chữ (tiêu đề, nhãn, thẻ logo chưa có logo) > 0,5 s · `G18_off_centre` nội dung trong thẻ (trừ thẻ tiêu đề căn trái) lệch tâm > 40 px liên tục > 0,5 s · `G19_waiting_slot` ô chờ trống (dòng tiền nét đứt, "? ? ?", vế so sánh chưa hiện) > 0,3 s | 0 |
| 11 | Nhạc và mức giọng (Sếp 24/12/2026, `scripts/qa_nhac.py`) | `G23_nhac_va_giong` + `R2_nhac_khac_tap_truoc`: bài trong `assets/kho/nhac.json`, đúng sha256, đúng không khí, khác 3 tập gần nhất; đo trên video cuối: riêng giọng, nhạc so với giọng, độ đều, đỉnh | giọng −14,5 ± 1 LUFS; nhạc −14 ± 0,5 dB, từng 5 giây lệch ≤ 2 dB; đỉnh ≤ −2 dBTP |

Ngoài 6 cổng, chỉ còn 2 điểm dừng **trước khi dựng** (không phải kiểm chất lượng): **C0** soát kịch bản (`build_episode.py` thoát 6 — giữ theo quy trình của mình) và **lỗi dữ liệu** không dựng được (chữ neo `at` không có trong lời đọc, thiếu ảnh, thiếu `aspect`, loại thẻ lạ — `compose_scene.py` thoát 2).

### 3b. Giọng (bước 3)

- **1 phiên thu duy nhất** cho cả tập (`"voiceSession"` trong `episode.json`, vd `"2026-12-18a"`; đổi phiên = mọi câu đọc lại trong **cùng 1 lần chạy**). **Cấm** ghép bản thu của nhiều phiên/nhiều ngày.
- **Giọng chính Quoc Thinh** (Sếp chốt 26/12/2026, [`GIONG_DOC.md`](GIONG_DOC.md)): đọc cả bài một lượt, tăng tốc đúng 10 %, không chỉnh nhịp từng câu, chỉ chèn thêm lặng ở chỗ nghỉ còn thiếu. Các luật một phiên, từng câu, 4,46 tiếng/giây trong mục này là của giọng dự phòng Hải Đăng.
- **Hải Đăng: câu ngắn 7–12 từ**, mỗi câu đọc riêng (`voice_mode: "sentence"`), **nhịp chuẩn** (Sếp chốt 22/12/2026): từng câu về **4,46 tiếng/giây**, trần 4,5, `atempo` 0,86–1,06, rút lặng trong câu (`config/bang_so.json`, `build_audio.py` `chinh_nhip`); **cấm** tự chỉnh `atempo` từng câu bằng tay; **cấm** đọc dính cả bài 1 hơi (`whole` bị chặn trong `build_audio.py`).
- **Mỗi câu 3 bản** (cùng phiên, cùng tốc độ); Whisper trên M4 chép mỗi bản bằng **2 mô hình** (mlx turbo + faster-whisper medium) và tự chọn bản **cả 2 mô hình nghe đúng 100 % mọi chữ**; không bản nào đạt → đọc thêm tối đa 3 bản; vẫn lệch → chọn bản ít chữ "cả 2 cùng sai" nhất, **báo Sếp, không tự đổi chữ** (`voice_report.json`).
- **Lặng:** **0,22 s** giữa câu trong mục; sang mục **0,52 s**; trong câu chỉ ở dấu phẩy, hai chấm. Tập cũ còn ghi `voiceTempo` vẫn 0,15–0,25 s / 0,45 s. Mép mỗi bản cắt theo đo năng lượng (chừa 0,05 s trước / 0,08 s sau), **không dùng `silenceremove`**, 48 kHz.
- **Nhép mỏ:** librosa RMS trên `voice.mp3` (30 khung/giây, nghỉ → khép, đang nói → đóng/mở theo giọng, giữ tối đa 0,20 s). **Bỏ Rhubarb** (chỉ hợp tiếng Anh).

### 3c. Kiểm thêm — CHỈ CẢNH BÁO (vẫn chạy, không chặn; Sếp quyết bỏ hẳn hay giữ)

Đặt `VH_STRICT_RULES=1` để các kiểm ở bước ghép cảnh/kiểm ảnh (C1b, C2, C3, tỷ lệ ô) dừng như trước. Các kiểm trong `run_qa.py` ngoài 6 cổng luôn chỉ ghi `warnings`.

| Cổng | Ở đâu | Kiểm gì | Ngưỡng | Khi trượt |
|---|---|---|---|---|
| C2 Độ dài | `compose_scene.py` (từ 120 s: luôn thoát 3; dưới 45 s: cảnh báo, `VH_STRICT_RULES=1` → thoát 3) | Video = chữ cuối + giữ cảnh cuối | Ưu tiên 45–60 s, trần dưới 120 s (trên 60 s chỉ nhắc); giữ cảnh cuối ≤ 3 s | **Sửa kịch bản** (thêm/bớt ý), không kéo giãn giọng/khoảng lặng |
| C3 Ảnh trong ô | `image_check.py` (cảnh báo; `VH_STRICT_RULES=1` → thoát 4) | Render đúng ô như video, AI thị giác riêng hỏi: ảnh có minh hoạ đúng ý câu, vật chính có bị cắt, có điều cấm/người/chữ tiếng Anh | Tỷ lệ ô đo được lệch khai báo ≤ 15 %; 5 câu trả lời đều đạt | `--redraw N` vẽ lại theo lý do; lệch tỷ lệ → sửa `"aspect"` theo số đo |
| G1 Phủ vùng thẻ | `run_qa.py` | Mỗi 2 khung: vùng thẻ y 285–1045 phủ nội dung thật; mảnh nhỏ < 1,5 % vùng (VS lẻ, 1 pill) không tính | dưới 35 % quá 0,5 s → ghi `warnings` trong `qa_report.json`, khung bị đánh dấu đỏ trên `qc_contact_30.jpg` | Sếp chốt 17/12/2026: không phải luật cứng. Maker xem và thường sửa bằng cách cho thẻ chính hiện đầu câu; Checker chấm theo rubric |
| C1b Luật hình | `compose_scene.py` (cảnh báo; `VH_STRICT_RULES=1` → thoát 2) | (a) thẻ `steps` khai `op` cho mọi bước sau bước 1, có `value` thì **tính lại chuỗi phép tính** và chặn nếu `=` sai; cấm trường `symbol` cũ · (b) câu có thẻ `question` phải có **một thẻ lớn** (`bigstat/stat/image/strike/bars/beforeafter`) hiện từ đầu câu · (c) vế `split` không được neo `+N:` (hai vế hiện trong cùng câu nói về chúng) · (d) `bars`: `display` phải bằng `value`, độ dài thanh = value/max · (e) **vòng 4:** hai vế `split` phải hiện cách nhau ≤ 0,3 s (không vế nào đứng một mình) · (f) cảnh mới (không còn thẻ cũ nào giữ lại) phải mở bằng **thẻ chính** (`image/bigstat/stat/split/bars/strike/beforeafter/header/question`), không mở bằng hàng `steps/pills/boxes` mờ · (g) thẻ đầu của cảnh mới không được có `at` (nó luôn hiện đầu câu) | 100 % | Sửa `episode.json` |
| G2 Cỡ chữ | `run_qa.py` | TSX không có số `fontSize` viết tay; token | thân chữ ≥ **34** px, nhãn/pill/ô bước ≥ **30** px (hiện: body 34, label 30, pill 30, phụ đề 46) | Sửa `design_tokens.json`, không hạ min |
| G2b Chữ trên điện thoại | `run_qa.py` (`qa_extra.py`) | (a) mọi token chữ × 390/1080 ≥ 10 px; (b) mỗi giây đo các dòng chữ trong khung (đo ở độ phân giải gốc, quy về màn 390 px) | (a) 100 %; (b) dòng nào có cỡ chữ đo được < 8 px → chặn (phép đo đọc thấp ~25 % với dòng chữ thường ngắn, nên ngưỡng đo thấp hơn sàn token) | Tăng token / bỏ chữ nhỏ. Xem `qc_phone_390.jpg` |
| G3 Độ dài file | `run_qa.py` | ffprobe + chữ cuối Whisper | Ưu tiên 45–60 s; **từ 120 s thì chặn**, trên 60 s chỉ ghi chú; **cảnh cuối sau chữ cuối ≤ `tailHoldMaxSec` (3 s)** — đo thật trên file, không tin số khai | như C2; cảnh cuối dài → hạ `tail_hold_sec` |
| G8 Ảnh đã kiểm | `run_qa.py` | `qc/image_check.json` đủ ô, đều đạt, không có ảnh vẽ lại sau lần kiểm | 100 % | chạy lại `image_check.py` |
| G9 Số trên màn hình | `run_qa.py` (`qa_extra.py`) | Mọi con số video vẽ ra (thẻ, pill, bước, thanh, CTA, phụ đề, dòng kênh) — đọc từ dữ liệu render `scene.json`, đúng thứ Remotion vẽ — phải nằm trong `validNumbers` của `episode.json` | 0 số lạ; thiếu `validNumbers` = trượt | Sửa số trên thẻ hoặc bổ sung `validNumbers` (kèm nguồn trong BRIEF) |
| G11 Thứ tự hiện | `run_qa.py` (`qa_extra.py`) | Đọc `scene.json`: (a) mọi thẻ/bước/vế/pill có `at` không được hiện **sớm hơn chữ neo > 0,3 s** (compose ghi `_anchorT` = lúc giọng đọc chữ đó); (b) thẻ **kết quả** (`bigstat/stat/strike`) không được hiện trước bước `=` của thẻ `steps` cùng câu | 0 lỗi | Sửa `at`/thứ tự thẻ |
| G2c Phông chữ | `run_qa.py` (`qa_extra.py`) | 5 file `public/fonts/BeVietnamPro-*.ttf` có đủ; mọi ký tự video vẽ ra có glyph trong cả 5 độ đậm (fontTools); TSX nạp phông bằng `delayRender` + `document.fonts.check` + `cancelRender` (render **lỗi** nếu phông không nạp được, không âm thầm rơi về phông hệ thống); token `family` bắt đầu bằng `Be Vietnam Pro` | 100 % | Tải lại phông / sửa token |
| G12 Chuyển cảnh | `run_qa.py` (`qa_v38.py`) | Mỗi lần đổi cảnh: soi 30 khung/giây từ 0,1 s trước tới 0,4 s sau — mọi khung từ lúc đổi phải có cảnh mới **đậm đủ** (điểm ảnh đậm ≥ 20 % khung đã ổn định 0,7 s sau): không khung trống, không khung mờ chồng. Tờ `qc/qc_transitions.jpg` (10 khung/giây) | 0 khung lỗi | Mẫu dựng: thẻ hiện **đục ngay từ khung đầu** (chỉ trượt/phóng, không mờ dần) |
| G13 Âm đuôi | `run_qa.py` (`qa_v38.py`) | Mức âm cảnh cuối (sau chữ cuối 0,3 s) so với các khoảng lặng giữa bài chỉ có nhạc (trung vị cửa sổ 100 ms, bỏ chỗ SFX còn kêu) | ≤ +2 dB | Trộn: 1 mức tăng cố định cho cả bài, mốc là giọng |
| G2d Dải follow | `run_qa.py` (`qa_v38.py`) | Dải "+ FOLLOW" 1 dòng ở 1080×1920 (cao ≤ 100 px); compose đo chữ bằng phông thật, quá dài thì bỏ khẩu hiệu | 100 % | — |
| W chữ lẻ | `run_qa.py` (`qa_v38.py`) | Phụ đề có dòng cuối chỉ 1 chữ ngắn (< 22 % dòng dài nhất). Mẫu dựng dùng `textWrap: balance` cho mọi khối chữ | — | Sửa câu nếu Checker thấy xấu |
| G10 Hình khớp câu | `run_qa.py` (`qa_extra.py`) | Mỗi câu lấy 2 khung (40 % và 80 % câu) + câu đang đọc → AI thị giác riêng (bước 8 trong `config/model_buoc.json`): hình có nói đúng ý câu không | mọi câu khớp; trượt in câu + giây; chi tiết `qc/g10_visual.json`, khung `qc/g10/` | Sửa thẻ/ảnh của câu đó |
| W luật hình (bước ghép) | `run_qa.py` đọc `scene.json` `_warnings` | Các luật C1b/C2 bị vi phạm lúc ghép cảnh | — | Sửa `episode.json` nếu Checker thấy lỗi |

Ngưỡng nằm ở `config/voice_profile.json` (độ dài, WER, số bản, lặng), `remotion-app/src/design_tokens.json` (cỡ chữ, vùng, giữ cảnh cuối) và đầu `scripts/run_qa.py` (`CORE_GATES`, phủ vùng, LUFS).
Báo cáo đầy đủ: `outputs/<id>/qc/qa_report.json` (`core_gates` = kết quả 6 cổng). Trượt 1 trong **6 cổng** → `[BLOCKED]`, chỉ có `_work/<id>-candidate.mp4` để soi, **không có FINAL**. Mọi kiểm khác chỉ hiện `WARN`.

Tờ cho người chấm (không phải cổng): **`qc/qc_contact_1s.jpg` (mỗi giây 1 khung, có ghi giây)**, `qc/qc_transitions.jpg` (khung quanh mỗi lần đổi cảnh), `qc/qc_lipsync_strip_2s.jpg`, `qc/qc_phone_390.jpg` (khung cỡ điện thoại 390 px, mỗi 5 s), `qc/qc_contact_30.jpg` (30 khung, mỗi khung ≈ thời lượng/30 ≈ 1,5 s, có ghi giây), `qc/qc_coverage.png`, `qc/qc_image_slots.jpg`, `qc/qc_sheet_9grid.jpg`, `qc/qc_closeup_1x1.jpg`, `qc/qc_mascot_pairs.jpg`, `_work/voice_report.json`.

## 4. Viết `episode.json` (schema 2)

Mẫu đầy đủ của khuôn cũ: `examples/mau_khuon_cu/episode.json`; khuôn v6: `examples/mau_v6_*/` + `docs/KHUON_V6.md` (thư mục tập `episodes/<id>/` không nằm trong git — xem `docs/DNA.md`). Kiểu dữ liệu: `remotion-app/src/types.ts`.

```jsonc
{ "schema": 2, "id": "bh01_x", "channelName": "KIẾN THỨC ECOM", "channelHandle": "", "channelTagline": "kiến thức bán hàng thực chiến",
  "voice": "Quoc Thinh", "voiceSession": "2026-12-18a", "bgmFile": "calm-background-228740.mp3", "bgmBatDau": 9.66, "signTextLines": ["Đến lượt", "bạn!"],
  "segments": [ { "id": "s01_x", "pose": "pointing", "pause": 0.35, "boost_db": 0.4,
      "phrases": [ { "text": "Câu đọc.", "hl": ["chữ tô cam"], "pose": "pointing", "pauseAfter": 0.2,
                     "cards": [ ...thẻ của câu này... ] } ] } ] }
```

- **Tên kênh:** "Kiến thức Ecom" (trên video viết `KIẾN THỨC ECOM`; hashtag `#kienthucecom`). Handle: TODO(Sếp) — để trống `channelHandle`, không dùng handle cũ. Chưa gắn logo kênh cho tới khi Sếp chốt.
- **Mỗi câu (phrase) là một nhịp hình.** `cards` = thay cả chồng thẻ từ câu này; `addCards` = thêm vào chồng đang có; không ghi gì = giữ nguyên chồng của câu trước.
- **Mốc theo giọng:** `"at": "ba nghìn"` — thẻ/ô/bước hiện đúng lúc giọng đọc tới chữ đó (viết như lời đọc, số bằng chữ). Không có `"at"` → hiện ngay đầu câu (cách nhau 0,12 s). `"+1:combo"` = chữ "combo" ở câu kế tiếp. **Không còn mốc khung hình cố định.**
- **Chuyển cảnh (tự động trong `compose_scene.py`):** câu có `cards` mới → **thẻ mới đầu tiên luôn hiện ngay đầu câu** (vòng 4: thẻ đó **không được** có `"at"` — compose chặn; và phải là thẻ chính, không phải hàng `steps/pills/boxes`), bước/ô/pill không có `at` sáng cùng thẻ; **bước/ô có `at` luôn chờ đúng chữ** (vòng 4 bỏ luật "bước 1 luôn sáng cùng thẻ" — đó là gốc lỗi pill 6% hiện sớm @13,1 s). Thẻ kết quả (`bigstat` 11%) neo vào chữ đọc kết quả, không hiện trước bước `=`. Thẻ cũ chỉ rời khi thẻ mới vào → không có khung chỉ còn tiêu đề mờ / thẻ xám. Chỉ đặt `"at"` muộn cho chi tiết phụ (bước 2–4, vế phải, pill).
- **Câu hỏi / câu twist:** luôn có **một thẻ lớn** lấp giữa vùng thẻ từ đầu câu (`bigstat` số sốc, `image` minh hoạ, `strike`, `bars`, `beforeafter`) — `question` + vài pill nhỏ là bị chặn (C1b).
- **Hình nói đúng câu đang đọc:** thứ hiện trên màn hình phải nói **đúng ý câu đang đọc**, không phải ý câu sau/câu trước. Ví dụ sai: câu "Bốn: test bằng lô hàng nhỏ" mà hình chỉ có "Ôm kho lớn". G10 kiểm tự động.
- **Vế so sánh:** `split`/VS có 2 vế → **cả hai vế hiện trong cùng câu đang nói về chúng** (cấm `+N:` trên vế; vế trái hiện đầu câu, vế phải neo chữ trong câu đó). Câu nào chỉ nói một vế thì dùng thẻ một vế (`image`, `stat`).
- **Giữ thẻ qua câu:** đặt `"key"` cho thẻ; câu sau ghi `{ "key": "s05_steps" }` → thẻ giữ nguyên, không bật lại.
- **Loại thẻ:** `header` (số mục, icon, tiêu đề, pill, phụ đề) · `stat` (số + nhãn + pill + ảnh) · `bigstat` (một con số rất to cho câu then chốt) · `image` · `steps` (các bước sáng dần theo `at`; **mỗi bước sau bước 1 khai `op`**: `+` `−` `×` `÷` `=` `→` — ký hiệu nối trên màn hình lấy từ `op`, không viết tay; có `value` ở mọi bước thì compose tính lại và chặn nếu sai, vd `{"value":"20.000đ"},{"op":"−","value":"1.200đ"},{"op":"=","value":"18.800đ"}`) · `split` (2 vế, mỗi vế có `title/value/image/logo/pill/desc/lines/at`; `lines` = 1–3 dòng chữ to (dòng đầu màu nhấn) cho vế không có ảnh — vế không ảnh được căn giữa, logo cao 110 px; hai vế phải hiện cách nhau ≤ 0,3 s; `"vs": true` → VS chỉ hiện khi **cả hai vế** đã lên) · `vs` (huy hiệu VS giữa thẻ trên và dưới, hiện khi cả hai đã lên) · `question` (thẻ tối) · `boxes` · `pills` · `cta` (gõ bình luận, tim chạy, follow — mốc `typeAt`, `heartAt`, `followAt`).
- **3 thẻ mới (v3):**
  - `strike` — số cũ bị gạch, số mới thay vào: `{"type":"strike","label":"PHÍ CỐ ĐỊNH","old":"12.600đ","new":"6.600đ","sub":"gộp 1 đơn","newAt":"sáu nghìn"}`. Dùng khi câu nói "từ A còn B" / "không phải A mà là B".
  - `bars` — so sánh độ lớn bằng thanh ngang, **độ dài đúng tỷ lệ số** (compose tính `value/max`, `display` phải bằng `value`): `{"type":"bars","title":"…","items":[{"label":"3 đơn lẻ","value":12600,"display":"12.600đ"},{"label":"1 combo","value":6600,"display":"6.600đ","at":"combo"}]}`. Dùng khi hai/ba số cùng đơn vị cần thấy chênh lệch.
  - `beforeafter` — trước → mũi tên → sau (mỗi bên `tag/label/value/image`; bên sau hiện ở `afterAt`): dùng cho câu chuyển trạng thái ("mở gian hàng 0đ → tháng đầu vẫn lỗ").
- **3 thẻ dữ liệu từ repo gốc v3.8 (ghép vào khuôn schema 2):**
  - `bar_threshold` — cột đứng + **vạch ngưỡng đỏ nét đứt** (cột vượt ngưỡng viền đỏ); compose kiểm `display` = `value`, chiều cao = value / `max` (mặc định 1,15 × số lớn nhất): `{"type":"bar_threshold","title":"DOANH THU NĂM","threshold":1000,"thresholdLabel":"NGƯỠNG 1 TỶ","items":[{"label":"Shop A","value":800,"display":"800 triệu"},{"label":"Shop B","value":1200,"display":"1,2 tỷ","at":"một tỷ hai"}],"note":"Vượt ngưỡng → phải kê khai","noteAt":"kê khai"}`. Dùng cho luật/thuế/hoàn tiền có mốc.
  - `calc` — bảng tính nhỏ (dòng hiện theo `at`, kết quả hiện ở `resultAt`, trước đó hiện "? ? ?"): `{"type":"calc","title":"ĐƠN 20 NGHÌN","items":[{"label":"Phí giao dịch 6%","value":"1.200đ"},{"label":"Phí cố định","value":"3.000đ","at":"ba nghìn","highlight":true}],"resultLabel":"TỔNG PHÍ","resultValue":"4.200đ","resultAt":"bốn nghìn hai"}`.
  - `split` có **`icon`** (+ `iconLabel`) ở mỗi vế = ô biểu tượng thay ảnh stock cho ý trừu tượng (bản `split_compare` của repo gốc); `divider` đổi chữ "VS" (vd `"SO VỚI"`). Logo trên vế tối tự nằm trong **ô trắng bo góc**.
- **So sánh cùng loại:** hai vế của `split`/VS phải cùng một đại lượng (tổng phí với tổng phí, phí cố định với phí cố định) — ví dụ: 12.600đ (3 đơn lẻ) vs 6.600đ (1 combo).
- **Số liệu một khối:** `"value": "21%"`, `"3.000đ"`, `"7,5%"`, `"200 triệu"`, `"x3"` — tiền tố/hậu tố cùng cỡ, cùng dòng. **Ô số không bao giờ hiện giá trị sai:** số nguyên nhỏ ≤ 20, phần trăm, hệ số (`x3`) và thứ hạng (`#4`) hiện **ngay giá trị cuối** kèm nảy; từ vòng 3 **không số nào đếm** (`timing.countUpSec` = 0) vì tờ 1 giây vẫn chụp được "19.997đ" lúc đang chạy — v3.9 vòng 2: số hiện ngay giá trị cuối + phóng nhẹ, **G15 OCR mọi khung chặn** (mục 4b); số tim CTA hiện đúng `heartTarget`, không nhảy — **không có số mặc định** (số bịa là lỗi chặn): không khai `heartTarget` thì chỉ trái tim đập, không hiện số.
- **Số hợp lệ:** khai `"validNumbers": ["12.600đ", "6.600đ", "3", "x3", …]` ở đầu `episode.json` — mọi số vẽ trên màn hình (kể cả số mục `01`, số tim CTA nếu có khai `heartTarget` thật) phải có ở đây, kèm nguồn trong `BRIEF.md` (G9).
- **Số ví dụ:** số không có nguồn chỉ được dùng như ví dụ minh hoạ và **thẻ phải ghi "VÍ DỤ"** (vd "200 triệu").
- **Bố cục:** vùng thẻ 285–1045 px luôn được lấp đầy: thẻ có ảnh giãn chiếm chỗ trống (`grow`), chồng không có ảnh thì chia đều. Bố cục cố định trong cả câu (thẻ chưa tới lượt vẫn giữ chỗ) nên không nhảy.
- **Ô ảnh** bắt buộc khai báo:
  ```jsonc
  "image": { "src": "episodes/<id>/s04_bang_phi.jpg", "aspect": "2:1",
             "meaning": "bảng đối soát phí BỊ TRỪ trên laptop…", "forbid": ["biểu đồ đi lên", "người", "chữ tiếng Anh"],
             "draw": "mô tả cảnh cho máy vẽ (tuỳ chọn)" }
  ```
  `aspect` = tỷ lệ ô thật (lần đầu chưa biết thì đoán; `image_check.py` in số đo để sửa). Ảnh lệch tỷ lệ ô > 25 % tự dùng `contain` trên nền cùng tông mép ảnh, còn lại `cover`.
- **Dáng cú theo câu.** Khuôn v6: 6 dáng `curious, pointing, shocked, magnifier, eureka, sign` **đã ẩn ở khuôn v6** (Sếp chốt 23/12/2026; ảnh vẫn giữ, chỉ khuôn cũ dùng), chọn trong bảng tra `python scripts/khuon6.py bang`. Khuôn cũ: câu khẳng định → `pointing`; đối lập gây sốc → `shocked`; câu hỏi → `curious` (cấm trên câu khẳng định, G5c); soi số → `magnifier`; giải pháp → `eureka`; kêu gọi bình luận → `sign`.
  **Kho cú 12/12 của repo gốc v3.8** (`public/mascot/`, 24 ảnh mỏ đóng/mở vẽ tay, thay bộ 6 dáng vẽ lại trước đây): thêm `warning` cảnh báo rủi ro, `gavel` chốt luật, `book` trích luật, `thumbsup` khuyên làm, `sad` lỗ vốn, `celebrate` thành công. Kiểm 18/12/2026: **12/12 cặp mỏ đạt** cổng 3 (đổi 353–697 px, 0 điểm đổi ngoài vùng mỏ; `sign` sát ngưỡng 353 px); **cảnh báo**: ảnh chỉ cao 328–351 px trong khi cú hiện cao ~525 px → phóng ~1,6×, có thể hơi mờ (xem `qc_closeup_1x1.jpg`). Khung bảng chữ của dáng `sign` đo lại cho bộ mới (`src/mascot_meta.json`).
- **Chữ:** phông **Be Vietnam Pro** offline (`public/fonts/`), mọi khối chữ `textWrap: 'balance'` (không rớt 1 chữ lẻ).
- **Chuyển cảnh (v3.8):** mỗi cảnh mới vào bằng 1 trong 6 kiểu (`pop_up`, `slide_left`, `slide_right`, `zoom_slam`, `flip_card`, `drop_in`), xoay theo mã tập, 2 cảnh liền nhau không trùng kiểu; **chỉ trượt/phóng/lật, không mờ dần** (G12). Tiếng động (SFX) chọn từ **kho xoay vòng** theo loại (pop, slide, impact, chime, click), không phát cùng 1 file 2 lần liền, mỗi file chỉnh về đúng mức âm của tiếng cũ cùng loại.
- **Cảnh cuối:** giữ ≤ 3 s sau chữ cuối (`tail_hold_sec` 2,0 s; G3 đo thật trên file); thẻ `cta` luôn có chuyển động (gõ chữ, tim đếm tiếp, follow).

### 4b. Hình phải "động" — luật v3.9 (Sếp 18/12/2026: "quá đơn điệu, thiếu ảnh thực tế, logo thực tế, thiếu hiệu ứng động và âm thanh")

**Luật hình (`compose_scene.py` kiểm, CHỈ CẢNH BÁO trong `W_compose_rules`, không chặn):**
1. **Mỗi câu có ít nhất 1 ảnh / logo / icon / động hoạ** trên vùng thẻ. Câu **chỉ có chữ** (question, bigstat, steps, pills, boxes… không kèm hình) **≤ 1/4 số câu** (`design_tokens.timing.textOnlyMaxFrac`).
2. **Mỗi câu ít nhất 1 chuyển động mới** (thẻ/ô/bước/tem/khoanh/logo/xu… bắt đầu trong câu đó).
3. **Vùng thẻ không đứng yên > 1,5 s** (`staticMaxSec`). Ảnh có Ken Burns, động hoạ tiền bay, logo/icon trôi, hoá đơn, CTA được tính là đang động; thẻ chỉ chữ thì phải rải mốc `at` / tem / khoanh trong câu.
4. Vẫn giữ G12: mọi chuyển động **chỉ trượt / phóng / xoay**, không mờ dần, không khung trong suốt; hiệu ứng **không che chữ** (tem nằm góc phải trên, khoanh đỏ vẽ quanh số, chữ phụ đề luôn hiện đủ từ đầu câu).

**Ảnh thật trước, AI vẽ sau.** Đồ vật / cảnh thật → khai
`"image": {"pixabay": "từ khoá tiếng Anh", "pixabayAlt": ["từ khoá dự phòng"], "aspect": "…", "meaning": "…", "forbid": [...]}`
(`src` tự sinh `episodes/<id>/px_<từ khoá>_<tỷ lệ>.jpg` nếu bỏ trống; `"focus": "top|bottom|left|right"` dời vùng cắt).
`build_episode.py` gọi `scripts/pixabay_media.py` trước khi vẽ ảnh thiếu: tìm Pixabay → loại ảnh có thẻ người/chữ theo `forbid` và ảnh đã dùng trong tập → chấm điểm (độ liên quan + tông kem/cam + ít mất khi cắt) → **AI nhìn soát 6 ứng viên đầu** (đúng ý, không người / bộ phận cơ thể, không chữ đọc được) → cắt **đúng tỷ lệ ô**, phủ kem 6 % → ghi nguồn vào `episodes/<id>/credits.json` (id, URL trang, tác giả, Pixabay Content License).
Cùng từ khoá trong một tập = **cùng một ảnh**, cắt theo từng ô (nhất quán giữa các cảnh). Pixabay không có → `gen_image.py` vẽ. Ảnh thật vẫn qua kiểm ảnh trong ô (C3/G8) — ảnh bị loại thì đổi từ khoá (vd "closed cardboard box" thay "cardboard box parcel") rồi chạy lại.
Khoá: `PIXABAY_API_KEY` (env, hoặc tự đọc `$VH_HOME/config/secrets.env`; không in, không ghi log).

**Logo thật:** `python scripts/fetch_logo.py brand meta facebook google tiktok shopee lazada` → `remotion-app/public/logos/<hãng>.svg` (svgl → iconify/thesvg → Wikimedia; nguồn ghi `logos/credits.json`; chỉ dùng để gọi tên hãng, không chỉnh sửa logo). Logo luôn nằm trên **ô trắng bo góc** (kể cả trên thẻ tối) nên logo đen không chìm.

**Kiểu chuyển động và khi nào dùng:**

| Kiểu | Khai trong `episode.json` | Dùng khi |
|---|---|---|
| Ken Burns (zoom 1,04→1,14 + trượt nhẹ trong `kenBurnsSec` 7 s) | tự động cho mọi ảnh `cover` | mọi ảnh tĩnh — không ảnh nào đứng im |
| Khung ảnh trượt vào (ngang ±150 px, nghiêng 2,5°) + *whoosh* | tự động cho thẻ `image` | mở cảnh bằng ảnh |
| ~~Số lăn~~ → số hiện ngay giá trị cuối, phóng 0,6×→1× (`numPopSec` 0,35 s) + *ting* (vòng 2) | tự động cho mọi `value` (stat, bigstat, split, strike, beforeafter…) | mọi con số. Khung chụp giữa chừng chỉ thấy **nửa chữ số bị cắt** (vị trí cuộn bị giữ 42–58 % giữa hai số), không bao giờ một số sai rõ ràng; từ `t + rollSec` hiện đúng giá trị cuối |
| Chữ bật từng từ | tự động: nhãn `bigstat`, chữ `question`, tiêu đề thẻ động hoạ | câu then chốt |
| Phụ đề: từ nảy đúng lúc giọng đọc tới; chữ `hl` có **vệt marker** vẽ dần | tự động (mốc từng chữ của giọng) | mọi câu |
| Khoanh đỏ vẽ dần quanh số | `"circle": {"at": "hai mươi mốt phần trăm"}` trên `stat` / `bigstat` | con số sốc, cần soi |
| Tem đóng dấu (đập 2,4×→1×, rung nhẹ) + *stamp* | `"stamp": {"text": "MỖI ĐƠN", "at": "mỗi đơn", "tone": "red"}` trên mọi thẻ | chốt ý: "CỐ ĐỊNH", "BAY MẤT", "BẮT BUỘC", "MIỄN" |
| Dòng tiền A → B: xu bay theo cung (lặp), pill số tiền bật + *coin* / *ting* | `{"type":"flow","from":{"icon":"🛍️","label":"Đơn 20.000đ"},"to":{"logo":"logos/shopee.svg","label":"Sàn thu phí"},"amount":"4.200đ","amountAt":"bốn nghìn hai","coinSymbol":"đ"}` | tiền / thuế chạy từ bên này sang bên kia, nước này sang nước kia (cờ emoji làm `icon`) |
| Logo bay vào lần lượt, trôi nhẹ + *pop* | `{"type":"logos","title":"…","items":[{"logo":"logos/meta.svg","name":"Meta"},{"logo":"logos/google.svg","name":"Google","at":"Google"}]}` | câu nhắc tên hãng / sàn |
| Hoá đơn mô phỏng, dòng in dần, dòng thuế **khoanh đỏ** | `{"type":"invoice","title":"HOÁ ĐƠN","seller":"…","items":[{"label":"Giá bán","value":"20.000đ"},{"label":"Phí cố định / đơn","value":"−3.000đ","mark":true,"at":"ba nghìn đồng","markAt":"cố định"}],"total":{"label":"…","value":"…"}}` | thuế / phí bị trừ trên chứng từ |
| Ô icon nảy rồi nhún nhẹ + *pop* | `{"type":"icons","items":[{"icon":"📦","label":"…","at":"…"}]}` | 2–4 ý trừu tượng, thay `boxes` chỉ chữ |
| VS rung khi đáp rồi phập phồng | tự động cho `vs` | so sánh |

**Âm thanh theo chuyển động** (`compose_scene.py`, kho xoay vòng, **không phát 1 file 2 lần liền**, mỗi file chỉnh về đúng mức của tiếng gốc cùng loại → luôn dưới giọng, đuôi không to — G13 giữ): *whoosh* khi trượt ảnh / thẻ động hoạ · *pop* khi logo / icon bật · *ting* khi số chốt · *stamp* khi đóng dấu · *coin* cho mỗi xu ở vòng bay đầu (vòng sau im). Kho mới `whoosh_*`, `ting_*`, `coin_*`, `stamp_*`, `pop_*` tự tổng hợp bằng `scripts/make_sfx.py` (CC0, không nguồn ngoài — `public/sfx/CREDITS.md`).

**Vòng 2 (Sếp soát demo 18/12/2026) — sửa luật 4b:**
- **Mặc định MƯỢT, không rung/giật.** Mọi chuyển động vào (thẻ, chữ, logo, icon, tem, VS, số) là **dịch/phóng nhẹ, êm dần trong 0,45 s, không vọt quá, không nảy**; không lắc màn hình; phụ đề không nảy chữ (chỉ vệt marker). Kiểu vào cảnh xoay vòng mặc định chỉ gồm `slide_left`, `pop_up`, `slide_right`, `drop_in`; `zoom_slam` / `flip_card` chỉ khi câu tự khai `"enter": "zoom_slam"`.
- **Nhấn mạnh 1–2 lần cả video:** đặt `"emphasis": true` trên thẻ của khoảnh khắc mạnh nhất (vd con số sốc chính) → thẻ đó mới có lò xo nảy, tem đập 2,4×, VS rung, rung màn hình, tiếng *stamp*. compose cảnh báo khi > 2 thẻ `emphasis`.
- **Số không bao giờ sai ở bất kỳ khung nào:** **bỏ số lăn/đếm**. Giá trị hiện **ngay đúng số cuối** từ khung đầu, chỉ phóng 0,6× → 1× (`numPopSec` 0,35 s) + *ting*. **Cổng chặn 7 — G15** (`qa_extra.g15_number_frames`): chụp **mọi khung 30 fps trong 1 s đầu** của mỗi phần tử có số, OCR bằng Apple Vision (`scripts/ocr_vision.swift`, offline), số đọc được phải là số của các thẻ đang hiện; dòng chữ có điểm ảnh trùng khung đã đứng yên cuối câu được coi là nội dung tĩnh (OCR đọc nhiễu, không phải số đang chạy). Kiểm ngược: G15 bắt được 8/30 khung sai ("2¾%", "240%") ở câu 1 bản v1. **v4.1 (18/12/2026, `scripts/qa_g15.py`):** chỉ đọc số khi **đứng yên** (vùng dòng chữ không đổi so với khung ±2), bỏ khung đang lăn/morph/trượt; bỏ chữ trên ảnh chụp (bản đồ, con dấu, nhãn hộp), ký hiệu đồng xu, mã vạch, số tiêu đề phần, ô chờ/`? ? ?`. Kiểm: bản đạt 0 báo nhầm; chèn "7.300đ" đứng yên → bắt 12 khung; số lăn đổi mỗi khung → bỏ qua. Chống lặp + kho ảnh: `docs/CHONG_LAP_VA_KHO.md`.
- **Chữ bật từng từ:** mọi chữ **hiện đủ từ khung đầu**, mỗi chữ chỉ trượt lên 10 px (không ẩn, không thu nhỏ — bản v1 chụp ra "GẦN … GẤP"). Dòng hoá đơn trượt vào cả dòng (không lộ dần từ trái — từng ra "20.00").
- **Ảnh Pixabay phải đúng VẬT CHÍNH của câu:** khai thêm `"subject"` (vd "MỘT chiếc kẹp tóc — kẹp là thứ nổi bật nhất"); tìm **không lọc hướng**; AI soát ứng viên ở **ô hẹp nhất và rộng nhất** của cùng từ khoá: vật chính rõ, trọn, là tâm điểm, đồ trang trí không lấn át — ảnh đẹp mà lạc ý là LOẠI. Không ảnh nào đạt → `"fallbackSrc"` (ảnh AI đã duyệt, cả nhóm ô dùng chung; ô lệch tỷ lệ > 25 % giữ nguyên ảnh, compose tự `contain`) hoặc `gen_image.py` vẽ.
- Bảng kiểu motion phía trên: "nảy", "đập", "rung" chỉ áp cho thẻ `emphasis`; "số lăn" thay bằng "số hiện ngay + phóng nhẹ".

**Vòng 3 — bộ motion mượt nhiều lớp (Sếp 18/12/2026).** Tự viết theo mô hình `@remotion/transitions` (vẽ 2 cảnh cùng lúc trong lúc chuyển) và `@remotion/paths` (nét vẽ dần bằng `pathLength`), không thêm gói ngoài:

| Kiểu | Khai trong `episode.json` | Làm gì |
|---|---|---|
| morph (shared element) | câu: `"enter": "morph", "morphFrom": [x, y]` (0–1 trong vùng thẻ) | cảnh mới mọc ra từ 1 điểm của cảnh cũ (logo, nút dòng tiền), cảnh cũ phóng vào điểm đó; 0,55 s |
| mask reveal | `"enter": "reveal"` | mặt nạ tròn mở từ giữa trên cảnh cũ |
| match-cut | `"enter": "match_wipe"` | dải màu cam quét ngang, cảnh mới nằm sau dải |
| path draw | thẻ `flow` (tự có) | mũi tên được **vẽ dần** từ A tới B rồi thành nét đứt chạy; nút đích là **khung nét đứt** chờ tới chữ của nó (không có khung gần trống) |
| kinetic type | thẻ `kinetic`: `items[{text, at, tone: "accent", size: "small"}]` | dòng chữ lớn đáp xuống theo chữ trong giọng, dòng nhấn có vệt marker |
| parallax 2 lớp | thẻ ảnh: `"parallax": true` | ảnh trôi Ken Burns một chiều, nhãn trôi chiều ngược |
| morph số | thẻ `strike`: `"morph": true` | số cũ (nguyên khối) bay lên thu nhỏ, số mới (nguyên khối) lên thay — không bao giờ có số giữa chừng |
| tiến độ | thẻ `progress` (`endAt`, `frac`) | thanh đầy dần, nhãn tĩnh |

- Cảnh cũ luôn được vẽ dưới mặt nạ (đóng băng ở khung trước chuyển) → không khung trống (G12).
- **Mặt nạ không được cắt qua số:** nếu cảnh cũ HOẶC cảnh mới có chữ số, compose tự đổi morph/reveal/match_wipe sang kiểu vào cảnh mượt (cảnh báo `W_compose_rules`). Lý do: mặt nạ từng cắt "10.000.000đ" thành "00.000đ" → G15 chặn.
- **Thẻ vào không được gần trống:** mục đầu của `logos/icons/invoice/kinetic` và nút nguồn của `flow` hiện ngay cùng thẻ (dù có `at`); các mục sau mới chờ chữ của mình.
- **Chọn bản đọc nghe cả bản trộn nhạc:** cổng 6 (G4) nghe câu trong bản đã trộn nhạc nền; bản đọc chỉ "sạch" khi nghe riêng sạch **và** trộn nhạc nền −12 dB (to hơn bản cuối 2 dB) ở vài chỗ khác nhau của đoạn nhạc không có chữ cả 2 mô hình cùng sai (vd "thuế" nghe riêng đúng, trộn nhạc thành "thuê").
- `"tailHoldSec"` (mặc định `tail_hold_sec` 2,0 s) cho phép tập rút đuôi sau chữ cuối để vào khung độ dài mà không phải bóp khoảng nghỉ.


## 5. Lệnh chạy một tập

```bash
.venv/bin/python scripts/build_episode.py episodes/<id>/episode.json --stills      # bước 4: ảnh tĩnh mỗi câu + MP3 + lưới (~11 s khi giọng có sẵn)
.venv/bin/python scripts/build_episode.py episodes/<id>/episode.json             # bước 5: giọng + ảnh + dựng Full HD 1 lần + 6 cổng (--redraw N: vẽ lại ảnh trượt kiểm, khi cần)
.venv/bin/python scripts/build_episode.py episodes/<id>/episode.json --preview     # nháp nửa cỡ, không kiểm, không FINAL (_work/<id>-PREVIEW.mp4)
.venv/bin/python scripts/build_episode.py episodes/<id>/episode.json --audio-only  # chỉ trộn lại nhạc lên bản render có sẵn (phải khớp cảnh/giọng/ảnh hiện tại) + cổng
.venv/bin/python scripts/fetch_logo.py svgl --search "shopee" --out-dir remotion-app/public/logos   # logo thương hiệu thật (svgl / lobe / iconify)
# bỏ mọi bộ nhớ đệm (đọc lại, chép lại, hỏi lại AI hết):   thêm --no-cache
# số luồng render Remotion (mặc định 6):                    --concurrency N
# soát tỷ lệ ô ảnh trước khi đọc giọng (build tự chạy):     .venv/bin/python scripts/slots.py episodes/<id>/episode.json
# đo lại tốc độ/độ đúng các mô hình Whisper:                .venv/bin/python scripts/asr_bench.py <id>
# chỉ sửa hình (kịch bản không đổi):           thêm --skip-tts   (giữ giọng đã chọn)
# đọc lại toàn bộ giọng:                       thêm --fresh-tts
# soi riêng:  scripts/compose_scene.py · scripts/image_check.py · scripts/run_qa.py <mp4> --episode <json>
```
**Tốc độ (vòng 4):** mọi bước đắt có bộ nhớ đệm theo **nội dung** trong `outputs/_cache/` (giọng từng câu: chữ+giọng+bản; chép lời: âm thanh+mô hình; kiểm ảnh: ảnh+ô+ý câu+điều cấm; G10: dữ liệu thẻ của câu+mẫu dựng) — sửa 1 thẻ chỉ làm lại phần dính tới thẻ đó. Giọng (vòng 6, `sentence`): 3 bản/câu, mỗi bản chép bằng 2 mô hình (có đệm); câu chưa có bản sạch đọc thêm ≤ 3 bản. Lần đầu không đệm ~5,5 phút (13 câu, 45 bản, nạp faster-whisper); có đệm ~15 s. G4 chép 2 mô hình × 13 câu ~73 s. Kiểm ảnh và G10 chạy 5 luồng; vẽ ảnh chạy song song với đọc giọng; tỷ lệ ô ảnh soát **trước** khi đọc giọng (lệch → thoát 2 sau vài giây, không phải chờ hết giọng).
Thời gian mỗi khâu in cuối lượt chạy (bảng "THỜI GIAN TỪNG KHÂU") và ghi `outputs/<id>/_work/timing.json`.
**Ngân sách ~15–20 phút/tập (Mac M4, tập ~13 câu):** bước 1–2 máy + người ~10–20 phút (ngoài phần Sếp duyệt); `--stills` ~20 s khi giọng có sẵn, lần đầu đọc 3 bản/câu + chép 2 mô hình ~5–6 phút; dựng Full HD + 6 cổng ~3 phút (render ~21 s, cổng ~2 phút, trong đó G4 2 mô hình ~73 s, G10 cảnh báo ~38 s). Đo thật vòng 6 (17/12/2026): `--stills` 20,1 s · Full HD 172,2 s.

`--qa-only`: chạy lại cổng trên `_work/<id>-candidate.mp4` đã có (khi chỉ sửa bộ kiểm) rồi mới đưa lên FINAL.
**Trộn âm (Sếp chốt 24/12/2026):** nhạc nền đều 20 % (−14 dB dưới RMS giọng, không ducking, lowpass 2800 Hz, −3,5 dB @1800 Hz) → **1 mức tăng cố định cho cả bài, tính để riêng giọng đạt −14,5 LUFS**, chặn đỉnh ở −2,5 dB. Trước đây chuẩn độ to trên cả bản trộn nên nhạc và tiếng động kéo giọng nhỏ xuống.

Mã thoát `build_episode.py`: 0 có FINAL · 1 trượt 1 trong 6 cổng · 2 lỗi dữ liệu (chữ neo không có trong lời đọc, thiếu ảnh/`aspect`, loại thẻ lạ) · 3 video từ 120 s trở lên (khuôn cũ, v5; họ v6 báo ở bước ghép cảnh, thoát 4) · 6 kịch bản chưa được soát (C0). Luật hình, ô ảnh lệch tỷ lệ, độ dài dưới 45 s, ảnh trượt kiểm: **chỉ cảnh báo** (thoát 2/3/4 như cũ khi đặt `VH_STRICT_RULES=1`).
Soát kịch bản: `scripts/script_review.py <episode.json> --prompt | --check`. Từ khó đọc: `docs/VIENEU_TU_KHO.md`.

**Từ điển phát âm** `config/pronunciation_vi.json`: `tts_rewrite` chỉ đổi chữ đưa vào VieNeu (phụ đề và chấm điểm vẫn dùng chữ gốc); `asr_alias` quy các cách Whisper viết khác về một dạng khi chấm. Mỗi mục mới phải thử bằng
`cd scripts && ../.venv/bin/python pron_test.py "câu gốc" "câu viết lại" --takes 3` và chỉ giữ khi hạ WER trên cả 3 bản (kết quả ghi vào `_tests`). Ví dụ đã thử: viết "Sốp pi / Tích tóc Sốp" làm **tệ hơn** (nghe thành "Soapy"), đã bỏ; "Thủ phạm, là" (thêm ngắt) sửa được "Thu phạm".

**Câu nào mọi bản đều lệch** được in `[WARN]` và ghi `summary.phrases_all_takes_deviate` trong `voice_report.json` — maker phải nêu trong báo cáo cho Checker/Sếp.

## 6. Chấm độc lập (K5) và duyệt

1. Maker chạy xong `build_episode.py` (đủ cổng) → gửi Checker: đường dẫn FINAL, `qc/qa_report.json`, `qc/qc_contact_1s.jpg`, `qc/qc_contact_30.jpg`, `qc/g10_visual.json`, `qc/image_check.json`, `_work/voice_report.json`, `BRIEF.md` (nguồn số liệu). **Không gửi kèm nhận xét "đạt".**
2. Checker là agent/người **khác maker**, chấm theo `docs/RUBRIC_CHECKER.md`, ghi `outputs/<id>/qc/qc_report.md`. Checker chỉ chấm, không sửa.
3. Trượt → maker sửa `episode.json`/ảnh/từ điển (không sửa bộ máy giữa lô), dựng lại, gửi chấm lại. Tối đa 3 lần; lần 3 trượt → "Cần Sếp xử lý".
4. Đạt → Sếp xem video và duyệt trước khi đăng (lần 2/2, kể cả tập Đỏ). Chỉ Sếp ghi duyệt (`OK:v<N>`); bot không bao giờ ghi cột duyệt.
5. K6: viết `outputs/<id>/PUBLISH.md`. Không commit video vào repo.

## 7. Năm nguyên nhân gốc hay gặp và chỗ đã chặn

| # | Nguyên nhân | Biểu hiện | Đã chặn bằng |
|---|---|---|---|
| 1 | Khuôn đóng cứng theo một tập: thẻ bật theo khung hình cố định, hình theo đoạn không theo câu | Ô đen trống, "VS" đứng một mình, câu không có hình | Schema 2 + `compose_scene.py`: mọi thẻ/ô/VS neo vào **chữ trong giọng**, hình theo **từng câu**; VS chỉ hiện khi đủ 2 vế (C1); vùng thẻ tự giãn; token chữ (G2); cảnh cuối ≤ 3 s và luôn chuyển động; **G1** đo phủ vùng thẻ |
| 2 | Prompt ảnh không có ý câu, điều cấm, tỷ lệ ô | Ảnh trái nghĩa, mất vật chính khi cắt vào ô | Ô ảnh khai `aspect` + `meaning` + `forbid`; `gen_image.py` cắt đúng tỷ lệ; **C3 `image_check.py`** chấm ảnh trong đúng ô như video; `--redraw` vẽ lại; **G8** chặn nếu chưa kiểm |
| 3 | Số tách khỏi đơn vị | "21" không đọc thành "21%" | `value` nhận tiền tố/hậu tố trong **một khối** cùng cỡ |
| 4 | Đoán độ dài thay vì đo; giọng đọc ngẫu nhiên | Video ngắn hơn 45 s; sai chữ lọt ra | `config/voice_profile.json` (tốc độ đo thật); **C2/G3** đo độ dài thật sau TTS; từ điển phát âm; Whisper nghe lại từng câu, sai thì đọc lại; **G4** so chữ từng câu trên audio cuối |
| 5 | Máy đo pixel bất kỳ, lưới ảnh thưa, người làm tự chấm | Lỗi trống/sai lọt qua | G1 bỏ mảnh nhỏ < 1,5 % vùng, quét mọi 2 khung; tờ 30 khung cho người chấm; cổng chặn FINAL; Checker độc lập theo `RUBRIC_CHECKER.md` |

**Luật giữ lại từ các vòng sửa:**

- VieNeu không đọc cả bài một hơi: giọng trôi tốc độ và không sửa được từng câu. Đọc từng câu trong 1 phiên. (Quoc Thinh thì đọc cả bài một lượt, Sếp đã nghe và duyệt.)
- G4 chặn theo **chữ cả 2 mô hình cùng nghe sai**, không chặn theo WER trung bình: WER thấp vẫn che được 1 chữ sai nghĩa.
- Cảnh mới mở bằng thẻ chính, đục ngay từ khung đầu; hai vế so sánh hiện cách nhau ≤ 0,3 s.
- Số không đếm, không lăn: hiện ngay giá trị cuối.
- Tỷ lệ ô ảnh lấy từ số đo ô thật, soát trước khi đọc giọng.
- Bộ nhớ đệm khoá theo **nội dung** (chữ, thẻ, ảnh, mẫu dựng), không khoá theo tên file.
- Kịch bản sai logic đời thật thì hình đẹp cũng trượt: người khác soát logic trước khi dựng (C0).

Lỗi còn biết (17/12/2026): VieNeu đọc chữ **"Gộp" đầu câu** sai ở mọi bản thử (Whisper nghe "Lột/Gục/Ngục/góp"; từ điển phiên âm và thêm ngắt đều không sửa được) — hệ thống chọn bản gần nhất và ghi cờ trong `voice_report.json`; nếu Sếp/Checker nghe không chấp nhận được thì cần đổi câu (duyệt lời lại) hoặc đổi giọng.

## 8. Thư mục ra của một tập

```
outputs/<id>/<id>-FINAL.mp4          chỉ có khi qua mọi cổng (không commit)
outputs/<id>/PUBLISH.md              gói đăng bài
outputs/<id>/qc/                     qa_report.json, image_check.json, qc_contact_1s.jpg, qc_contact_30.jpg, qc_transitions.jpg,
                                     qc_lipsync_strip_2s.jpg, qc_coverage.png, qc_image_slots.jpg, slots/, qc_sheet_9grid.jpg,
                                     qc_closeup_1x1.jpg, qc_mascot_pairs.jpg, qc_report.md (của Checker)
outputs/<id>/_review/                (soát ảnh tĩnh) still_XX.jpg, stills_grid.jpg, voice_mix.mp3, stills.json
outputs/<id>/_work/                  voice_report.json, timing.json, audio_parts/takes (bộ đệm giọng), probe/, <id>-candidate.mp4,
                                     <id>_raw.mp4 + <id>_raw.sig (cho --audio-only), <id>-PREVIEW.mp4
```
Khi chạy trong hệ Viral Hub (`VH_MODE`, `init-job`): kết quả bàn giao theo luật chung ghi vào `data/<mã>/<Ma_viec>/` — xem `docs/DIEU_PHOI_NHIEU_TAP.md`.

## 9. Đối chiếu với v3.8 của repo gốc (`467b343`) và việc Sếp giao 18/12/2026

| Điểm Sếp nêu | Hiện tại | Khớp? |
|---|---|---|
| Bỏ Rhubarb; nhép mỏ sóng âm librosa RMS | `build_audio.py` `rms_lipsync` (thuật toán repo gốc, giữ ≤ 0,20 s); thử thật: 306 nhịp / 37,5 s tiếng nói, mở dài nhất 0,20 s | ✔ |
| 24 ảnh mỏ cú 12/12 vẽ tay của repo gốc | lấy nguyên bộ repo gốc (thay bộ 6 dáng mình vẽ lại); 12/12 cặp đạt cổng 3 | ✔ (cảnh báo: ảnh cao 328–351 px, phóng ~1,6×) |
| Be Vietnam Pro offline `public/fonts/` | khuôn của mình nạp 5 file `.ttf` bằng `delayRender` (G2c); bộ `.woff2` + `be-vietnam-pro.css` của repo gốc đã kéo về nhưng khuôn không dùng | ✔ |
| Hải Đăng (dự phòng): thu 1 phiên, câu ngắn 7–12 từ, nghỉ 0,22 s, từng câu 4,46 tiếng/giây | `voiceSession`, `voice_mode: "sentence"`, nghỉ theo `bang_so.json`: giữa câu 0,22 s (0,18–0,3), sang mục 0,52 s (0,45–0,7), tập v6 cũ ghi búa cuối: sau câu gõ búa 1,25 s; `whole` bị chặn | ✔ (câu ngắn 7–12 từ là việc của người viết — `script_lint.py` chưa kiểm cận dưới) |
| Mỗi câu 3 bản, Whisper M4 (mlx turbo + faster-whisper) chọn bản đúng 100 % | đúng (mục 3b) | ✔ |
| Trừu tượng → `bar_threshold`, `calcCard`, `split_compare`; không ảnh stock | thẻ `bar_threshold`, `calc`, `split` + `icon` trong khuôn schema 2 | ✔ (chưa dựng thử — việc này không render) |
| Ảnh chụp chỉ cho đồ vật, test Che Chữ, mỗi ảnh tối đa 1 lần | luật bước 3; trùng ảnh = cổng 5 | ✔ |
| `textWrap: balance`; logo tối trên nền đen có ô trắng bo góc | có cả hai | ✔ |
| Nhạc: 1 bài, 1 đoạn trong kho `assets/kho/nhac.json`, 20 % giọng (−14 dB), giữ đều, không tự nén | đúng; không ducking. Có thêm đường cong mức nhạc chậm (±6 dB, không theo giọng) để san phẳng chỗ bản nhạc tự to dần (Sếp duyệt vòng 5) | ✔ |
| 48 kHz, cấm `silenceremove`, −14,5 LUFS, yuv420p bt709 | đúng (cổng 1) | ✔ |
| Gọn ~15–20 phút; đúng 6 cổng ĐẠT/LOẠI, còn lại cảnh báo | mục 3a / 3c | ✔ (bảng 3c chờ Sếp quyết bỏ hay giữ) |
| Giữ C0, `--stills` + 1 MP3 để soát trước, render Full HD 1 lần | đúng | ✔ |
| Giọng có EQ nhẹ (+2,4 dB @115 Hz, +1,4 dB @3 kHz) trước khi trộn | giống repo gốc | ✔ |
