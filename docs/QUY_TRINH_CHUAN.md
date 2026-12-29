# Quy trình làm một video

Trang này là quy trình đang dùng. Trang khác nói khác thì theo trang này; riêng cách viết lời theo [`VIET_LOI.md`](VIET_LOI.md), riêng từng format theo trang của format đó.
Mọi con số nằm ở `config/bang_so.json`; số ở đây lệch thì bảng số đúng. Trang cũ nằm ở `docs/luu-tru/`, chỉ để tra lịch sử, không còn hiệu lực.

## 1. Sáu format

| Tên | Khai | Dùng cho | Trang |
|---|---|---|---|
| Cú Diễn | `--khuon v6`, mặc định khi không khai | thẻ kem, cú làm trò với thẻ, ảnh lớn | [`KHUON_V6.md`](KHUON_V6.md) |
| Cú Kể Chuyện | `--khuon cu_ke` | hoạt hình một mình cú kể và chốt | [`KHUON_CU_KE.md`](KHUON_CU_KE.md) |
| Cú và Gà | `--khuon cu_ga` | hoạt hình hai nhân vật, có câu chữ ký | [`KHUON_CU_GA.md`](KHUON_CU_GA.md) |
| Cú Soi Ảnh | `--khuon v5` | kể bằng ảnh chụp lớn; chưa chiếu được đoạn phim | [`KHUON_V5.md`](KHUON_V5.md) |
| Phong cách 6 | `--khuon the_ke` | thẻ thông tin và ảnh thật lớn, không có cú, không có búa, đổi màu theo kênh; chưa chiếu được đoạn phim | [`KHUON_THE_KE.md`](KHUON_THE_KE.md) |
| Cú Giảng Bài | không có cờ | **chỉ để dựng lại tập cũ**, không nhận tập mới (mục 11) | [`BANG_THE_CANH.md`](BANG_THE_CANH.md) |

Năm format đầu đi chung một luồng, một bộ cổng, kết bằng cảnh mời vào nhóm. Bốn format có cú mở bằng cú gõ búa trong 1 giây đầu; Phong cách 6 vào lời ngay.

## 2. Các bước

Sếp duyệt đúng 2 lần: **duyệt lời** (khoá lời) và **duyệt trước khi đăng**. Áp cho mọi tập, kể cả tập Đỏ (thuế, pháp lý). Giữa hai lần đó máy tự chạy, chỉ dừng khi một cổng trượt.
Chọn chủ đề là Sếp giao đề bài, không tính là một lần duyệt.

