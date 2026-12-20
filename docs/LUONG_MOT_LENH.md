# LUỒNG MỘT LỆNH — `scripts/make_episode.py` (đề xuất tối ưu luồng "Kiến thức Ecom", mục E–F, Sếp duyệt 18/12/2026)

## Đợt 3 (Sếp duyệt 20/12/2026) — chủ đề → duyệt → kịch bản → duyệt → dựng

```bash
VH_MODE=run .venv/bin/python scripts/topics.py [--series tnt]                       # 0 chủ đề -> dừng chờ Sếp duyệt
VH_MODE=run .venv/bin/python scripts/make_batch.py --batch <lô> --series tnt \
      --topics outputs/_topics/<ts>/topics.txt                                       # 3 tập: nghiên cứu + viết + C0 -> dừng chờ Sếp duyệt kịch bản
VH_MODE=run .venv/bin/python scripts/make_batch.py --batch <lô> --approved          # dựng + cổng máy + QC Neon
```

**Bước 0 — chủ đề (`scripts/topics.py`, lệnh riêng):** Neon Med tìm tin ecom quốc tế 24 giờ qua (ít tin → 48–72 giờ hoặc
chủ đề kiến thức nền), ≥ 10 chủ đề, mỗi chủ đề ≥ 2 link nguồn + ngày đăng (ưu tiên sàn, IRS, cơ quan thuế), loại chủ đề trùng
các tập đã làm (đối chiếu `episodes/` + `outputs/`, file `DA_LAM.md`). Máy lọc chủ đề thiếu nguồn/ngày. Opus Med
(`claude -p --model opus --effort medium`, không công cụ) chọn 3 → `outputs/_topics/<ts>/CHU_DE.md` (Chủ đề · Tóm tắt · Vì sao nên
chọn · Nguồn · Caption ≤ 5 hashtag, không bịa "hot"; link lấy nguyên từ Neon, Opus không gõ link) + `topics.txt` (dòng
`<id> | <chủ đề>` cho make_batch) + `topics.json`. **Dừng chờ Sếp duyệt** (xoá/sửa dòng trong `topics.txt`).

**Mức model từng bước** (mỗi bước 1 biến, mặc định trong `scripts/neon.py` `STEP_MODELS`; tên model kiểm bằng `agy models`):

| Bước | Model | Biến |
|---|---|---|
| Tìm chủ đề | Neon `gemini-4-neon-medium` | `VH_NEON_MODEL_TOPICS` |
| Nghiên cứu chủ đề | Neon `gemini-4-neon-medium` | `VH_NEON_MODEL_RESEARCH` |
| Soát C0 (tối đa 3 vòng) | Neon `gemini-4-neon-medium` | `VH_NEON_MODEL_C0` |
| Chấm video K5 (ngưỡng 85, tối đa 3 lần) | Neon `gemini-4-neon-medium` | `VH_NEON_MODEL_QC` |
| Chọn chủ đề, viết + sửa kịch bản (cả sửa sau C0) | Opus `--effort medium` | `VH_CLAUDE_EFFORT` |
| Sửa sau kiểm trước render / cổng máy / QC | **Opus 5.5** `--effort medium` (Sếp chốt 20/12/2026: KHÔNG Sonnet ở bất kỳ khâu nào) | `VH_CLAUDE_EFFORT` |

**Luật viết mới (prompt Opus trong `make_episode.py` + C0 chấm thêm 4 mục `bon_diem`, thiếu/không đạt mục nào → KHÔNG QUA):**
hook 1–2 câu đầu cực mạnh (nỗi đau hoặc con số bất ngờ có nguồn) · người mới cũng hiểu (thuật ngữ nào cũng giải thích, có ví
dụ thật) · khán giả người Việt làm ecom quốc tế (Amazon, Etsy, Shopify, TikTok Shop US, POD, dropship), DN xuyên biên giới,
game/app, SaaS — ví dụ, sàn, tiền theo Mỹ, không Shopee/TikTok Shop VN · CTA cuối mời vào nhóm ở bình luận để được hỏi đáp
miễn phí về thuế, LLC Mỹ (không đọc tên nhóm). `research.py` cũng nghiên cứu theo khán giả này (nguồn Mỹ + sàn, thuật ngữ kèm giải thích).

