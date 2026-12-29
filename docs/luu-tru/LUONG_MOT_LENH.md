> **Lưu trữ 27/12/2026: trang này không còn hiệu lực**, chỉ để tra lịch sử. Quy trình đang dùng: [`docs/QUY_TRINH_CHUAN.md`](../QUY_TRINH_CHUAN.md).

# LUỒNG MỘT LỆNH — `scripts/make_episode.py` (đề xuất tối ưu luồng "Kiến thức Ecom", mục E–F, Sếp duyệt 18/12/2026)

## Khuôn v6 (Sếp duyệt 22/12/2026, sửa 23/12/2026) — thêm bước tạo asset, chỉ dừng chờ Sếp duyệt lời

```bash
make_episode.py --topic '…' --series bh --id <id> --khuon v6     # nghiên cứu + lời -> DỪNG 9: Sếp duyệt lời
make_episode.py --id <id> --approve-narration --by '<tên>'         # khoá lời
make_episode.py --id <id> --resume                                # kịch bản cảnh -> TẠO ASSET (máy tự kiểm, tự khoá) -> giọng -> dựng -> cổng máy -> chấm -> FINAL
```

Sếp duyệt đúng 2 lần: **duyệt lời** (khoá lời) và **duyệt trước khi đăng** (chốt 23/12/2026). Lần 2 nằm ngoài lệnh: Sếp xem FINAL rồi mới đăng; ngay trước khi đăng chạy `--kiem-truoc-dang`. Áp cho mọi tập, kể cả tập Đỏ.

Khác bảng bên dưới ở 3 chỗ: bước 2 viết thêm `canh.json`; bước **3c** `scripts/asset_tap.py` (tờ asset ở `outputs/<id>/asset/to-asset.jpg`) chen trước
bước 4; bước 5 thay bằng luật khuôn v6 soát ngay lúc dựng. Đổi ảnh, trò, dáng hay nhạc sau khi khoá thì máy kiểm và khoá lại. Chi tiết: `docs/KHUON_V6.md`.
**Soát khung tĩnh trước khi dựng** (27/12/2026, `scripts/soat_khung.py`, khoảng 10–20 giây): máy dựng thưa 6 khung mỗi giây rồi đo bằng đúng thước của cổng máy. Thẻ trống, hình đổi dồn, ảnh hiện quá ngắn,
đáy bẩn, chữ dưới 10 px: báo lỗi và đưa đi sửa ngay, chưa dựng cả bài. Chữ từ 10 tới dưới 12 px (quy về điện thoại rộng 390 px): chỉ nhắc. Hết lượt sửa thì máy vẫn dựng và cổng máy sau khi dựng quyết định.
Kết quả: `outputs/<id>/qc/soat_khung/`. Chạy tay: `python scripts/soat_khung.py episodes/<id>/episode.json`.

Lô nhiều tập (`make_batch.py --khuon v6`): sau khi duyệt lời, cả lô chạy thẳng tới FINAL; tập nào trượt cổng máy thì tập đó dừng.

Khuôn Cú Soi Ảnh `--khuon v5` (mở cho tập mới 27/12/2026) đi đúng luồng này, kể bằng ảnh lớn, có búa mở màn: `docs/KHUON_V5.md` mục 0.
Khuôn kể chuyện `--khuon cu_ga` (Sếp duyệt 25/12/2026) đi đúng luồng này, thêm `--chu-ky` cho câu chữ ký: `docs/KHUON_CU_GA.md`.
Khuôn một mình cú luật sư kể chuyện `--khuon cu_ke` (Sếp chốt 25/12/2026) cũng đi luồng này, không có câu chữ ký: `docs/KHUON_CU_KE.md`.

## Đợt 3 (Sếp duyệt 20/12/2026) — chủ đề → duyệt → kịch bản → duyệt → dựng

```bash
VH_MODE=run .venv/bin/python scripts/topics.py [--series bh]                        # 0 chủ đề -> dừng chờ Sếp duyệt
VH_MODE=run .venv/bin/python scripts/make_batch.py --batch <lô> --series bh --khuon v6 \
      --topics outputs/_topics/<ts>/topics.txt                                       # tối đa 5 tập: nghiên cứu + LỜI + C0 lời -> dừng chờ Sếp duyệt lời
VH_MODE=run .venv/bin/python scripts/make_batch.py --batch <lô> --approve-narration --by '<tên>' --approved
                                                                                     # khoá lời -> kịch bản tự động + dựng + cổng máy + QC Neon
```

**Bước 0 — chủ đề (`scripts/topics.py`, lệnh riêng; luật Sếp chốt 23/12/2026):**