| # | Bước | Máy làm gì | Ra | Dừng khi |
|---|---|---|---|---|
| 0 | Chủ đề (lệnh riêng) | `topics.py`: gom khoảng 30 chuyện, mở từng link, đo độ nóng, 7 cửa, chấm 100, trình tối đa 5 | `outputs/_topics/<giờ>/CHU_DE.md` | chờ Sếp chọn |
| 1 | Nghiên cứu | tra nguồn, mở từng link tìm đúng đoạn trích; link trang chủ không tính; hỏng thì tra lại 1 lượt, vẫn hỏng thì không được nói | `research.json`, `BRIEF.md` | không còn sự thật nào có nguồn |
| 2 | Lời | viết một mạch, đọc lại một lượt; soát lời (C0) cùng lúc Opus tự tra số liệu ở nguồn gốc, tối đa 3 vòng; một lượt nghe thử | `narration.md` | **chờ Sếp duyệt lời**; hoặc trượt 3 vòng |
| 2b | Đọc sớm | vừa khoá lời là Quoc Thinh đọc cả bài một lượt, trước khi tốn tiền viết cảnh, tìm ảnh; máy không chấm chữ, không tự đọc lại ([`GIONG_DOC.md`](GIONG_DOC.md) mục 3) | bộ đệm giọng | mã 7: bản đọc hỏng thì đọc bản mới theo lệnh máy in ra; có câu quá trần tốc độ thì sửa câu đó rồi duyệt lại lời |
| 3 | Cảnh | viết cảnh từ lời đã khoá, so khớp chữ 100 %, số trên thẻ phải có nguồn | `episode.json`, `canh.json` | lệch 1 chữ |
| 4 | Asset | lấy ảnh, ảnh màn hình, đoạn phim, nhạc; mỗi ô tối đa 12 ảnh ứng viên (`anh.ung_vien_toi_da`): lọc rẻ theo mô tả ảnh, xem một tờ ghép, rồi mới nhìn kỹ từng ảnh; tự kiểm rồi tự khoá | `asset.json`, `outputs/<id>/asset/to-asset.jpg` | sửa 1 lượt vẫn trượt |
| 5 | Giọng | lấy bản đã đọc ở bước 2b; tập làm dở từ trước thì đọc ở đây | `voice.mp3`, `voice_report.json` | hết số lượt vẫn sai |
| 6 | Dựng | soát khung tĩnh trước (Cú Diễn và Cú Kể Chuyện soát thêm hình và nét mặt cú có đúng từng câu không, Phong cách 6 chỉ soát hình, một lượt, chung đề sửa với lỗi khung tĩnh), rồi dựng Full HD, trộn nhạc, chạy cổng máy; trượt thì sửa cảnh, tối đa 2 lượt | bản ứng viên, `qc/` | hết lượt |
| 7 | Chấm | người chấm khác người làm, theo [`RUBRIC_CHECKER.md`](RUBRIC_CHECKER.md); đạt khi từ 85 điểm, 0 lỗi chặn, mở đầu từ 7/10; tối đa 3 lần. Cùng lúc một máy nhìn khác soát hình đúng câu trên chính video đó: câu lạc đi chung một đề sửa với phiếu chấm; ở bản cuối thì chỉ ghi vào báo cáo | đạt: `<id>-FINAL.mp4`; chưa đạt: `<id>-CHUA-DAT-<điểm>.mp4`; `BAO_CAO.md` | trượt 3 lần: báo Sếp |
| 8 | Đăng | Sếp xem và duyệt, kiểm lại nguồn, rồi đăng (mục 10) | | **chờ Sếp duyệt** |

- **Người làm không tự chấm.** Người viết không tự soát bài mình, trừ bước khai rõ trong `config/model_buoc.json`. Model chính, dự phòng: [`MODEL_DU_PHONG.md`](MODEL_DU_PHONG.md). Không dùng Sonnet ở bước nào.
- **Lời đã khoá thì không đổi một chữ.** Lỗi chỉ sửa được bằng đổi lời: máy ghi `CAN_DOI_LOI.md` hoặc ghi vào báo cáo, báo Sếp, không tự sửa. Sửa lời trong `narration.md` sau khi khoá thì khoá cũ hết hiệu lực, phải soát và duyệt lại.
- Soát lời chỉ chặn năm lỗi: không có nguồn hoặc lệch nguồn, bịa, người mới không hiểu, hai câu đầu vòng vo, lời mời hứa điều không có. Không chấm văn phong.
- **Lượt sửa chỉ được đổi hình của câu bị nêu.** Câu khác mà đổi ảnh hay đoạn phim thì máy trả lại hình cũ (`scripts/giu_anh.py`) và ghi vào báo cáo.
- Máy đo, trình duyệt hỏng giữa chừng thì đo lại một lần rồi dừng và nói rõ là lỗi công cụ, không giao cho người viết cảnh sửa.
- Lỗi chặn chỉ cần một bên bắt là sửa. Điểm thẩm mỹ lệch nhau thì Sếp quyết.

## 3. Lệnh

```bash
export VH_MODE=run
PY=.venv/bin/python
$PY scripts/topics.py                                                              # tuỳ chọn: tìm chủ đề
$PY scripts/make_episode.py --topic '<chủ đề>' --series <mã> --id <id> [--khuon …] [--kenh …] [--loi <file.txt>]   # dừng mã 9
$PY scripts/make_episode.py --id <id> --approve-narration --by '<tên>'             # Sếp duyệt lời
$PY scripts/make_episode.py --id <id> --resume                                     # chạy tới FINAL
$PY scripts/make_episode.py --id <id> --kiem-truoc-dang                            # ngay trước khi đăng
```

