# Cú Diễn: khuôn v6 (Sếp duyệt 22/12/2026)

Còn gọi là **Cú Diễn**, là format mặc định của tập mới: `make_episode.py --topic '…' --series … --id <id>` (thêm `--khuon v6` cũng vậy).
Trong `episode.json` ghi `"khuon": "v6"`. Tập cũ không ghi dòng này là Cú Giảng Bài, dựng lại y như trước.

## 1. Cái gì cố định, cái gì phải khác

| Cố định ở mọi tập | Khác nhau từng tập |
|---|---|
| Giọng Quoc Thinh đọc cả bài một lượt; dự phòng Hải Đăng, từng câu về 4,46 tiếng/giây (`GIONG_DOC.md`); trần Quoc Thinh 5,2, Hải Đăng 4,5; nghỉ ~0,22 s giữa câu, ~0,52 s sang mục | kiểu mở đầu (4 kiểu), khung kết (5 kiểu) |
| ưu tiên 45–60 s, trần dưới 120 s (`docs/QUY_TRINH_CHUAN.md`), −14,5 LUFS, nhạc 20 % giọng | ảnh thật từng câu |
| Thẻ kem, nền giấy kẻ ô, đề mục 01/02/03 màu #CC6B49, nhãn 4 màu | kiểu thẻ thân bài, thứ tự, chuyển động |
| Phụ đề vệt bút dạ ở từ khoá; phần tử trên thẻ hiện theo từ đang đọc | 5–7 trò của cú và dáng cú |
| Mở bằng số lớn + ảnh thật, cú phá thẻ trong 3 s đầu | tiếng động từng trò |
| Cú lên thẻ 6–8 lần (kể cả gõ búa), không hai câu liền nhau, giữa các trò cú đứng yên | bài nhạc theo không khí |
| **Gõ búa mở màn là signature** (Sếp chốt 24/12/2026, sửa 26/12/2026): giây 0 đã có bàn gỗ và cú cầm búa → giơ cao → gõ đúng 1 phát → bàn rút → đọc câu 1. Cả màn gói trong giây đầu: từ giây 0 tới câu 1 **tối đa 1 s**. Tiếng búa **= 120 % giọng đọc**, chưa đọc thì chưa có phụ đề | |

Nhịp búa mở màn nằm ở `config/bang_so.json`, mục `cu.bua_dau` (riêng nhịp của cu_ga, cu_ke ở đầu `scripts/khuon_cu_ga.py`, cùng lúc vào câu 1); nhạc vào ngay khi hết chỗ lặng của nhát búa, sát trước câu 1. "Cú phá thẻ trong 3 s đầu" tính từ lúc bắt đầu đọc câu 1.
**Tập cũ ghi búa ở cuối** (`"goBua": true` trong `episode.json`, `bua` có `cau` trong `canh.json`) mở lại vẫn dựng đúng kiểu cũ; đoạn dưới về phụ đề câu gõ búa chỉ áp cho các tập đó.

**18 % đáy (y ≥ 1574) luôn sạch.** Thẻ thu còn 90 %, cú đứng chờ cỡ 79 % bản gốc, phụ đề giữ cỡ. Cảnh búa dùng bàn liền đáy (`"ban": "lien"`,
mặc định): cú, búa, đế nằm trên vạch, dưới vạch chỉ có gỗ trơn. Phụ đề câu gõ búa dài quá 1 dòng thì máy tự tách 2 vế,
để lúc búa giơ cao còn ít dòng nhất (`tach_cau_bua`). Riêng cảnh búa, phụ đề dời lên 14 px (1 dòng) hoặc 44 px (2 dòng) để đầu búa
không chạm chữ; câu dài thì khối thẻ thu thêm vừa đủ, nhiều nhất khoảng 5,5 % (`phu_de_bua`). Cú, búa, bàn, đế và nhịp gõ không đổi. Phương án bàn thấp có chân (`"ban": "chan"`) để sẵn, tắt mặc định.

## 2. Mỗi tập gồm những file nào

| File | Ai viết | Có gì |
|---|---|---|
| `episode.json` | máy viết từ lời đã khoá | lời từng câu, từ tô vệt bút (`hl`); phần cuối của `segments` là lời mời (trò của cú ở câu ngay trước đó neo cách cuối câu ít nhất 2 chữ, sát quá thì đụng lúc đổi thẻ). Cách viết lời: `docs/VIET_LOI.md` |
| `canh.json` | máy viết | cảnh, trò, dáng, danh sách ảnh và dáng mới cần có |
| `asset.json` | `asset_tap.py` | bảng asset đã chốt |
| `asset.lock.json` | `asset_tap.py`, khi máy tự kiểm đạt | ai khoá (thường là máy), lúc nào, dấu vân tay ảnh + trò + dáng + nhạc |

