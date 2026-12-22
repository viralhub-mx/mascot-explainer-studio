# Khuôn v6 (Sếp duyệt 22/12/2026, lấy tập 3 làm gốc)

Bật bằng một dòng trong `episode.json`: `"khuon": "v6"`. Tập không khai dòng này dựng y như trước. Tập mới làm bằng một lệnh:
`make_episode.py --topic '…' --series … --id <id> --khuon v6`.

## 1. Cái gì cố định, cái gì phải khác

| Cố định ở mọi tập | Khác nhau từng tập |
|---|---|
| Giọng Hải Đăng, từng câu về 4,46 tiếng/giây, trần 4,5; nghỉ ~0,22 s giữa câu, ~0,52 s sang mục | kiểu mở đầu (4 kiểu), khung kết (4 kiểu) |
| 45–60 s, −14 LUFS, nhạc 20 % giọng | ảnh thật từng câu |
| Thẻ kem, nền giấy kẻ ô, đề mục 01/02/03 màu #CC6B49, nhãn 4 màu | kiểu thẻ thân bài, thứ tự, chuyển động |
| Phụ đề vệt bút dạ ở từ khoá; phần tử trên thẻ hiện theo từ đang đọc | 5–7 trò của cú và dáng cú |
| Mở bằng số lớn + ảnh thật, cú phá thẻ trong 3 s đầu | tiếng động từng trò |
| Cú lên thẻ 6–8 lần (kể cả gõ búa), không hai câu liền nhau, giữa các trò cú đứng yên | bài nhạc theo không khí |
| **Gõ búa cuối là signature**: bàn trượt lên, đặt đế, lấy búa, giơ cao, nhạc lặng, gõ 1 phát to nhất video, rồi mời nhóm | |

**18 % đáy (y ≥ 1574) luôn sạch.** Thẻ thu còn 90 %, cú đứng chờ cỡ 79 % bản tập 3, phụ đề giữ cỡ. Cảnh búa dùng bàn liền đáy (`"ban": "lien"`,
mặc định): cú, búa, đế nằm trên vạch, dưới vạch chỉ có gỗ trơn. Phụ đề câu gõ búa dài quá 1 dòng thì máy tự tách 2 vế,
để lúc búa giơ cao chỉ còn 1 dòng, đầu búa không chạm chữ (`tach_cau_bua`). Phương án bàn thấp có chân (`"ban": "chan"`) để sẵn, tắt mặc định.

## 2. Mỗi tập gồm những file nào

| File | Ai viết | Có gì |
|---|---|---|
| `episode.json` | máy viết từ lời đã khoá | lời từng câu, từ tô vệt bút (`hl`), câu tóm ý có `"goBua": true` |
| `canh.json` | máy viết | cảnh, trò, dáng, nhịp búa, danh sách ảnh và dáng mới cần có |
| `asset.json` | `asset_tap.py` | bảng asset đã chốt |
| `asset.lock.json` | lệnh duyệt | ai duyệt, dấu vân tay ảnh + trò + dáng + nhạc |

Tập mẫu để chép cách khai: `examples/khuon_v6_amazon/` (tập 3) và `examples/khuon_v6_thue_nha_thau/`.
Bảng kiểu thẻ, trò, dáng đầy đủ: `python scripts/khuon6.py bang`.

### Cách khai `canh.json`

- `canh`: mỗi cảnh có `id`, `kieu`, `cau` (số câu hoặc dãy câu), các trường của kiểu thẻ, và `m` là các mốc hiện.
  `muc` là đề mục: `{"so": "01", "ten": …, "hinh": …, "mau": "A|B|G|Y", "cham": 1}`, hoặc `"nhu_truoc"`.
- Mốc luôn neo vào chữ trong giọng: `"5:tám-0.5"` (chữ "tám" ở câu 5, sớm 0,5 s), `"S8"` / `"E8+0.2"` (đầu / cuối câu 8),
  `"@s8.sap"` (mốc của cảnh khác). Không ghi số giây cứng.
- `tro`: `{"ten": <trò trong kho>, "luc": <mốc>}`; chỉnh thêm được `x`, `y`, `H`, `giu`.
- `dang`: dáng đứng chờ từng câu, `{"cau": 4, "p": "book", "x": 430}`.
- `bua`: `{"cau": <câu tóm ý>, "dat": …, "lay": …, "nang": …, "gio": …}`. Nhát gõ máy tự đặt sau lời.
- `anh`: từng ảnh `{"cau", "vat": <1 vật chính, tiếng Anh>, "tu_khoa": […], "y": …, "ti_le", "cam": […]}`.
- `dang_moi`: chỉ khi kho thiếu dáng. Mỗi dáng `{"ve": <tả tiếng Anh>, "mo_ta": …, "tip": [ngang, cao]}`.
- `khong_khi`, `chu_de`: để chọn nhạc và ghi kho.
- Cảnh có số minh hoạ phải có chữ "VÍ DỤ", hoặc `"viDu": true` nếu tính tiếp từ ví dụ trước.

