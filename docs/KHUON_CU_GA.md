# Cú và Gà: khuôn cu_ga (Sếp duyệt 25/12/2026)

Kể chuyện bằng hai nhân vật: **gà là "bạn"**, gặp chuyện; **cú luật sư là người chốt**. Tên hiển thị của khuôn nằm ở đúng một chỗ: `assets/kho/cu_ga.json`, mục `ten_hien_thi`.
Bật bằng `"khuon": "cu_ga"` trong `episode.json`. Tập mới:

```bash
make_episode.py --topic '…' --series … --id <id> --khuon cu_ga [--chu-ky '<câu chữ ký riêng của tập>']
```

Nghiên cứu, duyệt lời, giọng, nhạc, trộn, chấm, duyệt trước khi đăng: dùng chung với khuôn v6 (`docs/QUY_TRINH_CHUAN.md`, `docs/KHUON_V6.md` mục 3, 4). File này chỉ ghi chỗ khác.

## 1. Cố định và thay đổi

| Cố định ở mọi tập | Khác nhau từng tập |
|---|---|
| Mở màn: cú gõ búa đúng 1 phát, gà nhảy dựng; câu 1 trong 1 giây, tiếng búa bằng 120 % giọng. Khung 0 đã có bảng chữ chủ đề hoặc vật chính (mục 3a) | chữ chủ đề (`chu_de`), vật trên bàn (`vat`) hoặc vật rơi (`roi`), dáng gà lúc đầu |
| Cảnh cuối: cú cốc đầu gà đúng **chữ cuối** của câu chữ ký | câu chữ ký (mặc định ở `assets/kho/cu_ga.json`) |
| Cảnh mời vào nhóm: bình luận được ghim, cú chỉ đúng nút bấm | câu mời, dáng cú, bên cú đứng |
| Gà trắng, khăn xanh, mào là cảm xúc; con cú duy nhất là cú luật sư | dáng, vai phụ, đồ vật, nền |
| Lông chỉ giảm, không mọc lại; mỗi lần mất lông một cách khác; không máu | mất mấy lần, vì chuyện gì |

## 2. Lời

- Cả bài là một câu chuyện liền mạch của "bạn". Trong lời không gọi người xem là gà; chỉ câu chữ ký mới nói.
- Cách viết lời: `docs/VIET_LOI.md`. Phần cuối của `segments` gồm lời mời nhóm rồi tới **câu chữ ký**.
- Máy tự thêm câu chữ ký khi viết lời; nó nằm trong lời Sếp duyệt và khoá, tính vào độ dài video, không tính là câu mời. Đổi riêng một tập: `--chu-ky`,
  hoặc sửa thẳng câu cuối trong `narration.md`. Bảng ở cảnh cuối lấy vế trước dấu phẩy đầu tiên của câu này, nên vế đó phải ngắn.

## 3. `canh.json`

Ví dụ bịa, đủ một bài: `examples/mau_cu_ga_gio_qua/`. Bảng tra đầy đủ (kiểu cảnh, lớp, dáng, đồ vật, tiếng): `python scripts/khuon_cu_ga.py bang`.

- `chu_de`, `khong_khi`, `nhac`, `anh`: như khuôn v6. `dinh`: các cụm từ không được tách dòng trong phụ đề.
- `canh`: danh sách cảnh theo thứ tự. Cảnh đầu là `bua_mo`; câu cuối (chữ ký) máy tự dựng, đừng khai. Các kiểu còn lại: `dien` (mặc định), `vat_long`, `can_mat`, `moi_nhom`, `rieng`, và các cảnh màn hình ở mục 3b.
- Cảnh thường khai `lop`, lớp sau đè lớp trước: `{"ga": [["dac_y", null], ["vui", "1:giá"]], "x": 360}`, `{"so": "100 đô", "luc": "1:một"}`.
  Chữ và số tự thu cỡ cho vừa một dòng, tự chừa mép 60 px.
- Mốc neo vào chữ trong giọng, viết như v6: `"3:lấy"`, `"5:giật+0.3"`, `"S4"`, `"E4"`.
- Cảnh có số phải khai `"viDu": true` (máy in nhãn VÍ DỤ) hoặc `"nguon": "<mã trong research.json>"`.
- `vai`: vai phụ, đồ vật riêng của tập, `{"<tên>": {"src": "episodes/<id>/….png", "mo_ta": …}}`: PNG hoặc WebP nguyên con, nền trong suốt, có dòng nguồn trong
  `episodes/<id>/credits.json` (mục `images`). Thiếu ảnh thì bước asset dừng và ghi cần vẽ gì. Máy không tự vẽ vai phụ.
