# DNA.md — Dạng video, phong cách chuẩn và luật viết của kênh "Kiến thức Ecom"

Repo này là **bộ DNA**: mang sang máy khác là làm được video cùng dạng, cùng phong cách. Repo **không** chứa lịch sử
các tập (thư mục tập, video, giọng, ảnh đã tải hoặc vẽ cho tập, vòng chấm, log, bộ đệm). Ví dụ mẫu để học cách khai và để test: `examples/mau_v6_chup_anh/`, `examples/mau_v6_dong_goi/`
(khuôn v6), `examples/mau_cu_ga_gio_qua/` (khuôn cu_ga), `examples/mau_cu_ke_quay_banh/` (khuôn cu_ke) và `examples/mau_khuon_cu/` (khuôn cũ). Đó là nội dung bịa, trung tính, không phải tập thật, không có media.

Tài liệu nào thắng khi mâu thuẫn: `docs/QUY_TRINH_CHUAN.md` (quy trình) → file này (dạng, phong cách, luật viết) →
`docs/LUONG_MOT_LENH.md` (lệnh một luồng). **Mọi con số (bố cục khuôn mới, giọng, độ dài, màu nhãn, ngưỡng kiểm) lấy từ BẢNG SỐ DUY NHẤT `config/bang_so.json`** (Sếp chốt 22/12/2026); khuôn cũ và cỡ chữ ở `remotion-app/src/design_tokens.json`. Cách dùng khuôn mới: `docs/KHUON_V5.md`.

## 1. Dạng video

