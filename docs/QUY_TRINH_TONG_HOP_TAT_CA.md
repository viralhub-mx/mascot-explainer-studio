# BẢN TỔNG HỢP DUY NHẤT — QUY TRÌNH 6 BƯỚC, REPO, CÔNG CỤ & TÀI LIỆU

> **Ghi chú M4 (item 47, Sếp chốt 21/12/2026):** trên máy M4 màu nhấn là **`#CC6B49`** (mọi số đề mục cùng 1 màu này); nhép mỏ librosa RMS, không Rhubarb. Khi dùng mẫu chỉ lấy logic chuyển động, 2–3 hiệu ứng/video. Quy trình chính: `docs/DNA.md` mục 5.
> Sếp duyệt đúng 2 lần: **duyệt lời** (khoá lời) và **duyệt trước khi đăng** (chốt 23/12/2026), kể cả tập Đỏ. Khuôn v6 có thêm bước tạo asset, máy tự kiểm rồi chạy tiếp (`docs/KHUON_V6.md`).

> **Kênh áp dụng:** `Kiến thức Ecom` (`mascot-explainer-studio` · Chuẩn **v3.8** · 0 đồng trên máy cá nhân)  
> **Nguyên tắc vàng:** Tách riêng **Người Làm (Maker)** và **Người Soi (Checker)** · Giữ nguyên bộ màu **giấy kem (`#F5F1E8`) + mực đen (`#18181B`) + 1 màu nhấn cam đất (`#CC6B49`)** · Nhạc nền **100% không cần ghi nguồn**.

---

## Bảng tổng hợp 1 trang (từng bước dùng gì?)