1. **Gom khoảng 30 chuyện:** Neon Med tìm web 3 nhóm song song (sàn quốc tế · thuế, luật · chuyện trong nước), tin 30 ngày, ưu tiên
   7 ngày. Gợi ý thêm từ YouTube trong tháng (`yt-dlp`, kèm lượt xem) và file ghi chú bài Facebook, X do Sếp đưa
   (`--ghi-chu <file>`, mỗi dòng 1 bài, bỏ tên người trước khi đưa). Không dùng vidIQ, không đăng nhập hay đọc Facebook.
2. **Máy kiểm và đo** (`scripts/topic_sources.py`): mở từng link, đọc ngày ngay trên trang; Google Trends Việt Nam 90 ngày bằng trình
   duyệt Orca; YouTube theo từ khoá. Video, từ khoá chỉ trùng chữ thì Opus chỉ ra, máy bỏ khỏi điểm. Nguồn lỗi hoặc số quá thưa thì ghi "chưa có số", điểm phần đó bằng 0, không ước.
3. **7 cửa, trượt một là loại**, cửa nào cũng có lý do: muốn hỏi tiếp · đúng khán giả · phổ thông · độc lập · có ảnh, logo thật (phải nêu
   tên và nơi lấy) · ít nhất 2 link khác nhau máy mở được và có ngày · không lặp (danh sách ngoài git, xem dưới). Opus xét, máy quyết cửa 6 và ghép.
4. **Chấm tối đa 10 chủ đề** = group 35 + độ nóng 30 (mới 10, tương tác hoặc từ khoá tăng 10, số nơi độc lập 10) + nhiều người 25 +
   hình 10. Độ nóng do máy tính từ số đo; Opus cho 3 mục còn lại; máy cộng.
5. **Trình tối đa 5**, ít hơn thì trình ít hơn → `outputs/_topics/<ts>/CHU_DE.md` + `topics.txt` (dòng `<id> | <chủ đề>` cho make_batch) +
   `topics.json`. Caption có máy kiểm theo Luật Caption (`docs/DNA.md` mục 2, luật 4). **Dừng chờ Sếp chọn.**

Không có trần tiền (Sếp bỏ 24/12/2026); đặt `--max-usd` hoặc `VH_CAP_USD` thì có hiệu lực. Đã có số sau đăng của tập trước (`scripts/so_lieu.py`) thì máy đưa bản tóm tắt vào lời dặn xét cửa và chấm. Mã thoát: 4 = hết model gom chủ đề hoặc chưa đăng nhập (báo Sếp) · 7 = hết model chọn chủ đề hoặc lỗi · 8 = sắp vượt trần.
Khán giả và từ khoá gom nằm ở `config/chu_de.json`. Chủ đề đã làm và đã bỏ **không vào git**: máy đọc dấu vân tay chung, thư mục tập trên máy, và
`$VH_HOME/data/kien-thuc-ecom/_chu-de.json` (bản thử: `data/_sandbox/kien-thuc-ecom/`), dạng `{"da_lam": [{"id": "…", "chu_de": "…"}], "da_bo": ["…"]}`.
**Làm xong hoặc Sếp bỏ một chủ đề thì thêm 1 dòng vào file đó.**

**Model chính từng bước** (lấy từ `config/model_buoc.json`; dự phòng và luật chuyển: `docs/MODEL_DU_PHONG.md`; biến chỉ để thử, tên model kiểm bằng `agy models`):

| Bước | Model | Biến |
|---|---|---|
| Tìm chủ đề | Neon `gemini-4-neon-medium` | `VH_NEON_MODEL_TOPICS` |
| Nghiên cứu chủ đề | Neon `gemini-4-neon-medium` | `VH_NEON_MODEL_RESEARCH` |
| Soát C0 (tối đa 3 vòng) | Neon `gemini-4-neon-medium` | `VH_NEON_MODEL_C0` |
| Đối chiếu độc lập số liệu trong lời (có web, không xem kết luận Neon) | Opus `--effort medium` | `VH_CLAUDE_EFFORT` |
| Chấm video K5 (ngưỡng 85, mở đầu ≥ 7/10, tối đa 3 lần) | Neon `gemini-4-neon-medium` | `VH_NEON_MODEL_QC` |
| Kiểm ảnh (quá 85 % hạn mức Gemini thì Opus) | Neon `gemini-4-neon-medium` | không có |
| Chọn chủ đề, viết + sửa kịch bản (cả sửa sau C0) | Opus `--effort medium` | `VH_CLAUDE_EFFORT` |
| Sửa sau kiểm trước render / cổng máy / QC | **Opus 5.6** `--effort medium` (Sếp chốt 20/12/2026: KHÔNG Sonnet ở bất kỳ khâu nào) | `VH_CLAUDE_EFFORT` |

**Cách viết lời: chỉ một trang, [`docs/VIET_LOI.md`](../VIET_LOI.md)** (Sếp chốt 26/12/2026). Số độ dài ở `config/bang_so.json`; người nghe và nội dung nhóm ở `config/chu_de.json`.