| Mục | Chuẩn |
|---|---|
| Khung | Dọc 9:16, 1080×1920, Full HD; h264, yuv420p, màu `bt709`; độ to **-14,5 LUFS** (cổng G6, G7) |
| Bố cục | **18 % đáy (y ≥ 1574) sạch hoàn toàn**: không cú, không bảng, không chữ, không thẻ. Trên thoáng 14 %. Khuôn mới (`"khuon": "v5"`): **B** mặc định (cú cạnh phụ đề), **C** cho ảnh lớn / tương tác (cú trong thẻ), **A** dự phòng (cú giữa, nhỏ) (layout `"sections"`, mỗi phần mở bằng thẻ `header` "01".."04") |
| Độ dài | Ưu tiên **45–60 s**, **15–20 câu**; trần: video **dưới 120 s**. Mỗi câu **7–12 từ**, trung bình 10–12 từ (câu CTA cuối ≤ 14), 1 ý chính/câu. Khi nào được dài hơn 60 s: luật 9 |
| Linh vật | **Cú luật sư** vẽ tay 2D: 12 dáng × 2 trạng thái mỏ = **24 ảnh** ở `remotion-app/public/mascot/` (curious, shocked, pointing, magnifier, eureka, sign, warning, gavel, book, thumbsup, sad, celebrate), cộng các dáng riêng của khuôn v6. Nhép mỏ theo độ to giọng (librosa RMS). **Khuôn v6:** 6 dáng `curious, pointing, shocked, magnifier, eureka, sign` **đã ẩn ở khuôn v6** (Sếp chốt 23/12/2026; ảnh vẫn giữ, chỉ khuôn cũ dùng); dáng dùng được xem `python scripts/khuon6.py bang`. **Khuôn cũ:** dáng khớp nghĩa câu (cổng G5c): khẳng định → pointing (CẤM curious), câu hỏi → curious, đối lập gây sốc → shocked, soi số → magnifier, giải pháp → eureka, kêu gọi bình luận → sign, cảnh báo → warning, chốt luật → gavel, trích luật → book, khuyên làm → thumbsup, lỗ vốn → sad, thành công → celebrate |
| Nền | Giấy kem kẻ ô `#F5F1E8`, **trôi nhẹ** (`bgMotion` trong design tokens) |
| Hộp thẻ | Kem chuyển `#FFF9F0 → #FBEDE6` (gradient 170°), màu nhấn cam đất `#CC6B49` |
| Màu nhãn | 4 màu có nghĩa: **cam đất** = mất tiền / cảnh báo · **xanh dương** = thông tin · **xanh lá** = đã kiểm tra · **vàng** = ví dụ |
| Số đề mục | Mọi số đề mục `01, 02, 03, 04` cùng **1 màu nhấn `#CC6B49`** (code: `C.accent` trong `HeaderCardView`). Không dùng `#E0532C` của tài liệu dhn0907, không mỗi số một màu |
| Chữ | **Be Vietnam Pro** (`remotion-app/public/fonts/`, giấy phép OFL). Cỡ chữ chỉ lấy từ design tokens (thân ≥ 34, nhãn ≥ 30), không viết số `fontSize` thẳng trong TSX (cổng G2_fonts) |
| Chuyển động | Thẻ dựng dần theo chữ đang đọc (`"at"` neo vào chữ trong giọng). Rung/giật chỉ **1–2 lần mỗi video**. Vùng thẻ không đứng yên quá 1,5 s |
| Âm thanh | Giọng chính **Quoc Thinh** (ElevenLabs), đọc cả bài một lượt, tăng tốc 10 % ([`GIONG_DOC.md`](GIONG_DOC.md)). Dự phòng **VieNeu "Hải Đăng"**, **nhịp chuẩn**: từng câu chỉnh về **4,46 tiếng/giây**, trần **4,5**, **1 phiên đọc cho cả tập** (không chia câu ra nhiều tiến trình), nghỉ **0,22 s** giữa câu trong mục, **0,52 s** khi sang mục; trong câu chỉ nghỉ ở dấu phẩy, hai chấm (0,1–0,27 s). Nhạc **chỉ lấy trong kho 10 bài (`assets/kho/nhac.json`)**, 1 bài và 1 đoạn/tập khớp không khí, không có bài mặc định (file mp3 ngoài git, `scripts/nhac.py`), khoá **-14 dB dưới giọng** (= 20 % âm lượng giọng), giữ đều. Không tự tải nhạc lạ. SFX CC0 ở `public/sfx/` theo nghĩa câu |
| Hình minh hoạ | Ưu tiên **ảnh thật / logo thật**. Thứ tự nguồn: kho kênh → Pixabay/Pexels → web chính thức (`webSrc`, bắt buộc ghi giấy phép) / Wikimedia (CC0, CC BY) → ảnh AI (9router, tối đa 10/tập). `subject` của ô ảnh chỉ ghi **1 vật chính**. Khái niệm trừu tượng (thuế, phí, tỉ lệ, luật) dùng **biểu đồ / bảng / thẻ icon**, không dùng ảnh stock. 0 người, 0 bàn tay, 0 chữ tiếng Anh, 0 watermark |
| Logo | Logo thật lấy bằng `scripts/fetch_logo.py`, **commit** vào `remotion-app/public/logos/` cùng `credits.json` |
| CTA | Mời vào nhóm ở bình luận. Không đọc tên nhóm. Không hiện số tim bịa (chỉ hiện khi file cảnh khai `heartTarget` thật) |

## 2. Luật viết kịch bản (Sếp duyệt 20/12/2026, sửa 23/12 và 24/12/2026)

Các luật này nằm trong prompt người viết (`WRITER_STATIC` trong `scripts/make_episode.py`) và trong prompt C0 (`C0_FORMAT`).

