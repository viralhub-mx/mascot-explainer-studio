# Phong cách 6: khuôn the_ke (Sếp cho lên chính thức 29/12/2026)

Thẻ thông tin và ảnh thật cỡ lớn, bố cục chừa chỗ cho nút của Reels. **Không có cú, không có nhân vật nào, không có búa mở màn.**
Tên hiển thị nằm ở đúng một chỗ: `assets/kho/the_ke.json`, mục `ten_hien_thi`.
Bật bằng `"khuon": "the_ke"` trong `episode.json`. Tập mới:

```bash
make_episode.py --topic '…' --series … --id <id> --khuon the_ke [--kenh <mã bộ nhận diện>]
```

Cùng luồng, giọng, kho nhạc và hai lần Sếp duyệt với các khuôn khác. Bộ dựng: `scripts/khuon_the_ke.py`, hình: `remotion-app/src/the_ke/`. File này đủ để viết một tập.

## 1. Cố định và thay đổi

| Cố định ở mọi tập | Khác nhau từng tập |
|---|---|
| Vào lời ngay, không chờ búa. Khung 0 đã có ảnh thật và chữ của câu 1 | ảnh và chữ mở đầu |
| Thẻ nằm trong vùng an toàn; phụ đề canh trái, tối đa 2 dòng, câu dài tự chia khúc; 18 % đáy sạch; cột nút bên phải không có chữ | kiểu cảnh, thứ tự cảnh |
| Cảnh cắt hoặc trượt, không mờ chồng. Hướng trượt và tiếng động máy tự đặt | lúc hiện của từng món, neo vào chữ trong giọng |
| Kết bằng đúng một cảnh `moi_nhom` | tiêu đề, bên và dạng của cảnh mời |
| Màu và tên nhóm lấy theo bộ nhận diện của kênh (mục 4) | kênh nào |

Mọi con số (vùng, cỡ chữ, thời lượng) ở `config/bang_so.json`, mục `the_ke`.

## 2. Lời

- Cách viết lời: `docs/VIET_LOI.md`. Người nói là người kể của kênh, không phải cú; gọi người nghe là "bạn".
- Tình huống dựng để minh hoạ thì nói rõ là ví dụ; luật, phí, hạn chót phải có nguồn.
- Phần cuối của `segments` là lời mời nhóm.

## 3. `canh.json`

Ví dụ đủ một bài: `examples/mau_the_ke_ten_anh/`. Bảng tra đầy đủ (kiểu cảnh, trường, màu, hình vẽ sẵn, tiếng): `python scripts/khuon_the_ke.py bang`.

Đầu file có `chu_de`, `khong_khi`, `nhac`, `anh` như khuôn v6; `dinh` là các cụm từ không nên tách dòng.

### Trường chung của mọi cảnh

| Trường | Nghĩa |
|---|---|
| `id`, `kieu` | tên cảnh, kiểu cảnh |
| `cau` | câu số mấy, hoặc danh sách `[3, 4, 5]`. Câu nào cũng phải có cảnh |
| `vao` | mốc vào cảnh; bỏ trống thì vào đầu câu |
| `nen_anh` | ảnh thật làm dải phía trên thẻ, cho cảnh vốn chỉ có thẻ |
| `viDu`, `nguon` | cảnh có số thì phải khai một trong hai: `"viDu": true` (máy in nhãn VÍ DỤ) hoặc `"nguon": "<mã trong research.json>"` |
| `tieng` | bỏ trống thì máy đặt theo hành động. `[]` là tắt tiếng cảnh đó; tự khai thì `[["pop", "6:chọn"]]` |

Mốc (`luc`, `vao`) neo vào chữ trong giọng: `"3:lấy"`, `"5:giật+0.3"`, `"S4"` (đầu câu 4), `"E4"` (hết câu 4).
Màu khai bằng chữ, không ghi mã màu: `A` nhấn, cảnh báo · `B` thông tin · `G` được, đúng · `Y` tiền, ví dụ · `N` trung tính.

### 13 kiểu cảnh

