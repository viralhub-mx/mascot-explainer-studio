# RUBRIC CHẤM ĐỘC LẬP (Checker) — video linh vật 9:16

Dùng ở bước 7 của `docs/QUY_TRINH_CHUAN.md`. Người chấm (Checker) phải là agent/người **khác maker**, chỉ chấm, **không sửa**.
Không đọc lời tự đánh giá của maker; chỉ dùng: video FINAL, kịch bản đã duyệt (`episode.json`), nguồn (`BRIEF.md`) và các tờ kiểm.

**Chia model (Sếp duyệt 18/12/2026, `docs/QUY_TRINH_CHUAN.md` mục 2):** maker = Claude; **người chấm thứ hai cả MP4 = Neon**
(`gemini-4-neon-medium`, gọi bằng `scripts/neon.py`, chấm mù — không đưa điểm/nhận xét của bên kia) theo rubric này: hình, bố cục,
số liệu, tiếng vấp. **Soát từng chữ giọng Hải Đăng vẫn là 2 mô hình Whisper trên M4** (cổng 6); giọng Quoc Thinh không soát chữ bằng máy, và bản chép máy lệch lời không phải bằng chứng đọc sai (Sếp chốt 28/12/2026). Claude checker chỉ để **phân xử** khi cần.
**Neon hết hạn mức** (Sếp chốt tối 27/12/2026): Opus 5.6 chấm thay, phiên mới, chấm mù, không phải phiên đã viết hay sửa bài, nhận khung hình và bản chép tiếng thay cho video (`docs/MODEL_DU_PHONG.md` mục 5); điểm trượt thì không đổi người chấm.
Lỗi chặn chỉ cần 1 bên bắt là sửa; điểm thẩm mỹ lệch → Sếp quyết.

## Đầu vào Checker phải mở
1. `outputs/<id>/<id>-FINAL.mp4` — **xem và nghe trọn video ít nhất 1 lần** (không chỉ nhìn ảnh tĩnh).
2. `outputs/<id>/qc/qc_contact_1s.jpg` — **mỗi giây 1 khung**, có ghi giây (tờ chính); `qc_contact_30.jpg` (30 khung); `qc_phone_390.jpg` (cỡ điện thoại).
3. `outputs/<id>/qc/qa_report.json` — kết quả cổng tự động: G2–G13 (gồm G2b chữ điện thoại, G2c phông, G2d dải follow, G5b nhép mỏ, G5c dáng, G9 số lạ, G10 hình khớp câu, G11 thứ tự hiện, G12 chuyển cảnh — tờ `qc/qc_transitions.jpg`, G13 âm đuôi — chi tiết `qc/g10_visual.json`) phải `pass: true` (nếu không có FINAL thì không chấm); G1 và W_ (chữ lẻ, trùng ảnh) là cảnh báo, xem mục `warnings`.
4. `outputs/<id>/qc/qc_image_slots.jpg` + `image_check.json`, `outputs/<id>/qc/qc_coverage.png`, `qc_closeup_1x1.jpg`, `qc_mascot_pairs.jpg`.
5. `outputs/<id>/_work/voice_report.json` (câu nào cả 3 bản đều lệch), `episodes/<id>/episode.json`, `episodes/<id>/BRIEF.md`, `episodes/<id>/script_review.json` (phiếu soát kịch bản), `docs/GIONG_DOC.md` mục 7.

`HINH_THAT` trong `qa_report.json` đếm hình thật (ảnh chụp, ảnh màn hình, đoạn phim; ảnh kho, logo, ảnh AI đếm riêng). Dưới 4 hình là lời **nhắc**, không phải lỗi chặn. Cổng ghi `khong_do` là tập không có gì để đo, không phải đạt.

Mọi ngưỡng (đáy sạch, tốc độ đọc, độ dài, cỡ chữ…) lấy ở `config/bang_so.json`; máy đo sẵn ở các cổng `S1`–`S12` trong `qa_report.json` (`docs/KHUON_V5.md` mục 3).