1. Câu 1 nghe riêng là hiểu ngay chuyện gì, viết như câu nói. Không bắt buộc là câu hỏi. Câu 2 trả lời ngay hoặc lật điều người xem tưởng. Mỗi tập **1 thân bài + 3 bản mở đầu khác kiểu**, Sếp chọn 1; trùng kiểu với tập trước cũng được (Sếp bỏ luật khác 3 tập gần nhất 24/12/2026). 8 kiểu (`cau_hoi` · `hieu_lam` · `con_so` · `tinh_huong` · `so_sanh` · `ke_chuyen` · `sai_lam` · `ket_qua_truoc`), mô tả ở `config/bang_so.json` mục `mo_dau`. Kể chuyện là chuyện minh hoạ, không nói hay ám chỉ là chuyện có thật.
2. Nói như người thật, xưng "bạn", khẩu ngữ (nhé, luôn, cỡ, tầm). Cấm mở câu "Bước một:", "Ví dụ:", "Thực tế,"; cấm định nghĩa kiểu sách, liệt kê kiểu thẻ. Được dùng "nhưng" ở chỗ lật ý, kể cả đầu câu; không lặp nhiều.
3. Giải thích thuật ngữ bằng việc người xem phải làm, không định nghĩa.
4. Mạch theo thứ tự làm thật, nối tự nhiên ("Đầu tiên…", "Xong thì…", "Có đơn thì…", "Nên…").
5. Tiền ví dụ, phí, tỉ lệ nói tròn, dễ nhớ, quy ra tiền thật; số chi tiết để trên màn hình / caption. Hạn chót và ngưỡng của luật thì đọc đúng, không làm tròn.
6. Chỉ nói ý đã kiểm trên nguồn chính thức, soát cả phí ẩn; không bịa số ở đâu, kể cả số trên màn hình.
7. Rủi ro nói nhẹ mà cụ thể, không doạ.
8. Lời mời cuối tối đa 2 câu: vào nhóm ở bình luận, nơi có nhiều cao thủ giải đáp. Mỗi tập một câu khác, không đọc tên nhóm, không buộc nhắc thuế hay LLC.
9. Nhắm 45–60 giây, 15–20 câu, mỗi câu 7–12 từ (trung bình 10–12), 1 ý chính. **Dài hơn 60 giây** (mọi khuôn, Sếp chốt 26/12/2026): chỉ khi nội dung cần,
   cắt đi thì người xem hiểu sai hoặc không làm theo được. Không phải khai gì, máy chỉ nhắc. Video thật phải **dưới 120 giây**, từ 120 giây trở lên thì máy
   chặn; nên giữ lời ước dưới 115 giây. Số câu tăng theo độ dài: 27–32 câu cho 90 giây, 39–44 câu khi sát trần; cứ 20–25 giây có một câu giữ người xem.
   Ôm nhiều ý thì tách tập.
10. Không hướng dẫn lách (mượn giấy tờ, tài khoản ảo, shop phụ, IP giả).
11. Caption: 1 câu hỏi gây tò mò, nêu điều nghịch lý của chủ đề chính (không lấy ý phụ), 1 emoji cuối câu; dòng trống; đúng 5 hashtag, 4 tag theo chủ đề và luôn có #kienthucecom. Không CTA, không giải thích hay lộ đáp án, không xưng "mình", không văn phong AI. Khung câu: "<việc người bán đã làm đúng>, sao vẫn <kết quả ngược ý>? 🤔". *(Khâu 6, bàn giao. Luồng chưa tự viết caption; người bàn giao viết theo luật này.)*

12. Tin, luật, chính sách: nói rõ đang là đề xuất hay đã áp dụng, và từ ngày nào.
13. Thứ tự cuối bài: **câu tóm ý** (khuôn v6: cú có một trò ở câu này; búa đã gõ ở đầu video) → **câu gợi một trường hợp riêng** của đúng chuyện vừa nói để người xem muốn hỏi, ví dụ "Vừa bán Shopee vừa nhận tiền nước ngoài thì tính thế nào?" → **lời mời** vào nhóm. Không kết bằng gõ số hay gõ từ khoá.
14. **Giữ người xem:** quanh giây 20–25 bắt buộc có 1 câu mang tin mới hoặc lật ý (bài dài thì cứ 20–25 giây một câu). Không phải câu đệm, không úp mở giả ("còn thiếu một thứ"). Người viết khai ở `giu`, máy ước mốc giây, C0 chấm ở cổng G7.
15. **Hứa thì trả lời:** điều câu mở đầu hỏi, hứa hay úp mở phải được trả lời rõ trong thân bài (cổng G8).
16. **Không văn AI, cả lời lẫn caption** (mọi khuôn, Sếp chốt 26/12/2026). Cách thử: đọc to từng câu, hỏi "ngồi cà phê kể cho bạn thì có nói y vậy không?". Từ nào làm ra vẻ thú nhận,
    hé lộ, gây kịch tính mà bỏ đi câu vẫn đủ ý thì bỏ; dùng động từ thường: kể, nói, chỉ, quên. Danh sách từ chỉ nằm ở `config/ai_style_patterns.json`, thêm từ = thêm 1 dòng.
    Điều phải hiểu nghĩa mới thấy (úp mở giả, câu chốt đối xứng quá đẹp, gượng dễ thương, tên công cụ lạ ném ra trước, câu hỏi cuối nhảy chuyện khác, câu nhồi hai ý) là lời dặn cho
    người viết và bước lọc, ghi ở `scripts/ai_style.py` (`NGHIA`, `NGHIA_LOI`). Mức `nhac` chỉ nhắc, bước lọc quyết theo nghĩa; mức `chan` thì lời chưa duyệt không được trình khi còn cụm đó, trừ khi câu đang nói nghĩa thường (khai thuế). Lời Sếp đã duyệt
    thì chỉ nhắc, máy không tự đổi chữ. Soát gói đăng bài: `python scripts/ai_style.py outputs/<id>/PUBLISH.md`.