| Kiểu | Dùng khi câu nói về | Bắt buộc |
|---|---|---|
| `anh_tran` | một vật, một tình huống, một con số; câu mở đầu | `anh`, `dong` (1–2 dòng) |
| `luoi_logo` | bốn cái tên có thật | `tieu_de`, `o` (đúng 4) |
| `ten_lon` | một cái tên cần nhớ | `logo`, `ten`, `luc` |
| `man_hinh` | bấm vào đâu trên trang nào | `anh`, `dia_chi`, `buoc`, `nut` |
| `buoc` | các bước theo thứ tự | `o` (2–4) |
| `hang_khoa` | nhiều thứ bị khoá | `tieu_de`, `o` (2–4), `khoa` |
| `so_to` | một con số | `tren`, `gia_tri`, `don_vi`, `luc` |
| `hoa_don` | các khoản tiền | `tieu_de`, `dong` (2–5) |
| `lenh` | câu lệnh hay mẫu chữ để chép | `nhan`, `lenh`, `go`, `the` (1–2) |
| `hai_cot` | được và không, nên và đừng | `tieu_de`, `trai`, `phai` |
| `thanh_muc` | tới một mức thì dừng | `tieu_de`, `dang`, `vach`, `ngung` |
| `so_do` | ba việc nối nhau | `o` (đúng 3) |
| `moi_nhom` | lời mời, luôn là cảnh cuối | `tieu_de` (2 dòng), `ghim`, `mui` |

- Hai cảnh liền nhau không cùng kiểu, cả bài dùng ít nhất 5 kiểu. Một cảnh dài tối đa 7,5 giây.
- Chữ trên thẻ ngắn: rộng quá ô dù đã ở cỡ nhỏ nhất thì máy báo đúng dòng cần viết lại. Khai thừa hay sai tên trường thì máy báo ngay.
- `moi_nhom` không khai tên nhóm, link. Trùng khung kết với tập trước thì máy tự đổi `ben` (`phai`, `trai`), `dang` (`duoi`, `tren`).

### Ảnh thật và ảnh màn hình

- Cảnh đầu phải có ảnh thật. Ảnh thật có mặt ít nhất một nửa thời gian video. Câu nói tới vật gì thì ảnh là đúng vật đó.
- Ảnh khai ở mục `anh` như mọi khuôn: `cau`, `vat`, `y`, `tu_khoa` (tiếng Anh, để tìm ảnh kho), `cam`. Ảnh có bàn tay thì được, thấy rõ mặt người thì cấm.
- Logo lấy trong `remotion-app/public/logos/` (viết `logos/<tên>.svg`). Logo riêng của tập phải có dòng nguồn trong `credits.json`.
- Ảnh màn hình là ảnh chụp trang có thật, khai `"loai": "man_hinh"` và `web` như [`DOAN_PHIM.md`](DOAN_PHIM.md) mục 1. Máy chụp khổ dọc `390:600` cho khuôn này; ảnh thấp quá thì báo lỗi.
- Nút phải bấm: `"nut": {"chu": "Đổi tên", "luc": "10:Đổi tên"}`. `chu` viết y như trên trang; máy tự tìm chỗ nút, phóng tới và khoanh lại. Trang không có chữ đó thì máy báo và liệt kê vài dòng đầu của trang.
  Ảnh chép tay vào không có bản đồ chữ thì khai thêm `x`, `y`, `w`, `h` của nút theo phần của ảnh (0 tới 1).
- **Không vẽ giao diện giả.** Không chụp được trang thật thì đổi sang `buoc`, `lenh` hoặc ảnh vật thật.
- Khuôn này chưa chiếu được đoạn phim (`doan`). Cần thì dùng ảnh màn hình.

## 4. Bộ nhận diện theo kênh

Tên kênh, nhóm được mời và màu nằm ở `config/kenh.json`, mục `bo_nhan_dien`. Hiện chỉ khuôn này đổi màu theo kênh.

| Mã | Kênh | Màu | Nhóm |
|---|---|---|---|
| `kien_thuc_ecom` (mặc định) | Kiến thức Ecom | màu gốc của repo: nền kem, nhấn cam đất | nhóm chung ở đầu file |
| `luat_de_hieu` | Luật Dễ Hiểu | màu gốc của repo; nhãn tên kênh đỏ rượu `#7A182E` phía trên thẻ | để trống, hiện chữ chung "Nhóm của kênh" |

