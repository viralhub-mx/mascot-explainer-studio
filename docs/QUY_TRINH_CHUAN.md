# QUY TRÌNH CHUẨN — làm 1 tập video linh vật (bản 3 — quy trình v3.8, Sếp duyệt 17/12/2026)

Đây là **tài liệu duy nhất** mô tả cách làm một tập, từ chủ đề tới gói đăng bài và chẩn đoán sau 48 h.
Khi tài liệu khác (README, SKILL.md, PRODUCTION_RULES.md, DECISION_MATRIX.md) nói khác, **tài liệu này thắng**.
Điều phối nhiều tập song song (lô, làn, nhịp tuần): [`docs/DIEU_PHOI_NHIEU_TAP.md`](DIEU_PHOI_NHIEU_TAP.md).
Sau đợt công cụ v3.8 **khuôn dựng đóng băng** cho các vòng video: vòng video chỉ đổi dữ liệu tập (`episode.json`, ảnh, từ điển).

## 1. Sáu bước, ba cổng Boss

| Bước | Việc | Lệnh / người | Ra | Qua khi | Thời gian mục tiêu |
|---|---|---|---|---|---|
| **1. Chủ đề + nguồn** | Chọn chủ đề; kiểm chứng mọi số liệu/điều luật bằng nguồn gốc (ghi `BRIEF.md`); đọc `anti_repetition_log.json` (5 tập gần nhất) để không lặp kiểu mở đầu, chuỗi cảnh, dáng cú | Maker | `episodes/<id>/BRIEF.md` | Mọi số có nguồn; không trùng log | 20–30 phút |
| **2. Kịch bản** | Viết **3 kịch bản khác góc** (Nỗi đau · Đảo ngược niềm tin · So sánh số liệu, kho `docs/VIRAL_HOOKS_AND_HUMANIZER.md`) → `script_lint.py` (độ dài theo 4,5 từ/s, câu ≤ 22 từ, văn AI, từ VieNeu khó) → **chấm mù** (người chấm không biết bản nào của ai) + **C0 soát logic/số** (người khác người viết, mục 1b) → chọn 1 bản ≥ 85/100 | Maker viết; worker khác chấm mù + soát | `scripts/*.txt`, `script_review.json` (`QUA`) | ≥ 85, C0 `QUA` | 30–40 phút |
| 🔶 **Cổng Boss 1** | Sếp duyệt kịch bản | Sếp | `scripts/v<N>_duyet.txt` | Sếp ghi duyệt | — |
| **3. Tài nguyên → `episode.json`** | Hình theo từng câu (mục 4). **Luật hình:** ý trừu tượng (phí, tỷ lệ, so sánh) → **biểu đồ/thẻ** (`bars`, `steps`, `bigstat`, `strike`), **không ảnh stock**; ảnh cụ thể phải qua **Bài test Che Chữ** (che phụ đề, người xem vẫn đoán đúng ý câu từ ảnh), **mỗi ảnh dùng 1 lần**, cùng đồ vật nhất quán giữa các ảnh trong 1 tập; logo thật qua `scripts/fetch_logo.py`. **Giọng:** thu cả bài ở **1 tốc độ** (VieNeu phẳng 0,97–0,99×, 48 kHz, cấm `silenceremove`); mặc định `voice_mode: "sentence"` (`config/voice_profile.json`, Sếp duyệt vòng 6): đọc **từng câu**, mọi câu **cùng 1 tốc độ** (`voiceTempo`), **3 bản/câu**; bản đạt = **cả 2 mô hình** (mlx large-v3-turbo + faster-whisper medium) nghe đúng **mọi chữ**; không bản nào đạt → đọc thêm tối đa 3 bản; vẫn lệch → chọn bản ít chữ cả 2 mô hình cùng sai nhất, **không tự đổi chữ**, báo Sếp (`voice_report.json`). Mỗi bản cắt mép theo đo năng lượng (không `silenceremove`), lặng giữa câu cố định **0,45 s** (`sentence_pause_sec`, sau câu hỏi `question_pause_sec`). Đọc cả bài 1 lượt (`whole`, vòng 5) đã bị loại: VieNeu đọc dồn, sai chữ, mất chỗ nghỉ | Maker; `gen_image.py`, `fetch_logo.py`, `build_episode.py` | `episode.json`, ảnh, `voice.mp3` (bộ đệm) | C1–C3 qua (mốc chữ, luật hình, tỷ lệ ô) | 20–30 phút |
| **4. Ảnh tĩnh + MP3** | `build_episode.py <ep> --stills`: 1 ảnh tĩnh giữa mỗi câu + `voice_mix.mp3` (giọng + nhạc đã trộn chuẩn) + lưới gộp; câu đổi so với lần trước đánh dấu **ĐỔI** | Maker | `outputs/<id>/_review/still_XX.jpg`, `stills_grid.jpg`, `voice_mix.mp3` | — | **< 60 s** (đo: 11 s khi giọng có sẵn) |
| 🔶 **Cổng Boss 2** | Sếp xem lưới ảnh + nghe MP3 (sửa hình/chữ lúc này rẻ nhất) | Sếp | — | Sếp duyệt | — |
| **5. Dựng Full HD + cổng tự động** | `build_episode.py <ep>`: render 1080×1920 30 fps, trộn nhạc, **mọi cổng chặn** (mục 3); song song: **kiểm độc lập nhẹ** (Checker khác maker, `docs/RUBRIC_CHECKER.md`, mở `qc_contact_1s.jpg` + `qc_transitions.jpg` + xem trọn video) | Maker chạy; Checker chấm | `<id>-FINAL.mp4` (chỉ khi qua cổng), `qc/` | Mọi cổng chặn đạt; Checker ≥ 85, 0 lỗi chặn | ~2 phút dựng + chấm |
| 🔶 **Cổng Boss 3** | Sếp xem video | Sếp | Sếp ghi duyệt (`OK:v<N>`) | — | — |
| **6. Lưu + đăng + đo** | Lưu kho; `PUBLISH.md` (tiêu đề bìa, caption, hashtag, bình luận ghim); thêm 1 dòng vào `anti_repetition_log.json` (kiểu hook, chuỗi cảnh, chuyển cảnh, dáng cú, nhạc, CTA); **sau 48 h** điền bảng chẩn đoán (dưới) | Maker | `PUBLISH.md`, log | — | 15 phút + 10 phút sau 48 h |