## A. Lỗi chặn (có 1 lỗi = TRƯỢT, bất kể điểm)
| Mã | Lỗi chặn |
|---|---|
| X1 | Con số/phí/luật sai so với nguồn trong `BRIEF.md`, hoặc con số không có nguồn cấp 1 |
| X2 | Giọng đọc sai chữ làm đổi nghĩa (ví dụ số sai "20%" thay "21%", "thu phạm", tên sàn sai) |
| X3 | Hình trái nghĩa câu đang đọc (ví dụ biểu đồ tăng khi nói bị trừ phí), ảnh thấy rõ mặt người (bàn tay, người nhìn từ sau lưng hoặc cắt trên vai thì được; riêng ảnh AI có người hay bàn tay vẫn là lỗi), watermark, chữ tiếng Anh đọc được trong ảnh |
| X4 | VS hiện khi chưa đủ 2 vế, hoặc hai vế so sánh khác loại đại lượng (ví dụ phí cố định một bên, tổng phí một bên) |
| X5 | Chữ trên màn hình sai chính tả / số không kèm đơn vị khiến hiểu sai ("21" thay vì "21%") / chữ bị cắt, tràn khung |
| X6 | Mỏ cú không nhép theo tiếng, hoặc lộ lỗi ghép hình (mỏ ma, viền lệch) |
| X7 | Độ dài dưới 45 s hoặc từ 120 s trở lên (tập có `ngoaiLe` kèm `choPhep` trong `episode.json`: theo khoảng khai ở đó), hoặc cảnh cuối đứng yên > 3 s. Mức ưu tiên là 45–60 s, nhưng dài hơn 60 s mà dưới 120 s thì **không phải lỗi chặn và không trừ điểm** ở phần nào chỉ vì dài |
| X12 | **18 % đáy khung (y ≥ 1574) có bất cứ thứ gì** ngoài nền của khuôn: cú, bảng, chữ, thẻ, ảnh, đồ vật. **Áp cho mọi khuôn.** Ngoại lệ duy nhất: mặt bàn gỗ trơn ở cảnh gõ búa được chạy liền xuống đáy (Sếp duyệt 22/12/2026) |
| X8 | Một cổng **chặn** (G2–G13) trong `qa_report.json` không `pass` (G1 và mục W_ chỉ là cảnh báo) |
| X9 | Ô số hiện giá trị sai dù chỉ thoáng qua (đếm từ 0 qua "x2", "20%", "thiếu đúng 3"…), hoặc phép tính trên thẻ sai dấu/sai kết quả |
| X10 | Hình đang nói ý **khác** câu đang đọc (vd câu "test bằng lô hàng nhỏ" mà hình chỉ có "Ôm kho lớn"), hoặc vế so sánh thứ hai chỉ hiện ở câu sau |
| X11 | **Tiêu đề, tên đề mục, bảng chữ lộ đáp án**: hiện khi lời còn đang hỏi hoặc đang nói ý trước, mà câu sau mới đọc tới điều nó nói. Phải soát từng tiêu đề kèm giây hiện và giây lời đọc tới. Cùng mã: hiệu ứng trái nghĩa câu (`docs/QUY_TAC_HIEU_UNG.md`): VS khi câu không so sánh A với B; gạch/X đỏ trên thông tin đúng hoặc khi lời chưa phủ định; nhãn/tiêu đề lộ đáp án trước khi giọng nói tới — kể cả **pill và phụ đề của tiêu đề phần** (vd pill "KHÔNG PHẢI NHÀ ĐẤT" từ câu "nhiều người tưởng…", phụ đề định nghĩa ngay câu hiểu lầm, pill "ĐÃ ĐĂNG KÝ" ngay câu hỏi "ai đi nộp?"); tiêu đề phần chỉ nêu chủ đề/câu hỏi trung tính |

## B. Thang điểm 100

**Không trừ điểm ở phần nào** vì câu dài hay ngắn, số câu, cách mở câu, thứ tự các ý ở cuối bài, hay vì lời thiếu một câu "giữ người xem" (Sếp chốt 26/12/2026, `docs/VIET_LOI.md`). Lời đã được Sếp duyệt trước khi dựng.