**Chọn kênh cho một tập:** `--kenh <mã>` lúc tạo tập, hoặc `"kenh": "<mã>"` trong `episode.json`. Không khai thì lấy `mac_dinh`. Mã lạ thì máy báo lỗi, không tự đoán.

**Thêm một kênh:** thêm một mục vào `bo_nhan_dien`, không sửa code.

| Trường | Nghĩa | Bỏ trống thì |
|---|---|---|
| `ten` | tên kênh, bắt buộc | |
| `nhan` | nhãn tên kênh phía trên thẻ, đứng yên suốt video: `chu`, `nen`, `mau_chu` (cũng là màu viền), `bieu_tuong` (hình vẽ sẵn, hiện có `can_can`), `nen_bieu_tuong`; khai thì đủ cả năm | giữ dòng tên nhỏ giữa thẻ và phụ đề |
| `nhom` | `{"ten", "link"}` của nhóm được mời | không khai: dùng nhóm chung; khai mà để rỗng: chữ chung, máy không bịa tên hay link |
| `mau.nen`, `ke`, `vet`, `nen_tren` | nền, đường kẻ, vệt, dải hai màu phía trên thẻ | không khai `mau`: màu gốc của repo |
| `mau.tong` | đủ năm tông `A B G Y N`; mỗi tông có `c` màu chính, `tint` nền thẻ, `mid` nền nhạt, `dk` chữ đậm trên nền thẻ, `on` chữ trên màu chính | |

Thêm hay đổi màu xong thì đo: `python scripts/kenh.py do <mã>`. Lệnh in tỉ lệ tương phản của từng cặp chữ và nền; chữ đọc được cần từ 4,5 : 1. Bộ không khai `mau` thì chỉ đo nhãn, không có nhãn thì không in gì.

**Kênh có nhãn** (y 161–259, giữa khung, số đo ở `config/bang_so.json`, mục `the_ke.nhan_kenh`): cổng S2 vẫn cấm chữ ở 14 % đầu, chỉ bỏ qua chữ vừa nằm trong đúng ô nhãn vừa khớp chữ của nhãn. Chọn ảnh mà vật chính nằm dưới nhãn (y từ 270) ở `anh_tran`; ở dải `nen_anh` thì tâm ảnh tự dời lên trên nhãn, chỉnh thêm bằng `pos`.

Lời, chữ trên thẻ và ảnh cũng không được nhắc tên kênh khác.

## 5. Cổng máy

Các cổng khác trong [`QUY_TRINH_CHUAN.md`](QUY_TRINH_CHUAN.md) giữ nguyên ngưỡng: vùng sạch, tốc độ đọc, cỡ chữ, chữ đè chữ, thẻ trống, độ dài, nguồn ảnh, số có nguồn, nhạc 20 % giọng, chống lặp với tập trước.

`V6_luat_khuon` soát thêm luật riêng ở mục 1 và 3. Hai cổng riêng: `TK_khong_nhan_vat` (không hình cú, gà, không tiếng búa) và `TK_vao_loi` (câu 1 bắt đầu trong 0,5 giây đầu, đo trên file giọng).
Nhắc, không chặn: ảnh của một bước hiện dưới 1 giây; hai tiếng động cách nhau dưới 0,4 giây.

Không áp dụng, có lý do:

| Luật | Vì sao |
|---|---|
| Búa mở màn: S14, `V6_bua_to_nhat` | không có búa; thay bằng `TK_vao_loi` |
| Nhép mỏ: `G5b_lipsync`, `G5_beak_pairs` | không có nhân vật nói |
| S13 lượt cú; so dáng cú và trò của cú với tập trước | không có cú; thay bằng `TK_khong_nhan_vat` |

Trước khi dựng cả bài, `scripts/hop_cau.py` vẫn soát hình có đúng câu không, chỉ bỏ câu hỏi về nét mặt cú. Người chấm theo [`RUBRIC_CHECKER.md`](RUBRIC_CHECKER.md), mục "Khuôn the_ke".

Soát file cảnh khi chưa có giọng: `make_episode.py --validate episodes/<id>/episode.json`. Xem ảnh tĩnh: `scripts/anh_thu.py` (README mục 4).