## Một tập — `scripts/make_episode.py`

Sau khi Sếp duyệt chủ đề, **một lệnh** chạy từ nghiên cứu tới video đã chấm:

```bash
VH_MODE=run .venv/bin/python scripts/make_episode.py --topic '<chủ đề>' --series bh --id bh01_<ten> --khuon v6 [--resume]
```

| # | Bước | Ai / script | Dừng khi |
|---|---|---|---|
| 1 | Nghiên cứu: đọc `episodes/_series/<series>/KIEN_THUC.md` + BRIEF/NGUON_GOC các tập trước của series, chỉ tra phần thiếu → máy mở từng link tìm đoạn trích (`scripts/kiem_nguon.py`: khớp / không khớp / chỉ trỏ trang chủ / không mở được; hỏng → Neon tra lại 1 lượt, vẫn hỏng → `research_loai.json`, không được nói) → `research.json` (sự thật + trích nguyên văn + điều khoản + link, hiểu lầm, góc mở đầu, ví dụ số) + `BRIEF.md`; nối sự thật mới vào `KIEN_THUC.md` | Neon Med · `scripts/research.py` | Neon lỗi (4 = đăng nhập/hạn mức → báo Sếp) · không còn sự thật nào có nguồn thật → 6 |
| 1b | **Lời thuyết minh** (cách viết và các bước soát: [`docs/VIET_LOI.md`](../VIET_LOI.md)): Opus 5.6 Med viết một mạch, phiên mới, chưa chia cảnh / thẻ / ảnh → đọc lại cả bài đúng một lượt → máy đo độ dài, tìm từ giọng không đọc được → máy tách riêng bảng nguồn từng số liệu → Neon Med C0 **cùng lúc** Opus Med tự tra số liệu ở nguồn gốc (`scripts/doi_chieu.py`), chung ≤ 3 vòng: hỏng cách viết thì viết lại cả bài, sai dữ kiện thì chỉ sửa câu đó → một lượt nghe thử như người xem, chỉ ghi vào bảng → `episodes/<id>/narration.md` → **DỪNG mã 9 chờ Sếp duyệt lời (lần duyệt 1/2; lần 2 là trước khi đăng)**. Duyệt: `--approve-narration --by '<tên>'` khoá sha vào `narration.lock.json`. Lời viết sẵn: `--loi <file.txt>`, nạp nguyên văn | Opus + máy + Neon | 3 vòng vẫn trượt, hoặc lời Sếp duyệt / nạp sẵn bị chặn → 3 · Opus đối chiếu lỗi → 6 |
| 2 | **Kịch bản từ lời đã khoá** (luồng lời): Opus Med chia câu/cảnh, gắn thẻ, ảnh, hiệu ứng; `phrases[].text` phải là lời khoá đúng từng chữ (máy so khớp, chỉ bỏ qua khoảng trắng / xuống dòng; `--validate` báo «lời lệch bản khoá»). C0 nhẹ bằng máy (chữ khớp + số trên thẻ có nguồn) thay Neon C0 → `script_review.json` kế thừa phiếu C0 của lời → khoá lời → đi thẳng sang bước 4, **không có cổng duyệt kịch bản** | Opus + máy | lệch lời khoá / C0 nhẹ trượt → 11 (không tự sửa lời) |
| 2 (cũ) | Tập cũ đã có `episode.json` mà không có `narration.json`: Kịch bản + file cảnh `episode.json` — Opus chỉ được sửa `episodes/<id>/`, KHÔNG đọc code dựng cảnh (`remotion-app/src`, `compose_scene.py`); lời dặn tĩnh + **bảng thẻ cảnh `docs/BANG_THE_CANH.md`** + **từ điển phát âm** nằm trong system prompt (cùng nội dung mỗi lượt → cache). Tự kiểm bằng `--validate` = **lint máy trước C0**: từ giọng không đọc được (`config/tts_lexicon.json` "avoid", `config/vieneu_hard_words.json`), thẻ cấm (`kinetic`, `question`), mọi số trên thẻ phải có trong `research.json` (trừ thẻ ghi "VÍ DỤ") | Opus (`claude -p --model opus --effort medium`) | Opus không chạy được → in `outputs/<id>/_make/VIEC_CAN_VIET_*.md`, agent tự sửa rồi `--resume` |
| 3 | Soát C0 (số liệu, logic, CTA, lặp ý, người mới hiểu, lời mời) → `script_review.json` (`writer` Opus, `reviewer` Neon); trượt → Opus sửa → soát lại. **C0 QUA → KHOÁ LỜI** (`_make/episode.locked.json`): mọi lần sửa sau (kiểm trước render, cổng máy, QC) không được đổi chữ trong `text`; đổi → tự trả về lời khoá (giữ phần sửa bố cục nếu còn hợp lệ). Giọng đọc sai 1 từ → `ttsEleven` cho Quoc Thinh, `ttsText` cho Hải Đăng (chỉ chữ đưa vào giọng). Lỗi chỉ sửa được bằng đổi lời → người sửa ghi `episodes/<id>/CAN_DOI_LOI.md`, luồng DỪNG (mã 8), lý do vào BAO_CAO; Sếp duyệt → `--unlock --resume` | Neon Med + Opus | trượt 3 vòng → báo Sếp |
| 4 | Song song: giọng Quoc Thinh đọc cả bài một lượt là dùng, không chấm chữ ([`GIONG_DOC.md`](../GIONG_DOC.md) mục 3); dự phòng Hải Đăng **1 bản/câu** (`voiceTakes: 1`; câu k+1 đọc trong lúc chép lời câu k; mô hình Whisper 2 chỉ chạy khi mô hình 1 nghe lệch; đọc lại khi CẢ HAI mô hình nghe sai — kể cả dưới nhạc −12 dB ở 1 vị trí — hoặc lặng giữa câu > 0,55 s / tốc độ lệch > 25 %; cùng 1 từ sai 2 lần đọc → thử cách viết trong từ điển, không có thì ghi "CẦN ĐỔI LỜI" vào `voice_report.json`, không đọc lần 3 vô ích) ‖ ảnh (kho → Pixabay/Pexels → `webSrc`/Wikimedia → ảnh AI; song song, có bộ đệm, trần `VH_IMG_BUDGET_SEC` 300 s) → ghép cảnh theo giọng → ảnh tĩnh giữa mỗi câu | `build_episode.py --stills` | > 10 ảnh AI |
| 5 | **Kiểm trước render** — `scripts/dry_check.py` (D1–D8, Worker B). Trượt → **không render**, **Opus** sửa file cảnh (lời khoá) | script + Opus | trượt sau 2 lượt sửa |
| 6 | Render Full HD + nhạc + cổng máy (`run_qa`). Khuôn v6, giọng Hải Đăng: giọng khô đúng mà trộn nhạc xong nghe sai thì máy tự thử vài lúc nhạc vào trước, chưa tính lượt sửa. **Cổng máy trượt → KHÔNG gọi Neon**: Opus sửa theo cổng (lời khoá) → dựng lại, tối đa 2 lượt | `build_episode.py --skip-tts` + Opus | cổng vẫn trượt sau 2 lượt → báo, bản ứng viên trong BAO_CAO |
| 7 | QC Neon K5 (chỉ khi cổng máy qua) theo `docs/RUBRIC_CHECKER.md`, tối đa 3 lần; lần 2–3 Opus sửa đúng chỗ bị nêu → dựng lại → Neon soi lại các giây đã sửa và chấm toàn video. **Đạt:** ≥ 85 (máy cộng từ 11 phần), mở đầu ≥ 7/10, không lỗi chặn, không lỗi số liệu/bản quyền, nhận ra kênh ≥ 8, không lặp ≥ 7, âm thanh & chuyển động ≥ 7, cổng máy qua. Phiếu thiếu bằng chứng kèm giây → hỏi lại 1 lần. Nhận xét về hình được đối chiếu với khung thật (`scripts/doi_chieu_hinh.py`); tả sai thì bỏ, tả sai quá ngưỡng thì chấm lại, **vẫn tính trong 3 lần**. Mở đầu trượt → sửa hình; sửa rồi vẫn trượt mà chỉ lời mới cứu được → mã 8, báo Sếp | Neon + Opus | 3 lần |
| 8 | Bản điểm cao nhất → `<id>-FINAL.mp4`; báo cáo `outputs/<id>/_make/BAO_CAO.md` (link, điểm, bảng ảnh 1 khung/giây, điểm còn tồn đọng, **KHÔNG ĐĂNG** nếu còn lỗi số liệu/bản quyền) | script | — |