Ví dụ để chép cách khai: `examples/mau_v6_chup_anh/` và `examples/mau_v6_dong_goi/` (nội dung bịa, trung tính, chưa có ảnh).
Bảng kiểu thẻ, trò, dáng đầy đủ: `python scripts/khuon6.py bang`.
Va chạm và sức nặng của vật: mục "Chuyển động có lực" dưới đây.

### Cách khai `canh.json`

- `canh`: mỗi cảnh có `id`, `kieu`, `cau` (số câu hoặc dãy câu), các trường của kiểu thẻ, và `m` là các mốc hiện.
  `muc` là đề mục: `{"so": "01", "ten": …, "hinh": …, "mau": "A|B|G|Y", "cham": 1}`, hoặc `"nhu_truoc"`.
  `hinh` của đề mục chỉ nhận: `store, wallet, swap, check, cal, chat, doc, user, pct, warn, card, globe` (khác thì `--validate` báo lỗi).
- Mốc luôn neo vào chữ trong giọng: `"5:tám-0.5"` (chữ "tám" ở câu 5, sớm 0,5 s), `"S8"` / `"E8+0.2"` (đầu / cuối câu 8),
  `"@s8.sap"` (mốc của cảnh khác). Không ghi số giây cứng.
- `tro`: `{"ten": <trò trong kho>, "luc": <mốc>}`; chỉnh thêm được `x`, `y`, `H`, `giu`.
  `luc` là khung va: neo đúng từ khoá, máy tự cho cú lấy đà sớm hơn, không đẩy cú va muộn đi.
- `chot` (không bắt buộc, khai trong cảnh): **ý chốt, tối đa 2 cảnh mỗi video**, không tính cú gõ búa. Hai cách:
  `"chot": {"luc": "8:phí", "chu": "PHÍ 15%", "mau": "A"}` đóng con dấu xuống đúng từ khoá (chỉ thẻ có mảng ảnh trống: `anh_so`,
  `hoa_don`, `soi_hoa_don`, `bang_lat`; `chu` ngắn 1–3 từ); `"chot": true` nâng cú va có sẵn của thẻ lên đủ mức (`nhan_dan`, `dan_mo`, `bang_lat`, `giu_lai`, `keo_rem`).
  Quanh ý chốt không cho cú diễn trò khác. Số trên dấu cũng phải có trong lời như mọi số trên thẻ.
- `nghiem` (không bắt buộc, khai trong cảnh): `"nghiem": true` cho chuyện buồn, cảnh báo nghiêm túc. Máy bỏ nảy, nhún, lún, cho hình đi chậm rồi dừng hẳn. Không khai cùng `chot`.
- `dang`: dáng đứng chờ từng câu, `{"cau": 4, "p": "book", "x": 430}`.
- `bua`: **không khai**, máy tự đặt búa mở màn. Tập viết mới lỡ khai búa cuối thì máy gỡ. (Tập cũ: `{"cau": <câu tóm ý>, "dat": …, "lay": …, "nang": …, "gio": …}`, giữ nguyên.)
- `anh`: từng ảnh `{"cau", "vat": <1 vật chính, tiếng Anh>, "tu_khoa": […], "y": …, "ti_le", "cam": […]}`.
- `dang_moi`: chỉ khi kho thiếu dáng. Mỗi dáng `{"ve": <tả tiếng Anh>, "mo_ta": …, "tip": [ngang, cao]}`.
- `khong_khi` (bắt buộc, một trong 5 không khí của kho nhạc) và `chu_de`: để chọn nhạc và ghi kho.
- `nhac` (không bắt buộc): `{"bai": "news-603976.mp3", "doan": 2}` để chỉ định bài và đoạn trong bảng tra. Bỏ trống thì máy chọn. Máy chặn khi bài
  không có trong kho, đoạn không có, đoạn ngắn hơn video, bài sai không khí hoặc trùng 3 tập gần nhất.
- `cong_don` (cột tiền cộng dồn): **không khai chiều cao**. Máy vẽ theo đúng tỉ lệ con số (100 và 20 là 5:1). Cột không có số ("+ thêm") tự vẽ nét đứt.
  Cột trộn số % với số thường thì phải khai thêm `"gt"` cùng đơn vị, không thì báo lỗi.
