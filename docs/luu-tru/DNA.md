> **Lưu trữ 27/12/2026: trang này không còn hiệu lực**, chỉ để tra lịch sử. Quy trình đang dùng: [`docs/QUY_TRINH_CHUAN.md`](../QUY_TRINH_CHUAN.md).

# DNA.md — Dạng video, phong cách chuẩn và luật viết của kênh "Kiến thức Ecom"

Repo này là **bộ DNA**: mang sang máy khác là làm được video cùng dạng, cùng phong cách. Repo **không** chứa lịch sử
các tập (thư mục tập, video, giọng, ảnh đã tải hoặc vẽ cho tập, vòng chấm, log, bộ đệm). Ví dụ mẫu để học cách khai và để test: `examples/mau_v6_chup_anh/`, `examples/mau_v6_dong_goi/`
(khuôn v6), `examples/mau_cu_ga_gio_qua/` (khuôn cu_ga), `examples/mau_cu_ke_anh_mien_phi/`, `examples/mau_cu_ke_quay_banh/` (khuôn cu_ke) và `examples/mau_khuon_cu/` (khuôn cũ). Đó là nội dung bịa, trung tính, không phải tập thật; ảnh kèm hai ví dụ cu_ke, cu_ga lấy từ Wikimedia Commons, giấy phép ở `credits.json`.

Tài liệu nào thắng khi mâu thuẫn: `docs/QUY_TRINH_CHUAN.md` (quy trình) → file này (dạng, phong cách, luật viết) →
`docs/LUONG_MOT_LENH.md` (lệnh một luồng). **Mọi con số (bố cục khuôn mới, giọng, độ dài, màu nhãn, ngưỡng kiểm) lấy từ BẢNG SỐ DUY NHẤT `config/bang_so.json`** (Sếp chốt 22/12/2026); khuôn cũ và cỡ chữ ở `remotion-app/src/design_tokens.json`. Cách dùng khuôn mới: `docs/KHUON_V5.md`.

## 1. Dạng video