## Một tập — `scripts/make_episode.py`

Sau khi Sếp duyệt chủ đề, **một lệnh** chạy từ nghiên cứu tới video đã chấm:

```bash
VH_MODE=run .venv/bin/python scripts/make_episode.py --topic '<chủ đề>' --series tnt --id tnt02_<ten> [--resume]
```

| # | Bước | Ai / script | Dừng khi |
|---|---|---|---|
| 1 | Nghiên cứu: đọc `episodes/_series/<series>/KIEN_THUC.md` + BRIEF/NGUON_GOC các tập trước của series, chỉ tra phần thiếu → `research.json` (sự thật + trích nguyên văn + điều khoản + link, hiểu lầm, góc mở đầu, ví dụ số) + `BRIEF.md`; nối sự thật mới vào `KIEN_THUC.md` | Neon Med · `scripts/research.py` | Neon lỗi (4 = đăng nhập/hạn mức → báo Sếp) |
| 2 | Kịch bản + file cảnh `episode.json` — Opus chỉ được sửa `episodes/<id>/`, KHÔNG đọc code dựng cảnh (`remotion-app/src`, `compose_scene.py`); lời dặn tĩnh + **bảng thẻ cảnh `docs/BANG_THE_CANH.md`** + **từ điển phát âm** nằm trong system prompt (cùng nội dung mỗi lượt → cache). Tự kiểm bằng `--validate` = **lint máy trước C0**: 7–12 từ/câu (câu CTA ≤ 14), từ giọng không đọc được (`config/tts_lexicon.json` "avoid", `config/vieneu_hard_words.json`), thẻ cấm (`kinetic`, `question`), mọi số trên thẻ phải có trong `research.json` (trừ thẻ ghi "VÍ DỤ") | Opus (`claude -p --model opus --effort medium`) | Opus không chạy được → in `outputs/<id>/_make/VIEC_CAN_VIET_*.md`, agent tự sửa rồi `--resume` |
| 2b | **Lọc văn phong AI** (Sếp chốt 20/12/2026) — chạy sau MỖI lần Opus viết/sửa lời, trước C0 và trước khi trình Sếp; lời chỉ khoá sau bước này. Lớp máy: mẫu cấm `config/ai_style_patterns.json` (thêm mẫu = thêm 1 dòng). Lớp model: Opus 5.5 Med đọc cả bài như người Việt nói chuyện, viết lại câu văn AI (khẩu ngữ, xưng "bạn"), giữ ý + số + 7–12 từ/câu; máy từ chối câu sửa làm đổi số / sai độ dài / thiếu `ttsText` / gây lỗi `--validate`. Báo cáo trước/sau: `outputs/<id>/_make/LOC_VAN_PHONG.md` | `scripts/ai_style.py` · Opus | Opus lỗi → chỉ báo, đi tiếp |
| 3 | Soát C0 (số liệu, logic, CTA, lặp ý, từ VieNeu khó + 4 mục Đợt 3: hook, người mới hiểu, khán giả, CTA nhóm) → `script_review.json` (`writer` Opus, `reviewer` Neon); trượt → Opus sửa → soát lại. **C0 QUA → KHOÁ LỜI** (`_make/episode.locked.json`): mọi lần sửa sau (kiểm trước render, cổng máy, QC) không được đổi chữ trong `text`; đổi → tự trả về lời khoá (giữ phần sửa bố cục nếu còn hợp lệ). Giọng đọc sai 1 từ → `ttsText` (chỉ chữ đưa vào giọng). Lỗi chỉ sửa được bằng đổi lời → người sửa ghi `episodes/<id>/CAN_DOI_LOI.md`, luồng DỪNG (mã 8), lý do vào BAO_CAO; Sếp duyệt → `--unlock --resume` | Neon Med + Opus | trượt 3 vòng → báo Sếp |
| 4 | Song song: giọng **1 bản/câu** (`voiceTakes: 1`; câu k+1 đọc trong lúc chép lời câu k; mô hình Whisper 2 chỉ chạy khi mô hình 1 nghe lệch; đọc lại khi CẢ HAI mô hình nghe sai — kể cả dưới nhạc −12 dB ở 1 vị trí — hoặc lặng giữa câu > 0,55 s / tốc độ lệch > 25 %; cùng 1 từ sai 2 lần đọc → thử cách viết trong từ điển, không có thì ghi "CẦN ĐỔI LỜI" vào `voice_report.json`, không đọc lần 3 vô ích) ‖ ảnh (kho → Pixabay/Pexels → `webSrc`/Wikimedia → ảnh AI; song song, có bộ đệm, trần `VH_IMG_BUDGET_SEC` 300 s) → ghép cảnh theo giọng → ảnh tĩnh giữa mỗi câu | `build_episode.py --stills` | > 10 ảnh AI |
| 5 | **Kiểm trước render** — `scripts/dry_check.py` (D1–D8, Worker B). Trượt → **không render**, **Opus** sửa file cảnh (lời khoá) | script + Opus | trượt sau 2 lượt sửa |
| 6 | Render Full HD + nhạc + cổng máy (`run_qa`). **Cổng máy trượt → KHÔNG gọi Neon**: Opus sửa theo cổng (lời khoá) → dựng lại, tối đa 2 lượt | `build_episode.py --skip-tts` + Opus | cổng vẫn trượt sau 2 lượt → báo, bản ứng viên trong BAO_CAO |
| 7 | QC Neon K5 (chỉ khi cổng máy qua) theo `docs/RUBRIC_CHECKER.md`, tối đa 3 lần; lần 2–3 Opus sửa đúng chỗ bị nêu → dựng lại → Neon soi lại các giây đã sửa và chấm toàn video. **Đạt:** ≥ 85, không lỗi chặn, không lỗi số liệu/bản quyền, nhận ra kênh ≥ 8, không lặp ≥ 7, âm thanh & chuyển động ≥ 7, cổng máy qua | Neon + Opus | 3 lần |
| 8 | Bản điểm cao nhất → `<id>-FINAL.mp4`; báo cáo `outputs/<id>/_make/BAO_CAO.md` (link, điểm, bảng ảnh 1 khung/giây, điểm còn tồn đọng, **KHÔNG ĐĂNG** nếu còn lỗi số liệu/bản quyền) | script | — |