**Bảng chẩn đoán sau 48 h** (chỉ số yếu → khâu cần sửa ở tập sau):

| Chỉ số yếu | Khâu cần sửa |
|---|---|
| Ít view | Hook 2 giây đầu |
| Ít like | Ý tưởng |
| Ít comment | Cảm xúc |
| Xem ngắn (giữ chân thấp) | Nhịp |
| Ít share | Độ gần gũi |
| Ít save | Giá trị |

**Công cụ Sếp nêu trong v3.8 nhưng CHƯA CÀI trên máy M4:** `last30days`, `TubeLabHQ`, `humanizer`, `fabric`, Nano Banana — đánh dấu **chưa cài**; bước 1–2 làm tay theo kho `docs/VIRAL_HOOKS_AND_HUMANIZER.md`; ảnh dùng **9router** (`gen_image.py`). TODO(Sếp): có cài các công cụ này không.

**Maker không tự chấm, không tự tuyên bố "đạt".** Maker chỉ báo "đã qua cổng tự động" và chuyển cho Checker.

### 1b. Cổng soát kịch bản (trước khi dựng)

1. Người viết xong `episode.json` + `BRIEF.md` (nguồn) → chạy `script_lint.py episodes/<id>/episode.json` (độ dài, câu dài, văn AI, **từ VieNeu hay đọc sai** kèm từ thay).
2. `python scripts/script_review.py episodes/<id>/episode.json --prompt` → in lời giao việc (ghi kèm `_review_prompt.md`) cho **một worker khác người viết**.
3. Người soát kiểm **từng câu**: (1) mỗi con số và khẳng định có nguồn — số chỉ là ví dụ thì trên hình ghi "VÍ DỤ"; (2) lập luận đúng ngoài đời (vd: khách mua 3 món cùng shop thì sàn có gộp 1 đơn không); (3) phép tính đúng dấu, đúng kết quả; (4) lời hứa CTA làm được; (5) không lặp ý; (6) không dùng từ trong `docs/VIENEU_TU_KHO.md` (hoặc có bằng chứng đã thử giọng và Whisper nghe đúng); (7) so sánh cùng loại.
4. Người soát ghi `episodes/<id>/script_review.json` (`verdict` `QUA`/`KHONG_QUA`, `script_sha`, `writer`, `reviewer`, từng câu). Kịch bản sửa sau khi soát → mã đổi → **soát lại**.
5. `build_episode.py` kiểm phiếu trước mọi bước (thoát 6 nếu thiếu/sai mã/trùng người). Tập `"internalSample": true` (mẫu nội bộ, không đăng — hiện chỉ ep01) chỉ cảnh báo.