- `tieng_bo`: tên tiếng tự động muốn bỏ ở một chỗ; `lang_nhac`: đoạn cho nhạc lặng.
- Ảnh chụp phải hiện hơn 2,5 giây. Câu dài đã cắt cụm thì một cụm thường không đủ: cho cảnh có ảnh kéo qua hai cụm, `"cau": [7, 8]`, chữ đổi theo từng cụm.
- Khoảng trống đứng yên 3 giây quá trần thì cổng S6 chặn: cho chữ hiện sớm hơn, dời nhân vật, thêm vật, hoặc tách cảnh.

- `dan`: dàn nhân vật, **không khai** thì là gà và cảnh cốc đầu. `{"chinh": …, "ket": …}`: `chinh` là `"ga"`, tên một vai của tập, hoặc `null` (chỉ có cú).
  Muốn làm video một mình cú thì dùng khuôn `cu_ke` (`docs/KHUON_CU_KE.md`), đừng khai ở đây. Khác gà thì mở màn và lời mời tự đổi theo, cảnh kết là `"canh"`: tập tự khai cảnh cho câu cuối. Chỉ khai khi Sếp giao; luật lông và cảnh cốc đầu chỉ áp khi có gà.
  Thêm kiểu kết mới dùng chung: `KET` trong `scripts/khuon_cu_ga.py` và `remotion-app/src/cu_ga/co_dinh.tsx`.

### 3a. Đời 2: `"doi": 2` (Sếp duyệt 27/12/2026, áp cho cả khuôn `cu_ke`)

Tập mới khai `"doi": 2` ở đầu `canh.json`; thiếu thì `--validate` báo lỗi. Tập làm trước đó (đã có `asset.lock.json`) không khai và dựng lại y như cũ.

- **Khung 0** phải cho người tắt tiếng biết video nói gì. Trong cảnh `bua_mo` khai ít nhất một trong hai:
  `"chu_de": "Bán giỏ quà, lãi?"` là bảng chữ 3–5 tiếng treo sẵn; `"vat": {"do": "khay_banh"}` hoặc `{"anh": "…"}` là vật chính nằm sẵn trên bàn (ảnh ở `vat` phải dùng tiếp ở cảnh câu 1).
  Có `vat` thì bỏ `roi`; có `chu_de` thì `roi` không dùng bảng. Cú gõ búa giữ nguyên 1 giây.
- **Cảnh mời** (`moi_nhom`): bình luận có link được ghim và tên nhóm, cú chỉ vào nút, nút nhún mỗi 1,1 giây. `cu`: `go_bang`, `bung` hoặc `choc`; `ben`: `trai`, `phai`.
  Tên nhóm và link lấy ở `config/kenh.json`, dùng chung mọi format, đừng khai lại trong cảnh. Chưa có thì để trống: màn hình ghi chữ chung, không có link.

### 3b. Cảnh màn hình (dùng chung cho `cu_ke`, cần đời 2)

Câu nhắc tới thứ có thật thì cho xem ảnh thật thật to. Người viết chỉ khai vài dòng, máy tự tính chỗ, cỡ chữ, đường máy quay (`scripts/canh_man_hinh.py`). Trường của từng kiểu: `khuon_cu_ga.py bang`.

| Kiểu | Dùng khi | Khai chính |
|---|---|---|
| `anh_lon` | món hàng, vật, nơi chốn có thật | `anh`, `phong`, `nhan` |
| `trang_web` | công cụ, sàn, văn bản: ảnh chụp trang có thanh địa chỉ | như trên, `dia_chi` |
| `chat` | hỏi đáp với khách, với công cụ AI | `ten`, `tin` |
| `lenh` | lệnh gõ vào máy | `dong` |
| `hai_cot` | so sánh hai lựa chọn | `trai`, `phai`, `chon` |
| `cong_cu` | 2–4 công cụ, mỗi cái một ảnh kết quả | `ds` |

- Ảnh chiếm từ 35 % màn hình. Cú (hoặc gà: `"ga"` thay `"cu"`, chỉ khuôn cu_ga) đứng chồng góc dưới; đổi bên bằng `"ben"`.
- `phong`: `["8:ảnh", x, y, rộng, cao]`, bốn số là phần của ảnh từ 0 tới 1. Máy phóng tới đó đúng chữ "ảnh" của câu 8, tối đa 2 lần. Ảnh màn hình không khai `phong` thì máy tự phóng vào đoạn có chữ `den`; `"phong": []` là đứng yên. Cú che chỗ đang phóng thì `V6_luat_khuon` chặn.
- Ảnh màn hình khai `"loai": "man_hinh"` kèm link trang, máy tự chụp: [`DOAN_PHIM.md`](DOAN_PHIM.md) mục 1. Không thấy rõ mặt người, không lộ tài khoản; bàn tay, người từ sau lưng thì được.
- Đoạn phim 2–5 giây: lớp `{"doan": "<tên>"}`, [`DOAN_PHIM.md`](DOAN_PHIM.md) mục 2.
- Đọc `examples/mau_cu_ke_anh_mien_phi/`: đủ sáu kiểu, bảy hình thật.
- Thêm kiểu mới: một mục ở `KIEU_MOI`, một hàm ở `MAY` (`scripts/canh_man_hinh.py`), một phần vẽ ở `ManHinh` (`remotion-app/src/cu_ga/man_hinh.tsx`). Lớp mới khai `hops` và `chus` để các cổng soát được chữ.