- **Số chốt của câu mở đầu đứng yên ít nhất 1,2 s** trước khi thẻ sau trượt vào. Máy tự cho số hiện sớm hơn chữ đọc nếu cần; vẫn thiếu thì chặn.
- Dáng ghi `"an"` trong `assets/kho/dang.json` (`curious, shocked, pointing, magnifier, eureka, sign`: khác nét các dáng còn lại, Sếp chốt ẩn ở khuôn v6 ngày 23/12/2026)
  không hiện trong bảng tra và bị `--validate` chặn. Ảnh vẫn giữ trong kho vì khuôn cũ còn dùng.
- Thẻ mở đầu đọc liền `tem` + `de` + `so` + `donVi` phải ra đúng ý câu 1; câu trả lời chỉ hiện ở mặt sau.
- `chong_anh`: ảnh sau đè mép ảnh trước. Nhãn bị che thì máy dời hoặc thu nhỏ vào phần còn thấy; vẫn mất chữ thì `khuon6.py kiem` báo lỗi.
- `binh_luan`: trước mốc `link` chỉ có ảnh và câu hỏi. Khung nhóm, tên nhóm, dòng link hiện đúng mốc `link`; khai `nut` sớm hơn thì máy dời nút tới sau `link` 0,3 s.
- `the_lat`: `truoc.chu` và `sau.chu` nhận tối đa 2 dòng, xuống dòng bằng `\n`. Dài quá thì máy thu nhỏ; vẫn không vừa thì `khuon6.py kiem` báo lỗi.
- `dien_thoai`: câu hỏi hiện đúng mốc `gui`, kể cả khi `gui` sớm hơn `link`. Đặt `gui` vào đúng câu nêu câu hỏi.
- Mở đầu có chữ hoa nhiều dấu ("VỠ HẾT"): máy tự dời dòng nhãn lên và chỉnh cỡ để dấu không đè dòng trên (`khuon6.cho_dau`). Số và chữ không dấu giữ nguyên.
- Máy tự lo: đế gỗ chỉ đặt khi bàn đã đứng yên; trò kéo dài quá lúc đổi thẻ thì tự rút ngắn; cú không đứng che nhãn (`nhan_dan`), cột giá (`phieu`),
  số ở thẻ mở đầu `lat_mo` (`hat_the`: cú thò vào từ mép phải, phía trên hàng số), chữ hai ô (`khen` ở `so_hai`) và chữ trên rèm (`keo_rem`: cú đu phía ngoài sợi dây). Trò có khai `x` riêng thì máy giữ đúng chỗ đã khai.
- Hải Đăng (dự phòng) luôn đọc 1 bản/câu, câu nghe sai mới đọc lại tối đa 2 lần. Không cần khai `voiceTakes`; thiếu thì máy tự hiểu là 1.
- Cảnh có số minh hoạ phải có chữ "VÍ DỤ", hoặc `"viDu": true` nếu tính tiếp từ ví dụ trước.

### Cảnh tràn khung: ảnh lớn và bình luận ghim (Sếp duyệt 27/12/2026)

Hai kiểu thẻ này để hình phủ hết bề ngang từ mép trên xuống y = 1000. Cú đứng to ở góc dưới, đầu đè góc hình; phụ đề đứng cạnh cú, canh trái.
Người viết không khai chỗ của cú hay phụ đề, máy tự đặt (số ở `config/bang_so.json`, mục `tran_khung`). Không khai trò ở hai kiểu này.

**`anh_lon`: 2–5 cảnh mỗi tập** (thiếu hoặc thừa thì máy nhắc, không chặn).