Dừng giữa chừng vì lý do gì thì đọc dòng lỗi, sửa đúng chỗ, chạy lại `--resume`: bước đã xong không làm lại, giọng và ảnh đã có không tốn thêm tiền.

| Cờ khác | Việc |
|---|---|
| `--validate <episode.json>` | soát file cảnh, không dựng |
| `--until narration` · `c0` · `stills` | dừng sớm (`stills` là ảnh tĩnh của tập thật: đã có giọng, ảnh, nhạc). Xem thử hình khi chưa có gì: `scripts/anh_thu.py`, xem README mục 4 |
| `--writer manual` | không gọi AI viết; in việc cần viết ra `outputs/<id>/_make/VIEC_CAN_VIET_*.md` |
| `--no-fix --dry-warn --max-qc 1` | dựng lại tập cũ bằng bộ đệm, không sửa nội dung |
| `--unlock` | bỏ khoá lời khi Sếp đã cho đổi lời |

| Mã thoát | Nghĩa |
|---:|---|
| 0 | có FINAL, chấm đạt |
| 1 | dựng xong nhưng chưa đạt sau 3 lần chấm |
| 2 | cần người viết |
| 3 | soát lời trượt 3 vòng, hoặc câu của Sếp sai nguồn |
| 4 | kiểm trước khi dựng trượt |
| 5 | vượt giới hạn (thời gian, số ảnh AI, trần tiền nếu có đặt) |
| 6 | hết model nghiên cứu, soát, chấm, hoặc chưa đăng nhập |
| 7 | asset hoặc dựng lỗi |
| 8 | cần đổi lời đã khoá |
| 9 | chờ Sếp duyệt lời |
| 11 | cảnh lệch lời đã khoá |
| 13 | kiểm trước khi đăng thấy có thay đổi |

Dòng cuối của lệnh luôn là `KẾT LUẬN: ĐẠT …` hoặc `KẾT LUẬN: CHƯA ĐẠT …` kèm điểm và đường dẫn. Chỉ bản chấm đạt mang tên FINAL; bản của lượt trước nằm trong `_work/`.

Lượt sửa sau khi chấm mà không tăng điểm thì luồng dừng sớm, báo cáo ghi mục nào kéo điểm. Sửa tay file cảnh rồi chạy `--resume` thì máy dựng và chấm bản đó.
Bản dựng lại trượt cổng mà còn video của lần trước thì có `<id>-DOC-TRUOC.txt` nằm cạnh, ghi video đó thuộc lần dựng nào.

Giới hạn (`bang_so.json`, mục `gioi_han`): 90 phút luồng, 3 vòng soát lời, 2 lượt sửa theo cổng, 3 lần chấm, 10 ảnh AI. Không có trần tiền, trừ khi đặt `VH_CAP_USD`; báo cáo luôn ghi đủ chi phí.

## 4. Cổng máy

Trượt một cổng chặn thì không có FINAL, chỉ có bản ứng viên ở `outputs/<id>/_work/`. Kết quả đầy đủ: `outputs/<id>/qc/qa_report.json`.

| Cổng chặn | Kiểm gì |
|---|---|
| G6, G7 | 1080×1920, 30 hình/giây, yuv420p, bt709, AAC 48 kHz; −14,5 LUFS ± 1 |
| G5, G5b, G5c | cặp ảnh mỏ đúng, mỏ nhép theo tiếng, dáng khớp câu |
| G14 | không ảnh nào hiện ở 2 cảnh |
| G4 | giọng: đủ chỗ nghỉ giữa câu. Riêng Hải Đăng thêm: không chữ nào cả hai máy nghe cùng nghe sai |
| G9, G15 | số trên hình có trong `validNumbers`, đúng ở mọi khung |
| G17, G19 (Cú Giảng Bài, Cú Soi Ảnh); G16, G18 (Cú Giảng Bài) | khung chỉ có chữ, ô chờ trống; nền tối, lệch tâm |
| G20 | chống lặp (mục 7) |
| G22 | hai lần chuyển cảnh liền không cùng hướng (Cú Soi Ảnh) |
| G23, R2 | nhạc và mức giọng (mục 5) |
| S1 tới S14 | 18 % đáy sạch, 14 % đầu không chữ, tốc độ đọc, ảnh đủ lâu, chữ đủ to trên điện thoại, thẻ trống, chữ đè chữ, độ dài, nguồn ảnh, búa. Bảng ở [`KHUON_V5.md`](KHUON_V5.md) mục 3; mức riêng của từng format ở trang format |
| `V5_…`, `V6_…`, `CG_…`, `TK_…` | búa mở màn, tiếng búa, luật riêng của format. Phong cách 6 không có cú và búa nên không đo các cổng đó: [`KHUON_THE_KE.md`](KHUON_THE_KE.md) mục 5 |