**Giới hạn (`config/bang_so.json` mục `gioi_han`):** > 90 phút luồng, > 3 lần QC, > 10 ảnh AI/tập → dừng, báo. **Không có trần tiền** (Sếp bỏ 24/12/2026): chi phí từng bước vẫn ghi đủ trong `BAO_CAO.md`; đặt `VH_CAP_USD` thì mới dừng vì tiền. Neon tối đa 2 lượt `agy` cùng lúc trên máy (`VH_NEON_MAX`, `scripts/proc_slot.py`; thử 19/12/2026: 3 lượt nhỏ cùng lúc vẫn chạy bình thường). Mỗi bước ghi số giây + số lượt gọi AI vào
`outputs/<id>/_make/make_log.json` (và `state.json` để `--resume`).

**Cờ khác**
- `--resume` — chạy tiếp từ bước dở (giữ thời gian đã dùng). Câu không đổi thì giữ giọng, kết quả kiểm ảnh, ảnh tĩnh (cache).
- `--writer manual` — không gọi Opus: dừng ở bước cần viết, in việc cần làm.
- `--no-fix --dry-warn --max-qc 1` — chạy lại một tập cũ bằng cache, không sửa nội dung (kiểm trước render chỉ cảnh báo).
- `--validate episodes/<id>/episode.json` — lint máy (bước 2). Tập đã có `fingerprint.json` hoặc lời đã qua C0: lỗi về lời / thẻ cấm chỉ cảnh báo (chạy lại bằng cache vẫn dựng).
- `--approve-narration --by '<tên>'` — Sếp duyệt lời: khoá sha (từ chối khi lời chưa có C0 QUA, còn câu chưa đối chiếu được, hay `narration.md` vừa sửa tay chưa soát lại).
- `--loi <file.txt>` — nạp lời đã viết sẵn, không đổi chữ nào (`docs/VIET_LOI.md`).
- `--kiem-truoc-dang` — ngay trước khi đăng: mở lại nguồn và cho Opus tra lại lời đã khoá. Thoát 0 ĐẠT, 13 CÓ THAY ĐỔI, 6 chưa kiểm được. Không sửa file nào của tập; kết quả ở `outputs/<id>/_make/KIEM_TRUOC_DANG.md`.
- `--until narration` · `--plan '<json>'` — dùng bởi `make_batch.py` pha A (dừng ở cổng duyệt lời; kế hoạch series nhạc/bộ thẻ).
- `--until c0` — dừng sau kịch bản + C0 nhẹ (không còn là cổng Sếp).
- `--unlock` — bỏ khoá lời khi Sếp duyệt đổi lời. `--qc-on-gate-fail` — vẫn chấm Neon khi cổng trượt (không khuyên dùng).