| Trường | Cách khai |
|---|---|
| `anh`, `chu` (bắt buộc) | `chu` ngắn, tối đa 2 dòng (`\n`), tô màu bằng `*…*`; mốc `m.chu` là một mốc, hoặc mỗi dòng một mốc |
| `cho` | chỗ trống của ảnh để đặt chữ: `tren_trai` (mặc định), `tren_phai`, `duoi_trai`. Cú đứng bên trái thì `duoi_phai` thay cho `duoi_trai` |
| `ben` | `phai` (mặc định) hoặc `trai`: cú đứng bên nào. Chọn bên không có vật chính của ảnh |
| `tem`, `mau`, `pos` | nhãn nhỏ trên chữ; màu A/B/G/Y; phần ảnh cần giữ khi cắt (`"50% 30%"`) |
| `nguon` | tên trang ghi ở góc ảnh màn hình; bỏ trống thì máy lấy tên miền. Ảnh khai là ảnh màn hình thì máy tự vẽ cửa sổ trình duyệt và ẩn thanh đề mục, nên mở mục mới bằng thẻ khác |
| `soi`, `khung` | phóng vào `{"x", "y", "to"}`, khoanh `[x, y, rộng, cao]`, đều tính theo % của ảnh; mỗi thứ cần mốc cùng tên trong `m`. Ảnh màn hình không khai `soi` mà chữ còn nhỏ thì máy tự phóng vào đoạn có chữ `den`; `khung` tự nới cho ôm trọn dòng chữ |

Ảnh màn hình thật: khai `"loai": "man_hinh"` ở mục `anh`, máy tự chụp trang. Cách khai chung cho mọi format: [`DOAN_PHIM.md`](DOAN_PHIM.md) mục 1.

### Cú né chữ, máy quay trang web theo câu (mặc định của tập mới, Sếp giao 27/12/2026)

`"ne_chu": 4` ở đầu `canh.json`; tập mới máy tự ghi (`true`, `2`, `3` là các bản trước, tập đã khoá asset giữ nguyên). Tập đã khoá asset hoặc đã có FINAL không có dòng này thì dựng lại y như trước. Có khai thì:

- **Cú làm trò không đè chữ của thẻ.** Máy đo hộp từng dòng chữ bằng trình duyệt và bóng thật của cú, rồi chọn chỗ gần chỗ cũ nhất: nhích, lật bên, thu nhỏ, đổi lối vào, đáp vào góc. Bản 2 còn tránh che biểu tượng và tránh bay ngang chữ. Tay cú vẫn chạm thẻ. Không còn chỗ nào sạch thì `khuon6.py kiem` và `--validate` báo lỗi: đổi trò, hoặc đổi `luc`. Mã: `scripts/ne_chu.py`.
- **Trang web giữ trọn bề ngang**, không phóng, nên thanh đầu trang và câu chữ không bị cắt. Ảnh được chụp cao; máy quay đi dọc trang tới dòng trùng chữ với câu đang đọc và khoanh dòng đó, câu đổi ý thì đổi chỗ; khung dừng ở dấu chấm câu, không ôm sang câu kế. Không dòng nào khớp thì không khoanh bừa. Một trang ghi nhiều bước thì gộp các câu vào một cảnh. Mã: `scripts/diem_nhin.py`.
- `"nhin": [{"luc": "8:chữ trong lời", "chu": "chữ y như trên trang"}]` ở cảnh `anh_lon` hoặc `doan_phim`: tự chỉ dòng cần khoanh.
- **Nhãn `chu` không đè chữ của trang**: máy đổi góc, hết chỗ thì bỏ nhãn vì phụ đề đã có lời.
- Ảnh chụp trang web chỉ dùng ở `anh_lon`; đặt vào thẻ khác thì `--validate` báo lỗi.
- **Bài chỉ cách làm**: câu nào bảo bấm gì, vào đâu thì cảnh đó phải là màn hình thật của bước đó (`anh_lon` với ảnh màn hình, hoặc đoạn phim), và không quá 14 giây liền thiếu hình thật. Trang công khai không có bước đó thì ghi `"khong_co_man_hinh": "lý do"` ở cảnh.

- **Tiêu đề không lộ đáp án**: tiêu đề trùng cụm từ mà tới câu sau lời mới đọc thì `--validate` chặn, so theo mốc từng từ (đã có giọng thật thì theo giọng thật). Đổi thành tiêu đề trung tính, câu hỏi, hoặc cho tiêu đề vào ở đúng cảnh của câu đó.
- **Đổi cảnh không đẩy chữ vào 14 % đầu khung (bản 4)**: máy tự chọn hướng, không cần khai `huong`. Chỉ trượt lên khi cả hai cảnh cùng có thanh đề mục (cảnh cũ bị cắt ở mép dưới thanh); còn lại trượt ngang, xen trái phải. Không mờ chồng. Mã: `huong_an_toan` trong `scripts/khuon6.py`.
- **Thanh trình duyệt của `anh_lon` để trống (bản 4)** vì thanh nằm trong 14 % đầu; tên trang đã ghi ở nhãn nguồn dưới đáy cửa sổ. Bóng dưới chân cú to không lan xuống 18 % đáy.