Các kiểm khác vẫn chạy nhưng chỉ cảnh báo, trong đó có `HINH_THAT` (dưới 4 hình thật thì nhắc). Cổng ghi "không đo" nghĩa là tập không có gì để đo, không phải đạt.
Trước khi dựng cả bài, `scripts/soat_khung.py` dựng thưa 6 khung mỗi giây và đo bằng cùng thước, khoảng 10 tới 20 giây.

## 5. Nhạc và âm thanh

Áp cho mọi format; đo trên video cuối bằng `scripts/qa_nhac.py`, trượt là không có FINAL.

- Chỉ dùng 10 bài trong `assets/kho/nhac.json`. File mp3 ở ngoài git, tải bằng `scripts/nhac.py tai`. Thiếu file hay sai sha256 thì dừng, không thay bài.
- Mỗi tập một bài đúng không khí, khác 3 tập gần nhất, và một đoạn phù hợp. Chỉ khi cả hai bài của không khí đó vừa dùng thì mới lấy không khí khác.
- Giọng là mốc: riêng giọng −14,5 LUFS. Nhạc bằng 20 % giọng (−14 dB), đều cả bài, không tự nhỏ đi khi có giọng. Đỉnh không quá −2 dBTP.
- Nhạc lặng đúng lúc búa gõ, theo vị trí búa thật trong tập. Tiếng búa bằng 120 % giọng, không tiếng nào to hơn.
- Tiếng động theo nghĩa của hình: [`QUY_TAC_HIEU_UNG.md`](QUY_TAC_HIEU_UNG.md). Giọng đọc: [`GIONG_DOC.md`](GIONG_DOC.md).

## 6. Hình

- Câu nhắc tên sàn, ứng dụng, công cụ, cơ quan thì cho xem **trang thật**: ảnh màn hình hoặc đoạn phim quay trang, khai theo [`DOAN_PHIM.md`](DOAN_PHIM.md). Mỗi tập nên có từ 4 hình thật.
- Bài chỉ cách làm thì tìm đủ màn hình cho từng bước trước, xong mới tới ảnh kho. Ảnh kho yếu nghĩa thì đổi hoặc bỏ, không giữ cho đủ số.
- Câu khác, thứ tự tìm: kho ảnh của kênh, Pixabay và Pexels, trang chính thức có ghi giấy phép, Wikimedia (CC0, CC BY), cuối cùng mới vẽ AI. Quá nửa số hình phải là hình thật.
- Ảnh màn hình và ảnh khai là hình thật thì không bao giờ bị thay bằng ảnh kho hay ảnh AI.
- Ảnh khai đúng **một vật chính**. Khái niệm trừu tượng (thuế, phí, tỉ lệ) dùng thẻ số liệu, không dùng ảnh kho.
- **Người trong ảnh** (Sếp chốt 27/12/2026, mọi format; ảnh kho, ảnh và đoạn phim quay trang): bàn tay, người nhìn từ sau lưng hoặc cắt trên vai thì được. Thấy rõ mặt thì cấm. Ảnh AI vẫn không vẽ người, không vẽ bàn tay.
- **Cấm:** rõ mặt người, watermark, chữ tiếng Anh trong ảnh chụp, bản đồ, quả địa cầu, cờ nước nào cũng vậy, đường biên giới, ảnh lộ thời cũ. Chữ và logo của chính trang trong ảnh màn hình thì được.
- Mọi hình có dòng nguồn và giấy phép trong `credits.json`. Máy nhìn lỗi thì hình chưa chấm không được nhận, máy dừng chứ không đoán.
- Logo thật lấy bằng `scripts/fetch_logo.py`, đặt vào `remotion-app/public/logos/` kèm `credits.json` và phải vào git.
- Tên nhóm và link nhóm nằm một chỗ: `config/kenh.json`. Chưa có link thì để trống, trên hình ghi chữ chung.