C0 đánh **trượt** câu vi phạm luật 1, 6, 8, 10, 14, 15, câu nói đề xuất như thể đã áp dụng (luật 12), và hạn chót hay ngưỡng luật nói lệch nguồn (luật 5).
Câu Sếp đã duyệt thì C0 không đề nghị viết lại; nếu câu đó phạm lỗi chặn thì luồng dừng báo Sếp. Vi phạm luật 2–4, 7, 13 và phần còn lại của 5, 12 chỉ được ghi vào `issues` để sửa, không đánh trượt.
**Luôn có bước lọc văn phong AI trước C0** (`scripts/ai_style.py` + `config/ai_style_patterns.json`). Lời chỉ khoá sau bước này.

**Lời thuyết minh trước, kịch bản sau** (item 37, Sếp chốt 20/12/2026). Các luật trên áp vào **lời thuyết minh** — bước viết
riêng, trước khi có cảnh, thẻ hay ảnh:

0. Trước khi viết: máy mở từng link của thẻ nghiên cứu, tìm đoạn trích trên trang (`scripts/kiem_nguon.py`). Link trang chủ không tính là nguồn. Không khớp thì
   Neon tra lại 1 lượt, vẫn không được thì sự thật đó chuyển sang mục "không được nói". Trang chặn máy đọc: ghi "không mở được", để bước đối chiếu quyết.
1. Opus 5.6 Med viết 1 thân bài + 3 bản mở đầu, đọc liền mạch hook → thân → lời mời, kèm nguồn (mã `research.json`) cho từng số liệu
   (`episodes/<id>/narration.json`; prompt `NARRATION_STATIC` dùng chung khối luật `WRITING_RULES` với người viết kịch bản).
2. Lint máy (7–12 từ/câu, câu cuối ≤ 14, 3 phần đúng thứ tự, lời mời ≤ 2 câu và khác tập trước, ước tính dưới 120 s (quá 60 s thì nhắc), từ giọng không đọc được, số
   trong bảng nguồn phải có trong `research.json`) → lọc văn phong AI → **Neon Med C0 trên lời**, chạy cùng lúc với
   **đối chiếu độc lập** (`scripts/doi_chieu.py`: Opus Med có công cụ web tự tra số liệu, điều luật, hạn chót, ngưỡng trong lời ở nguồn gốc, không được xem
   kết luận của Neon). Sai hoặc không xác nhận được là chặn. Cả hai dùng chung ≤ 3 vòng, Opus Med sửa giữa vòng.
   Rồi tới **cổng người xem** (`scripts/nguoi_xem.py`, mọi khuôn, luật ở `docs/LUONG_MOT_LENH.md`): máy đóng vai khán giả đọc thử; tối đa 3 vòng, vẫn chưa qua thì cứ trình Sếp kèm điểm thật và câu yếu.