Số ở `config/bang_so.json`, mục `ne_chu`, `diem_nhin`, `anh`, `chu`.

Trước khi dựng cả bài, `scripts/hop_cau.py` cho một lượt nhìn độc lập xem hình có đúng điều từng câu nói không; ảnh yếu nghĩa thì trả về cho người viết cảnh đổi. Mỗi lần chấm lại soát trên chính video đó.

### Bố cục to (mặc định của tập mới, Sếp chốt 27/12/2026)

`"bo_cuc": "lon"` ở đầu `canh.json`: khối thẻ to hơn và hạ xuống gần phụ đề, cú nhỏ lại để nhường chỗ. Tập mới quên khai thì máy tự ghi vào `canh.json` trước khi khoá asset. Tập đã khoá asset, đã có FINAL hoặc gõ búa cuối thì máy không đụng: không khai (hoặc `"goc"`) là bố cục cũ, dựng lại y như trước. Cảnh tràn khung và cảnh nhóm không đổi. Số ở `config/bang_so.json`, mục `bo_cuc_lon`.

**`ghim_nhom`: khung kết mời vào nhóm.** Bình luận được ghim có ô link mang tên nhóm; cú chỉ tay chạm đúng ô link từ chữ mời bấm.
Chỉ cần mốc `bam`. Tên và link nhóm máy lấy ở `config/kenh.json`; chưa có link thì máy ghi chữ chung "Link vào nhóm", đừng tự nghĩ ra link.
Thêm được: `anh`, `loiGhim`, `dang` (`nguoc_nhin` mặc định, `hat_the`, `dan`), `ben` (`phai` mặc định, `trai`). Ba dáng và hai bên thành sáu khung kết khác nhau;
tập mới trùng khung kết với 3 tập gần nhất thì máy tự đổi dáng hoặc bên.

### 10 giây đầu không đứng hình

`"nhip_dau": true` trong `canh.json`: đoạn nào ở 10 giây đầu không có gì đổi quá 1,5 giây thì máy thêm một nhịp phóng nhẹ. Thẻ có ảnh thì chỉ ảnh phóng, chữ đứng nguyên;
thẻ không có ảnh lớn thì cả thẻ phóng 2 %. Tập viết mới máy tự bật; tập cũ không có dòng này dựng y như trước, `khuon6.py kiem` chỉ nhắc.

### Chuyển động có lực

Áp sẵn cho mọi trò và thẻ, người viết cảnh không phải làm gì. Số nằm một chỗ: `config/bang_so.json` mục `luc`; hàm dùng chung: `remotion-app/src/khuon6/luc.ts`.

| Mức | Khi nào | Máy làm gì |
|---|---|---|
| Giữ nguyên | thẻ, ảnh, nhãn không bị chạm | như cũ |
| Nhẹ | cú làm trò | lùi lấy đà 4 khung, lao tới 3 khung, chạm đúng từ khoá; vật bị chạm lún 10 px ngay khung va rồi về chỗ, không dội; cú đáp xuống thì nhún (cao 0,92, ngang 1,05, chân làm gốc); rời hình trong 0,25 s |
| Đủ mức | `chot` | thêm: vật nhích ngược 10 px trước khi va, lún xuống dưới chỗ cũ 14 px (tổng quãng đi 24 px), dội đúng một lần, rồi yên tới khung 15 |
| Tắt | `nghiem` | không nảy, không nhún, không lún |

Chữ và số chỉ dời chỗ theo thẻ quanh cú va, không co giãn, không nhoè. Mực của con dấu chỉ hiện từ khung va. Tiếng của cú va rơi đúng khung va.
Thêm trò mới vào `assets/kho/tro.json`: `va` = [lực về phía trước, lực xuống] để vật phản ứng, `da` = số giây lên sớm thêm để lấy đà, `dap` = cú có nhún khi đáp.

## 3. Bước tạo asset theo tập (máy tự kiểm, không chờ duyệt)

Đứng sau khi Sếp duyệt lời và máy viết xong `canh.json`, trước khi dựng.