| Phần | Điểm | Chấm gì | Trừ điểm |
|---|---|---|---|
| 1. Đúng sự thật & nguồn | 10 | Mọi con số khớp `BRIEF.md`, phép tính đúng (ví dụ 6 % × 20.000 = 1.200) | −3 mỗi chỗ diễn đạt dễ hiểu lầm (lỗi sai số = X1) |
| 2. Giọng đọc | 10 | Rõ, đúng chữ, ngắt nghỉ tự nhiên, không méo | −2 mỗi chữ đọc lệch không đổi nghĩa; −3 nếu nhịp gấp/vấp rõ hoặc có câu vượt trần tiếng/giây của **giọng tập đang dùng** (Quoc Thinh 5,2; Hải Đăng 4,5; máy đo sẵn ở cổng `S3`, giọng ghi trong `voice_report.json`); −2 nếu sang mục mà không nghỉ rõ hơn giữa câu (0,52 s so với 0,22 s) |
| 3. Hình khớp câu | 15 | Mỗi câu có hình/thẻ riêng nói đúng ý câu (câu dài chia nhiều cụm phụ đề: hình theo ý của cụm đang đọc, hai cụm cùng ý dùng chung một hình thì không trừ); thẻ, số, bước hiện **đúng lúc** giọng đọc tới | −3 mỗi câu thiếu hình riêng; −2 mỗi thẻ hiện lệch > 0,7 s so với chữ |
| 4. Bố cục & dễ đọc | 15 | Vùng thẻ đầy đặn, không khoảng trống lớn giữa thẻ và phụ đề; câu hỏi/twist có một thẻ lớn giữa vùng; chuyển cảnh không có khung chỉ còn tiêu đề mờ/thẻ xám; chữ đủ lớn đọc được trên điện thoại (xem `qc_phone_390.jpg`); tô cam đúng từ khoá | −3 mỗi khung lộn xộn/chồng chữ; −3 nếu cỡ chữ khó đọc; −3 mỗi đoạn vùng thẻ trống/chỉ còn mảnh lẻ > 0,5 s (cảnh báo G1 — khung viền đỏ trên `qc_contact_30.jpg`; không còn là lỗi chặn theo Sếp 17/12/2026, Checker tự xem và chấm) |
| 5. Ảnh | 10 | Ảnh đúng ý, vật chính trọn trong ô, cùng tông kem, không chữ | −3 mỗi ảnh yếu ý hoặc bị cắt nhẹ |
| 6. Linh vật | 10 | Dáng khớp ý câu (khẳng định → chỉ tay, hỏi → "?", sốc → "!!", soi số → kính lúp, giải pháp → bóng đèn, CTA → bảng hoặc khung cuối); nhép mỏ theo tiếng | −3 mỗi câu sai dáng (dùng "?" cho câu khẳng định = −5) |
| 7. Chuyển động & nhịp — hiệu ứng hợp nghĩa câu | 5 | Mỗi nhấn mạnh đúng nghĩa và đúng lúc từ khoá (highlight/khoanh = chỉ vào chi tiết đúng; X/gạch = phủ định; dòng tiền = tiền đi đúng chiều; tích = xác nhận; tem + rung ≤ 2 lần ở ý chốt, không tính cú gõ búa); trong một phần chỉ dựng dần, giữa phần đổi tiêu đề số; morph chỉ cho cùng đối tượng; không cảnh đứng yên | −2 mỗi hiệu ứng lệch nghĩa nhẹ hoặc lệch > 0,5 s so với từ khoá; −2 mỗi đoạn đứng yên > 2 s; trái nghĩa = X11 |
| 8. Âm thanh tổng | 5 | Nhạc trong kho `assets/kho/nhac.json`, đúng không khí, 20 % giọng (−14 dB), đều cả bài, không lấn giọng, lặng đúng lúc búa gõ rồi vào lại êm (số đo: cổng `G23_nhac_va_giong`); SFX theo **nghĩa** (cùng nghĩa = cùng họ tiếng cả video, chuỗi liệt kê cao độ tăng dần), không quá 1 tiếng khác loại trong 0,8 s, chuyển động phụ im lặng; to đều | −2 mỗi lỗi nghe thấy (tiếng sai họ, boom cho gạch/X, tiếng dồn) |
| 9. Mở đầu 3 giây | 10 | Người đang lướt có dừng lại không: xem giây 0–3 **một lần tắt tiếng, một lần có tiếng** | theo mốc ở mục B1 |
| 10. Nhịp giữa bài | 5 | Phần giữa luôn có điều mới để nghe tiếp, hình đổi theo lời | theo mốc ở mục B1 |
| 11. Lời mời | 5 | Lời mời tự nhiên, hứa đúng việc nhóm làm, người xem biết bấm vào đâu | theo mốc ở mục B1 |

### B1. Mốc điểm phần 9, 10, 11 (Sếp duyệt 24/12/2026)

Trước đây phần mở đầu và lời mời gộp chung 5 điểm, 19/29 lượt chấm cho điểm tối đa nên không phân biệt được video mạnh với video yếu. Từ nay chấm theo mốc: **bắt đầu từ mốc giữa**, có bằng chứng mới cộng lên. Phần nào cũng phải ghi bằng chứng kèm **giây**: trên màn hình có gì, lời đang nói gì. Không ghi được bằng chứng thì không quá nửa số điểm; phiếu thiếu bằng chứng bị trả lại.

**Phần 9: mở đầu 3 giây (0–10).** Ghi ít nhất 2 mốc: khung ở giây 0–1 và khung ở giây 2–3.