**Trần tạm (mục F + spec_A2):** > 90 phút luồng, > 3 lần QC, > 10 ảnh AI/tập, Claude > 7 USD/tập (`VH_CAP_USD`) → dừng, báo. Neon tối đa 2 lượt `agy` cùng lúc trên máy (`VH_NEON_MAX`, `scripts/proc_slot.py`; thử 19/12/2026: 3 lượt nhỏ cùng lúc vẫn chạy bình thường). Mỗi bước ghi số giây + số lượt gọi AI vào
`outputs/<id>/_make/make_log.json` (và `state.json` để `--resume`).

**Cờ khác**
- `--resume` — chạy tiếp từ bước dở (giữ thời gian đã dùng). Câu không đổi thì giữ giọng, kết quả kiểm ảnh, ảnh tĩnh (cache).
- `--writer manual` — không gọi Opus: dừng ở bước cần viết, in việc cần làm.
- `--no-fix --dry-warn --max-qc 1` — chạy lại một tập cũ bằng cache, không sửa nội dung (kiểm trước render chỉ cảnh báo).
- `--validate episodes/<id>/episode.json` — lint máy (bước 2). Tập đã có `fingerprint.json` hoặc lời đã qua C0: lỗi về lời / thẻ cấm chỉ cảnh báo (chạy lại bằng cache vẫn dựng).
- `--until c0` · `--plan '<json>'` — dùng bởi `make_batch.py` (dừng ở Cổng Boss 1; kế hoạch series hookType/nhạc/bộ thẻ).
- `--unlock` — bỏ khoá lời khi Sếp duyệt đổi lời. `--qc-on-gate-fail` — vẫn chấm Neon khi cổng trượt (không khuyên dùng).

**Mã thoát:** 0 QC đạt · 1 xong nhưng chưa đạt sau 3 lần · 2 cần người viết · 3 C0 trượt 3 vòng · 4 kiểm trước render trượt ·
5 vượt trần · 6 lỗi Neon · 7 lỗi dựng · 8 cần đổi lời đã khoá (chờ Sếp).