## 2. Chuẩn bị (1 lần cho mỗi máy)

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt   # VieNeu, faster-whisper, librosa, scipy, PIL
python scripts/setup_tools.py                                         # Rhubarb Lip Sync (tools/rhubarb)
cd remotion-app && npm install && cd ..
```
Khoá ảnh AI (9router) — nạp vào biến môi trường, **không in, không ghi ra file/log/commit/báo cáo**:
```bash
export NR_KEY=$(sqlite3 ~/.9router/db/data.sqlite "select key from apiKeys where name='Default Key' limit 1")
```
(`build_episode.py` tự nạp khoá theo cách này nếu chưa có, và gỡ khoá khỏi môi trường của Remotion.)

## 3. Cổng tự động và ngưỡng (chặn xuất FINAL)

| Cổng | Ở đâu | Kiểm gì | Ngưỡng | Khi trượt |
|---|---|---|---|---|
| C1 Mốc chữ | `compose_scene.py` (thoát 2) | Mọi `"at"` phải có trong lời đọc của câu đó (hoặc câu `+N:` sau). `vs` phải có thẻ trên và dưới. Thẻ ảnh phải hiện đủ lâu. | 100 % | Sửa `"at"` đúng chữ đọc (số viết bằng chữ) |
| C2 Độ dài | `compose_scene.py` (thoát 3) | Video = chữ cuối + giữ cảnh cuối | 45–55 s; giữ cảnh cuối ≤ 3 s | **Sửa kịch bản** (thêm/bớt ý), không kéo giãn giọng/khoảng lặng |
| C3 Ảnh trong ô | `image_check.py` (thoát 4) | Render đúng ô như video, AI thị giác riêng hỏi: ảnh có minh hoạ đúng ý câu, vật chính có bị cắt, có điều cấm/người/chữ tiếng Anh | Tỷ lệ ô đo được lệch khai báo ≤ 15 %; 5 câu trả lời đều đạt | `--redraw N` vẽ lại theo lý do; lệch tỷ lệ → sửa `"aspect"` theo số đo |
| G1 Phủ vùng thẻ — **CẢNH BÁO, không chặn** | `run_qa.py` | Mỗi 2 khung: vùng thẻ y 285–1045 phủ nội dung thật; mảnh nhỏ < 1,5 % vùng (VS lẻ, 1 pill) không tính | dưới 35 % quá 0,5 s → ghi `warnings` trong `qa_report.json`, khung bị đánh dấu đỏ trên `qc_contact_30.jpg` | Sếp chốt 17/12/2026: không phải luật cứng. Maker xem và thường sửa bằng cách cho thẻ chính hiện đầu câu; Checker chấm theo rubric |
| C0 Soát kịch bản | `build_episode.py` (thoát 6) | `script_review.json` = `QUA`, đúng mã lời thoại, người soát ≠ người viết | 100 % | Soát lại (mục 1b) |
| C1b Luật hình | `compose_scene.py` (thoát 2) | (a) thẻ `steps` khai `op` cho mọi bước sau bước 1, có `value` thì **tính lại chuỗi phép tính** và chặn nếu `=` sai; cấm trường `symbol` cũ · (b) câu có thẻ `question` phải có **một thẻ lớn** (`bigstat/stat/image/strike/bars/beforeafter`) hiện từ đầu câu · (c) vế `split` không được neo `+N:` (hai vế hiện trong cùng câu nói về chúng) · (d) `bars`: `display` phải bằng `value`, độ dài thanh = value/max · (e) **vòng 4:** hai vế `split` phải hiện cách nhau ≤ 0,3 s (không vế nào đứng một mình) · (f) cảnh mới (không còn thẻ cũ nào giữ lại) phải mở bằng **thẻ chính** (`image/bigstat/stat/split/bars/strike/beforeafter/header/question`), không mở bằng hàng `steps/pills/boxes` mờ · (g) thẻ đầu của cảnh mới không được có `at` (nó luôn hiện đầu câu) | 100 % | Sửa `episode.json` |
| G2 Cỡ chữ | `run_qa.py` | TSX không có số `fontSize` viết tay; token | thân chữ ≥ **34** px, nhãn/pill/ô bước ≥ **30** px (hiện: body 34, label 30, pill 30, phụ đề 46) | Sửa `design_tokens.json`, không hạ min |
| G2b Chữ trên điện thoại | `run_qa.py` (`qa_extra.py`) | (a) mọi token chữ × 390/1080 ≥ 10 px; (b) mỗi giây đo các dòng chữ trong khung (đo ở độ phân giải gốc, quy về màn 390 px) | (a) 100 %; (b) dòng nào có cỡ chữ đo được < 8 px → chặn (phép đo đọc thấp ~25 % với dòng chữ thường ngắn, nên ngưỡng đo thấp hơn sàn token) | Tăng token / bỏ chữ nhỏ. Xem `qc_phone_390.jpg` |
| G3 Độ dài file | `run_qa.py` | ffprobe + chữ cuối Whisper | 45–55 s; **cảnh cuối sau chữ cuối ≤ `tailHoldMaxSec` (3 s)** — đo thật trên file, không tin số khai | như C2; cảnh cuối dài → hạ `tail_hold_sec` |
| G4 Giọng | `run_qa.py` | Cắt **từng câu** từ bản trộn cuối (giữa khoảng lặng trước → giữa khoảng lặng sau), chép bằng **2 mô hình** (mlx `whisper-large-v3-turbo` + faster-whisper medium), so kịch bản (số/đơn vị quy đổi, `asr_alias`); đo lặng giữa 2 câu trên `voice.mp3` | **Chặn** khi có chữ mà **cả 2 mô hình cùng nghe sai** ở cùng vị trí (trừ `g4_accept`); lặng giữa câu ≥ 0,30 s; WER mỗi câu ≤ 0,20, trung bình ≤ 0,08 | Đọc lại câu đó (bản mới); không đổi chữ kịch bản nếu Sếp chưa duyệt |
| G5 Mỏ cú | `run_qa.py` (`mascot_pair_qc.py`) | Cặp mỏ đóng/mở chỉ khác ở mỏ, ảnh cao ≥ 350 px — cho **6 dáng gốc + mọi dáng tập dùng** (12 dáng đã đăng ký; dáng hỏng liệt kê "unusable") | 100 % | `prepare_mascot.py`; không dùng dáng hỏng |
| G5b Nhép mỏ | `run_qa.py` (`qa_v38.py`) | `lipsync.json`: số lần đóng/mở ≥ 2/giây tiếng nói; **không lần mở nào > 0,28 s** (`build_audio.py` tự chặt đoạn mở dài bằng nhịp đóng 2 khung). Tờ `qc_lipsync_strip_2s.jpg` | 100 % | — |
| G5c Dáng theo câu | `run_qa.py` (`qa_v38.py`) | `curious` (dấu ?) chỉ trên câu có "?" | 0 lỗi | Đổi `pose` |
| G6 Định dạng | `run_qa.py` | 1080×1920, yuv420p, tv, 3 thẻ bt709, AAC 48 kHz stereo | đúng hết | sửa bước trộn |
| G7 Âm lượng | `run_qa.py` | EBU R128 | −14,5 LUFS ± 1 | sửa bước trộn |
| G8 Ảnh đã kiểm | `run_qa.py` | `qc/image_check.json` đủ ô, đều đạt, không có ảnh vẽ lại sau lần kiểm | 100 % | chạy lại `image_check.py` |
| G9 Số trên màn hình | `run_qa.py` (`qa_extra.py`) | Mọi con số video vẽ ra (thẻ, pill, bước, thanh, CTA, phụ đề, dòng kênh) — đọc từ dữ liệu render `scene.json`, đúng thứ Remotion vẽ — phải nằm trong `validNumbers` của `episode.json` | 0 số lạ; thiếu `validNumbers` = trượt | Sửa số trên thẻ hoặc bổ sung `validNumbers` (kèm nguồn trong BRIEF) |
| G11 Thứ tự hiện | `run_qa.py` (`qa_extra.py`) | Đọc `scene.json`: (a) mọi thẻ/bước/vế/pill có `at` không được hiện **sớm hơn chữ neo > 0,3 s** (compose ghi `_anchorT` = lúc giọng đọc chữ đó); (b) thẻ **kết quả** (`bigstat/stat/strike`) không được hiện trước bước `=` của thẻ `steps` cùng câu | 0 lỗi | Sửa `at`/thứ tự thẻ |
| G2c Phông chữ | `run_qa.py` (`qa_extra.py`) | 5 file `public/fonts/BeVietnamPro-*.ttf` có đủ; mọi ký tự video vẽ ra có glyph trong cả 5 độ đậm (fontTools); TSX nạp phông bằng `delayRender` + `document.fonts.check` + `cancelRender` (render **lỗi** nếu phông không nạp được, không âm thầm rơi về phông hệ thống); token `family` bắt đầu bằng `Be Vietnam Pro` | 100 % | Tải lại phông / sửa token |
| G12 Chuyển cảnh | `run_qa.py` (`qa_v38.py`) | Mỗi lần đổi cảnh: soi 30 khung/giây từ 0,1 s trước tới 0,4 s sau — mọi khung từ lúc đổi phải có cảnh mới **đậm đủ** (điểm ảnh đậm ≥ 20 % khung đã ổn định 0,7 s sau): không khung trống, không khung mờ chồng. Tờ `qc/qc_transitions.jpg` (10 khung/giây) | 0 khung lỗi | Mẫu dựng: thẻ hiện **đục ngay từ khung đầu** (chỉ trượt/phóng, không mờ dần) |
| G13 Âm đuôi | `run_qa.py` (`qa_v38.py`) | Mức âm cảnh cuối (sau chữ cuối 0,3 s) so với các khoảng lặng giữa bài chỉ có nhạc (trung vị cửa sổ 100 ms, bỏ chỗ SFX còn kêu) | ≤ +2 dB | Trộn: loudnorm **2 lượt, tuyến tính** (1 mức tăng cố định) |
| G2d Dải follow | `run_qa.py` (`qa_v38.py`) | Dải "+ FOLLOW" 1 dòng ở 1080×1920 (cao ≤ 100 px); compose đo chữ bằng phông thật, quá dài thì bỏ khẩu hiệu | 100 % | — |
| W chữ lẻ — **cảnh báo** | `run_qa.py` (`qa_v38.py`) | Phụ đề có dòng cuối chỉ 1 chữ ngắn (< 22 % dòng dài nhất). Mẫu dựng dùng `textWrap: balance` cho mọi khối chữ | — | Sửa câu nếu Checker thấy xấu |
| W trùng ảnh — **cảnh báo** | `run_qa.py` (`qa_v38.py`) | Cùng 1 file ảnh ở 2+ cảnh khác nhau (luật v3.8: mỗi ảnh 1 lần) | — | Tập mới: mỗi ảnh 1 lần |
| G10 Hình khớp câu | `run_qa.py` (`qa_extra.py`) | Mỗi câu lấy 2 khung (40 % và 80 % câu) + câu đang đọc → AI thị giác riêng (`cx/gpt-6.2-sol`): hình có nói đúng ý câu không | mọi câu khớp; trượt in câu + giây; chi tiết `qc/g10_visual.json`, khung `qc/g10/` | Sửa thẻ/ảnh của câu đó |

Ngưỡng nằm ở `config/voice_profile.json` (độ dài, WER, số bản), `remotion-app/src/design_tokens.json` (cỡ chữ, vùng, giữ cảnh cuối) và đầu `scripts/run_qa.py` (phủ vùng, LUFS).
Báo cáo đầy đủ: `outputs/<id>/qc/qa_report.json`. Trượt bất kỳ cổng **chặn** nào (mọi cổng trừ G1 và các mục `W_…`) → `[BLOCKED]`, chỉ có `_work/<id>-candidate.mp4` để soi, **không có FINAL**.

Tờ cho người chấm (không phải cổng): **`qc/qc_contact_1s.jpg` (mỗi giây 1 khung, có ghi giây)**, `qc/qc_transitions.jpg` (khung quanh mỗi lần đổi cảnh), `qc/qc_lipsync_strip_2s.jpg`, `qc/qc_phone_390.jpg` (khung cỡ điện thoại 390 px, mỗi 5 s), `qc/qc_contact_30.jpg` (30 khung, mỗi khung ≈ thời lượng/30 ≈ 1,5 s, có ghi giây), `qc/qc_coverage.png`, `qc/qc_image_slots.jpg`, `qc/qc_sheet_9grid.jpg`, `qc/qc_closeup_1x1.jpg`, `qc/qc_mascot_pairs.jpg`, `_work/voice_report.json`.

## 4. Viết `episode.json` (schema 2)

Mẫu đầy đủ: `episodes/ep02_phi_san_don_re/episode.json`, `episodes/ep01_ecom_4_pillars/episode.json`. Kiểu dữ liệu: `remotion-app/src/types.ts`.

```jsonc
{ "schema": 2, "id": "ep03_x", "channelName": "KIẾN THỨC ECOM", "channelHandle": "", "channelTagline": "kiến thức bán hàng thực chiến",
  "voice": "Hải Đăng", "voiceTempo": 0.99, "bgmFile": "bgm/bgm_pixabay_chill_piano.mp3", "signTextLines": ["Đến lượt", "bạn!"],
  "segments": [ { "id": "s01_x", "pose": "pointing", "pause": 0.35, "boost_db": 0.4,
      "phrases": [ { "text": "Câu đọc.", "hl": ["chữ tô cam"], "pose": "pointing", "pauseAfter": 0.2,
                     "cards": [ ...thẻ của câu này... ] } ] } ] }