| Mục | Chuẩn |
|---|---|
| Khung | Dọc 9:16, 1080×1920, Full HD; h264, yuv420p, màu `bt709`; độ to **-14,5 LUFS** (cổng G6, G7) |
| Bố cục | **18 % đáy (y ≥ 1574) sạch hoàn toàn**: không cú, không bảng, không chữ, không thẻ. Trên thoáng 14 %. Khuôn mới (`"khuon": "v5"`): **B** mặc định (cú cạnh phụ đề), **C** cho ảnh lớn / tương tác (cú trong thẻ), **A** dự phòng (cú giữa, nhỏ) (layout `"sections"`, mỗi phần mở bằng thẻ `header` "01".."04") |
| Độ dài | Ưu tiên **45–60 s**, cần thì dài hơn; trần: video **dưới 120 s**. Không có luật số câu hay số từ mỗi câu (`docs/VIET_LOI.md`) |
| Linh vật | **Cú luật sư** vẽ tay 2D: 12 dáng × 2 trạng thái mỏ = **24 ảnh** ở `remotion-app/public/mascot/` (curious, shocked, pointing, magnifier, eureka, sign, warning, gavel, book, thumbsup, sad, celebrate), cộng các dáng riêng của khuôn v6. Nhép mỏ theo độ to giọng (librosa RMS). **Khuôn v6:** 6 dáng `curious, pointing, shocked, magnifier, eureka, sign` **đã ẩn ở khuôn v6** (Sếp chốt 23/12/2026; ảnh vẫn giữ, chỉ khuôn cũ dùng); dáng dùng được xem `python scripts/khuon6.py bang`. **Khuôn cũ:** dáng khớp nghĩa câu (cổng G5c): khẳng định → pointing (CẤM curious), câu hỏi → curious, đối lập gây sốc → shocked, soi số → magnifier, giải pháp → eureka, kêu gọi bình luận → sign, cảnh báo → warning, chốt luật → gavel, trích luật → book, khuyên làm → thumbsup, lỗ vốn → sad, thành công → celebrate |
| Nền | Giấy kem kẻ ô `#F5F1E8`, **trôi nhẹ** (`bgMotion` trong design tokens) |
| Hộp thẻ | Kem chuyển `#FFF9F0 → #FBEDE6` (gradient 170°), màu nhấn cam đất `#CC6B49` |
| Màu nhãn | 4 màu có nghĩa: **cam đất** = mất tiền / cảnh báo · **xanh dương** = thông tin · **xanh lá** = đã kiểm tra · **vàng** = ví dụ |
| Số đề mục | Mọi số đề mục `01, 02, 03, 04` cùng **1 màu nhấn `#CC6B49`** (code: `C.accent` trong `HeaderCardView`). Không dùng `#E0532C` của tài liệu dhn0907, không mỗi số một màu |
| Chữ | **Be Vietnam Pro** (`remotion-app/public/fonts/`, giấy phép OFL). Cỡ chữ chỉ lấy từ design tokens (thân ≥ 34, nhãn ≥ 30), không viết số `fontSize` thẳng trong TSX (cổng G2_fonts) |
| Chuyển động | Thẻ dựng dần theo chữ đang đọc (`"at"` neo vào chữ trong giọng). Rung/giật chỉ **1–2 lần mỗi video**, không tính cú gõ búa. Vùng thẻ không đứng yên quá 1,5 s |
| Âm thanh | Giọng chính **Quoc Thinh** (ElevenLabs), đọc cả bài một lượt, tăng tốc 10 % ([`GIONG_DOC.md`](../GIONG_DOC.md)). Dự phòng **VieNeu "Hải Đăng"**, **nhịp chuẩn**: từng câu chỉnh về **4,46 tiếng/giây**, trần **4,5**, **1 phiên đọc cho cả tập** (không chia câu ra nhiều tiến trình), nghỉ **0,22 s** giữa câu trong mục, **0,52 s** khi sang mục; trong câu chỉ nghỉ ở dấu phẩy, hai chấm (0,1–0,27 s). Nhạc **chỉ lấy trong kho 10 bài (`assets/kho/nhac.json`)**, 1 bài và 1 đoạn/tập khớp không khí, không có bài mặc định (file mp3 ngoài git, `scripts/nhac.py`), khoá **-14 dB dưới giọng** (= 20 % âm lượng giọng), giữ đều. Không tự tải nhạc lạ. SFX CC0 ở `public/sfx/` theo nghĩa câu |
| Hình minh hoạ | Ưu tiên **ảnh thật / logo thật**. Câu nhắc tên sàn, ứng dụng, công cụ, cơ quan: **ảnh màn hình hoặc trang chính thức trước**, rồi mới tới kho, ảnh kho, ảnh AI (27/12/2026, `config/noi_chinh_thuc.json`). Mỗi tập nên có từ 4 hình thật (chỉ nhắc, `scripts/dem_hinh.py`). Câu khác, thứ tự nguồn: kho kênh → Pixabay/Pexels → web chính thức (`webSrc`, bắt buộc ghi giấy phép) / Wikimedia (CC0, CC BY) → ảnh AI (9router, tối đa 10/tập). `subject` của ô ảnh chỉ ghi **1 vật chính**. Khái niệm trừu tượng (thuế, phí, tỉ lệ, luật) dùng **biểu đồ / bảng / thẻ icon**, không dùng ảnh stock. 0 người, 0 bàn tay, 0 chữ tiếng Anh, 0 watermark |
| Logo | Logo thật lấy bằng `scripts/fetch_logo.py`, **commit** vào `remotion-app/public/logos/` cùng `credits.json` |
| CTA | Mời vào nhóm ở bình luận. Không đọc tên nhóm. Không hiện số tim bịa (chỉ hiện khi file cảnh khai `heartTarget` thật) |

## 2. Lời thuyết minh

**Cách viết lời chỉ nằm ở [`docs/VIET_LOI.md`](../VIET_LOI.md)** (Sếp chốt 26/12/2026, thay toàn bộ luật viết cũ ở mục này). Các điều dưới đây là luật nội dung và luật khoá, không phải luật hành văn.

1. **Đúng nguồn:** chỉ nói ý đã kiểm trên nguồn chính thức, soát cả phí ẩn; không bịa số ở đâu, kể cả số trên màn hình. Hạn chót và ngưỡng của luật đọc đúng, không làm tròn.
   Tin, luật, chính sách nói rõ đang là đề xuất hay đã áp dụng, từ ngày nào.