**Mã thoát:** 0 QC đạt · 1 xong nhưng chưa đạt sau 3 lần · 2 cần người viết · 3 C0 trượt 3 vòng · 4 kiểm trước render trượt ·
5 vượt giới hạn · 6 hết model nghiên cứu, người soát, người chấm hoặc Opus đối chiếu · 7 lỗi dựng (cả khi hết máy nhìn ảnh, giọng hay Whisper lỗi 2 lần) · 8 cần đổi lời đã khoá (chờ Sếp) · 9 chờ Sếp duyệt lời thuyết minh · 11 kịch bản lệch lời
đã khoá / C0 nhẹ trượt. 13 kiểm trước khi đăng thấy có thay đổi. Mã 12 (chờ duyệt tờ asset) đã bỏ 23/12/2026; asset trượt máy tự kiểm là mã 7.

Chỉ chạy trong phiên Orca trên M4 (Neon qua `agy` cần Keychain). Opus không sửa code trong luồng: lỗi nằm trong code cảnh mẫu
→ ghi `episodes/<id>/LOI_KY_THUAT.md`, báo kỹ thuật.

## Luật rút ra từ các vòng làm trước (Sếp duyệt 20/12/2026)

1. **Lời:** theo `docs/VIET_LOI.md`.
2. **Ảnh thật:** `subject` chỉ 1 vật chính, không bối cảnh/chất liệu/đạo cụ — người chấm ảnh đòi đủ từng chi tiết
   (subject chi tiết: 0/8 ô có ảnh thật; nới subject: 3/8 qua). Điều cấm để ở `forbid`. `--validate` **cảnh báo** subject
   nhiều hơn 1 vật / có bối cảnh / > 5 từ, và máy tự cắt phần sau «,» «+» «trên» «với» «đặt» «buộc»… khi tìm + chấm ảnh
   (`scripts/subject_rule.py`). Bộ đệm "nhóm từ khoá đã trượt" khoá theo subject (cả bản đã cắt) + từ khoá chính + từ
   khoá phụ, và chỉ nhớ `VH_IMG_NOHIT_TTL_H` giờ (mặc định 24; 0 = không nhớ); thử lại ngay: `VH_IMG_RETRY=1`.
3. **Logo thật** (`scripts/fetch_logo.py`) phải **commit** vào `remotion-app/public/logos/` + `credits.json`; chỉ để trên
   1 worktree thì máy/worktree khác dựng sẽ 404.
4. **Từ C0 nghi giọng đọc sai** (vd «đều»): không đổi lời đã duyệt — thử bằng `scripts/pron_test.py`, ghi kết quả vào
   `episodes/<id>/NGUON_GOC_THU_GIONG.md` (C0 đọc mọi `NGUON_GOC*.md`); đọc đúng ≥ 8/9 bản thì giữ lời.