```

- **Tên kênh:** "Kiến thức Ecom" (trên video viết `KIẾN THỨC ECOM`; hashtag `#kienthucecom`). Handle: TODO(Sếp) — để trống `channelHandle`, không dùng handle cũ. Chưa gắn logo kênh cho tới khi Sếp chốt.
- **Mỗi câu (phrase) là một nhịp hình.** `cards` = thay cả chồng thẻ từ câu này; `addCards` = thêm vào chồng đang có; không ghi gì = giữ nguyên chồng của câu trước.
- **Mốc theo giọng:** `"at": "ba nghìn"` — thẻ/ô/bước hiện đúng lúc giọng đọc tới chữ đó (viết như lời đọc, số bằng chữ). Không có `"at"` → hiện ngay đầu câu (cách nhau 0,12 s). `"+1:combo"` = chữ "combo" ở câu kế tiếp. **Không còn mốc khung hình cố định.**
- **Chuyển cảnh (tự động trong `compose_scene.py`):** câu có `cards` mới → **thẻ mới đầu tiên luôn hiện ngay đầu câu** (vòng 4: thẻ đó **không được** có `"at"` — compose chặn; và phải là thẻ chính, không phải hàng `steps/pills/boxes`), bước/ô/pill không có `at` sáng cùng thẻ; **bước/ô có `at` luôn chờ đúng chữ** (vòng 4 bỏ luật "bước 1 luôn sáng cùng thẻ" — đó là gốc lỗi pill 6% hiện sớm @13,1 s). Thẻ kết quả (`bigstat` 11%) neo vào chữ đọc kết quả, không hiện trước bước `=`. Thẻ cũ chỉ rời khi thẻ mới vào → không có khung chỉ còn tiêu đề mờ / thẻ xám. Chỉ đặt `"at"` muộn cho chi tiết phụ (bước 2–4, vế phải, pill).
- **Câu hỏi / câu twist:** luôn có **một thẻ lớn** lấp giữa vùng thẻ từ đầu câu (`bigstat` số sốc, `image` minh hoạ, `strike`, `bars`, `beforeafter`) — `question` + vài pill nhỏ là bị chặn (C1b).
- **Hình nói đúng câu đang đọc:** thứ hiện trên màn hình phải nói **đúng ý câu đang đọc**, không phải ý câu sau/câu trước. Ví dụ sai (ep01 bản 2): câu "Bốn: test bằng lô hàng nhỏ" mà hình chỉ có "Ôm kho lớn". G10 kiểm tự động.
- **Vế so sánh:** `split`/VS có 2 vế → **cả hai vế hiện trong cùng câu đang nói về chúng** (cấm `+N:` trên vế; vế trái hiện đầu câu, vế phải neo chữ trong câu đó). Câu nào chỉ nói một vế thì dùng thẻ một vế (`image`, `stat`).
- **Giữ thẻ qua câu:** đặt `"key"` cho thẻ; câu sau ghi `{ "key": "s05_steps" }` → thẻ giữ nguyên, không bật lại.
- **Loại thẻ:** `header` (số mục, icon, tiêu đề, pill, phụ đề) · `stat` (số + nhãn + pill + ảnh) · `bigstat` (một con số rất to cho câu then chốt) · `image` · `steps` (các bước sáng dần theo `at`; **mỗi bước sau bước 1 khai `op`**: `+` `−` `×` `÷` `=` `→` — ký hiệu nối trên màn hình lấy từ `op`, không viết tay; có `value` ở mọi bước thì compose tính lại và chặn nếu sai, vd `{"value":"20.000đ"},{"op":"−","value":"1.200đ"},{"op":"=","value":"18.800đ"}`) · `split` (2 vế, mỗi vế có `title/value/image/logo/pill/desc/lines/at`; `lines` = 1–3 dòng chữ to (dòng đầu màu nhấn) cho vế không có ảnh — vế không ảnh được căn giữa, logo cao 110 px; hai vế phải hiện cách nhau ≤ 0,3 s; `"vs": true` → VS chỉ hiện khi **cả hai vế** đã lên) · `vs` (huy hiệu VS giữa thẻ trên và dưới, hiện khi cả hai đã lên) · `question` (thẻ tối) · `boxes` · `pills` · `cta` (gõ bình luận, tim chạy, follow — mốc `typeAt`, `heartAt`, `followAt`).
- **3 thẻ mới (v3):**
  - `strike` — số cũ bị gạch, số mới thay vào: `{"type":"strike","label":"PHÍ CỐ ĐỊNH","old":"12.600đ","new":"6.600đ","sub":"gộp 1 đơn","newAt":"sáu nghìn"}`. Dùng khi câu nói "từ A còn B" / "không phải A mà là B".
  - `bars` — so sánh độ lớn bằng thanh ngang, **độ dài đúng tỷ lệ số** (compose tính `value/max`, `display` phải bằng `value`): `{"type":"bars","title":"…","items":[{"label":"3 đơn lẻ","value":12600,"display":"12.600đ"},{"label":"1 combo","value":6600,"display":"6.600đ","at":"combo"}]}`. Dùng khi hai/ba số cùng đơn vị cần thấy chênh lệch.
  - `beforeafter` — trước → mũi tên → sau (mỗi bên `tag/label/value/image`; bên sau hiện ở `afterAt`): dùng cho câu chuyển trạng thái ("mở gian hàng 0đ → tháng đầu vẫn lỗ").