1. `python scripts/asset_tap.py lam episodes/<id>/episode.json`
   - lập bảng asset theo câu: ảnh, logo, trò, dáng, tiếng, 1 bài nhạc;
   - tìm trong kho chung trước (ảnh chưa dùng ở 10 tập gần nhất); thiếu thì tìm ảnh thật có giấy phép (Pixabay, Pexels, Wikimedia), né
     ảnh của 10 tập trước; vẫn thiếu mới vẽ AI và ghi rõ là ảnh AI; quá nửa phải là ảnh thật;
   - dáng cú mới vẽ PNG nguyên con (`scripts/ve_dang.py`), không tách bộ phận, không mờ chồng; vẽ xong máy so với cú gốc, trượt thì sang máy vẽ kế (`docs/MODEL_DU_PHONG.md`);
   - máy tự kiểm: ảnh khớp câu, đủ nguồn, cú nguyên con, không lặp;
   - xuất **tờ asset** `outputs/<id>/asset/to-asset.jpg` để xem lại.
2. Đạt hết thì máy tự khoá (`asset.lock.json`), cất ảnh vào kho chung và **chạy tiếp sang dựng**. Sếp chốt 23/12/2026: không cần duyệt tờ asset.
   Trượt mục nào thì Opus sửa cảnh, tối đa 2 lượt (`gioi_han.sua_asset`), kèm đúng lý do máy nhìn loại từng ảnh; ảnh hỏng không làm dừng các ảnh khác; vẫn trượt là dừng, không khoá, không dựng (`make_episode.py` thoát 7). Không có trần tiền, trừ khi đặt `VH_CAP_USD` hoặc `--tran-usd` (vượt thì thoát 5).
3. Đổi ảnh, trò, dáng hay nhạc sau khi khoá thì khoá hết hiệu lực: trước khi dựng máy tự kiểm lại, đạt thì khoá lại, trượt thì chặn.

Tập cũ đang dừng ở mã 12: chạy `--resume`, máy kiểm lại asset có sẵn rồi đi tiếp, không tải hay vẽ lại. Lệnh cũ `--approve-asset --by '<tên>'`
vẫn chạy được (vẫn từ chối khi máy kiểm trượt) nhưng không bắt buộc.

**Ảnh bị cấm ở mọi tập, kể cả ảnh AI và ảnh trong kho:**
- bản đồ, quả địa cầu, cờ, đường biên giới (dễ lộ chi tiết nhạy cảm). Nói "nước ngoài" thì dùng vật cụ thể: cây cầu, toà nhà, sân bay, kiện hàng;
- ảnh lộ thời cũ: năm khác năm nay, logo đã đổi, giao diện app đời cũ.

Chặn ở 3 chỗ: lời nhắc cho máy viết + kiểm `canh.json`, lọc tags trước khi tải, máy nhìn chấm hai mục riêng `map` và `old`.
Ảnh nào lọt mà người chấm bắt được thì thêm mã vào `ANH_LOAI` (`scripts/pixabay_media.py`).

**Máy nhìn lỗi hoặc hết hạn mức** khác với "không có ảnh thật hợp": `asset_tap.py lam` thử lại một lần rồi dừng, mã thoát 6, không vẽ ảnh AI thay.
Ảnh AI đã vẽ mà chưa chấm được thì cất ở `outputs/<id>/asset/cho_nhin/`; đợi máy nhìn chạy lại rồi chạy lại đúng lệnh đó.

Dựng thử: `build_episode.py … --thu` dựng được khi asset chưa đạt, nhưng **không bao giờ ra FINAL**. FINAL khuôn v6 cần **lời đã được Sếp duyệt và
khoá** (`narration.lock.json` khớp lời của tập). Chạy thử trọn luồng thì duyệt lời hoặc asset bằng tên bắt đầu là `THU NGHIEM`: chạy hết các bước
nhưng cũng không ra FINAL.

## 4. Kho dùng chung

| Kho | Ở đâu | Có gì |
|---|---|---|
| Dáng cú | `assets/kho/dang.json` + `remotion-app/public/mascot*` | dáng gốc, 11 dáng khuôn v6, 5 dáng búa, 5 dáng mới |
| Trò | `assets/kho/tro.json` | 18 trò: cú làm gì, hợp thẻ nào, tiếng gì |
| Nhạc | `assets/kho/nhac.json` | 10 bài Pixabay, 5 không khí, link, sha256 và các đoạn hợp dùng; file mp3 ở ngoài git |
| Tiếng động | `remotion-app/public/sfx/v6/` | gõ, bật, trượt, đồng xu, ổ khoá, giấy… |
| Logo | `remotion-app/public/logos/` + `credits.json` | sàn và ví hay dùng |
| Ảnh đã dùng | `_kho-asset/` cạnh kho dấu vân tay (ngoài git) | ảnh kèm nguồn, chủ đề, tập đã dùng |

