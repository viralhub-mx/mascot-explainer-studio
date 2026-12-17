# QUY TRÌNH CHUẨN — làm 1 tập video linh vật (bản 2 — mẫu dựng v3, 17/12/2026)

Đây là **tài liệu duy nhất** mô tả cách làm một tập từ `episode.json` đã duyệt tới gói đăng bài.
Khi tài liệu khác (README, SKILL.md, PRODUCTION_RULES.md, DECISION_MATRIX.md) nói khác, **tài liệu này thắng**.
Điều phối nhiều tập song song (lô, làn, cổng Sếp, nhịp tuần): xem [`docs/DIEU_PHOI_NHIEU_TAP.md`](DIEU_PHOI_NHIEU_TAP.md).

> **Phạm vi.** Quy trình này chỉ **chốt luồng dựng video từ `episode.json` đã duyệt trở đi** (K3–K6).
> Phần chủ đề, nghiên cứu và kịch bản (K0–K2) đang là **TẠM, chưa phải luật** — Sếp sẽ còn thay đổi;
> cách làm hiện tại ghi ở `docs/DIEU_PHOI_NHIEU_TAP.md` và `AGENTS.md` (Khâu 1–2).

## 1. Các khâu và bước kỹ thuật

**Thứ tự mới (Sếp duyệt 17/12/2026):**
chủ đề → kịch bản → **soát logic + giọng (người khác người viết)** → Sếp duyệt kịch bản (theo lô) → dựng (ảnh và giọng chạy song song) → cổng kiểm tự động → chấm độc lập → Sếp duyệt video.

Tên khâu K0–K6 khớp với `docs/DIEU_PHOI_NHIEU_TAP.md`.