3. `episodes/<id>/narration.md` (3 bản mở đầu và bản khuyên dùng, lời đọc liền, từng câu, nguồn, kết quả đối chiếu kèm link, thời lượng ước tính, C0, chi phí) → **dừng chờ Sếp duyệt lời**.
   Đây là lần duyệt 1 trong đúng 2 lần của Sếp; lần 2 là trước khi đăng.
4. Sếp duyệt → `make_episode.py --id <id> --approve-narration --hook 1|2|3 --by '<tên>'` (bỏ `--hook` thì lấy bản khuyên dùng) ghi sha của lời đã ghép bản được chọn vào `narration.lock.json`.
5. Kịch bản (chia câu/cảnh, thẻ, ảnh, hiệu ứng) chạy tự động từ lời đã khoá. Máy so khớp chữ 100 % với lời khoá (chỉ bỏ qua
   khoảng trắng và xuống dòng); lệch là chặn, không tự sửa lời. C0 nhẹ bằng máy: số trên thẻ phải có nguồn. Rồi tới giọng, ảnh,
   render, chấm như cũ. Asset do máy tự kiểm, không chờ duyệt.
6. Sửa lời sau khi khoá (trong `narration.md` hoặc `narration.json`) thì khoá mất hiệu lực: quay lại bước 2 và Sếp duyệt lại. Sếp tự viết hoặc sửa tay câu mở đầu thì lời chỉ còn đúng 1 bản, không ép có 3.
7. **Ngay trước khi đăng:** `make_episode.py --id <id> --kiem-truoc-dang` mở lại nguồn và cho Opus tra lại lời đã khoá, chỉ báo ĐẠT hoặc CÓ THAY ĐỔI, không sửa lời.

Khán giả: lõi là người Việt bán ra quốc tế (Amazon, Etsy, Shopify, TikTok Shop US, POD, dropship), game/app, SaaS, Mỹ là chính; được mở sang chủ đề
trong nước nhiều người quan tâm. Ví dụ, sàn và tiền theo đúng khán giả của từng chủ đề: chuyện trong nước thì dùng Shopee, TikTok Shop Việt Nam, tiền
đồng. Nguồn chung cho mọi bước: `config/chu_de.json`.

## 3. Luồng model và giới hạn

Bảng dưới là model chính. Dự phòng từng bước (Sếp chốt 24/12/2026): `config/model_buoc.json`, luật ở `docs/MODEL_DU_PHONG.md`.

| Bước | Model | Ghi chú |
|---|---|---|
| Nghiên cứu, C0 soát kịch bản, chấm K5 | **Neon Med** (`gemini-4-neon-medium` qua CLI `agy`) | Biến: `VH_NEON_MODEL_RESEARCH`, `VH_NEON_MODEL_C0`, `VH_NEON_MODEL_QC`. QC đạt khi **≥ 85 điểm, 0 lỗi chặn và mở đầu ≥ 7/10**, tối đa **3 lần chấm**. C0 tối đa 3 vòng |
| Viết lời thuyết minh, đối chiếu số liệu trong lời (có web), sửa lời theo C0, viết kịch bản từ lời khoá, lọc văn phong AI, mọi khâu sửa (dry_fix, gate_fix, qc_fix) | **Opus 5.6 Med** (`claude -p --model opus --effort medium`) | **Không dùng Sonnet** ở bất kỳ khâu nào (`call_opus` từ chối model "sonnet") |
| Kiểm ảnh | **Neon Med**, quá 85 % hạn mức thì Opus 5.6 Med | Hết cả hai: dừng, báo Sếp |
| Ảnh AI | 9router (`gpt-image-2.6-sunburst`, chất lượng medium) | Vẽ song song `VH_IMG_AI_PAR` (mặc định 6) |
| Giọng, chép lời | ElevenLabs, dự phòng VieNeu (MPS), mlx-whisper large-v3-turbo + faster-whisper medium | 1 tiến trình VieNeu một lúc trên máy (`proc_slot "tts"`); giọng 1 tập đọc liền 1 phiên (`proc_slot "voice"`) |
| Render | Remotion 4 | 1 tập render một lúc (`VH_RENDER_SLOTS`); mỗi tập thư mục riêng `outputs/<id>/_active/` |

