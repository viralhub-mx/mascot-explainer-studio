# Cú Soi Ảnh: khuôn v5 (Sếp duyệt 22/12/2026)

> Khuôn v5 còn gọi là **Cú Soi Ảnh**. Từ 27/12/2026 tập mới dùng được bằng luồng một lệnh: `make_episode.py --khuon v5` (mục 0). Tập v5 đã dựng thì dựng lại y như cũ, vì thứ mới chỉ bật khi tập khai `"buaDau": true`. Khác khuôn v6 ở 3 chỗ:
> - khung kết, chuyển cảnh, cách hiện ảnh so với **2 tập** trước (v6: 3 tập); nhạc thì khuôn nào cũng so 3 tập; kiểu mở đầu thì không khuôn nào so (Sếp bỏ 24/12/2026);
> - tập cũ (không khai `buaDau`): búa gõ **ngay trước câu mời**. Tập mới: búa mở màn như mọi khuôn;
> - còn dùng 6 dáng `curious, pointing, shocked, magnifier, eureka, sign` (v6: đã ẩn).
> Khung cuối `go_bua` (cú quay lại gõ búa vào khung chữ) **tắt mặc định** theo Sếp chốt 22/12/2026: máy không tự chọn nữa, chỉ dùng khi tập ghi rõ.

Bật bằng **một dòng** trong `episode.json`: `"khuon": "v5"`. Tập không khai dòng này dựng y như trước.

## 0. Tập mới: búa mở màn và luồng một lệnh (27/12/2026)

    VH_MODE=run python scripts/make_episode.py --topic '<chủ đề>' --series bh --id <id> --khuon v5

- Cùng các bước, cùng hai lần duyệt của Sếp như bốn khuôn kia ([`QUY_TRINH_CHUAN.md`](QUY_TRINH_CHUAN.md)). Chỉ có một file `episode.json`, không có `canh.json`. Mẫu: `examples/mau_v5_xep_ke/episode.json`.
- Máy tự ghi `"khuon": "v5"` và `"buaDau": true`. Khi đó trong 1 giây đầu: thẻ của câu 1 đã đứng sẵn, cú giơ búa gõ một phát, bàn rút đi, cú về chỗ rồi mới đọc câu 1. Chưa đọc thì chưa có phụ đề. Tiếng búa bằng 120 % giọng, nhạc lặng quanh nhát búa. Số lấy ở `config/bang_so.json`, mục `cu.bua_dau`, dùng chung với khuôn v6.
- Đã có búa mở màn thì không dùng khung cuối `go_bua` (búa đúng một phát); máy chặn nếu khai cả hai.
- Bàn búa là bàn thấp, đứng trọn trên vạch đáy sạch.
- **Chưa chiếu được đoạn phim, chưa tự chụp trang web.** Khai `doan`, `phim` hay file mp4 trong thẻ là máy báo lỗi và chỉ cách đổi. Cần đoạn phim thì làm bằng Cú Diễn, Cú Kể Chuyện hoặc Cú và Gà. Ảnh màn hình dùng được nếu có sẵn file, khai `"loai": "man_hinh"` ở ô ảnh.
- Cổng máy: `V5_bua_mo_man` (gõ xong rồi mới đọc, trong 1 giây) và `V5_bua_to_nhat` (búa đúng 120 % giọng) chặn FINAL, thêm vào các cổng S ở mục 3.

## 1. Ba bố cục (`"boCuc"` ở cả tập hoặc ở từng câu)

| Mã | Khi nào | Cú | Phụ đề |
|---|---|---|---|
| **B** (mặc định) | cảnh thường | bên phải, cạnh phụ đề | bên trái, canh trái |
| **C** | ảnh lớn, cảnh cú tương tác với thẻ | đứng trong thẻ | dải dưới thẻ, canh giữa |
| **A** | dự phòng | giữa, nhỏ hơn | trên đầu cú, canh giữa |

- Toạ độ nằm ở `config/bang_so.json` mục `bo_cuc`. Không ghi số trong mã.
- **18 % đáy (y ≥ 1574) chỉ có nền giấy**: không cú, không bảng, không chữ, không thẻ.
- C mà cảnh không có ảnh lớn thì máy tự lùi về B và ghi cảnh báo.
- Cú là ảnh PNG gốc, đổi dáng ở đáy nhịp nhún, không hoà mờ. Khi đổi bố cục, cú đi đường không quệt qua phụ đề.

## 2. Giọng

Giọng chính Quoc Thinh đọc cả bài một lượt, không chỉnh từng câu ([`GIONG_DOC.md`](GIONG_DOC.md)). Khi dùng Hải Đăng, khuôn v5 (hoặc tập không khai `voiceTempo`) dùng **bộ chỉnh nhịp chuẩn**: từng câu về đích 4,46 tiếng/giây, trần 4,5; nghỉ giữa câu
0,22 s, sang mục 0,52 s. Mã: `scripts/build_audio.py` → `chinh_nhip`. Số: `bang_so.json` mục `giong`.