| Điểm | Khi nào |
|---|---|
| 9–10 | Đủ cả bốn: (a) ngay giây 0–1 đã thấy vật thật, con số hoặc cảnh đúng chuyện đang nói, to và rõ trên điện thoại; (b) tắt tiếng vẫn hiểu video nói chuyện gì; (c) hai câu đầu chạm việc của người xem rồi cho thấy có cách hoặc họ được gì, theo `docs/VIET_LOI.md`; hỏi thẳng hay "Khoan…" đều được; (d) hình đổi hoặc chuyển động có nghĩa trong 3 giây. 10 điểm chỉ khi không nghĩ ra cách mở nào mạnh hơn cho chuyện này |
| 7–8 | Có (b) và (c), thiếu một trong hai điều (a), (d) hoặc có nhưng yếu |
| 5–6 | Phải nghe tiếng mới hiểu; hoặc hình chung chung dùng cho video nào cũng được (cú đứng, câu hỏi chữ to, biểu tượng); hoặc hình chính vào sau giây 1,5 |
| 3–4 | Hết giây 3 vẫn chưa rõ chuyện gì; hoặc khung đầu gần trống, chỉ có tiêu đề |
| 0–2 | Chào hỏi, giới thiệu kênh, hoặc mở không liên quan tới nội dung |

**Búa mở màn** (mọi khuôn có cú, từ 24/12/2026; khuôn v5 từ 27/12/2026; người chấm được báo khi tập có búa này): trong 1 giây đầu là cú giơ búa, gõ 1 phát, bàn rút đi, chưa có lời và chưa có phụ đề. Đó là đúng khuôn, **không trừ điểm**. Khi đó:
- mốc giây 0–1 vẫn phải ghi: thẻ mở đầu phía trên bàn đã có vật thật hoặc con số đúng chuyện chưa (điều a), hình lúc gõ có rõ không;
- "3 giây", "hình chính vào sau giây 1,5" và mốc giây 2–3 tính **từ lúc bắt đầu đọc câu 1**;
- quá 1 giây mới đọc câu 1, gõ quá 1 phát, hoặc phụ đề hiện khi chưa đọc: ghi vào lỗi cần sửa.

**Khuôn cu_ga** (`docs/KHUON_CU_GA.md`; người chấm được báo khi tập dùng khuôn này): video kể chuyện bằng hình vẽ, gà là người xem, cú luật sư chốt. Không trừ điểm vì:
- không có thẻ đề mục, không có ảnh chụp, cú không có mặt ở mọi câu;
- cảnh mở màn, cảnh mời nhóm và cảnh cuối (cú cốc đầu gà đúng chữ cuối câu chữ ký) giống tập trước: đó là phần cố định. Cú cốc đầu không phải nhát búa thứ hai;
- câu chữ ký trêu gà ở cuối bài: Sếp đã duyệt.
Vẫn tính lỗi như thường: hình không khớp câu, gà mọc lại lông, số minh hoạ thiếu nhãn VÍ DỤ, chuyện minh hoạ nói như chuyện có thật.

**Khuôn cu_ke** (`docs/KHUON_CU_KE.md`; người chấm được báo khi tập dùng khuôn này): cú luật sư kể chuyện của chính cú, xưng "mình". Không trừ điểm vì:
- không có thẻ đề mục, không có ảnh chụp; cú có mặt ở hầu hết cảnh vì cú là nhân vật chính;
- cú xưng "mình" ở phần kể.
Vẫn tính lỗi: có con cú thứ hai hoặc có gà, nét mặt cú ngược với câu, cả bài một nét mặt, vật lơ lửng vô cớ, số minh hoạ thiếu nhãn VÍ DỤ, chuyện minh hoạ nói như chuyện có thật.

**Khuôn the_ke** (`docs/KHUON_THE_KE.md`; người chấm được báo khi tập dùng khuôn này): thẻ thông tin và ảnh thật, giọng người kể của kênh. Không trừ điểm vì:
- không có cú, không có nhân vật nào; điều khoản nói về cú (nhép mỏ, dáng, nét mặt) thì bỏ qua;
- không có búa mở màn: câu 1 đọc ngay, mọi mốc giây tính từ giây 0;
- không có thẻ đề mục;
- màu nền, màu nhấn khác nền kem khi tập thuộc kênh khác: so với bộ nhận diện của kênh đó trong `config/kenh.json`;
- cảnh mời vào nhóm giống bố cục tập trước.
Vẫn tính lỗi: hình không khớp câu, giao diện vẽ giả trông như ảnh chụp thật, thấy rõ mặt người, số minh hoạ thiếu nhãn VÍ DỤ, còn tên hay màu của kênh khác, chuyện minh hoạ nói như chuyện có thật; có hình cú hoặc tiếng búa.