2. **Không hướng dẫn lách** (mượn giấy tờ, tài khoản ảo, shop phụ, IP giả).
3. **Lời mời vào nhóm** chỉ hứa điều nhóm có thật (`config/chu_de.json`, mục `nhom_co_gi`), không đọc tên nhóm.
4. **Caption** (Sếp chốt 27/12/2026): 1–2 câu ngắn, viết như nói với bạn bán hàng. Tập cảnh báo thì nhắc nhau coi chừng; tập chỉ cách làm hay công cụ thì nói lợi ích, không cảnh báo. Câu hỏi hay câu khẳng định, có emoji hay không đều được. Dòng trống, rồi đúng 5 hashtag, luôn có #kienthucecom. Không kêu gọi, không xưng "mình", phần chữ tối đa 160 ký tự (`config/bang_so.json` mục `caption`). *(Khâu 6, bàn giao. Luồng chưa tự viết caption; người bàn giao viết theo luật này.)*

**Lời trước, kịch bản sau** (item 37, Sếp chốt 20/12/2026): lời viết và duyệt xong mới chia cảnh, thẻ, ảnh.

1. Máy mở từng link của thẻ nghiên cứu, tìm đoạn trích trên trang (`scripts/kiem_nguon.py`). Link trang chủ không tính là nguồn. Không khớp thì tra lại 1 lượt, vẫn không được thì sự thật đó
   chuyển sang mục "không được nói". Trang chặn máy đọc: ghi "không mở được", để bước đối chiếu quyết.
2. Viết, soát C0, đối chiếu nguồn, nghe thử: `docs/VIET_LOI.md` mục "Máy làm gì". Ra `episodes/<id>/narration.md`, **dừng chờ Sếp duyệt lời** (lần duyệt 1/2; lần 2 là trước khi đăng).
3. Sếp duyệt → `make_episode.py --id <id> --approve-narration --by '<tên>'` ghi sha của lời vào `narration.lock.json`.
4. Kịch bản (chia câu/cảnh, thẻ, ảnh, hiệu ứng) chạy tự động từ lời đã khoá. Máy so khớp chữ 100 % với lời khoá (chỉ bỏ qua
   khoảng trắng và xuống dòng); lệch là chặn, không tự sửa lời. C0 nhẹ bằng máy: số trên thẻ phải có nguồn. Asset do máy tự kiểm, không chờ duyệt.
5. Sửa lời sau khi khoá (trong `narration.md` hoặc `narration.json`) thì khoá mất hiệu lực: soát lại và Sếp duyệt lại.
6. **Ngay trước khi đăng:** `make_episode.py --id <id> --kiem-truoc-dang` mở lại nguồn và cho Opus tra lại lời đã khoá, chỉ báo ĐẠT hoặc CÓ THAY ĐỔI, không sửa lời.

## 3. Luồng model và giới hạn

Bảng dưới là model chính. Dự phòng từng bước (Sếp chốt 24/12/2026): `config/model_buoc.json`, luật ở `docs/MODEL_DU_PHONG.md`.

| Bước | Model | Ghi chú |
|---|---|---|
| Nghiên cứu, C0 soát kịch bản, chấm K5 | **Neon Med** (`gemini-4-neon-medium` qua CLI `agy`) | Biến: `VH_NEON_MODEL_RESEARCH`, `VH_NEON_MODEL_C0`, `VH_NEON_MODEL_QC`. QC đạt khi **≥ 85 điểm, 0 lỗi chặn và mở đầu ≥ 7/10**, tối đa **3 lần chấm**. C0 tối đa 3 vòng |
| Viết lời thuyết minh, đối chiếu số liệu trong lời (có web), sửa lời theo C0, viết kịch bản từ lời khoá, mọi khâu sửa (dry_fix, gate_fix, qc_fix) | **Opus 5.6 Med** (`claude -p --model opus --effort medium`) | **Không dùng Sonnet** ở bất kỳ khâu nào (`call_opus` từ chối model "sonnet") |
| Kiểm ảnh | **Neon Med**, quá 85 % hạn mức thì Opus 5.6 Med | Hết cả hai: dừng, báo Sếp |
| Ảnh AI | 9router (`gpt-image-2.6-sunburst`, chất lượng medium) | Vẽ song song `VH_IMG_AI_PAR` (mặc định 6) |
| Giọng, chép lời | ElevenLabs, dự phòng VieNeu (MPS), mlx-whisper large-v3-turbo + faster-whisper medium | 1 tiến trình ôm VieNeu một lúc trên máy (`proc_slot.giu_giong`), giọng chính gọi qua mạng nên không cần khoá; giọng dự phòng 1 tập đọc liền 1 phiên (`proc_slot "voice"`) |
| Render | Remotion 4 | 1 tập render một lúc (`VH_RENDER_SLOTS`); mỗi tập thư mục riêng `outputs/<id>/_active/` |

