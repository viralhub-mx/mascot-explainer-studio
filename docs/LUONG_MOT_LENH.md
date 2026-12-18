# LUỒNG MỘT LỆNH — `scripts/make_episode.py` (đề xuất tối ưu luồng "Kiến thức Ecom", mục E–F, Sếp duyệt 18/12/2026)

Sau khi Sếp duyệt chủ đề, **một lệnh** chạy từ nghiên cứu tới video đã chấm:

```bash
VH_MODE=run .venv/bin/python scripts/make_episode.py --topic '<chủ đề>' --series tnt --id tnt02_<ten> [--resume]
```

| # | Bước | Ai / script | Dừng khi |
|---|---|---|---|
| 1 | Nghiên cứu: đọc `episodes/_series/<series>/KIEN_THUC.md` + BRIEF/NGUON_GOC các tập trước của series, chỉ tra phần thiếu → `research.json` (sự thật + trích nguyên văn + điều khoản + link, hiểu lầm, góc mở đầu, ví dụ số) + `BRIEF.md`; nối sự thật mới vào `KIEN_THUC.md` | Neon · `scripts/research.py` | Neon lỗi (4 = đăng nhập/hạn mức → báo Sếp) |
| 2 | Kịch bản + file cảnh `episode.json` (thẻ cảnh có sẵn, `docs/QUY_TAC_HIEU_UNG.md`, lịch sử 5 tập gần nhất) — Opus chỉ được sửa `episodes/<id>/`, tự kiểm bằng `--validate` | Opus (`claude -p --model opus`) | Opus không chạy được → in `outputs/<id>/_make/VIEC_CAN_VIET_*.md`, agent tự sửa rồi `--resume` |
| 3 | Soát C0 (số liệu, logic, CTA, lặp ý, từ VieNeu khó) → `script_review.json` (`writer` Opus, `reviewer` Neon); trượt → Opus sửa → soát lại | Neon + Opus | trượt 2 vòng → báo Sếp |
| 4 | Song song: giọng **1 bản/câu** (`voiceTakes: 1`, chỉ đọc lại tối đa 2 lượt câu Whisper nghe sai / lặng giữa câu > 0,55 s / tốc độ lệch > 25 %; tốc độ 1,04×; Ecom, VAT, TikTok chuẩn hoá trước khi so) ‖ ảnh (kho → Pixabay → ảnh AI) → ghép cảnh theo giọng → ảnh tĩnh giữa mỗi câu | `build_episode.py --stills` | > 10 ảnh AI |
| 5 | **Kiểm trước render** — `scripts/dry_check.py`: D1 thời lượng 45–60 s · D2 neo chữ · D3 ô ảnh (có file, đúng tỉ lệ) · D4 nền tối (G16) · D5 căn giữa (G18) · D6 khung chỉ có chữ (G17) · D7 ô chờ trống (G19). Trượt → **không render**, Opus sửa file cảnh | script + Opus | trượt sau 2 lượt sửa |
| 6 | Render Full HD + nhạc + cổng máy (`run_qa`) | `build_episode.py --skip-tts` | — |
| 7 | QC Neon K5 theo `docs/RUBRIC_CHECKER.md`, tối đa 3 lần; lần 2–3 Opus sửa đúng chỗ bị nêu → dựng lại → Neon soi lại các giây đã sửa và chấm toàn video. **Đạt:** ≥ 85, không lỗi chặn, không lỗi số liệu/bản quyền, nhận ra kênh ≥ 8, không lặp ≥ 7, âm thanh & chuyển động ≥ 7, cổng máy qua | Neon + Opus | 3 lần |
| 8 | Bản điểm cao nhất → `<id>-FINAL.mp4`; báo cáo `outputs/<id>/_make/BAO_CAO.md` (link, điểm, bảng ảnh 1 khung/giây, điểm còn tồn đọng, **KHÔNG ĐĂNG** nếu còn lỗi số liệu/bản quyền) | script | — |

**Trần tạm (mục F):** > 90 phút luồng, > 3 lần QC, > 10 ảnh AI/tập → dừng, báo. Mỗi bước ghi số giây + số lượt gọi AI vào
`outputs/<id>/_make/make_log.json` (và `state.json` để `--resume`).

**Cờ khác**
- `--resume` — chạy tiếp từ bước dở (giữ thời gian đã dùng). Câu không đổi thì giữ giọng, kết quả kiểm ảnh, ảnh tĩnh (cache).
- `--writer manual` — không gọi Opus: dừng ở bước cần viết, in việc cần làm.
- `--no-fix --dry-warn --max-qc 1` — chạy lại một tập cũ bằng cache, không sửa nội dung (kiểm trước render chỉ cảnh báo).
- `--validate episodes/<id>/episode.json` — kiểm file cảnh (JSON, ghép cảnh với giờ ước lượng, độ dài, câu dài, số ảnh AI).

**Mã thoát:** 0 QC đạt · 1 xong nhưng chưa đạt sau 3 lần · 2 cần người viết · 3 C0 trượt 2 vòng · 4 kiểm trước render trượt ·
5 vượt trần · 6 lỗi Neon · 7 lỗi dựng.

Chỉ chạy trong phiên Orca trên M4 (Neon qua `agy` cần Keychain). Opus không sửa code trong luồng: lỗi nằm trong code cảnh mẫu
→ ghi `episodes/<id>/LOI_KY_THUAT.md`, báo kỹ thuật.