| Bước | Làm gì | Repo & Kỹ năng dùng | Công cụ / Script / Mô hình | Tài liệu đọc / đối chiếu |
| :--- | :--- | :--- | :--- | :--- |
| **1. Săn chủ đề & nguồn thật** *(2–3 phút)* | Chọn chủ đề đang nóng (ưu tiên video đột biến từ kênh `< 50K` follower); chốt nhãn **`Reach`** *(kéo người mới)* hay **`Depth`** *(chuyển đổi)*; tra số liệu/luật thật; kiểm lịch sử chống lặp để tránh lặp dáng Cú, ảnh, nhạc (kiểu mở đầu được trùng, Sếp bỏ luật 24/12/2026). | • `mvanhorn/last30days-skill`<br>• `TubeLabHQ/youtube-research-skills`<br>• `EnrichLabs Virality` *(web miễn phí)*<br>• `coreyhaines31/marketingskills` *(7 kỹ năng)*<br>• `JuneYaooo/rea-video` *(mổ xẻ video mẫu)* | • `yt-dlp`<br>• Tìm kiếm web xác minh văn bản/số liệu gốc<br>• `scripts/anti_repeat.py` | • `docs/WINNING_STRUCTURES.md`<br>• `docs/DECISION_MATRIX.md` *(mục 1)*<br>• `docs/QUY_TRINH_CHUAN.md` |
| **2. Viết lời thuyết minh** *(3–5 phút)* | Viết 1 thân bài + 3 bản mở đầu khác kiểu, Sếp chọn 1 (`15–20 câu`, mỗi câu `7–12 từ`, câu cuối `≤ 14`). Chạy máy đo câu dài & từ sáo AI. Người/AI khác soát riêng logic & số liệu (**Cổng `C0`**), lint `≥ 85/100` + tiêu đề `0:00` không lặp lời thoại. | • `blader/humanizer` *(v5.0 — khử mùi AI)*<br>• `danielmiessler/fabric` *(4 mẫu nén ý: `extract_wisdom`, `create_micro_summary`, `improve_writing`, `write_micro_essay`)*<br>• `vyralcontent/content-skills` *(7 kỹ năng)*<br>• `rediumvex/viral-hooks-skill` *(100 hook 3s)*<br>• `Jakeschincariol/master-skills` *(`virality`)* | • `scripts/script_lint.py` *(chấm 100 điểm, bắt câu dài quá `12 từ`)*<br>• 1 Agent viết + 1 Agent khác soát `C0` | • `docs/VIRAL_HOOKS_AND_HUMANIZER.md`<br>• `docs/WINNING_STRUCTURES.md`<br>• `docs/DECISION_MATRIX.md` *(mục 2)* |
| **🔶 Sếp duyệt lần 1: lời** | Sếp duyệt **lời thuyết minh**, khoá lời. | — | — | `narration.md` |
| **3A. Hình ảnh, logo, biểu đồ & hiệu ứng** *(~2 phút)* | • **Ý trừu tượng** *(thuế, luật, tiền)* → thẻ UI, biểu đồ cột, bảng tính.<br>• **Đồ vật thật** → lấy 4 ứng viên ghép lưới `contact_sheet.jpg`, soi mắt + **bài test mù 5 từ** + ghi phiếu chọn 3 dòng (không trùng ảnh, không người, không watermark, không chữ tiếng Anh thừa).<br>• **Logo thật** → tải SVG chuẩn.<br>• **Linh vật** → dùng 24 ảnh gốc (`12 dáng × 2 mỏ`), dáng khớp đúng câu (`curious ?` chỉ cho câu hỏi). Khuôn v6 không dùng 6 dáng curious, pointing, shocked, magnifier, eureka, sign. | • `pheralb/svgl` *(logo thương hiệu)*<br>• `lobehub/lobe-icons` *(340+ logo AI)*<br>• `iconify/iconify` *(200.000+ icon SVG)*<br>• `danielgatis/rembg` *(tách nền PNG)*<br>• `google-research/harness2` *(tham khảo)* | • `scripts/fetch_media.py` *(Pixabay API & Openverse OAuth2 `CC0/PDM`; có hỗ trợ Pexels nhưng Pexels đang tạm dừng cấp khóa mới)*<br>• `scripts/fetch_logo.py`<br>• `scripts/prepare_mascot.py` *(chỉ khi đổi linh vật mới)*<br>• `Nano Banana` / `gpt-image-2.6-sunburst` *(khi cần vẽ ảnh riêng)*<br>• `remotion-app/public/mascot/` *(24 ảnh Cú)* | • `docs/DECISION_MATRIX.md` *(mục 5–6)*<br>• `docs/KHO_HIEU_UNG_DUYET.md` *(16 FX đã duyệt + Đợt 4 chờ chốt)*<br>• `docs/CUSTOM_MASCOT_GUIDE.md`<br>• `episodes/<ep_id>/episode.json` |
| **3B. Giọng đọc, nhép mỏ & nhạc nền** *(~2–3 phút)* | • Giọng chính **Quoc Thinh** đọc cả bài một lượt (`docs/GIONG_DOC.md`).<br>• Dự phòng Hải Đăng: thu **từng câu ngắn `7–12 từ`** trong 1 phiên duy nhất, **từng câu về 4,46 tiếng/giây (trần 4,5)** *(hoặc đối đáp 2 giọng `Trúc Ly` ↔ `Hải Đăng`)*.<br>• Đo sóng âm tiếng Việt `1/30s` để đóng/mở mỏ.<br>• Dò nhịp trống BPM.<br>• Chọn đúng **1 bài nhạc nền** khớp tâm trạng trong kho 10 bài Pixabay, máy chọn đoạn. | • `wyzowl/sfx-kit` *(320 SFX CC0; repo chính lọc sẵn 19 âm hay dùng)* | • `scripts/build_audio.py`<br>• **ElevenLabs** *(Quoc Thinh)*<br>• **`VieNeu-TTS`** *(dự phòng: Hải Đăng / Trúc Ly / Thiện Minh)*<br>• **`librosa RMS`** *(nhép mỏ tiếng Việt + dò nhịp BPM)*<br>• **`faster-whisper`** *(căn mốc từng chữ; Mac M4 có thêm `mlx whisper-large-v3-turbo`)*<br>• *Bỏ `Rhubarb Lip Sync` từ v3.8* | • `assets/kho/nhac.json` *(kho 10 bài nhạc)*<br>• `docs/DECISION_MATRIX.md` *(mục 3–4)* |
| **4. Ảnh tĩnh + 1 file MP3** *(15–60 giây)* | **Không render vội Full HD.** Xuất nhanh ảnh tĩnh từng cảnh kèm 1 file MP3 đã trộn nhạc để sửa sớm cho nhanh và nhẹ máy. | — | • `scripts/build_episode.py --stills`<br>• `Remotion still` + `FFmpeg` | `stills_sheet_gate2.jpg` + `PREVIEW.mp3` |
| *(soát ảnh tĩnh)* | Người làm xem ảnh tĩnh & nghe thử MP3 giọng + nhạc; không phải lần duyệt của Sếp. | — | — | Ảnh tĩnh + MP3 |
| **5. Dựng Full HD & kiểm tự động** *(3–6 phút)* | Dựng dọc `1080×1920`, `30fps`, font `Be Vietnam Pro` offline, trộn nhạc **đều `= 20%` giọng đọc** (lọc ấm, không tự nén nhỏ), độ to **`-14.5 LUFS`**, đỉnh **`-2.0 dBFS`**, màu **`bt709`**. Tự xuất 3 ảnh kiểm lỗi và tự chặn trùng ảnh / đơ mỏ / sai dáng Cú. | • `iart-ai` (`motion-skills` — 21 kỹ năng)<br>• `video-shotcraft` *(124 công thức cảnh)*<br>• `video-talkcraft` *(78 công thức cảnh)*<br>• `Leonxlnx/cinetic` *(8 chuyển cảnh + `tempo.py` bắt giây chết)*<br>• `motion-reverse` / `reanimate` *(dịch ngược hiệu ứng khó)*<br>• `HyperFrames` *(công cụ phụ dự phòng)* | • `scripts/build_episode.py --skip-tts`<br>• **`Remotion 4.0.550`** + React 19 + TypeScript *(tùy chọn: `GSAP`, `Rough.js`, `tegaki`, `matter-js`)*<br>• **`FFmpeg` / `FFprobe`**<br>• **`PySceneDetect`** (`analyze_cuts.py`)<br>• `scripts/run_qa.py` + `cv2` / `Pillow` | • `docs/PRODUCTION_RULES.md`<br>• `docs/KHO_HIEU_UNG_DUYET.md`<br>• `AGENTS.md` |
| **🔶 Sếp duyệt lần 2: trước khi đăng** | Sếp xem video Final + lưới 9 khung → duyệt thì mới đăng. | — | — | `*-FINAL.mp4`, `qc_sheet_9grid.jpg`, `qc_closeup_1x1.jpg`, `qc_lipsync_strip_2s.jpg` |
| **6. Lưu kho, đăng & đo 48 giờ** *(1–2 phút)* | Chuyển bản Final sang thư mục chốt, viết tiêu đề bìa + caption + hashtag + bình luận ghim, ghi 1 dòng vào `anti_repetition_log.local.json` *(cục bộ, không commit)*. Sau 48 giờ soi **Bảng chẩn đoán 6 dòng** *(view → Hook; like → ý tưởng; comment → cảm xúc; xem ngắn → nhịp; share → gần gũi; save → giá trị)*. | — | • `PUBLISH.md` / `caption_dang_kenh.txt`<br>• `scripts/anti_repeat.py` | • `docs/QUY_TRINH_CHUAN.md` *(Bước 6)* |