5. **Cổng G4 trượt ngẫu nhiên theo lượt đọc** (chỉ Hải Đăng): dùng lại `ttsText` đã qua G4 ở lần dựng trước; tên riêng bị chép sai
   thì thêm `asr_alias` trong `episode.json` của tập (tên nhiều tập dùng: `asr_alias_theo_loi` trong `config/pronunciation_vi.json`), không đổi lời.
6. **Lời đã khoá** (có `script_sha` đã duyệt): lỗi chỉ sửa được bằng đổi lời **không chặn** các lượt sửa `dry_fix`,
   `gate_fix`, `qc_fix` (và lượt `_fix` của người viết): máy lọc ra, ghi vào `BAO_CAO.md` mục "lời đã khoá, chỉ báo cho
   Sếp", không tốn lượt Opus. Gồm: `--validate` từ VieNeu khó / độ dài ước lượng / từ giọng không đọc được;
   kiểm trước render D1 (thời lượng); cổng G3 khi thời lượng ngoài khung (45 tới dưới 120 s); lỗi Neon K5 gắn `"phan": "loi"`. Phát âm
   (G4, ngữ điệu) **vẫn sửa** bằng `ttsText` (không nằm trong `script_sha`). Còn toàn lỗi thuộc lời thì luồng không dựng
   lại vô ích: kiểm trước render vẫn render; cổng máy dừng báo Sếp; sau QC giữ bản tốt nhất. Trước đây tốn ~0,5 USD/tập.
   Test: `.venv/bin/python -m unittest discover -s tests -v`.
7. **CTA:** không hiện số tim mặc định (số bịa); chỉ hiện khi file cảnh khai `heartTarget` thật.
8. **Điểm hay bị trừ:** câu cuối cần 1 điểm nhấn hình riêng; vùng thẻ không đứng yên > 1,5 s
   (thêm mục bật giữa đoạn); `TODO(Sếp)`: renderer còn `fontSize: 38` viết cứng (cảnh báo G2_fonts) — sửa qua PR code cảnh.

## Số liệu sau đăng (Sếp duyệt 24/12/2026)

```bash
VH_MODE=run .venv/bin/python scripts/so_lieu.py ghi <id> --xem-qua-3s 41.5 --xem-trung-binh 19 --luot-xem 5200 --binh-luan 14 --chia-se 6 --luu 30 --vao-nhom 9
VH_MODE=run .venv/bin/python scripts/so_lieu.py xem
```

Người đăng gõ số sau 48 giờ; số nào không có thì bỏ cờ đó, máy ghi trống, không ước. Máy **không** vào Facebook. Lưu ngoài git ở `_so-lieu/`, cạnh `_dau-van-tay/`.
Có số rồi thì bản tóm tắt tự vào lời dặn người viết lời và `topics.py`; chưa có thì bỏ qua.

## Cả lô — `scripts/make_batch.py` (spec_A2 việc 7)

```bash
VH_MODE=run .venv/bin/python scripts/make_batch.py --batch lo01 --series bh --khuon v6 --topics topics.txt   # pha A -> cổng duyệt lời
VH_MODE=run .venv/bin/python scripts/make_batch.py --batch lo01 --approve-narration --by '<tên>' --approved   # khoá lời + pha C + D
```

- **Pha A** (song song `--par 3` tập, Neon ≤ 2 cùng lúc): kế hoạch series (nhạc, bộ thẻ thân bài — xoay vòng theo
  `anti_repeat`) → `make_episode.py --until narration --plan …` (nghiên cứu + lời thuyết minh + C0 trên lời) →
  `outputs/_batch/<lô>/CONG_BOSS_LOI.html` (lời cả lô 1 trang: đọc liền, từng câu, nguồn, ước tính, C0, chi phí). Thoát 10, chờ
  Sếp duyệt lời. Sếp sửa lời → sửa khối lời trong `episodes/<id>/narration.md` rồi chạy lại lệnh pha A.
- **Duyệt lời:** `--approve-narration --by '<tên>'` (kèm `--only id1,id2` nếu chỉ duyệt một số tập) khoá lời từng tập; thêm
  `--approved` để dựng luôn. Tập chưa khoá lời bị bỏ qua ở pha C (ghi log). Không còn trang duyệt kịch bản / tải trước ảnh ở pha A
  (kịch bản viết trong pha C, ảnh tải trong `--stills`).
- **Pha C** (dây chuyền): làn dựng chạy `make_episode.py --id <k> --resume` lần lượt; làn giọng thu trước tập k+1 cùng lúc
  (`build_audio.py --flow`, cùng cache bản đọc `outputs/<k+1>/_work`). Cả máy chỉ 1 tiến trình nạp VieNeu (giọng dự phòng) một lúc (mục "Giọng" bên dưới).