**Cảnh viết riêng bằng mã**, chỉ khi dữ liệu không diễn được: `episodes/<id>/canh_rieng.tsx` (ngoài git), xuất `CANH = { ten: ({ s, c }) => … }`, dùng lại hình ở
`remotion-app/src/cu_ga/hinh.tsx`. Trong `canh.json`: `{"kieu": "rieng", "ve": "ten", "cau": …, "m": {…}, "chu": [mọi chữ vẽ ra], "dang": ["ga:lo_1"]}`.
Máy chép sang `remotion-app/src/rieng/<id>/` (cũng ngoài git) lúc dựng. Phải khai `chu` và `dang` vì các cổng đọc từ đó. Máy viết không dùng kiểu này.

## 4. Kho

| Kho | Ở đâu |
|---|---|
| Gà (4 mức lông), đồ vật, dáng cú riêng, cảnh cốc đầu; bảng dáng, tiếng | `remotion-app/public/cu_ga/`, `assets/kho/cu_ga.json` |
| Dáng cú dùng chung | `remotion-app/public/mascot*` (bảng ở `assets/kho/dang.json`; 6 dáng ẩn vẫn ẩn) |
| Tiếng làm tại repo hoặc CC0 | `remotion-app/public/sfx/` |
| Tiếng gà, tiếng nhổ, tiếng bật (Pixabay, cấm phát lại nguyên file) | **ngoài git**: `$VH_HOME/data/kien-thuc-ecom/_tieng/`, đổi bằng `VH_TIENG_DIR` |

Máy mới: `python scripts/khuon_cu_ga.py tieng` báo file còn thiếu kèm tác giả, link; `tieng --tu <thư mục>` chép vào kho sau khi đối chiếu sha256. Thiếu tiếng thì không dựng.
Kho ảnh giữ dưới 15 MB (test canh).

## 5. Cổng máy

Bộ dựng ghi `scene.json` (cảnh, chữ, ảnh, dáng, tiếng, vùng thẻ và phụ đề) nên `scripts/qa_v6.py` chạy đủ như v6, **cùng ngưỡng**: G4, G5, G5b, G6, G7, G9, G20, G23, S1–S14,
`V6_luat_khuon`, `V6_bua_to_nhat`, `V6_bua_mo_man`. Thêm `CG_nguon_hinh`: mọi hình trong phim phải nằm trong kho hoặc có nguồn ở `credits.json`.

`V6_luat_khuon` của khuôn này soát: đúng 1 tiếng búa; câu nào cũng có cảnh; cảnh ≤ 12 giây; lông không mọc lại; các lần vặt khác cách; mỗi lúc một con cú; cú không che chữ;
chữ trong vùng cho phép và không đè nhau; số có `viDu` hoặc `nguon`; đúng 1 cảnh mời; cuối bài gà đủ lông hoặc gần trụi (cảnh cốc đầu chỉ có hai bản đó).

Chống lặp (G20): thân bài so theo kiểu cảnh + dáng gà + vật chính; bộ trò gồm các dáng cú và các cách mất lông, trùng không quá một nửa với từng tập trong 3 tập gần nhất.
Tập nào cũng vặt đủ 3 lần thì phần dáng cú phải đổi nhiều hơn.

Không áp dụng, có lý do:

| Luật | Vì sao |
|---|---|
| R8 khung kết phải khác 3 tập gần nhất | cảnh cốc đầu là chữ ký, giống nhau có chủ ý. Báo cáo G20 ghi rõ. Tập tự khai cảnh kết thì luật vẫn áp |
| Luật trò của v6 (6–8 trò, cú phá thẻ trong 3 giây đầu, không hai câu liền) | hình do gà và cảnh dẫn, cú chỉ vào để chốt. Vẫn đếm lượt cú (tối đa 8), cấm vắng cú cả bài |
| R5 chuyển cảnh | cảnh cắt thẳng, không có kiểu chuyển để đếm |
| S4, S11 (ảnh chụp) | chỉ có gì để đo khi tập khai `anh` |