## 7. Chống lặp và dữ liệu ngoài git

`scripts/anti_repeat.py` so dấu vân tay của tập với các tập trước:

| Luật | Ngưỡng |
|---|---|
| Bài nhạc | khác 3 tập gần nhất |
| Khung kết | khác 3 tập gần nhất (Cú Soi Ảnh: 2 tập; cảnh cốc đầu của Cú và Gà được miễn). Tập mới trùng thì máy tự đổi dáng cú, bên đứng ở cảnh mời (Phong cách 6: đổi bên và dạng của cảnh mời) |
| Bộ trò, dáng | trùng không quá một nửa với từng tập trong 3 tập gần nhất |
| Cảnh thân bài | trùng không quá 50 % với từng tập trong 5 tập gần nhất |
| Ảnh, đoạn phim | không dùng lại trong 10 tập (logo, trang, văn bản thì được) |
| Kiểu mở đầu | được trùng, chỉ ghi lại (`hookType`) |

Chặn FINAL ở năm format nhận tập mới; Cú Giảng Bài chỉ cảnh báo.

Repo không chứa dữ liệu tập nào. Mọi thứ của tập nằm ngoài git; `VH_HOME` là thư mục dữ liệu chung (mặc định xem README):

| Ở đâu | Có gì | Mất thì sao |
|---|---|---|
| `episodes/<id>/` | nghiên cứu, lời, khoá lời, cảnh, nguồn ảnh | mất tập |
| `outputs/<id>/` | video, giọng, báo cáo, tờ soát, bộ đệm | dựng lại được, tốn tiền giọng |
| `$VH_HOME/data/kien-thuc-ecom/_dau-van-tay/` | dấu vân tay các tập | máy quên tập cũ, có thể lặp |
| `…/_kho-asset/` · `…/_nhac/` · `…/_tieng/` · `…/_so-lieu/` · `…/_chu-de.json` | ảnh đã duyệt, mp3 nhạc, tiếng cần giấy phép, số sau đăng, chủ đề đã làm và đã bỏ | tải hoặc ghi lại |

- `VH_MODE=edit` chỉ ghi vào `$VH_HOME/data/_sandbox/`. Kho thật rỗng trong khi kho thử có tập: `VH_MODE=run python scripts/anti_repeat.py dong-bo`.
- Tập cũ thiếu khung kết hay bộ trò: `anti_repeat.py bo-sung <id> --ket … --tro a,b,c`. Cả hai lệnh chỉ in ra; thêm `--ghi` mới ghi, và không đè cái đã có.
- Trong code, test, tài liệu, commit không ghi tên, mã, lời hay ảnh của tập nào. Bài học viết thành luật chung.

## 8. Nhiều tập cùng lúc

```bash
$PY scripts/make_batch.py --batch <lô> --series <mã> --khuon v6 --topics topics.txt      # nghiên cứu + lời cả lô, dừng mã 10
$PY scripts/make_batch.py --batch <lô> --approve-narration --by '<tên>' --approved       # khoá lời rồi dựng cả lô
```