## 3. Máy tự kiểm `scripts/qa_safe.py`

Chạy tự động trong `run_qa.py`. Khuôn v5: trượt là **chặn FINAL**. Khuôn cũ: chỉ cảnh báo. Chạy tay:

    VH_MODE=edit python scripts/qa_safe.py <video.mp4> --scene <scene.json> --episode <episode.json> --voice <voice_report.json>

| Cổng | Bắt lỗi gì | Chặn |
|---|---|---|
| S1 | có hình/chữ ở 18 % đáy | có |
| S2 | có chữ ở 14 % đầu | có |
| S3 | câu đọc quá trần của giọng đang dùng (Quoc Thinh 5,2, Hải Đăng 4,5 tiếng/giây; báo rõ câu nào, tốc độ bao nhiêu) | có |
| S3b | nghỉ sang mục không dài hơn nghỉ giữa câu | báo |
| S4 | ảnh hiện dưới 2,5 s | có |
| S4b | hình đổi dồn dập (≥ 2 lần cách nhau < 1,5 s) | có |
| S5 | chữ dưới 10 px trên màn hình rộng 390 px (từ 10 tới dưới 12 px: chỉ nhắc) | có |
| S6 / S6b | thẻ gần trống quá 10 % thời lượng / vùng thẻ trống trơn > 0,2 s | có |
| S7 | phụ đề bị che hoặc chữ đè chữ > 0,3 s | có |
| S8 | dưới 45 s hoặc từ 120 s trở lên (ưu tiên 45–60 s, dài hơn chỉ nhắc) | có |
| S9 | lặp với tập trước (chi tiết `anti_repeat.py`) | có (từ Đợt 2) |
| S10 | khung cuối cũ hoặc giống tập trước | báo |
| S11 | ảnh không rõ nguồn, hoặc dưới 50 % ảnh thật | có |
| S12 | gần như chỉ một màu nhấn | báo |
| S13 | cú lên thẻ quá 4 lần, lặp động tác, lặp dáng | báo |
| S14 | búa quá 1 lần, sai chỗ, hoặc dùng để hiện chữ | chặn |

Giới hạn đã biết: máy **không** chấm được "mở đầu yếu", "hiệu ứng đơn điệu", "tương tác gượng". Người chấm vẫn phải xem.

## 4. Chống lặp

Dấu vân tay mỗi tập nằm ở kho chung ngoài git (`$VH_HOME/data/kien-thuc-ecom/_dau-van-tay/`), mọi workspace đọc chung. `VH_MODE=edit`
chỉ ghi vào `data/_sandbox/`.

## 5. Thẻ hiển thị `hienThi` (8 kiểu)

Một câu = một thẻ, đứng một mình dưới thanh mục (không ghép với thẻ khác). `"kieu"` ghi tên kiểu, hoặc `"auto"` để máy xoay vòng chọn.

| `kieu` | Là gì | Bắt buộc | Thêm được | Bố cục | Việc của cú |
|---|---|---|---|---|---|
| `anh_tran` | ảnh kín thẻ, bảng chữ trên góc | `image`, `chu` | `phu`, `tem` | B, C | go, day, keo, hat, xe |
| `anh_so` | ô số to bên trái, ảnh bên phải | `image`, `so` | `nhan`, `donVi`, `phu`, `soAt`, `phuAt` | B, C | go, hat, xe |
| `chong_anh` | 2–3 ảnh kiểu ảnh in, đọc tới đâu sáng tới đó | `items[{image, nhan, at}]` | | B | day, go, keo |
| `khung_may` | cửa sổ máy tính có việc cần làm và nút bấm | `items[{text, at}]`, `nut` | `nutXong`, `logo`, `tieuDe`, `image` | B, C | bam |
| `logo_vat` | biển treo có logo, sau lưng là ảnh thật | `image`, `logo` | `nhan`, `items` | B, C | go, day |
| `dong_tien` | đồng tiền đi từ nơi này sang nơi kia | `tu`, `den` (mỗi bên `logo` hoặc `image`, `nhan`, `so`) | `mat`, `matAt` | B | keo |
| `lo_ra` | tờ giấy che cả thẻ, xé hoặc hất ra | `image`, `chu`, `che` | `phu` | B, C | xe, hat |
| `anh_nen_cu` | ảnh lớn, cú đứng trong ảnh | `image`, `chu` | `phu`, `tem` | C | go, day, keo |

- `chu` xuống dòng bằng `\n`. Ảnh có số in sẵn (mặt máy tính, tờ tiền) thì khai `"soTrongAnh": ["12"]` ở ô ảnh.

## 6. Cú tác động lên thẻ (`cuLam`)

    "cuLam": {"viec": "go", "vao": "<chữ đang đọc lúc chạm>"}

`go` gõ · `day` đẩy · `keo` kéo · `bam` bấm nút · `hat` hất tờ che · `xe` xé tờ che. Hai việc sau cần `"che"` (chữ trên tờ che).