- **So sánh cùng loại:** hai vế của `split`/VS phải cùng một đại lượng (tổng phí với tổng phí, phí cố định với phí cố định) — ví dụ ep02: 12.600đ (3 đơn lẻ) vs 6.600đ (1 combo).
- **Số liệu một khối:** `"value": "21%"`, `"3.000đ"`, `"7,5%"`, `"200 triệu"`, `"x3"` — tiền tố/hậu tố cùng cỡ, cùng dòng. **Ô số không bao giờ hiện giá trị sai:** số nguyên nhỏ ≤ 20, phần trăm, hệ số (`x3`) và thứ hạng (`#4`) hiện **ngay giá trị cuối** kèm nảy; từ vòng 3 **không số nào chạy** (`timing.countUpSec` = 0) vì tờ 1 giây vẫn chụp được "19.997đ" lúc đang chạy; số tim CTA hiện đúng `heartTarget`, không nhảy.
- **Số hợp lệ:** khai `"validNumbers": ["12.600đ", "6.600đ", "3", "x3", …]` ở đầu `episode.json` — mọi số vẽ trên màn hình (kể cả số mục `01`, số tim CTA `1.500`) phải có ở đây, kèm nguồn trong `BRIEF.md` (G9).
- **Số ví dụ:** số không có nguồn chỉ được dùng như ví dụ minh hoạ và **thẻ phải ghi "VÍ DỤ"** (vd ep01 "200 triệu").
- **Bố cục:** vùng thẻ 285–1045 px luôn được lấp đầy: thẻ có ảnh giãn chiếm chỗ trống (`grow`), chồng không có ảnh thì chia đều. Bố cục cố định trong cả câu (thẻ chưa tới lượt vẫn giữ chỗ) nên không nhảy.
- **Ô ảnh** bắt buộc khai báo:
  ```jsonc
  "image": { "src": "episodes/<id>/s04_bang_phi.jpg", "aspect": "2:1",
             "meaning": "bảng đối soát phí BỊ TRỪ trên laptop…", "forbid": ["biểu đồ đi lên", "người", "chữ tiếng Anh"],
             "draw": "mô tả cảnh cho máy vẽ (tuỳ chọn)" }
  ```
  `aspect` = tỷ lệ ô thật (lần đầu chưa biết thì đoán; `image_check.py` in số đo để sửa). Ảnh lệch tỷ lệ ô > 25 % tự dùng `contain` trên nền cùng tông mép ảnh, còn lại `cover`.