## 3. Bước tạo asset theo tập (có chỗ DỪNG chờ Sếp)

Đứng sau khi Sếp duyệt lời và máy viết xong `canh.json`, trước khi dựng.

1. `python scripts/asset_tap.py lam episodes/<id>/episode.json`
   - lập bảng asset theo câu: ảnh, logo, trò, dáng, tiếng, 1 bài nhạc;
   - tìm trong kho chung trước (ảnh chưa dùng ở 3 tập gần nhất); thiếu thì tìm ảnh thật có giấy phép (Pixabay, Pexels, Wikimedia), né
     ảnh của 10 tập trước; vẫn thiếu mới vẽ AI và ghi rõ là ảnh AI; quá nửa phải là ảnh thật;
   - dáng cú mới vẽ PNG nguyên con (`scripts/ve_dang.py`), không tách bộ phận, không mờ chồng;
   - máy tự kiểm: ảnh khớp câu, đủ nguồn, cú nguyên con, không lặp;
   - xuất **tờ asset** `outputs/<id>/asset/to-asset.jpg` rồi **dừng, mã thoát 12**.
2. Sếp xem tờ asset. Duyệt: `python scripts/make_episode.py --id <id> --approve-asset --by '<tên>'`. Ảnh được cất vào kho chung.
3. `--resume` để dựng. Đổi ảnh, trò, dáng hay nhạc sau khi duyệt thì khoá hết hiệu lực, phải duyệt lại.

Trần tiền mỗi lần chạy: `--tran-usd` (mặc định 2). Sắp vượt thì máy dừng để hỏi.
Tập thử: `build_episode.py … --thu` dựng được khi chưa duyệt, nhưng **không bao giờ ra FINAL**.

## 4. Kho dùng chung

| Kho | Ở đâu | Có gì |
|---|---|---|
| Dáng cú | `assets/kho/dang.json` + `remotion-app/public/mascot*` | dáng gốc, 11 dáng tập 3, 5 dáng búa, 5 dáng mới |
| Trò | `assets/kho/tro.json` | 18 trò: cú làm gì, hợp thẻ nào, tiếng gì |
| Nhạc | `assets/kho/nhac.json` | 7 bài, 5 không khí, có nguồn và giấy phép |
| Tiếng động | `remotion-app/public/sfx/v6/` | gõ, bật, trượt, đồng xu, ổ khoá, giấy… |
| Logo | `remotion-app/public/logos/` + `credits.json` | sàn và ví hay dùng |
| Ảnh đã duyệt | `_kho-asset/` cạnh kho dấu vân tay (ngoài git) | ảnh kèm nguồn, chủ đề, tập đã dùng |

Thêm nhạc: thêm 1 dòng ở `nhac.json`, bắt buộc có giấy phép rõ (CC0 hoặc Pixabay Content License) và nguồn.

## 5. Chống lặp (G20, chặn cứng)

So với **3 tập gần nhất**: kiểu mở đầu, khung kết, bài nhạc phải khác; bộ trò trùng không quá một nửa. Ảnh: không dùng lại trong 10 tập.
Kho đa dạng của khuôn v5 (8 kiểu trưng bày, 3 khung kết) vẫn còn cho tập khuôn v5; hướng "cú quay lại gõ búa vào khung chữ" đã
**tắt mặc định** theo quyết định 22/12/2026, khuôn v6 không dùng.

## 6. Máy tự kiểm

`scripts/qa_v6.py` chạy sau khi dựng; trượt cổng chặn là không có FINAL. Gồm các cổng cũ (kỹ thuật, nhép mỏ, cặp mỏ, giọng đúng chữ, số, chống lặp),
`qa_safe.py` S1–S14, và hai cổng riêng: `V6_luat_khuon` (luật cú và nhịp), `V6_bua_to_nhat` (búa to nhất video).

Vài ngưỡng `qa_safe` được nới **chỉ cho khuôn v6**, vì bản tập 3 Sếp đã duyệt chạm các ngưỡng đó: mặt bàn gỗ trơn ở đáy lúc gõ búa; ảnh phụ hiện thêm
giữa thẻ tối thiểu 1,5 s (ảnh chính vẫn 2,5 s); tối đa 2 chỗ đổi hình cách nhau dưới 1,5 s; tối đa 3 chuyển cảnh liền cùng hướng.
Máy không chấm được "mở đầu yếu" hay "tương tác gượng": người chấm vẫn phải xem trọn video.
