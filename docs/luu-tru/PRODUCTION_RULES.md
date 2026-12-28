> **Lưu trữ 27/12/2026: trang này không còn hiệu lực**, chỉ để tra lịch sử. Quy trình đang dùng: [`docs/QUY_TRINH_CHUAN.md`](../QUY_TRINH_CHUAN.md).

# 10 LUẬT CỨNG SẢN XUẤT — MASCOT EXPLAINER STUDIO

Mọi tập video xuất từ xưởng đều **BẮT BUỘC tuân thủ cứng 10 thông số đã kiểm chứng thực tế** dưới đây.
Quy trình làm và các cổng tự động kiểm những thông số này: **`docs/QUY_TRINH_CHUAN.md`** (khi mâu thuẫn, tài liệu đó thắng).
> Vị trí thẻ, phụ đề, cú ở luật 1 và cảnh kết ở luật 3 là của **khuôn cũ**: tập mới dùng khuôn v6 (`docs/KHUON_V6.md`); khuôn này giữ để dựng lại tập cũ. Hai khuôn khác nhau về cảnh, cú, búa, ảnh thì KHUON_V6 thắng.

Cỡ chữ/màu/vùng lấy từ `remotion-app/src/design_tokens.json`, không viết số trực tiếp.

1. **Tỷ lệ dọc chuẩn Facebook Reels / TikTok (`1080×1920`, 30 fps):**
   - `0% → 15%` trên cùng (`0–285px`): **Trống thoáng hoàn toàn** (nền giấy kem ô ly `#F5F1E8`, lưới mảnh `44×44px`). v4.2: lưới trôi chéo chậm (bước 1 px, 5 lần/giây, `design_tokens.bgMotion`), chỉ nền chuyển động; dung lượng file tăng ≤ 15 %.
   - **Màu hộp (Sếp chốt 19/12/2026): phương án a** — nền hộp kem ấm chuyển sắc `#FFF9F0 → #FBEDE6`, giữ viền màu theo tông. `design_tokens.cardTheme = "a"` là mặc định; không tô màu lên ảnh; chữ trên hộp giữ tương phản ≥ 4,5:1.
   - `15% → 54.5%` (`285–1045px`): Cụm thẻ nội dung **giãn lấp đầy vùng** (thẻ có ảnh chiếm chỗ trống; không còn `flex-start` để trống nửa dưới). Chữ phụ ≥ `28px`, nhãn/pill ≥ `24px`.
   - `55%` (`1058–1223px`): Phụ đề 1–2 dòng **không khung**, chữ đen đậm `46px`, tô màu cam đất `#CC6B49` đúng 1–2 từ khóa nhấn, có crossfade 4 khung khi đổi câu.
   - `64% → 93%` (`1230–1780px`): Linh vật vẽ tay 2D (cao `~525px`) đứng thấp phía dưới.

2. **Thẻ theo giọng, chống trống màn hình:**
   - Mỗi câu một nhịp hình; mọi thẻ/ô/VS hiện đúng lúc giọng đọc tới chữ neo (`"at"`), không còn mốc khung hình cố định. Thẻ không neo hiện ngay đầu câu.
   - Vùng thẻ nên phủ ≥ `35%` nội dung thật (VS lẻ, 1 pill không tính); dưới ngưỡng quá `0.5 giây` thì G1 **cảnh báo** (không chặn), Checker xem và chấm.

3. **Chuyển động bắt mắt (Không hiện cứng cả cụm):**
   - Số liệu quan trọng dùng **Number Counter** chạy động, số kèm đơn vị trong **một khối** (`21%`, `3.000đ`, `7,5%`) — số tim CTA chỉ hiện khi file cảnh khai `heartTarget` thật.
   - Nút đối đầu **`VS`** chỉ hiện khi **cả hai vế** đã lên, giáng mạnh kèm rung camera nhẹ (`±7px` trong 8 khung).
   - Các bước tuần tự (`1 · 2 · 3 · 4`) và hộp (`boxes`) dựng dần theo lời đọc: chỉ hiện ô đã tới, các ô đang hiện luôn **căn giữa hàng** và trượt mượt sang khi ô mới vào (v4.2, thay cho hàng mờ sẵn). Số lớn (`bigstat`/`strike`/`stat`) căn giữa dọc, chữ dài tự thu nhỏ, chừa chỗ cho dấu dưới (`ệ`, `ộ`).
   - Không cho Opus chọn thẻ chỉ có chữ to không hình: `kinetic`, `question` (`dry_check` D8 cảnh báo).
   - Cảnh kết có ô bình luận gõ từng ký tự thật + con trỏ cam nhấp nháy + nút `GỬI` nhấn lún + dải `+ FOLLOW`, neo theo lời đọc; giữ cảnh cuối ≤ `3s` sau chữ cuối.