- **Dáng cú theo câu:** câu khẳng định → `pointing`; đối lập gây sốc → `shocked`; câu hỏi → `curious` (cấm trên câu khẳng định, G5c); soi số → `magnifier`; giải pháp → `eureka`; kêu gọi bình luận → `sign`.
  6 dáng mới từ repo gốc (`warning` cảnh báo rủi ro, `gavel` chốt luật, `book` trích luật, `thumbsup` khuyên làm, `sad` lỗ vốn, `celebrate` thành công) **đã đăng ký nhưng chưa dùng được**: cặp mỏ chỉ cao 349 px (dáng gốc 1100 px, hiện ở 525 px → bị phóng to mờ), 5/6 cặp mỏ đóng/mở giống hệt nhau (mỏ không động), nét vẽ khác bộ cú hiện tại. G5 chặn tập nào dùng chúng. Cần vẽ lại cùng nét bộ hiện tại (TODO(Sếp)).
- **Chuyển cảnh (v3.8):** mỗi cảnh mới vào bằng 1 trong 6 kiểu (`pop_up`, `slide_left`, `slide_right`, `zoom_slam`, `flip_card`, `drop_in`), xoay theo mã tập, 2 cảnh liền nhau không trùng kiểu; **chỉ trượt/phóng/lật, không mờ dần** (G12). Tiếng động (SFX) chọn từ **kho xoay vòng** theo loại (pop, slide, impact, chime, click), không phát cùng 1 file 2 lần liền, mỗi file chỉnh về đúng mức âm của tiếng cũ cùng loại.
- **Cảnh cuối:** giữ ≤ 3 s sau chữ cuối (`tail_hold_sec` 2,0 s; G3 đo thật trên file); thẻ `cta` luôn có chuyển động (gõ chữ, tim đếm tiếp, follow).

## 5. Lệnh chạy một tập

```bash
.venv/bin/python scripts/build_episode.py episodes/<id>/episode.json --stills      # bước 4 / Cổng Boss 2: ảnh tĩnh mỗi câu + MP3 + lưới (~11 s khi giọng có sẵn)
.venv/bin/python scripts/build_episode.py episodes/<id>/episode.json --redraw 2    # bước 5: giọng + ảnh + dựng Full HD + mọi cổng
.venv/bin/python scripts/build_episode.py episodes/<id>/episode.json --preview     # nháp nửa cỡ, không kiểm, không FINAL (_work/<id>-PREVIEW.mp4)
.venv/bin/python scripts/build_episode.py episodes/<id>/episode.json --audio-only  # chỉ trộn lại nhạc lên bản render có sẵn (phải khớp cảnh/giọng/ảnh hiện tại) + cổng
.venv/bin/python scripts/fetch_logo.py svgl --search "shopee" --out-dir remotion-app/public/logos   # logo thương hiệu thật (svgl / lobe / iconify)
# bỏ mọi bộ nhớ đệm (đọc lại, chép lại, hỏi lại AI hết):   thêm --no-cache
# số luồng render Remotion (mặc định 6):                    --concurrency N
# soát tỷ lệ ô ảnh trước khi đọc giọng (build tự chạy):     .venv/bin/python scripts/slots.py episodes/<id>/episode.json
# đo lại tốc độ/độ đúng các mô hình Whisper:                .venv/bin/python scripts/asr_bench.py
# chỉ sửa hình (kịch bản không đổi):           thêm --skip-tts   (giữ giọng đã chọn)
# đọc lại toàn bộ giọng:                       thêm --fresh-tts
# soi riêng:  scripts/compose_scene.py · scripts/image_check.py · scripts/run_qa.py <mp4> --episode <json>
```
**Tốc độ (vòng 4):** mọi bước đắt có bộ nhớ đệm theo **nội dung** trong `outputs/_cache/` (giọng từng câu: chữ+giọng+bản; chép lời: âm thanh+mô hình; kiểm ảnh: ảnh+ô+ý câu+điều cấm; G10: dữ liệu thẻ của câu+mẫu dựng) — sửa 1 thẻ chỉ làm lại phần dính tới thẻ đó. Giọng (vòng 6, `sentence`): 3 bản/câu, mỗi bản chép bằng 2 mô hình (có đệm); câu chưa có bản sạch đọc thêm ≤ 3 bản. Lần đầu không đệm ~5,5 phút (13 câu, 45 bản, nạp faster-whisper); có đệm ~15 s. G4 chép 2 mô hình × 13 câu ~73 s. Kiểm ảnh và G10 chạy 5 luồng; vẽ ảnh chạy song song với đọc giọng; tỷ lệ ô ảnh soát **trước** khi đọc giọng (lệch → thoát 2 sau vài giây, không phải chờ hết giọng).
Thời gian mỗi khâu in cuối lượt chạy (bảng "THỜI GIAN TỪNG KHÂU") và ghi `outputs/<id>/_work/timing.json`.
**Thời gian dự kiến (Mac M4, ep02 13 câu, 48 s):** dựng đủ không đệm (`--no-cache`) ~2 phút (126 s); sửa nhỏ (1 thẻ / 1 câu chữ) ~1–1,5 phút (69–75 s: giọng ~6 s, kiểm ảnh ~7–11 s, render ~22 s, trộn 5 s, cổng ~28–31 s). Đọc lại 1 câu thêm ~5–10 s.