| Khâu | Việc | Lệnh / người | Đầu vào | Đầu ra | Điều kiện qua |
|---|---|---|---|---|---|
| K0–K2 *(TẠM)* | Chủ đề → nguồn → kịch bản → `episode.json` | Maker + Sếp (Cổng A, B) | — | `episodes/<id>/episode.json` (schema 2), `BRIEF.md` (nguồn) | Sếp duyệt kịch bản |
| K2b Soát kịch bản | Người **khác người viết** soát từng câu: nguồn số liệu, lập luận đúng đời thật, phép tính, lời hứa CTA, lặp ý, từ VieNeu hay đọc sai (mục 1b) | `script_review.py --prompt` → người soát ghi `script_review.json` | `episode.json`, `BRIEF.md` | `episodes/<id>/script_review.json` (verdict `QUA`, đúng `script_sha`) | **Chưa QUA = không dựng** (`build_episode.py` thoát 6; tập mẫu nội bộ chỉ cảnh báo) |
| K3a Giọng | VieNeu đọc 3 bản/câu, Whisper chọn bản sát kịch bản, lấy mốc giờ từng chữ | `build_episode.py` bước 2 (`build_audio.py`) | `episode.json`, `config/pronunciation_vi.json`, `config/voice_profile.json` | `voice.mp3`, `timings.json` (có `words`), `lipsync.json`, `beats.json`, `_work/voice_report.json` | Có báo cáo WER từng câu |
| K3b Ảnh | Vẽ ảnh theo ý câu + điều cấm + tỷ lệ ô | `gen_image.py --missing` | khai báo `image` trong `episode.json` | ảnh trong `remotion-app/public/episodes/<id>/` + `*.prompt.txt` | — (kiểm ở K4) |
| K4 Dựng | Ghép cảnh theo giọng → kiểm ảnh trong ô → render → trộn nhạc → **cổng tự động** | `build_episode.py` | tất cả ở trên | `outputs/<id>/<id>-FINAL.mp4` **chỉ khi qua mọi cổng chặn** | Cổng C0–C3 + G2–G11 (gồm G2b, G2c) chặn; G1 cảnh báo (mục 3) |
| K5 Chấm độc lập | Agent KHÁC maker chấm theo rubric | Checker, `docs/RUBRIC_CHECKER.md` | FINAL.mp4, `qc/` | `outputs/<id>/qc/qc_report.md` | ≥ 85/100, 0 lỗi chặn. Tối đa 3 lần; trượt lần 3 → Cần Sếp xử lý |
| Cổng C | Sếp xem video | Sếp | FINAL + `qc_report.md` | Sếp ghi duyệt | — |
| K6 Gói đăng | Tiêu đề bìa, caption, hashtag, bình luận ghim | Maker | FINAL | `outputs/<id>/PUBLISH.md` | Tập mức Đỏ: JNT duyệt |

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
| G4 Giọng | `run_qa.py` | Whisper (`scripts/asr.py`: mlx `whisper-large-v3-turbo` trên chip Apple, đo ngang faster-whisper medium — xem `_asr_benchmark` trong `voice_profile.json`) chép lại audio cuối theo từng câu, so kịch bản (số/đơn vị quy đổi) | WER mỗi câu ≤ 0,20; trung bình ≤ 0,08 | `--fresh-tts` đọc lại; thêm từ vào từ điển phát âm (đã thử bằng `pron_test.py`) |
| G5 Mỏ cú | `run_qa.py` (`mascot_pair_qc.py`) | Cặp mỏ đóng/mở mỗi dáng chỉ khác ở mỏ | 6/6 | `prepare_mascot.py` |
| G6 Định dạng | `run_qa.py` | 1080×1920, yuv420p, tv, 3 thẻ bt709, AAC 48 kHz stereo | đúng hết | sửa bước trộn |
| G7 Âm lượng | `run_qa.py` | EBU R128 | −14,5 LUFS ± 1 | sửa bước trộn |
| G8 Ảnh đã kiểm | `run_qa.py` | `qc/image_check.json` đủ ô, đều đạt, không có ảnh vẽ lại sau lần kiểm | 100 % | chạy lại `image_check.py` |
| G9 Số trên màn hình | `run_qa.py` (`qa_extra.py`) | Mọi con số video vẽ ra (thẻ, pill, bước, thanh, CTA, phụ đề, dòng kênh) — đọc từ dữ liệu render `scene.json`, đúng thứ Remotion vẽ — phải nằm trong `validNumbers` của `episode.json` | 0 số lạ; thiếu `validNumbers` = trượt | Sửa số trên thẻ hoặc bổ sung `validNumbers` (kèm nguồn trong BRIEF) |
| G11 Thứ tự hiện | `run_qa.py` (`qa_extra.py`) | Đọc `scene.json`: (a) mọi thẻ/bước/vế/pill có `at` không được hiện **sớm hơn chữ neo > 0,3 s** (compose ghi `_anchorT` = lúc giọng đọc chữ đó); (b) thẻ **kết quả** (`bigstat/stat/strike`) không được hiện trước bước `=` của thẻ `steps` cùng câu | 0 lỗi | Sửa `at`/thứ tự thẻ |
| G2c Phông chữ | `run_qa.py` (`qa_extra.py`) | 5 file `public/fonts/BeVietnamPro-*.ttf` có đủ; mọi ký tự video vẽ ra có glyph trong cả 5 độ đậm (fontTools); TSX nạp phông bằng `delayRender` + `document.fonts.check` + `cancelRender` (render **lỗi** nếu phông không nạp được, không âm thầm rơi về phông hệ thống); token `family` bắt đầu bằng `Be Vietnam Pro` | 100 % | Tải lại phông / sửa token |
| G10 Hình khớp câu | `run_qa.py` (`qa_extra.py`) | Mỗi câu lấy 2 khung (40 % và 80 % câu) + câu đang đọc → AI thị giác riêng (`cx/gpt-6.2-sol`): hình có nói đúng ý câu không | mọi câu khớp; trượt in câu + giây; chi tiết `qc/g10_visual.json`, khung `qc/g10/` | Sửa thẻ/ảnh của câu đó |

Ngưỡng nằm ở `config/voice_profile.json` (độ dài, WER, số bản), `remotion-app/src/design_tokens.json` (cỡ chữ, vùng, giữ cảnh cuối) và đầu `scripts/run_qa.py` (phủ vùng, LUFS).
Báo cáo đầy đủ: `outputs/<id>/qc/qa_report.json`. Trượt bất kỳ cổng **chặn** nào (mọi cổng trừ G1) → `[BLOCKED]`, chỉ có `_work/<id>-candidate.mp4` để soi, **không có FINAL**.