**Không có trần tiền** (Sếp bỏ 24/12/2026): luồng không tự dừng vì tiền, nhưng báo cáo vẫn ghi đủ chi phí từng bước. Ai đặt `VH_CAP_USD` thì vẫn có hiệu lực.
Giới hạn còn giữ (chất lượng và chống chạy lặp, `config/bang_so.json` mục `gioi_han`): 90 phút luồng, 3 vòng C0, 3 lần QC, 2 lượt sửa theo cổng máy, 10 ảnh AI, trên nửa là ảnh thật. Vượt thì luồng dừng.
Khi lời đã khoá (có `script_sha` đã duyệt), lỗi chỉ sửa được bằng đổi lời **không** tốn lượt sửa: luồng ghi vào báo cáo
mục "lời đã khoá, chỉ báo cho Sếp".

## 4. Cổng kiểm (chặn FINAL)

6 cổng ĐẠT/LOẠI (kỹ thuật phát sóng, nhép mỏ, cặp mỏ, dáng khớp câu, không trùng ảnh, giọng: chỗ nghỉ, Hải Đăng thêm đúng chữ) cùng các cổng G1–G20
của `scripts/run_qa.py`. Chi tiết ở `docs/QUY_TRINH_CHUAN.md` mục 3 và `docs/RUBRIC_CHECKER.md` (rubric Neon chấm).

## 5. Quy trình M4 mới (item 47, Sếp chốt 21/12/2026)

Lời Sếp dặn trong luồng hiện tại thắng tài liệu dhn0907. Giữ nguyên bộ cú 24 ảnh mỏ, phong cách, nền giấy kem, màu nhấn
`#CC6B49`, giọng Quoc Thinh (dự phòng Hải Đăng); nhép mỏ librosa RMS (không Rhubarb). Mọi khâu viết và sửa dùng **Opus 5.6 Med**, không Sonnet.
Chọn chủ đề là Sếp giao đề bài, không tính vào 2 lần duyệt.
Sếp duyệt đúng 2 lần: **duyệt lời** (khoá lời) và **duyệt trước khi đăng** (chốt 23/12/2026); áp cho mọi tập, kể cả tập Đỏ.

### 5.1 Luồng

| # | Bước | Model / công cụ | Dừng / cổng |
|---|---|---|---|
| 1 | Gom ~30 chuyện, đo Trends + YouTube, kiểm link | Neon Med + máy (`topics.py`) | — |
| 2 | 7 cửa, chấm 100, trình tối đa 5 | Opus 5.6 Med + máy cộng điểm | Sếp chọn chủ đề (giao đề bài) |
| 3 | Viết lời thuyết minh một mạch, phiên mới, đề ngắn (`docs/VIET_LOI.md`) | Opus 5.6 Med | — |
| 4 | Đọc lại cả bài đúng một lượt; danh sách từ sáo chỉ để nhắc | Opus 5.6 Med | — |
| 5 | **Lớp LỜI**: C0 cùng lúc Opus Med tự tra lại số liệu, tối đa 3 vòng; xong thì một lượt nghe thử như người xem (chỉ ghi vào bảng) | Neon Med + Opus 5.6 Med | trượt 3 vòng → báo Sếp |
| 6 | **Sếp duyệt lời** → khoá sha (lần duyệt 1/2) | người | chờ duyệt |
| 7 | Máy viết kịch bản (chia cảnh, thẻ, ảnh, hiệu ứng) khớp lời khoá 100 % | Opus 5.6 Med | lệch 1 chữ → chặn |
| 7b | Khuôn v6: tạo asset theo tập, xuất tờ asset để xem lại | máy tự kiểm (`asset_tap.py`) | đạt → chạy tiếp, không chờ duyệt; trượt → dừng |
| 8 | Giọng + ảnh + dựng (render Remotion, nhạc 1 bài trong kho 10 bài) | ElevenLabs (dự phòng VieNeu), mlx-whisper, Remotion | — |
| 9 | **Lớp MÁY**: cổng G1–G20 + `run_qa.py` (một lượt, một báo cáo `qa_report.json`) | máy | trượt → Opus Med sửa, tối đa 2 lượt |
| 10 | **Lớp CHẤM CUỐI**: Neon Med chấm video ≥ 85, 0 lỗi chặn, mở đầu ≥ 7/10, tối đa 3 lần | Neon Med | trượt 3 lần → báo Sếp |
| 11 | **Sếp duyệt trước khi đăng** (lần duyệt 2/2) | người | chờ duyệt |
| 12 | Kiểm lại nguồn (`--kiem-truoc-dang`), rồi **đăng Facebook Reels** (gói đăng, mục 5.4) | máy + Opus Med / người | có thay đổi → báo Sếp |
| 13 | Sau 48 giờ ghi số liệu: `scripts/so_lieu.py ghi <id> …` (người gõ, máy không vào Facebook) | người | — |