`--qa-only`: chạy lại cổng trên `_work/<id>-candidate.mp4` đã có (khi chỉ sửa bộ kiểm) rồi mới đưa lên FINAL.
**Trộn âm (v3.8):** nhạc nền đều 20 % (−14 dB dưới RMS giọng, không ducking, lowpass 2800 Hz, −3,5 dB @1800 Hz) → **loudnorm 2 lượt tuyến tính** về −14,5 LUFS (lượt 1 đo, lượt 2 áp 1 mức tăng cố định). Bản cũ 1 lượt chạy kiểu động, kéo nhạc to lên ở cảnh cuối.

Mã thoát `build_episode.py`: 0 có FINAL · 1 cổng QA trượt · 2 lỗi mốc chữ/thẻ/luật hình hoặc ô ảnh lệch tỷ lệ (soát sớm) · 3 độ dài ngoài 45–55 s · 4 ảnh trượt kiểm · 6 kịch bản chưa được soát (C0).
Soát kịch bản: `scripts/script_review.py <episode.json> --prompt | --check`. Từ khó đọc: `docs/VIENEU_TU_KHO.md`.

**Tập mẫu:** `episodes/ep01_ecom_4_pillars` là **tập mẫu nội bộ, không đăng** (`"internalSample": true`) — dùng thử mẫu dựng; CTA nói "tập sau", số 200 triệu ghi "VÍ DỤ".

**Từ điển phát âm** `config/pronunciation_vi.json`: `tts_rewrite` chỉ đổi chữ đưa vào VieNeu (phụ đề và chấm điểm vẫn dùng chữ gốc); `asr_alias` quy các cách Whisper viết khác về một dạng khi chấm. Mỗi mục mới phải thử bằng
`cd scripts && ../.venv/bin/python pron_test.py "câu gốc" "câu viết lại" --takes 3` và chỉ giữ khi hạ WER trên cả 3 bản (kết quả ghi vào `_tests`). Ví dụ đã thử: viết "Sốp pi / Tích tóc Sốp" làm **tệ hơn** (nghe thành "Soapy"), đã bỏ; "Thủ phạm, là" (thêm ngắt) sửa được "Thu phạm".

**Câu nào cả 3 bản đều lệch** được in `[WARN]` và ghi `summary.phrases_all_takes_deviate` trong `voice_report.json` — maker phải nêu trong báo cáo cho Checker/Sếp.

## 6. Chấm độc lập (K5) và duyệt

1. Maker chạy xong `build_episode.py` (đủ cổng) → gửi Checker: đường dẫn FINAL, `qc/qa_report.json`, `qc/qc_contact_1s.jpg`, `qc/qc_contact_30.jpg`, `qc/g10_visual.json`, `qc/image_check.json`, `_work/voice_report.json`, `BRIEF.md` (nguồn số liệu). **Không gửi kèm nhận xét "đạt".**
2. Checker là agent/người **khác maker**, chấm theo `docs/RUBRIC_CHECKER.md`, ghi `outputs/<id>/qc/qc_report.md`. Checker chỉ chấm, không sửa.
3. Trượt → maker sửa `episode.json`/ảnh/từ điển (không sửa bộ máy giữa lô), dựng lại, gửi chấm lại. Tối đa 3 lần; lần 3 trượt → "Cần Sếp xử lý".
4. Đạt → Cổng C: Sếp xem video. Chỉ Sếp ghi duyệt (`OK:v<N>`); bot không bao giờ ghi cột duyệt.
5. K6: viết `outputs/<id>/PUBLISH.md`. Không commit video vào repo.

## 7. Bài học ep02 — 5 nguyên nhân gốc và chỗ đã chặn

| # | Nguyên nhân (ep02) | Biểu hiện | Đã chặn bằng |
|---|---|---|---|
| 1 | Khuôn dựng đóng cứng theo ep01: 8 kiểu cảnh, thẻ bật theo khung cố định (60/85/95/100), hình theo đoạn không theo câu, chữ 18–22 px, chồng thẻ không giãn, CTA đứng yên | Ô đen trống ~3 s ở s04, "VS" đứng một mình ~3 s ở s06, câu "Thủ phạm…" không có hình, nửa trên trống | Schema 2 + `compose_scene.py`: mọi thẻ/ô/VS neo vào **chữ trong giọng**, hình theo **từng câu**, thẻ `bigstat`; VS chỉ hiện khi đủ 2 vế (C1); vùng thẻ tự giãn lấp đầy; token chữ ≥ 28/24 px (G2); cảnh cuối ≤ 3 s và luôn chuyển động; **G1** đo phủ vùng thẻ từng 2 khung |
| 2 | Ảnh: AI vẽ s04 thành "dashboard tăng trưởng" (ngược nghĩa "bị trừ phí"); `cover` trong dải rộng chỉ còn cây và cốc | Ảnh trái nghĩa, mất vật chính | Ô ảnh khai báo `aspect` + `meaning` + `forbid`; `gen_image.py` đưa ý câu, điều cấm, tỷ lệ ô vào prompt rồi cắt đúng tỷ lệ; **C3 `image_check.py`**: render đúng ô như video, AI thị giác riêng chấm đúng ý / bị cắt / điều cấm; `--redraw` vẽ lại; **G8** chặn nếu chưa kiểm |
| 3 | Bộ đếm chỉ nhận số, "%" nằm ở nhãn nhỏ | "21" không đọc thành "21%" | `value` nhận tiền tố/hậu tố trong **một khối** cùng cỡ ("21%", "3.000đ", "7,5%") |
| 4 | Giọng & độ dài: lint đoán 3,3 từ/s (VieNeu đọc ~4,5 từ/s) → video 44,7 s; VieNeu ngẫu nhiên, không có từ điển, đọc sai ngành/gộp/thủ phạm | Video ngắn hơn 45 s; sai chữ lọt ra | `config/voice_profile.json` (4,5 từ/s đo thật) cho `script_lint.py`; **C2/G3** đo độ dài thật sau TTS, ngoài 45–55 s thì dừng và báo sửa kịch bản; từ điển phát âm đã thử nghiệm; **3 bản/câu + Whisper chọn** bản sát nhất; **G4** WER từng câu trên audio cuối; báo câu cả 3 bản đều lệch |
| 5 | QA mù: "không trống" đo bằng pixel bất kỳ (VS lẻ cũng tính), lưới chỉ 9 khung, maker tự chấm | Lỗi trống/sai lọt qua | G1 bỏ mảnh nhỏ < 1,5 % vùng, quét mọi 2 khung, ngưỡng 35 %/0,5 s (**cảnh báo**, đánh dấu đỏ trên tờ 30 khung); tờ 30 khung cho người chấm; **các cổng chặn G2–G8 chặn FINAL**; Checker độc lập theo `RUBRIC_CHECKER.md`; maker không tự tuyên bố đạt |