**Không có trần tiền** (Sếp bỏ 24/12/2026): luồng không tự dừng vì tiền, nhưng báo cáo vẫn ghi đủ chi phí từng bước. Ai đặt `VH_CAP_USD` thì vẫn có hiệu lực.
Giới hạn còn giữ (chất lượng và chống chạy lặp, `config/bang_so.json` mục `gioi_han`): 90 phút luồng, 3 vòng C0, 3 vòng người xem (mục `nguoi_xem`), 3 lần QC, 2 lượt sửa theo cổng máy, 10 ảnh AI, trên nửa là ảnh thật. Vượt thì luồng dừng.
Khi lời đã khoá (có `script_sha` đã duyệt), lỗi chỉ sửa được bằng đổi lời **không** tốn lượt sửa: luồng ghi vào báo cáo
mục "lời đã khoá, chỉ báo cho Sếp".

## 4. Cổng kiểm (chặn FINAL)

6 cổng ĐẠT/LOẠI (kỹ thuật phát sóng, nhép mỏ, cặp mỏ, dáng khớp câu, không trùng ảnh, giọng đúng chữ) cùng các cổng G1–G20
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
| 3 | Viết lời thuyết minh: **1 thân bài + 3 bản mở đầu** khác kiểu (8 kiểu, trích skill viral-hooks) | Opus 5.6 Med | — |
| 4 | Lọc văn phong AI (skill humanizer + `config/ai_style_patterns.json`) | máy + Opus 5.6 Med | — |
| 5 | **Lớp LỜI**: C0 + 8 cổng G1–G8 cho cả 3 bản trong **một lượt** Neon Med, cùng lúc Opus Med tự tra lại số liệu; tối đa 3 vòng (Opus Med sửa giữa vòng) | Neon Med + Opus 5.6 Med | trượt 3 vòng → báo Sếp |
| 5b | **Cổng người xem**: mỗi bản mở đầu 1 phiên mới. Qua khi khán giả của tập từ 7/10, không còn câu bị chê chưa xử lý, kể lại đúng chuyện; cần ít nhất 1 bản qua | Neon Med (hết thì Opus 5.6 Med) | chưa qua → sửa, C0 và đối chiếu lại, tối đa 3 vòng → vẫn trình Sếp, ghi điểm thật và câu yếu |
| 6 | **Sếp chọn câu mở đầu và duyệt lời** → khoá sha (lần duyệt 1/2) | người | chờ duyệt |
| 7 | Máy viết kịch bản (chia cảnh, thẻ, ảnh, hiệu ứng) khớp lời khoá 100 % | Opus 5.6 Med | lệch 1 chữ → chặn |
| 7b | Khuôn v6: tạo asset theo tập, xuất tờ asset để xem lại | máy tự kiểm (`asset_tap.py`) | đạt → chạy tiếp, không chờ duyệt; trượt → dừng |
| 8 | Giọng + ảnh + dựng (render Remotion, nhạc 1 bài trong kho 10 bài) | ElevenLabs (dự phòng VieNeu), mlx-whisper, Remotion | — |
| 9 | **Lớp MÁY**: cổng G1–G20 + `run_qa.py` (một lượt, một báo cáo `qa_report.json`) | máy | trượt → Opus Med sửa, tối đa 2 lượt |
| 10 | **Lớp CHẤM CUỐI**: Neon Med chấm video ≥ 85, 0 lỗi chặn, mở đầu ≥ 7/10, tối đa 3 lần | Neon Med | trượt 3 lần → báo Sếp |
| 11 | **Sếp duyệt trước khi đăng** (lần duyệt 2/2) | người | chờ duyệt |
| 12 | Kiểm lại nguồn (`--kiem-truoc-dang`), rồi **đăng Facebook Reels** (gói đăng, mục 5.4) | máy + Opus Med / người | có thay đổi → báo Sếp |
| 13 | Sau 48 giờ ghi số liệu: `scripts/so_lieu.py ghi <id> …` (người gõ, máy không vào Facebook) | người | — |