4. **Đóng/mở mỏ thật bằng sóng âm tiếng Việt `librosa RMS` (Cấm dán hình giả & bỏ `Rhubarb` tiếng Anh):**
   - `Rhubarb Lip Sync` chỉ tối ưu cho tiếng Anh nên đọc tiếng Việt dễ bị đơ mở/khép giữa câu. Từ **v3.8**, `build_audio.py` đo trực tiếp độ to RMS từng khung hình (`1/30s`) của giọng đọc tiếng Việt: **nghỉ → khép im; đang nói → tự đóng mở đều theo nhịp giọng, cấm đơ mở quá `0.20s`**.
   - **Kho linh vật `12/12` gốc (`public/mascot/`):** Toàn bộ 24 file `_closed.png` / `_open.png` đều là nét vẽ tay thật khớp tọa độ `0 pixel` (tạo bằng chỉnh sửa ảnh trực tiếp từ tờ gốc + `matchTemplate`), **không** dùng script cắt-dán vá mỏ.

5. **Biểu cảm khớp 100% ngữ cảnh câu nói:**
   - CẤM đặt dáng `?` (`curious`) trên câu khẳng định. Chỉ dùng `curious` cho câu hỏi thật sự.
   - Khuôn v6: 6 dáng `curious, pointing, shocked, magnifier, eureka, sign` **đã ẩn ở khuôn v6** (Sếp chốt 23/12/2026; ảnh vẫn giữ, chỉ khuôn cũ dùng).

6. **Ảnh minh họa 100% đúng nghĩa & sạch chữ tiếng Anh:**
   - 0% hình người, 0% watermark, 0% chữ tiếng Anh thừa (`FOR LEASE`, `Tax Withholding`...).
   - Mỗi ô ảnh khai báo tỷ lệ khung (`aspect`), ý cần thể hiện (`meaning`) và điều cấm (`forbid`); ảnh lệch tỷ lệ ô tự dùng `contain` trên nền đồng tông.
   - Mọi ảnh phải qua `scripts/image_check.py`: ghép vào ô y như khi dựng rồi AI thị giác riêng chấm đúng ý câu / không bị cắt vật chính.
   - Logo thương hiệu ngang (như Shopee) hiển thị đúng tỷ lệ ngang (`height: 42px; width: auto`), không lặp lại tên thương hiệu bên cạnh.

7. **LUẬT NHẠC CHUNG, mọi tập, mọi khuôn (Sếp chốt 24/12/2026).** Số nằm ở `config/bang_so.json` (`video`, `nhac`); trượt là không có FINAL (`scripts/qa_nhac.py`, cổng `G23`):
   - **Chỉ dùng nhạc trong kho** `assets/kho/nhac.json`: 10 bài Pixabay, 5 không khí, mỗi không khí 2 bài. Bài mới phải có tác giả, link trang, không đăng ký Content ID, không nhãn AI, không lời hát. File mp3 không vào git (`scripts/nhac.py tai`, `kiem`). Không có bài mặc định: thiếu file hay sai sha256 thì dừng.
   - **Mỗi tập một bài đúng không khí, khác 3 tập gần nhất, và một đoạn phù hợp**, không nhất thiết từ đầu bài. Chỉ khi cả hai bài của không khí đó vừa dùng thì mới lấy bài không khí khác.
   - **Giọng là mốc:** riêng phần giọng trong bản cuối đạt độ to chuẩn của video (−14,5 ± 1 LUFS), nhạc và tiếng động không được kéo giọng nhỏ xuống. **Nhạc đúng 20 % giọng (−14 dB)**, đều cả bài, không tự nhỏ đi khi có giọng, không to hơn ở đoạn nào.
   - **Nhạc lặng đúng lúc búa gõ**, theo vị trí búa thực tế trong tập (đầu hay cuối video), rồi vào lại êm.
   - Lọc ấm chống chói cho nhạc nền: `lowpass=f=2800` + `equalizer=f=1800:t=q:w=1.2:g=-3.5` để nhạc êm tai, không bao giờ chói hay lẫn vào giọng đọc.