**Phần 10: nhịp giữa bài (0–5).** Ghi giây của đoạn cuốn nhất và đoạn chùng nhất.

| Điểm | Khi nào |
|---|---|
| 5 | Đoạn nào cũng có điều mới, **hình đổi theo đúng lúc nói**, kể cả khi đang giữa một câu dài, và không đoạn nào quá 5 giây chùng xuống |
| 3–4 | Vẫn cuốn nhưng hình đổi chậm hơn lời, hoặc có một đoạn chùng |
| 1–2 | Hình gần như đứng yên trong khi lời đi tiếp, hoặc nhiều đoạn chùng |
| 0 | Lặp ý, người xem không mất gì khi lướt đi |

**Phần 11: lời mời (0–5).** Ghi giây của lời mời.

| Điểm | Khi nào |
|---|---|
| 5 | Mời vào nhóm ở bình luận, nối tự nhiên từ chuyện đang nói, hoặc nhẹ như sực nhớ ra (`docs/VIET_LOI.md`), hứa đúng việc nhóm làm (giải đáp về luật, thuế, pháp lý, ecom); màn hình chỉ rõ chỗ bấm, hiện cùng lúc với lời |
| 3–4 | Lời mời rõ nhưng gượng, như đọc quảng cáo, hoặc hình không chỉ chỗ bấm |
| 1–2 | Chỉ kêu gọi chung (theo dõi, bấm thích), hoặc bắt gõ số, gõ từ khoá |
| 0 | Không có lời mời |

**ĐẠT** = ≥ 85 điểm **và** 0 lỗi chặn **và** mở đầu (phần 9) ≥ 7/10. Thiếu một trong ba = **TRƯỢT** (maker sửa, tối đa 3 lần; lần 3 trượt → "Cần Sếp xử lý"). Tổng điểm do máy cộng từ 11 phần (`config/bang_so.json`, mục `cham`).

Mở đầu trượt thì **sửa hình trước** (hình vào sớm hơn, vật và số to hơn, có chuyển động). Đã sửa hình mà vẫn trượt, và chỉ còn cách đổi hai câu đầu, thì dừng báo Sếp vì lời đã khoá.

### B2. Nhận xét về hình phải đúng với khung hình (Sếp duyệt 24/12/2026)

Mọi nhận xét về hình, khen cũng như chê, phải kèm **giây** và chỉ tả thứ thật sự thấy ở giây đó. Máy cắt 3 khung quanh giây ấy, nhờ một model khác, Gemini tắt thì Opus ở một phiên mới (bước 14b, `docs/MODEL_DU_PHONG.md`), nhìn và đối chiếu:
- tả đúng, hoặc nhìn khung chưa kết luận được: giữ;
- **tả sai** (vật, chữ, số không có trên khung): đánh dấu, không dùng để sửa video;
- tả sai từ 3 nhận xét trở lên **và** quá 15 % số nhận xét đã kết luận (`config/bang_so.json`, `cham.ta_sai`): bỏ phiếu, chấm lại đúng video đó. Lần chấm lại **vẫn tính** vào tối đa 3 lần; hết lượt thì giữ phiếu và báo cáo ghi rõ "đọc dè dặt".

## C. Mẫu báo cáo `outputs/<id>/qc/qc_report.md`

```markdown
# QC <id> — lần <n> — Checker: <tên agent/người>, <ngày>
Video: <đường dẫn FINAL>  sha1: <từ qa_report.json>
Kết luận: ĐẠT | TRƯỢT   Điểm: <x>/100   Lỗi chặn: <không | X?: mô tả @ giây>

| Phần | Điểm | Ghi chú (kèm giây) |
|---|---|---|
| 1 Sự thật | /10 | |
| ... | | |
| 9 Mở đầu 3 giây | /10 | @0.5s … · @2.5s … |

## Lỗi cần sửa (theo thứ tự ưu tiên)
1. @12.4s — <lỗi> — đề xuất sửa ở <episode.json / ảnh / từ điển phát âm>
```

Checker ghi rõ **giây** cho mọi lỗi để maker tìm lại được trên `qc_contact_1s.jpg`.
Tập mẫu nội bộ (`"internalSample": true`): số ví dụ không cần nguồn nhưng thẻ phải ghi "VÍ DỤ"; không chấm X1 cho số đó. Checker không ghi vào cột duyệt của Sếp.