- **Pha D**: `outputs/_batch/<lô>/TONG_KET.html` — video, bảng ảnh 1 khung/giây, điểm Neon, lỗi còn lại, chi phí, thời gian từng tập.
- Mỗi tập chạy tiếp riêng được bằng `make_episode.py --id <id> --resume`; chạy lại `make_batch` bỏ qua tập đã xong pha.

## Chạy 2–3 tập cùng lúc (20/12/2026)

- **Thư mục làm việc riêng mỗi tập:** cảnh/giọng/nhép mỏ của tập `<id>` nằm ở `outputs/<id>/_active/`
  (`scene.json`, `timings.json`, `lipsync.json`, `beats.json`, `remotion_props.json`) và `remotion-app/public/active/<id>/voice.mp3`.
  Remotion đọc qua `--props=outputs/<id>/_active/remotion_props.json` — **không còn ghi vào `src/active_episode/` chung**
  (thư mục cũ chỉ còn cho Remotion Studio xem tay; tập cũ được chép sang thư mục mới khi dựng lại, không xoá gì).
  Mã: `scripts/active.py`. Biến `VH_ACTIVE_EP` do script tự đặt.
- **Khoá render:** `proc_slot "render"` — tối đa `VH_RENDER_SLOTS` (mặc định **1**) tập render + trộn nhạc + cổng QA cùng lúc;
  tập khác chờ, log ghi "chờ khoá render". Ảnh tĩnh `--stills`, ảnh, nghiên cứu, viết vẫn chạy song song.
- **Giọng:** cả khâu giọng 1 tập nằm trong `proc_slot "voice"` (1 tập/lúc) → giọng mỗi tập đọc liền 1 phiên, không xen tập khác.
  Mọi khoá nằm ở `$VH_HOME/locks`; không đặt `VH_HOME` thì vẫn là `/Users/ViralHub-Universe/locks`, nên các workspace chặn được nhau.
  **Cả máy chỉ 1 tiến trình ôm VieNeu** (24/12/2026, máy 16 GB): khoá lấy trước khi nạp mô hình, nhả khi mô hình đã ra khỏi RAM.
- **Script thử giọng:** dùng `build_audio.Voice` hoặc `scripts/pron_test.py` thì khoá tự lấy, không phải viết gì thêm; đang có tiến trình
  khác giữ thì in `[SLOT] voice: … chờ` rồi xếp hàng. Đọc xong mà script còn chạy lâu thì gọi `vx.dong()` để trả RAM và khoá.
  Tự gọi `Vieneu()` thì phải gọi `proc_slot.giu_giong()` **trước** (lấy "voice" rồi "tts", không đảo). Khoá này lấy lồng trong cùng
  tiến trình được. Đừng mở 2 script thử để chạy nhanh hơn: script thứ hai sẽ chỉ đứng chờ.
- **Lô:** `make_batch.py --approved --build-par 2` (hoặc `VH_BUILD_PAR`, trần = `VH_SLOTS`, mặc định 3) chạy pha C 2 tập
  song song; `--build-par 1` = dây chuyền cũ (làn giọng thu trước tập k+1). Khi song song, `VH_VISION_PAR` chia đều cho các tập.
- **Cổng QA song song:** `run_qa.py` chạy G4 (chép lời), G10 (AI nhìn) và tờ soát ở luồng phụ; `VH_QA_PAR=0` = nối tiếp như cũ.
- **Nhìn ảnh lỗi = không nhận ảnh:** hết Gemini thì Opus nhìn thay; hết cả hai thì dừng. Ảnh chưa ai nhìn **bị loại** thay vì nhận "chưa chấm",
  và nhóm từ khoá không bị ghi "đã trượt" (lần sau tìm lại).

## Lời thuyết minh trước kịch bản (item 37, Sếp chốt 20/12/2026)

Trong lệnh này chỉ có một chỗ chờ Sếp: **duyệt lời** (lần duyệt còn lại là trước khi đăng). Sau khi khoá lời, kịch bản (chia cảnh, thẻ, ảnh, hiệu ứng) chạy tự động rồi đi thẳng sang
giọng, ảnh, render, chấm.

```bash
VH_MODE=run .venv/bin/python scripts/make_episode.py --topic '<chủ đề>' --series bh --id <id> --khuon v6   # -> narration.md, thoát 9
VH_MODE=run .venv/bin/python scripts/make_episode.py --id <id> --approve-narration --by '<tên>'    # khoá sha của lời
VH_MODE=run .venv/bin/python scripts/make_episode.py --id <id> --resume                            # kịch bản -> … -> video
.venv/bin/python scripts/narration.py episodes/<id>/narration.json                                  # xem sha / ước tính / khoá
```