### 5.2 Ba lớp kiểm (thay mọi lượt kiểm lẻ trước đây)

- **Lớp LỜI** = C0 (số liệu có nguồn, logic, CTA, lặp ý, từ VieNeu khó, khán giả, người mới hiểu) + 8 cổng nhị phân
  **ĐẠT/TRƯỢT + 1 câu lý do** (không chấm thang 1–5), tất cả trong **một lượt Neon Med**:
  - G1: tắt tiếng / đọc riêng câu 1 vẫn hiểu ngay chuyện gì (không bắt buộc là câu hỏi).
  - G2: có cú bẻ (Break) trong 0–2 giây đầu (câu 2 trả lời / lật điều người xem tưởng).
  - G3: không nối ý kiểu "và rồi…"; nối bằng NHƯNG / BỞI VẬY / thứ tự làm thật.
  - G4: chống rác — đối thủ đổi mỗi logo rồi đăng y chang được thì TRƯỢT.
  - G5: câu nào không thêm tin mới hoặc không đổi cảm xúc thì TRƯỢT (luật cắt Walter Murch).
  - G6: ảnh/hình minh hoạ được theo nghĩa đen, 0 % chữ Anh thừa, đúng dáng Cú, mỏ khớp âm (ở bước lời: mỗi câu có vật /
    con số cụ thể để minh hoạ đúng nghĩa).
  - G7: quanh giây 20–25 có câu mang tin mới hoặc lật ý; chỉ có câu đệm thì TRƯỢT.
  - G8: thân bài trả lời đúng điều câu mở đầu hỏi, hứa hay úp mở.
  Mỗi bản mở đầu còn được chấm riêng: G1, G2, ghép với thân có xuôi, thân có trả lời điều bản đó hứa, số có nguồn. Hết 3 vòng mà thân đạt và còn ít nhất
  1 bản đạt thì vẫn trình; bản trượt (kể cả lỗi kiểm máy chỉ nằm ở bản đó) ghi rõ lý do và không chọn được.
- **Đối chiếu độc lập** = Opus tự tra từng câu có số liệu, luật, hạn chót, ngưỡng; kết quả và link nằm trong `narration.md`. Sửa câu nào chỉ tra lại câu đó.
  Mục "hook" cũ của 4 điểm Đợt 3 nằm trong G1 + G2; giữ 3 mục còn lại (người mới hiểu, khán giả, CTA nhóm).
- **Lớp MÁY** = cổng G1–G20 của `scripts/run_qa.py` chạy một lượt, một báo cáo; lỗi chặn giữ nguyên như mục 4.
- **Lớp CHẤM CUỐI** = Neon Med chấm video theo `docs/RUBRIC_CHECKER.md`: ≥ 85 điểm, 0 lỗi chặn, mở đầu ≥ 7/10, tối đa 3 lần. Mở đầu, nhịp giữa bài và lời mời phải có bằng chứng kèm giây.

### 5.3 Công cụ

- **Chỉ nối 2 skill vào prompt**: `viral-hooks-skill` (rediumvex, MIT) — chỉ trích phần chọn hook (nhóm câu hỏi, đập hiểu
  lầm, con số cụ thể, khoảng trống tò mò), không nhồi cả file; `humanizer` (blader, MIT) — dùng ở bước lọc văn phong AI.
  Các skill / repo khác trong `tools/` không nạp vào prompt.
- **Trang tham khảo** (Sếp chốt 26/12/2026): lượt viết lời mới còn đọc các ý trong `docs/THAM_KHAO_VIET_KICH_BAN.md`. Chỉ tham khảo, luật ở mục 2 đứng trên;
  người soát và người chấm không đọc trang này. Lời đã khoá và tập đã có lời từ trước không đổi.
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
- Caption 1 câu hỏi gây tò mò + 5 hashtag, luôn có #kienthucecom (luật 11 mục 2).

Chưa làm trong code (để sau, cần PR riêng): gộp code kiểm thành 1 lượt, chuyển thư mục xuất sang `data/<mã>/<Ma_viec>/`,
cổng PySceneDetect, rembg, component hoá `docs/fx-samples/`.