---

## Kho tài nguyên cố định dùng xuyên suốt *(0 đồng · không cần ghi nguồn)*

- **Repo chính của xưởng:** `dhn0907/mascot-explainer-studio`
- **Cài môi trường 1 lệnh:** `python scripts/setup_tools.py`
- **Linh vật:** 24 ảnh gốc chú Cú (`12 dáng × 2 trạng thái mỏ đóng/mở`) tại `remotion-app/public/mascot/`
- **Font chữ offline:** `Be Vietnam Pro` tại `remotion-app/public/fonts/`
- **10 bài nhạc nền Sếp chọn, 5 không khí:** `assets/kho/nhac.json` (file mp3 ngoài git: `scripts/nhac.py`)
- **Kho hiệu ứng đặc biệt:** `FX-01 → FX-16` đã lưu tại `docs/KHO_HIEU_UNG_DUYET.md` *(+ Đợt 4 `#19–#24` đã xuất demo chờ Boss chốt)*.

---

## Danh mục file tài liệu gốc

| Tài liệu | Dùng ở bước nào |
| :--- | :--- |
| `docs/QUY_TRINH_CHUAN.md` | Tổng thể 6 bước chuẩn v3.8 |
| `docs/DECISION_MATRIX.md` | Bảng tiêu chuẩn chọn lọc ở Bước 1, 2, 3 |
| `docs/WINNING_STRUCTURES.md` | Bước 1 & 2 (5 khung cấu trúc video thắng) |
| `docs/VIRAL_HOOKS_AND_HUMANIZER.md` | Bước 2 (mở đầu 3 giây & khử mùi văn AI) |
| `docs/KHO_HIEU_UNG_DUYET.md` | Bước 3A & 5 (danh sách hiệu ứng được phép dùng / đã loại) |
| `docs/CUSTOM_MASCOT_GUIDE.md` | Bước 3A (khi muốn đổi sang linh vật mới) |
| `assets/kho/nhac.json` | Bước 3B (chọn nhạc theo tâm trạng) |
| `docs/PRODUCTION_RULES.md` | Bước 5 (10 luật cứng về khung hình, âm thanh, QA) |
| `AGENTS.md` | Sổ tay tổng cho AI Agent vận hành xưởng |
| `05_studio-video-ai/AGENTS.md` | Bản đồ công cụ & vai trò Maker ↔ Checker toàn Công ty 05 |

*(Tất cả tài liệu `AGENTS.md`, `README.md`, `PRODUCTION_RULES.md`, `QUY_TRINH_CHUAN.md` đã được đồng bộ 100%: dùng `librosa RMS` thay `Rhubarb`, độ dài `15–20 câu × 7–12 từ`, bộ màu `#F5F1E8` + `#18181B` + 1 màu nhấn duy nhất `#CC6B49` cho mọi số đề mục.)*
