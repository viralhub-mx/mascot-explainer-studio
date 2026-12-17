# Mascot Explainer Studio — Hệ Thống Sản Xuất Video Kiến Thức 9:16 Hàng Loạt (0 Đồng · CPU)

> **Biến 1 file kịch bản `episode.json` thành video dọc 9:16 (TikTok / Facebook Reels / YouTube Shorts) chuẩn phát sóng:**
> - **Bố cục 3 tầng chuẩn Facebook Reels:** Trống thoáng 15% trên cùng · Cụm thẻ xếp tầng 3 lớp giữa vùng vàng · Phụ đề không khung tô màu từ khóa · Linh vật vẽ tay 2D đứng thấp phía dưới.
> - **Linh vật nhép mỏ thật từng âm tiết:** Dùng **`Rhubarb Lip Sync v1.14.0`** đóng–mở mỏ vẽ tay theo từng nguyên âm/phụ âm *(kèm sẵn bộ 6 dáng **Cú Học Giả Luật Sư** và công cụ tự động đổi sang bất kỳ linh vật nào khác)*.
> - **Âm thanh phòng thu khóa cứng:** Giọng đọc tiếng Việt (`VieNeu-TTS`) + nhạc nền giữ đều **`= 20%` âm lượng giọng đọc** *(cắt dải chói trên `2.8 kHz`, không bị lẫn giọng)* + hiệu ứng tiếng động CC0 + chuẩn màu **`bt709`** & độ to **`-14.5 LUFS`**.
> - **Thiết kế sẵn cho AI Agent tiếp nhận 100%:** Chỉ cần đưa repo này cho bất kỳ AI nào (Claude Code, Cursor, Antigravity, Codex...), AI đọc `AGENTS.md` + `SKILL.md` là tự vận hành trơn tru cả 6 khâu.

---

## 1. Kiến trúc thư mục

```text
mascot-explainer-studio/
├── AGENTS.md                  # Sổ tay vận hành 6 khâu (Maker ↔ Checker) cho AI
├── SKILL.md                   # Kỹ năng chuẩn để mọi AI Agent tiếp nhận 100%
├── docs/
│   ├── PRODUCTION_RULES.md          # 10 luật cứng về tỷ lệ khung, nhịp hiệu ứng, âm thanh 20%, QA 1:1
│   ├── DECISION_MATRIX.md           # Ma trận 6 tiêu chuẩn chọn kịch bản, ảnh, nhạc, SFX (kèm nhắc pháp lý)
│   ├── VIRAL_HOOKS_AND_HUMANIZER.md # 10 nhóm công thức Hook 3s & luật khử mùi văn AI tiếng Việt
│   └── CUSTOM_MASCOT_GUIDE.md       # Hướng dẫn 3 bước thay linh vật mới (từ 1 tấm ảnh 2x3)
├── scripts/
│   ├── setup_tools.py               # Tải tự động Rhubarb Lip Sync v1.14.0 & kiểm tra FFmpeg/Node
│   ├── script_lint.py               # Máy đo kịch bản tiếng Việt (100 điểm, chống mùi văn AI)
│   ├── fetch_media.py               # Săn ảnh miễn phí lọc theo mã màu (Pexels / Pixabay API)
│   ├── prepare_mascot.py            # 6 sheet 2 khung (mỏ khép | mỏ hé) -> 12 sprite tách nền + kiểm cặp mỏ
│   ├── mascot_pair_qc.py            # Kiểm cặp _closed/_open chỉ khác nhau ở mỏ
│   ├── build_audio.py               # Tạo giọng VieNeu-TTS + timings.json + Rhubarb lipsync + librosa beats
│   ├── build_episode.py             # LỆNH 1 CHẠM: chạy toàn bộ từ episode.json -> MP4 Final + QC Sheets
│   └── run_qa.py                    # Xuất lưới 9 khung hình + ảnh zoom 1:1 mặt linh vật + đo FFprobe
├── episodes/
│   └── ep01_ecom_4_pillars/
│       └── episode.json       # Tập mẫu hoàn chỉnh (sao chép file này để làm Tập 02, 03...100)
└── remotion-app/              # Template Remotion đọc 100% dữ liệu từ episode.json
```

---

## 2. Cài đặt nhanh (5 phút, chạy 0 đồng trên laptop CPU)

**Yêu cầu:** Python `3.10–3.12`, Node.js `20+`, và `ffmpeg` trong PATH.

```bash
# 1. Cài thư viện Python
pip install -r requirements.txt

# 2. Tải tự động Rhubarb Lip Sync v1.14.0 & kiểm tra môi trường
python scripts/setup_tools.py

# 3. Cài thư viện Remotion
cd remotion-app
npm install
cd ..
```

---

## 3. Sản xuất video hàng loạt chỉ bằng 1 lệnh

```bash
# Bước 1: Sao chép tập mẫu và sửa nội dung/kịch bản trong episode.json (schema 2, docs/QUY_TRINH_CHUAN.md mục 4)
# Bước 2 (Cổng Boss 2): ảnh tĩnh giữa mỗi câu + MP3 giọng trộn nhạc + lưới gộp (~11 s khi giọng có sẵn)
python scripts/build_episode.py episodes/<id>/episode.json --stills
# (tuỳ chọn) bản NHÁP nửa cỡ để xem nhịp, không kiểm, không FINAL
python scripts/build_episode.py episodes/<id>/episode.json --preview
# Bước 3: dựng Full HD + mọi cổng tự động -> FINAL chỉ khi qua hết
python scripts/build_episode.py episodes/<id>/episode.json
# Chỉ chỉnh nhạc nền, KHÔNG render lại hình (bản render phải khớp cảnh/giọng/ảnh hiện tại), rồi chạy lại cổng
python scripts/build_episode.py episodes/<id>/episode.json --audio-only
```

Thành phẩm xuất ra tại `outputs/<episode_id>/` (quy trình đầy đủ, cổng tự động và ngưỡng: **`docs/QUY_TRINH_CHUAN.md`**):
- `<episode_id>-FINAL.mp4` — chỉ được tạo khi **qua mọi cổng tự động chặn G2–G13 (G1 phủ vùng thẻ và các mục W_ chỉ cảnh báo)**: `1080×1920`, 3 thẻ màu `bt709`, `-14.5 LUFS`, nhạc nền đều 20%, 45–55 s, vùng thẻ không trống, giọng khớp kịch bản.
- `qc/qa_report.json` — kết quả từng cổng; `qc/qc_contact_30.jpg` — 30 khung (~1,5 s/khung) cho người chấm độc lập;
  `qc/qc_image_slots.jpg` — từng ảnh trong ô đúng như khi dựng + kết quả AI kiểm; `qc/qc_sheet_9grid.jpg`, `qc/qc_closeup_1x1.jpg`,
  `qc/qc_lipsync_strip_2s.jpg` — dải 8 khung trong 2 giây xác nhận mỏ đóng–mở; `qc/qc_transitions.jpg` — khung quanh mỗi lần đổi cảnh.
- Chấm độc lập theo `docs/RUBRIC_CHECKER.md` (người làm không tự chấm).

---

## 4. Dành cho AI Agent khác tiếp nhận
Nếu bạn gửi repo này cho một AI khác, chỉ cần nhắn 1 câu:
> *"Hãy đọc `AGENTS.md` và `docs/QUY_TRINH_CHUAN.md`, sau đó sản xuất 1 video mới về chủ đề `[CHỦ ĐỀ CỦA BẠN]` theo đúng chuẩn của repo này."*