File của tập (`episodes/<id>/`, ngoài git): `narration.json` (nguồn máy: 3 phần hook/than/cta, bảng nguồn từng số liệu),
`doi_chieu.json` (Opus tra từng câu, nhớ theo câu nên sửa câu nào chỉ tra lại câu đó),
`narration.md` (bản cho Sếp đọc và sửa: lời đọc liền, khối lời mỗi dòng 1 câu, nguồn, thời lượng ước tính, C0, chi phí),
`narration_review.json` (phiếu Neon C0 trên lời), `narration.lock.json` (khoá: sha + câu + người duyệt + lúc duyệt),
`scripts/narration.txt` (mỗi dòng 1 câu, đầu vào C0). Bước kịch bản ghi `script_review.json` kế thừa phiếu C0 của lời
(`narration_sha`) để `build_episode.py` vẫn kiểm C0 như cũ.

Luật khoá:
- Câu Sếp viết, sửa tay hay nạp sẵn thì máy không viết lại; câu đó sai nguồn thì dừng báo Sếp (mã 3).
- Duyệt bị từ chối khi lời chưa có C0 QUA đúng sha hiện tại, còn câu chưa đối chiếu đạt, hoặc `narration.md` vừa sửa tay mà chưa chạy lại `--resume`.
- So khớp kịch bản với lời khoá: nối mọi `phrases[].text`, bỏ mọi khoảng trắng / xuống dòng, so từng ký tự (cả dấu câu).
  Lệch → `--validate` báo «lời lệch bản khoá» (Opus tự sửa bản chép trong lượt viết); vẫn lệch → luồng dừng mã 11. Lời không
  bao giờ bị máy hay Opus tự sửa ở bước này. `ttsText` (chữ chỉ đưa vào giọng) không tính.
- Sửa lời sau khi khoá → khoá cũ đổi tên `narration.lock.void-<lúc>.json` (không xoá), lời qua C0 và đối chiếu lại, Sếp duyệt
  lại; khi duyệt lại, kịch bản tự cập nhật theo lời mới (khoá lời cũ của kịch bản cũng bỏ).
- Lỗi chỉ sửa được bằng đổi lời ở các bước sau (mã 8, `CAN_DOI_LOI.md`) → sửa trong `narration.md`, duyệt lại.

## Độ dài video và ngoại lệ khai theo tập

**Luật chung, mọi khuôn (Sếp chốt 26/12/2026):** ưu tiên 45–60 giây; video thật phải dưới 120 giây. Số ở `config/bang_so.json` (`video.dai_min`, `dai_max`, `dai_tran`),
máy đọc qua `scripts/ngoai_le.py`.

| Độ dài video thật | Máy làm gì |
|---|---|
| dưới 45 s | như trước: khuôn v6, cu_ga, cu_ke và bước kiểm trước render của khuôn cũ báo lỗi |
| 45–60 s | đạt, không nhắc |
| trên 60 s, dưới 120 s | đạt, chỉ nhắc; không phải khai hay nêu lý do |
| từ 120 s trở lên | chặn, không ra FINAL |

- Lời ước (trước khi đọc) theo cùng khung; từ 115 giây thì máy nhắc cắt bớt, vì giọng thật có thể vượt trần sau khi Sếp đã duyệt lời.
- Không có luật số câu hay số từ mỗi câu. Câu dài máy tự chia cụm cho phụ đề (`scripts/chia_cau.py`).
- Nhạc: máy ưu tiên bài có đoạn đủ dài. Kho hiện có ít bài dài: không bài nào đủ thì máy in `phải lặp`, khi đó nên đổi không khí nhạc hoặc bổ sung kho.

**Ngoại lệ (khuôn v6, cu_ga, cu_ke)** chỉ cần khi muốn khoảng **ngoài** luật trên: video từ 120 giây. Người có quyền phải cho phép; khai mục `ngoaiLe`
trong `episodes/<id>/narration.json` (máy tự chép sang `episode.json`), Opus không khai được:

```json
"ngoaiLe": {"thoiLuong": [45, 125],
            "choPhep": {"nguoi": "Sếp", "ngay": "2026-12-23", "nguyenVan": "<nguyên văn câu cho phép>"}}
```

- `thoiLuong` chỉ nới, không siết luật chung. Thiếu người, ngày, nguyên văn thì coi như không khai. Tập cũ khai kiểu `lyDo` (người viết tự khai, luật 23/12/2026) vẫn đọc được, nhưng mục đó không còn tác dụng: tập theo luật chung. Mã đọc ở một chỗ: `scripts/ngoai_le.py`.
- Theo ngoại lệ: lint lời, `--validate`, lời nhắc cho Opus và Neon (C0, chấm K5), luật khuôn (`khuon6.soat`), cổng S8.
- Khuôn cũ và v5 không có ngoại lệ độ dài, chỉ theo luật chung.
- Không nới: từ giọng đọc sai, tốc độ đọc, 18 % đáy, chống lặp, điểm chấm, số vòng sửa.