8. **Giọng đọc:** chính là Quoc Thinh (ElevenLabs), đọc cả bài một lượt, luật ở [`GIONG_DOC.md`](../GIONG_DOC.md). Các luật dưới đây về từng câu, 1 phiên, 3 bản là của giọng dự phòng Hải Đăng (`VieNeu-TTS`):
   - **Thu từng câu trong 1 phiên duy nhất:** Chạy `build_audio.py` tách kịch bản thành **từng câu** có khoảng nghỉ `pauseAfter` (`0.22s`; sang mục `0.52s`), máy chỉnh **từng câu về 4,46 tiếng/giây** (trần 4,5; `atempo` 0,86–1,06; số ở `config/bang_so.json`). **CẤM** ghép chắp vá nhiều phiên thu khác ngày, **CẤM** tự chỉnh `atempo` từng câu bằng tay, và **KHÔNG** ném nguyên 170 từ dính liền đọc 1 hơi!
   - 48 kHz stereo, **CẤM dùng `silenceremove`** (tránh mất âm cuối tiếng Việt).
   - **Quoc Thinh đọc cả bài một lượt là dùng, không chấm chữ** (Sếp chốt 28/12/2026, `docs/GIONG_DOC.md` mục 3). **Hải Đăng: mỗi câu đọc 3 bản trong cùng 1 phiên, cùng tốc độ** (Mac M4): Whisper chép lời bằng **2 mô hình** (`mlx whisper-large-v3-turbo` + `faster-whisper medium`) và tự chọn bản **cả 2 mô hình nghe đúng 100% mọi chữ**; không bản nào đạt → đọc thêm tối đa 3 bản; vẫn lệch → báo Sếp, **không tự đổi chữ** kịch bản. Từ điển phát âm `config/pronunciation_vi.json`. Video ưu tiên `45–60s` đo thật, trần dưới `120s`.

9. **Đóng gói phát sóng chuẩn mạng xã hội (`FFmpeg`):**
   - Đủ cả 3 thẻ màu **`yuv420p (tv, bt709)`** (`color_space=bt709`, `color_primaries=bt709`, `color_transfer=bt709`).
   - Độ to: riêng giọng và cả bài đều **`-14.5 LUFS`** ± 1, đỉnh **`-2.0 dBFS`**, `AAC 192k 48kHz`, `+faststart`.