Chỉ chạy trong phiên Orca trên M4 (Neon qua `agy` cần Keychain). Opus không sửa code trong luồng: lỗi nằm trong code cảnh mẫu
→ ghi `episodes/<id>/LOI_KY_THUAT.md`, báo kỹ thuật.

## Bài học tập chuẩn "Bán Etsy từ Việt Nam" (Sếp chấm 9/10, 20/12/2026) — luật cho các tập sau

Tập này (dựng bằng luồng Opus mọi khâu + ảnh nhiều nguồn + lọc văn phong) là **mốc chất lượng**: Neon 96/100, 48 s, 17 câu,
34 phút luồng, Claude ~2,4 USD. Video và file tập KHÔNG nằm trong repo; các luật rút ra:

1. **Giọng lời:** 17 câu khẩu ngữ, xưng "bạn", câu 7–12 từ, số tròn ("cỡ 15%", "tầm 21 đô"), mở bằng câu hỏi nỗi đau
   ("Ở Việt Nam mà bán hàng cho khách Mỹ được không?"), CTA mời vào nhóm ở bình luận. Đây là ví dụ giọng chuẩn trong
   `config/ai_style_patterns.json` → `good_example` (bước 2b dùng làm mẫu).
2. **Ảnh thật:** `subject` chỉ 1 vật chính, không bối cảnh/chất liệu/đạo cụ — người chấm ảnh đòi đủ từng chi tiết
   (subject chi tiết: 0/8 ô có ảnh thật; nới subject: 3/8 qua). Điều cấm để ở `forbid`. `--validate` **cảnh báo** subject
   nhiều hơn 1 vật / có bối cảnh / > 5 từ, và máy tự cắt phần sau «,» «+» «trên» «với» «đặt» «buộc»… khi tìm + chấm ảnh
   (`scripts/subject_rule.py`). Bộ đệm "nhóm từ khoá đã trượt" khoá theo subject (cả bản đã cắt) + từ khoá chính + từ
   khoá phụ, và chỉ nhớ `VH_IMG_NOHIT_TTL_H` giờ (mặc định 24; 0 = không nhớ); thử lại ngay: `VH_IMG_RETRY=1`.
3. **Logo thật** (`scripts/fetch_logo.py`) phải **commit** vào `remotion-app/public/logos/` + `credits.json`; chỉ để trên
   1 worktree thì máy/worktree khác dựng sẽ 404.
4. **Từ C0 nghi giọng đọc sai** (vd «đều»): không đổi lời đã duyệt — thử bằng `scripts/pron_test.py`, ghi kết quả vào
   `episodes/<id>/NGUON_GOC_THU_GIONG.md` (C0 đọc mọi `NGUON_GOC*.md`); đọc đúng ≥ 8/9 bản thì giữ lời.
5. **Cổng G4 trượt ngẫu nhiên theo lượt đọc:** dùng lại `ttsText` đã qua G4 ở lần dựng trước; tên riêng bị chép sai
   (vd "Etsy bền" → "SCBN") thì thêm `asr_alias` trong `config/pronunciation_vi.json`, không đổi lời.
6. **Lời đã khoá** (có `script_sha` đã duyệt): lỗi chỉ sửa được bằng đổi lời **không chặn** các lượt sửa `dry_fix`,
   `gate_fix`, `qc_fix` (và lượt `_fix` của người viết): máy lọc ra, ghi vào `BAO_CAO.md` mục "lời đã khoá, chỉ báo cho
   Sếp", không tốn lượt Opus. Gồm: `--validate` độ dài câu / từ VieNeu khó / độ dài ước lượng / từ giọng không đọc được;
   kiểm trước render D1 (thời lượng); cổng G3 khi thời lượng ngoài 45–60 s; lỗi Neon K5 gắn `"phan": "loi"`. Phát âm
   (G4, ngữ điệu) **vẫn sửa** bằng `ttsText` (không nằm trong `script_sha`). Còn toàn lỗi thuộc lời thì luồng không dựng
   lại vô ích: kiểm trước render vẫn render; cổng máy dừng báo Sếp; sau QC giữ bản tốt nhất. Trước đây tốn ~0,5 USD/tập.
   Test: `.venv/bin/python -m unittest discover -s tests -v`.