### 5.2 Ba lớp kiểm (thay mọi lượt kiểm lẻ trước đây)

- **Lớp LỜI** = C0, chỉ chặn năm lỗi: không có nguồn hoặc lệch nguồn, bịa trải nghiệm hay con số, người mới nghe không hiểu, hai câu đầu vòng vo,
  lời mời hứa điều không có thật. Độ dài từ 120 giây do máy chặn. Không chấm văn phong (`docs/VIET_LOI.md`).
- **Đối chiếu độc lập** = Opus tự tra từng câu có số liệu, luật, hạn chót, ngưỡng; kết quả và link nằm trong `narration.md`. Sửa câu nào chỉ tra lại câu đó.
- **Lớp MÁY** = cổng G1–G20 của `scripts/run_qa.py` chạy một lượt, một báo cáo; lỗi chặn giữ nguyên như mục 4.
- **Lớp CHẤM CUỐI** = Neon Med chấm video theo `docs/RUBRIC_CHECKER.md`: ≥ 85 điểm, 0 lỗi chặn, mở đầu ≥ 7/10, tối đa 3 lần. Mở đầu, nhịp giữa bài và lời mời phải có bằng chứng kèm giây.

### 5.3 Công cụ

- **Không nạp skill hay kho mẫu câu nào vào đề viết lời** (Sếp chốt 26/12/2026); chỉ có một bài mẫu để nghe giọng, xem `docs/VIET_LOI.md`.
- **Không dùng** `video-talkcraft` (giấy phép PolyForm Noncommercial) và `animation-reverse-engineering` (không có giấy phép).
- Chép lời: giữ **mlx-whisper** làm chính; **faster-whisper chỉ dự phòng** (khi mlx nghe lệch hoặc không chạy được).
- Ảnh kho: `scripts/fetch_media.py` có Pexels, Pixabay và **Openverse** (CC, không cần khoá; dùng sau Pixabay).
- Nhạc: chỉ các bài trong kho `assets/kho/nhac.json`, 20 % giọng như luật cũ.
- **Hiệu ứng đặc biệt**: lấy logic chuyển động từ `docs/fx-samples/` khi cần (bảng mã `docs/KHO_HIEU_UNG_DUYET.md`, đổi màu
  sang `#CC6B49` + nền kem), **2–3 hiệu ứng lớn/video**; cú tương tác với thẻ tính riêng, không nằm trong 2–3 cái này. Không dùng #4 Cọ mực, #5 Rung vẽ tay 12 fps; Wave 4 chỉ khi Sếp yêu cầu.

### 5.4 Gói đăng Facebook Reels (bước 12)

- **Chữ to ở giây 0** (mở vòng tò mò, không lặp nguyên văn lời đọc), đọc được khi tắt tiếng.
- **Ảnh bìa** (khung dọc, chữ to, cùng màu kênh).
- **Comment ghim** có link group.
- **CTA mời vào group** ở cuối video, không đặt trong caption (không đọc tên nhóm trong lời).
- Caption ngắn theo loại chuyện của tập + 5 hashtag, luôn có #kienthucecom (mục 2, luật 4).

Chưa làm trong code (để sau, cần PR riêng): gộp code kiểm thành 1 lượt, chuyển thư mục xuất sang `data/<mã>/<Ma_viec>/`,
cổng PySceneDetect, rembg, component hoá `docs/fx-samples/`.