10. **Kiểm duyệt 2 lớp + 6 cổng nhị phân `PASS/FAIL` (`scripts/run_qa.py`):**
    - **Cổng `C0` (trên LỜI THUYẾT MINH, trước khi Sếp duyệt lời):** 1 agent độc lập (Neon Med) soát riêng **logic & số liệu/luật** của lời (chống lỗi tính sai trước khi thu giọng); cùng lúc 1 lượt Opus Med riêng tự tra số liệu ở nguồn gốc, không xem kết luận của Neon. Item 37 (Sếp chốt 20/12/2026): lời viết và duyệt **trước** kịch bản — `make_episode.py` dừng ở `episodes/<id>/narration.md` (mã 9), Sếp duyệt bằng `--approve-narration` (khoá sha). Đây là lần duyệt 1/2, lần 2 là trước khi đăng; kịch bản (cảnh, thẻ, ảnh) chạy tự động từ lời khoá, máy so khớp chữ 100 % (chỉ bỏ qua khoảng trắng / xuống dòng), lệch là chặn (mã 11), không tự sửa lời. Sửa lời sau khi khoá → quay lại bước lời, duyệt lại.
    - **Kho nghiên cứu & kịch bản (`python scripts/setup_tools.py`):** Tự động tải 4 bộ hỗ trợ Bước 1–2 (`last30days`, `TubeLabHQ`, `humanizer`, và 4 mẫu nén ý `fabric`) vào `./tools/`. Kết hợp tham khảo [docs/WINNING_STRUCTURES.md](WINNING_STRUCTURES.md) *(5 khung xương video triệu view thật — **chỉ tham khảo nhịp điệu, không chép nội dung**)*.
    - **Nguyên tắc dùng "tủ đồ nghề":** Chạy hằng ngày đúng bộ lõi (`EnrichLabs`, `last30days`, `TubeLabHQ`, `script_lint.py`, `fetch_logo.py`, `librosa RMS`, `Remotion`, `run_qa.py`). Các công cụ nâng cao (`GSAP`, `Rough.js`, `fabric`...) **chỉ lôi ra khi cần** để giữ gọn ~15 phút/tập.
    - **Soát ảnh tĩnh + MP3 trước khi render MP4 (không phải lần duyệt của Sếp):** Xuất vài khung ảnh tĩnh bằng `remotion still` + 1 file MP3 trộn nhạc để người làm soát trước khi chạy render Full HD đúng 1 lần.
    - **Khái niệm trừu tượng không nhồi ảnh stock:** Số liệu/luật/thuế/hoàn tiền dùng **Biểu đồ cột (`bar_threshold`) · Bảng tính UI (`calcCard`) · Thẻ icon (`split_compare`)**; chỉ dùng ảnh chụp cho đồ vật cụ thể (qua **bài test Che Chữ** — che tiêu đề vẫn đoán đúng nghĩa).
    - **Font & Cân dòng:** Dùng trọn bộ **`Be Vietnam Pro` offline** (`public/fonts/`) + CSS **`textWrap: 'balance'`** trên mọi tiêu đề/phụ đề/mô tả (0 rớt 1 từ lẻ). Logo tối trên thẻ đen tự lót **ô trắng bo góc**.
    - Bắt buộc soi bằng mắt cả **lưới 9 khung (`qc_sheet_9grid.jpg`)** VÀ **ảnh zoom cận cảnh 1:1 mặt linh vật & bảng chữ (`qc_closeup_1x1.jpg`)** trước khi bàn giao.
    - Chốt chặn tự động (`run_qa.py`): tự động báo `FAIL` nếu **trùng ảnh (`≥ 2 lần`)**, **mỏ đơ mở `> 0.28s`**, **cặp mỏ hỏng (`< 350 px`)**, hoặc **dùng dáng `curious` `?` trên câu khẳng định**.
    - **6 cổng ĐẠT/LOẠI chặn FINAL** (`run_qa.py`, `CORE_GATES`): **(1)** kỹ thuật phát sóng (1080×1920, `yuv420p` bt709 đủ 3 thẻ, 48 kHz, −14,5 LUFS ±1) · **(2)** nhép mỏ (≥ 2 nhịp/giây, không đơ mở > 0,28 s) · **(3)** cặp mỏ của dáng dùng trong tập khác nhau ≥ 350 px và chỉ khác ở vùng mỏ · **(4)** dáng khớp câu (`curious` chỉ trên câu hỏi) · **(5)** không trùng ảnh (mỗi ảnh tối đa 1 lần) · **(6)** giọng (lặng giữa câu ≥ 0,15 s; riêng Hải Đăng thêm: không chữ nào cả 2 mô hình Whisper cùng nghe sai) · thêm **nhạc và mức giọng** (mục 7, `G23`). Mọi kiểm khác vẫn chạy nhưng **chỉ cảnh báo** (bảng "kiểm thêm, chỉ cảnh báo" trong `docs/QUY_TRINH_CHUAN.md`).
    - Checker khác maker xem trọn video + tờ `qc/qc_contact_1s.jpg` / `qc_contact_30.jpg` (kèm `qc_closeup_1x1.jpg`) và chấm theo `docs/RUBRIC_CHECKER.md`. Maker không tự chấm.