7. **CTA:** không hiện số tim mặc định (số bịa); chỉ hiện khi file cảnh khai `heartTarget` thật.
8. **Điểm Neon còn trừ (làm tốt hơn ở tập sau):** câu cuối cần 1 điểm nhấn hình riêng; vùng thẻ không đứng yên > 1,5 s
   (thêm mục bật giữa đoạn); `TODO(Sếp)`: renderer còn `fontSize: 38` viết cứng (cảnh báo G2_fonts) — sửa qua PR code cảnh.

## Cả lô — `scripts/make_batch.py` (spec_A2 việc 7)

```bash
VH_MODE=run .venv/bin/python scripts/make_batch.py --batch lo01 --series tnt --topics topics.txt   # pha A/B -> Cổng Boss 1
VH_MODE=run .venv/bin/python scripts/make_batch.py --batch lo01 --approved                         # pha C + D
```

- **Pha A/B** (song song `--par 3` tập, Neon ≤ 2 cùng lúc): kế hoạch series (hookType, nhạc, bộ thẻ thân bài — xoay vòng theo
  `anti_repeat`) → `make_episode.py --until c0 --plan …` → tải trước ảnh (Pixabay + ảnh AI thiếu) → `outputs/_batch/<lô>/CONG_BOSS_1.html`
  (kịch bản cả lô 1 trang). Thoát 10, chờ Sếp.
- **Pha C** (dây chuyền): làn dựng chạy `make_episode.py --id <k> --resume` lần lượt; làn giọng thu trước tập k+1 cùng lúc
  (`build_audio.py --flow`, cùng cache bản đọc `outputs/<k+1>/_work`). VieNeu chỉ 1 tiến trình một lúc (`proc_slot` "tts").
- **Pha D**: `outputs/_batch/<lô>/TONG_KET.html` — video, bảng ảnh 1 khung/giây, điểm Neon, lỗi còn lại, chi phí, thời gian từng tập.
- Mỗi tập chạy tiếp riêng được bằng `make_episode.py --id <id> --resume`; chạy lại `make_batch` bỏ qua tập đã xong pha.

## Chạy 2–3 tập cùng lúc (PR #3, 20/12/2026)

- **Thư mục làm việc riêng mỗi tập:** cảnh/giọng/nhép mỏ của tập `<id>` nằm ở `outputs/<id>/_active/`
  (`scene.json`, `timings.json`, `lipsync.json`, `beats.json`, `remotion_props.json`) và `remotion-app/public/active/<id>/voice.mp3`.
  Remotion đọc qua `--props=outputs/<id>/_active/remotion_props.json` — **không còn ghi vào `src/active_episode/` chung**
  (thư mục cũ chỉ còn cho Remotion Studio xem tay; tập cũ được chép sang thư mục mới khi dựng lại, không xoá gì).
  Mã: `scripts/active.py`. Biến `VH_ACTIVE_EP` do script tự đặt.
- **Khoá render:** `proc_slot "render"` — tối đa `VH_RENDER_SLOTS` (mặc định **1**) tập render + trộn nhạc + cổng QA cùng lúc;
  tập khác chờ, log ghi "chờ khoá render". Ảnh tĩnh `--stills`, ảnh, nghiên cứu, viết vẫn chạy song song.
- **Giọng:** cả khâu giọng 1 tập nằm trong `proc_slot "voice"` (1 tập/lúc) → giọng mỗi tập đọc liền 1 phiên, không xen tập khác.
- **Lô:** `make_batch.py --approved --build-par 2` (hoặc `VH_BUILD_PAR`, trần = `VH_SLOTS`, mặc định 3) chạy pha C 2 tập
  song song; `--build-par 1` = dây chuyền cũ (làn giọng thu trước tập k+1). Khi song song, `VH_VISION_PAR` chia đều cho các tập.
- **Cổng QA song song:** `run_qa.py` chạy G4 (chép lời), G10 (AI nhìn) và tờ soát ở luồng phụ; `VH_QA_PAR=0` = nối tiếp như cũ.
- **Nhìn ảnh lỗi = không nhận ảnh:** khi 9router nhìn ảnh lỗi (429/503), ảnh **bị loại** thay vì nhận "chưa chấm",
  và nhóm từ khoá không bị ghi "đã trượt" (lần sau tìm lại).