- Trang duyệt lời cả lô: `outputs/_batch/<lô>/CONG_BOSS_LOI.html`; tổng kết: `TONG_KET.html`. Duyệt một phần: thêm `--only id1,id2`. Tập nào trượt thì chỉ tập đó dừng.
- Cả máy: tối đa 3 việc nặng (`VH_SLOTS`), 1 lượt dựng (`VH_RENDER_SLOTS`), 1 tập làm giọng, 1 tiến trình ôm giọng Hải Đăng, 2 lượt `agy`. Khoá nằm ở `$VH_HOME/locks` nên các workspace tự chờ nhau; thấy dòng `[SLOT] … chờ` là đang xếp hàng.
- Mỗi tập có thư mục làm việc riêng `outputs/<id>/_active/`, dựng song song không giẫm nhau.
- Lỗi nằm trong code giữa lúc làm tập: ghi `LOI_KY_THUAT.md`, sửa bằng PR riêng, không vá tay trong tập.
- `agy` cần Keychain của phiên macOS: chỉ chạy trong phiên đăng nhập, không qua SSH hay launchd. Tắt hẳn bằng `VH_TAT_CONG_CU=agy`, máy đi sang model dự phòng.

## 9. Độ dài

Ưu tiên 45–60 giây, video thật dưới 120 giây.

| Video thật | Máy làm gì |
|---|---|
| dưới 45 giây | chặn |
| 45–60 giây | đạt |
| trên 60, dưới 120 giây | đạt, chỉ nhắc |
| từ 120 giây | chặn |

Muốn ngoài khoảng này thì Sếp phải cho phép; khai trong `narration.json` (Cú Diễn, Cú Kể Chuyện, Cú và Gà, Phong cách 6), thiếu người, ngày hay nguyên văn là không tính:

```json
"ngoaiLe": {"thoiLuong": [45, 125], "choPhep": {"nguoi": "Sếp", "ngay": "2026-01-01", "nguyenVan": "<câu cho phép>"}}
```

## 10. Đăng và đo

1. Sếp xem FINAL và duyệt. Chỉ Sếp ghi cột duyệt.
2. `--kiem-truoc-dang` mở lại nguồn, tra lại lời đã khoá: thoát 0 là đạt, 13 là có thay đổi thì báo Sếp, không tự sửa.
3. Người bàn giao viết `outputs/<id>/PUBLISH.md`: chữ to ở ảnh bìa, caption, bình luận ghim có link nhóm. Luồng chưa tự viết phần này.
   Caption: 1–2 câu ngắn, tối đa 160 ký tự, như nói với bạn bán hàng; chuyện cảnh báo thì nhắc nhau, chuyện cách làm thì nói lợi ích; không kêu gọi, không xưng "mình"; dòng trống rồi đúng 5 hashtag, luôn có #kienthucecom.
4. Sau 48 giờ người đăng gõ số, số nào không có thì bỏ cờ đó: `python scripts/so_lieu.py ghi <id> --xem-qua-3s 41.5 --luot-xem 5200 --vao-nhom 9`. Máy không vào Facebook. Có số rồi thì bản tóm tắt tự vào lời dặn của bước chủ đề và bước lời.

## 11. Phong cách cố định và tập cũ

- Phong cách 6 lấy màu theo bộ nhận diện của kênh (`config/kenh.json`); các format khác dùng màu dưới đây.
- Nền giấy kem kẻ ô `#F5F1E8`, thẻ kem `#FFF9F0 → #FBEDE6`, màu nhấn và mọi số đề mục `#CC6B49`, phông Be Vietnam Pro. Nhãn: cam đất là mất tiền hay cảnh báo, xanh dương là thông tin, xanh lá là đã kiểm tra, vàng là ví dụ.
- 18 % đáy (y ≥ 1574) sạch. Cảnh cắt hoặc trượt, không mờ chồng. Cú là ảnh nguyên con, không tách bộ phận; con cú duy nhất là cú luật sư.
- Số hiện đúng giá trị cuối từ khung đầu, không đếm, không lăn. Số minh hoạ có nhãn "VÍ DỤ". Không hiện số tim bịa.
- **Cú Giảng Bài** đã ngừng cho tập mới. Tập đã có `episode.json` không ghi `khuon` thì `--resume` vẫn dựng đúng như cũ. Kiểu dữ liệu: `remotion-app/src/types.ts` và `BANG_THE_CANH.md`.
- Đổi linh vật, kho hiệu ứng mẫu, khung xương video tham khảo: xem `docs/luu-tru/`, chỉ để tham khảo.