### Nhạc: file ngoài git, mỗi tập một đoạn

Luật chung cho mọi khuôn: `docs/QUY_TRINH_CHUAN.md` mục 5. Khuôn khác v6 khai `"khongKhi"` trong `episode.json`, máy chọn bài và đoạn.

- **File mp3 không vào git** (giấy phép Pixabay cấm phát lại nguyên file). Chỗ để: `$VH_HOME/data/kien-thuc-ecom/_nhac/`, đổi bằng `VH_NHAC_DIR`;
  cạnh đó có ảnh chụp trang từng bài (`trang/`) và ngày tải (`NGUON.json`).
- Máy mới: `VH_MODE=run python scripts/kiem_tieng.py --tai` (cả nhạc lẫn mô hình giọng), hoặc riêng nhạc: `VH_MODE=run python scripts/nhac.py tai` rồi `python scripts/nhac.py kiem`. Thiếu file hay sai sha256 thì dừng và báo, không dùng bài khác thay.
- `episode.json` lưu bài (`bgmFile`) và giây bắt đầu (`bgmBatDau`, đầu một đoạn trong `nhac.json`). Máy lấy đoạn đầu tiên trong danh sách đủ dài cho video;
  bài không có đoạn nào đủ dài thì mới lặp, có in cảnh báo. Đổi bài hay đổi đoạn thì khoá asset hết hiệu lực.
- Video dài hơn các đoạn thường: Acoustic Guitar, Solving Mysteries và Comedy Detective có thêm một đoạn gần trọn bài (137, 138, 114 giây). Giữa bài nhạc
  nghỉ, nhỏ đi 3–5 dB; đường san mức kéo về trong ±1,5 dB, cổng cho ±2 dB. Hai đoạn dài bắt đầu cùng giây với một đoạn ngắn nên `episode.json` có thêm
  `bgmDen` (giây cuối đoạn). Tập không có `bgmDen` dùng đoạn ngắn như lúc dựng.
- Đo mức, san mức, trộn, nghe thử giọng trên nền nhạc và dò nhịp đều lấy nhạc từ `nhac.cat()`: cùng một đoạn.
- Nhạc lặng theo đúng lúc gõ búa, búa ở đâu cũng được. Búa ở đầu video thì nhạc chỉ bắt đầu sau nhát búa, vào ở đầu đoạn.
- Thêm bài: mở trang bài bằng trình duyệt, chỉ nhận khi JSON-LD không có `Content ID Registered: true`, trang không có nhãn "AI generated", bài không có lời hát, và ghi Pixabay
  Content License (trang không trả JSON-LD là bị chặn, không tính là đạt). Rồi `python scripts/nhac.py do <file.mp3>` lấy các đoạn, thêm 1 mục vào `nhac.json`.

## 5. Chống lặp (G20, chặn cứng)

So với **3 tập gần nhất**: khung kết, bài nhạc phải khác; bộ trò trùng không quá một nửa. Ảnh: không dùng lại trong 10 tập.
Kiểu mở đầu (câu và thẻ) được trùng: Sếp bỏ luật này 24/12/2026.
Kho đa dạng của khuôn v5 (8 kiểu trưng bày, 3 khung kết) vẫn còn cho tập khuôn v5; hướng "cú quay lại gõ búa vào khung chữ" đã
**tắt mặc định** theo quyết định 22/12/2026, khuôn v6 không dùng.

Tập ghi trước khi có hai mục khung kết, trò thì máy in cảnh báo "chưa so được". Cách bổ sung: `docs/QUY_TRINH_CHUAN.md` mục 7.

## 6. Máy tự kiểm

**Chữ tràn khung** (`khuon6.khop_chu`): đề mục, `phieu`, `anh_so` và mặt trước của `dan_mo`, `lat_mo`, `keo_rem` được đo bằng phông thật. Vừa thì giữ
nguyên cỡ gốc; tràn thì thu nhỏ; thu tới sàn vẫn tràn thì `khuon6.py kiem` báo lỗi kèm độ dài nên rút còn. `hoa_don` nhận tối đa 5 dòng, và ở mọi thẻ
có danh sách, số mục phải bằng số mốc.