- Cú và vật dùng chung một công thức (`remotion-app/src/khuon/tacDong.ts`), nên đầu ngón tay luôn trùng vật; `tests/test_dot2.py` đo mọi tổ hợp, lệch phải < 1 px.
- Máy tự dời lúc chạm nếu thẻ chưa đứng yên hoặc cú không kịp về chỗ. Tờ che phải ở trên màn ≥ 1,5 s, thứ lộ ra ≥ 1,4 s (thiếu thì báo).
- Mỗi việc có họ tiếng động riêng.
- **Cú vừa phải (Sếp chốt 22/12/2026):** cú lên thẻ khoảng **4 lần mỗi video** (tính cả gõ búa), chỉ ở ý chốt, **mỗi lần một động tác khác nhau**.
  Câu khác cú đứng dưới, đổi dáng, không nhảy. Thẻ vẫn tự chuyển động đúng chữ: `"tuLam": {"vao": "..."}` (bỏ trống thì máy tự đặt).
  `"viec": "auto"` để máy chọn động tác chưa dùng.
- Hai câu liền nhau trùng dáng, hoặc một dáng dùng quá 1/4 số câu: máy tự đổi sang dáng cùng nhóm nghĩa (`bang_so.json` → `cu.nhom_dang`).
- Thêm dáng mới (chỉ sau khi Sếp duyệt): 2 ảnh mỏ đóng / mở vào `public/mascot/`, một dòng trong `mascot_meta.json`, tên dáng vào nhóm nghĩa.

## 7. Khung cuối `khungCuoi` (3 kiểu, thay bảng "Đến lượt bạn!")

| `kieu` | Diễn biến | Bắt buộc |
|---|---|---|
| `go_bua` | thẻ của câu chốt vẫn trên màn; cú quay về phía thẻ, gõ **một phát** vào đó trong khoảng lặng, thẻ giật và nghiêng nhẹ; tới chữ `moiAt` thẻ văng đi, hiện ảnh và lời mời | `image`, `moi`, `moiAt` |
| `the_nhom` | thẻ nhóm, cú bấm nút | `image`, `tieuDe`, `phu`, `nut`, `nutXong` |
| `binh_luan` | gõ câu hỏi, cú bấm gửi | `image`, `tieuDe`, `cauHoi`, `moi` |

**Luật búa (Sếp chốt 22/12/2026):** búa dùng đúng MỘT lần, ngay trước câu mời nhóm. Không dùng búa để hiện chữ, thẻ hay nhãn; không cầm búa ở cảnh khác.
`"goVao"`: `canh` hất vào cạnh dưới thẻ, cú đứng tại chỗ (mặc định); `mat` cú bật lên gõ vào mặt khung chữ. `"dangBua"`: `cu` dáng có sẵn, `moi` bộ dáng vung búa
(ảnh ở `public/mascot_new/`, chờ Sếp duyệt nên chưa nằm trong repo). Không bục, không đế gỗ. Khoảng nghỉ trước câu mời là 0,7 s để tiếng búa không đè lời.
Dáng `gavel` khai ở câu khác tự đổi sang `pointing`; gõ quá 1 lần hoặc sai chỗ thì không ghép được cảnh, và S14 chặn FINAL.

`"auto"`: máy tránh khung cuối của 2 tập liền trước. Khung cuối kéo dài qua câu sau: câu sau chỉ ghi lại `{"key": "..."}`.
Dáng `sign` (cầm bảng) tự đổi sang `thumbsup` vì bảng sẽ trống chữ.

## 8. Màu có nghĩa

`nghia` (thẻ, dòng), `pillNghia` (thanh mục): `canh_bao` cam đất = mất tiền, cảnh báo · `thong_tin` xanh dương · `da_kiem` xanh lá = đã kiểm tra ·
`vi_du` vàng · `thuong` trung tính. Không khai thì máy đoán theo chữ. Nhãn có chữ "ví dụ" luôn vàng. Số đề mục luôn #CC6B49.

## 9. Máy xoay vòng

`scripts/xoay_vong.py` chọn kiểu cho thẻ `"auto"`: đủ dữ liệu, đứng được bố cục, làm được việc đã khai; ưu tiên kiểu ít dùng nhất ở tập này và 2 tập
trước, không lặp kiểu ngay cảnh trước. Muốn có nhiều lựa chọn thì ghi dư trường trên thẻ (`image` + `chu` + `so` + `che` + `logo`).
Lựa chọn được nhớ lại, dựng lại không đổi hình.

## 10. Chống lặp chặn cứng

`bang_so.json` → `chong_lap.chan = true`: tập khuôn v5 lặp tập trước (cổng G20) thì không ra FINAL. Khuôn cũ vẫn chỉ cảnh báo.

## 11. Xem nhanh

    python scripts/xem_khung.py outputs/<id>/_active/remotion_props.json to.png 1.2 3.4 5.0-6.0/8