Tờ cho người chấm (không phải cổng): **`qc/qc_contact_1s.jpg` (mỗi giây 1 khung, có ghi giây)**, `qc/qc_phone_390.jpg` (khung cỡ điện thoại 390 px, mỗi 5 s), `qc/qc_contact_30.jpg` (30 khung, mỗi khung ≈ thời lượng/30 ≈ 1,5 s, có ghi giây), `qc/qc_coverage.png`, `qc/qc_image_slots.jpg`, `qc/qc_sheet_9grid.jpg`, `qc/qc_closeup_1x1.jpg`, `qc/qc_mascot_pairs.jpg`, `_work/voice_report.json`.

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
- **Dáng cú theo câu:** câu khẳng định → `pointing`; đối lập gây sốc → `shocked`; câu hỏi → `curious` (cấm trên câu khẳng định); soi số → `magnifier`; giải pháp → `eureka`; kêu gọi bình luận → `sign`.
- **Cảnh cuối:** giữ ≤ 3 s sau chữ cuối (`tail_hold_sec` 2,0 s; G3 đo thật trên file); thẻ `cta` luôn có chuyển động (gõ chữ, tim đếm tiếp, follow).

## 5. Lệnh chạy một tập

```bash
.venv/bin/python scripts/build_episode.py episodes/<id>/episode.json --redraw 2    # K3a + K3b + K4 + cổng (vẽ ảnh thiếu tự chạy song song với giọng)
# bỏ mọi bộ nhớ đệm (đọc lại, chép lại, hỏi lại AI hết):   thêm --no-cache
# số luồng render Remotion (mặc định 6):                    --concurrency N
# soát tỷ lệ ô ảnh trước khi đọc giọng (build tự chạy):     .venv/bin/python scripts/slots.py episodes/<id>/episode.json
# đo lại tốc độ/độ đúng các mô hình Whisper:                .venv/bin/python scripts/asr_bench.py
# chỉ sửa hình (kịch bản không đổi):           thêm --skip-tts   (giữ giọng đã chọn)
# đọc lại toàn bộ giọng:                       thêm --fresh-tts
# soi riêng:  scripts/compose_scene.py · scripts/image_check.py · scripts/run_qa.py <mp4> --episode <json>
```
**Tốc độ (vòng 4):** mọi bước đắt có bộ nhớ đệm theo **nội dung** trong `outputs/_cache/` (giọng từng câu: chữ+giọng+bản; chép lời: âm thanh+mô hình; kiểm ảnh: ảnh+ô+ý câu+điều cấm; G10: dữ liệu thẻ của câu+mẫu dựng) — sửa 1 thẻ chỉ làm lại phần dính tới thẻ đó. Giọng: mỗi câu đọc **1 bản** trước, chỉ câu lệch (WER > `retake_if_wer_over` 0,05) đọc thêm tối đa 2 bản. Kiểm ảnh và G10 chạy 5 luồng; vẽ ảnh chạy song song với đọc giọng; tỷ lệ ô ảnh soát **trước** khi đọc giọng (lệch → thoát 2 sau vài giây, không phải chờ hết giọng).
Thời gian mỗi khâu in cuối lượt chạy (bảng "THỜI GIAN TỪNG KHÂU") và ghi `outputs/<id>/_work/timing.json`.
**Thời gian dự kiến (Mac M4, ep02 13 câu, 48 s):** dựng đủ không đệm (`--no-cache`) ~2 phút (126 s); sửa nhỏ (1 thẻ / 1 câu chữ) ~1–1,5 phút (69–75 s: giọng ~6 s, kiểm ảnh ~7–11 s, render ~22 s, trộn 5 s, cổng ~28–31 s). Đọc lại 1 câu thêm ~5–10 s.

`--qa-only`: chạy lại cổng trên `_work/<id>-candidate.mp4` đã có (khi chỉ sửa bộ kiểm) rồi mới đưa lên FINAL.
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
outputs/<id>/qc/                     qa_report.json, image_check.json, qc_contact_30.jpg, qc_coverage.png,
                                     qc_image_slots.jpg, slots/, qc_sheet_9grid.jpg, qc_closeup_1x1.jpg, qc_mascot_pairs.jpg,
                                     qc_report.md (của Checker)
outputs/<id>/_work/                  voice_report.json, audio_parts/takes (bộ đệm giọng), probe/, <id>-candidate.mp4
```
Khi chạy trong hệ Viral Hub (`VH_MODE`, `init-job`): kết quả bàn giao theo luật chung ghi vào `data/<mã>/<Ma_viec>/` — xem `docs/DIEU_PHOI_NHIEU_TAP.md`.