Lỗi còn biết (17/12/2026): VieNeu đọc chữ **"Gộp" đầu câu** sai ở mọi bản thử (Whisper nghe "Lột/Gục/Ngục/góp"; từ điển phiên âm và thêm ngắt đều không sửa được) — hệ thống chọn bản gần nhất và ghi cờ trong `voice_report.json`; nếu Sếp/Checker nghe không chấp nhận được thì cần đổi câu (Cổng B) hoặc đổi giọng.

## 8. Thư mục ra của một tập

```
outputs/<id>/<id>-FINAL.mp4          chỉ có khi qua mọi cổng (không commit)
outputs/<id>/PUBLISH.md              gói đăng bài
outputs/<id>/qc/                     qa_report.json, image_check.json, qc_contact_1s.jpg, qc_contact_30.jpg, qc_transitions.jpg,
                                     qc_lipsync_strip_2s.jpg, qc_coverage.png, qc_image_slots.jpg, slots/, qc_sheet_9grid.jpg,
                                     qc_closeup_1x1.jpg, qc_mascot_pairs.jpg, qc_report.md (của Checker)
outputs/<id>/_review/                (Cổng Boss 2) still_XX.jpg, stills_grid.jpg, voice_mix.mp3, stills.json
outputs/<id>/_work/                  voice_report.json, timing.json, audio_parts/takes (bộ đệm giọng), probe/, <id>-candidate.mp4,
                                     <id>_raw.mp4 + <id>_raw.sig (cho --audio-only), <id>-PREVIEW.mp4
```
Khi chạy trong hệ Viral Hub (`VH_MODE`, `init-job`): kết quả bàn giao theo luật chung ghi vào `data/<mã>/<Ma_viec>/` — xem `docs/DIEU_PHOI_NHIEU_TAP.md`.

## 9. Đối chiếu cấu hình với quy trình v3.8 của Sếp (17/12/2026)

| Điểm Sếp nêu | Hiện tại | Khớp? |
|---|---|---|
| VieNeu tốc độ phẳng 0,97–0,99× | `voiceTempo` 0,99, cả bài 1 tốc độ | ✔ |
| 48 kHz, cấm `silenceremove` | 48 kHz; không dùng `silenceremove` | ✔ |
| Thu **cả bài 1 lần** ở 1 tốc độ | Vòng 6: đọc **từng câu**, mọi câu cùng 1 tốc độ, 3 bản/câu (+≤ 3 nếu lệch), chọn bản cả 2 mô hình nghe đúng mọi chữ, lặng giữa câu 0,45 s. Thử cả bài 1 lượt ở vòng 5 thì chấm 82/100 (5 chữ lệch, mất chỗ nghỉ) | ✘ khác — **Sếp quyết vòng 6** (từng câu, 1 tốc độ) |
| Giọng: không nói gì thêm | Giọng có EQ nhẹ (+2,4 dB @115 Hz, +1,4 dB @3 kHz) và loudnorm riêng trước khi trộn | ? — **Sếp xác nhận** giữ hay bỏ |
| Nhạc nền chỉ từ kho Sếp duyệt | 1 file `bgm/bgm_pixabay_chill_piano.mp3` | ? — TODO(Sếp): file này có trong kho duyệt không |
| Nhạc ~20 % giọng (−14 dB dưới RMS), không ducking | đúng | ✔ |
| lowpass 2800 Hz, −3,5 dB @1800 Hz | đúng | ✔ |
| −14,5 LUFS | đúng; từ v3.8 đo 2 lượt, tuyến tính | ✔ (đổi cách đo, không đổi đích) |
| yuv420p, tv, bt709 đủ 3 thẻ; 1080×1920 30 fps | đúng (G6) | ✔ |
| QA: lưới 9 khung + cận 1:1 + dải nhép mỏ 2 s | có cả 3 (`qc_sheet_9grid.jpg`, `qc_closeup_1x1.jpg`, `qc_lipsync_strip_2s.jpg`) | ✔ |
| Báo trùng ảnh | cảnh báo `W_duplicate_images` | ✔ (ep02 có 2 ảnh dùng ở 3 cảnh — tập cũ, giữ nguyên) |
| Mỏ đơ mở > 0,28 s | G5b chặn; build tự chặt | ✔ |
| Cặp mỏ < 350 px | G5 chặn dáng tập dùng; 6 dáng mới 349 px → chưa dùng được | ✔ |