**Hai lớp chữ đè nhau (S7):** máy đọc chữ không chắc ở 2 mẫu liền nhau thì chặn. Chỉ tha khi đọc ra trọn đúng nguyên văn phụ đề đang hiện, và cắt riêng
dòng đó phóng to đọc lại vẫn đúng chữ với độ tin cao hơn (`qa_safe.chu_de`).

**Nhạc và mức giọng** (`scripts/qa_nhac.py`, cổng `G23_nhac_va_giong`, áp cho mọi khuôn): đo trên chính video cuối. Riêng giọng −14,5 ± 1 LUFS; nhạc dưới giọng
14 dB (± 0,5), từng 5 giây lệch không quá 2 dB; im quanh nhát búa; đỉnh không quá −2 dBTP. Luật gốc: `docs/QUY_TRINH_CHUAN.md` mục 5.

`scripts/qa_v6.py` chạy sau khi dựng; trượt cổng chặn là không có FINAL. Gồm các cổng cũ (kỹ thuật, nhép mỏ, cặp mỏ, chỗ nghỉ của giọng (Hải Đăng thêm đúng chữ), số, chống lặp),
`qa_safe.py` S1–S14, và hai cổng riêng: `V6_luat_khuon` (luật cú và nhịp), `V6_bua_to_nhat` (tiếng búa). Búa mở màn: đỉnh 50 ms của búa phải bằng 120 % đỉnh 50 ms của riêng giọng trong bản đã trộn (cao hơn 1,6 dB, lệch tối đa 0,5 dB; `to_bang_giong`, `to_sai_so_db`), và không tiếng nào to hơn búa: lúc trộn máy tự hạ tiếng đó, không nâng búa. Tập cũ ghi búa cuối: búa to nhất video, như cũ. Tập có búa mở màn thêm `V6_bua_mo_man`: đo trên bài giọng thật, từ giây 0 tới tiếng nói
đầu tiên quá 1 s là chặn. Giọng đọc từ trước 26/12/2026 chừa 1,38 s nên phải chạy lại bước giọng; S14 đọc chữ trên khung hình để chắc chưa đọc thì chưa có phụ đề.

**Quoc Thinh không bị chấm chữ** (Sếp chốt 28/12/2026, `docs/GIONG_DOC.md` mục 3). Hai đoạn dưới đây chỉ áp cho giọng dự phòng Hải Đăng.

**Nghe lệch chỉ ở cặp r/d/gi hoặc tr/ch** (cả hai mô hình): giọng miền Bắc đọc giống nhau nên máy chỉ cảnh báo, cắt đoạn đó ra `outputs/<id>/qc/nghe_lai/cau_NN.mp3` để Sếp nghe.
Lệch thêm bất cứ chỗ nào khác (dấu, vần, chữ khác, thiếu chữ) thì vẫn chặn.

**Giọng khô đúng mà trộn nhạc xong máy nghe sai:** máy tự thử lùi lúc nhạc vào (`config/bang_so.json`, `video.nhac_lui_thu`), trộn lại phần tiếng rồi nghe lại, chưa tính là một
lượt sửa. Lùi là kéo dài chỗ lặng ở đầu bài (`music_cut`), nên nhạc không vào trước khi búa gõ xong, vẫn vào từ đầu đoạn đã chọn và vẫn bằng 20 % giọng; mức nào trượt cổng nhạc thì bỏ.
Đổi giọng, bài hay đoạn nhạc thì mức đã nhớ hết hiệu lực. Giọng khô cũng sai thì không thử, xử lý như cũ.

Cổng S6 "thẻ có nội dung thật" của khuôn v6: mảng một màu phẳng (rèm, cột, nền thẻ) **không tính là nội dung**. Chỗ trống liền lớn nhất đứng yên suốt 3 s
không được quá 16 % vùng thẻ (bản đạt đo được 10,6 %; bản bị chê thẻ trống 18–21 %). Trần nằm ở `config/bang_so.json`.

Vài ngưỡng `qa_safe` được nới **chỉ cho khuôn v6**, vì bản gốc Sếp đã duyệt chạm các ngưỡng đó: mặt bàn gỗ trơn ở đáy lúc gõ búa; ảnh phụ hiện thêm
giữa thẻ tối thiểu 1,5 s (ảnh chính vẫn 2,5 s); tối đa 2 chỗ đổi hình cách nhau dưới 1,5 s; tối đa 3 chuyển cảnh liền cùng hướng.
Máy không chấm được "mở đầu yếu" hay "tương tác gượng": người chấm vẫn phải xem trọn video, và Sếp duyệt trước khi đăng.
