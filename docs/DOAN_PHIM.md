# Hình thật: ảnh màn hình và đoạn phim

Câu nhắc tới một trang, một công cụ, một sàn thì cho người xem thấy đúng thứ đó. Có hai cách, dùng được ở Cú Diễn, Cú Kể Chuyện, Cú và Gà. Phong cách 6 chỉ dùng được cách thứ nhất, ảnh màn hình.

## 1. Ảnh màn hình: một cách khai cho mọi format

Trong `canh.json`, mục `anh`:

```json
"anh": {
  "episodes/<id>/trang_phi.png": {
    "cau": 4, "vat": "fee table on the help page", "y": "bảng phí trên trang trợ giúp", "ti_le": "3:2",
    "loai": "man_hinh",
    "web": {"page": "https://vi-du.example/bang-phi", "license": "trang công khai, trích để minh hoạ, có ghi nguồn", "den": "Bảng phí"}
  }
}
```

| Trường | Nghĩa |
|---|---|
| `loai` | `man_hinh`: máy không bao giờ thay bằng ảnh kho hay ảnh AI |
| `web.page`, `web.license` | trang cần chụp và vì sao được dùng. Bắt buộc, trừ khi file đã nằm sẵn trong thư mục ảnh của tập và có dòng trong `credits.json` |
| `web.den` | chữ trên trang cần cuộn tới. Không thấy chữ đó thì máy chụp đầu trang và nhắc |
| `web.an` | bộ chọn CSS cần ẩn. Bảng xin cookie máy tự ẩn |
| `web.url` | link thẳng tới một file ảnh có sẵn trên trang chính thức; có thì máy tải file đó thay vì chụp |

**Chọn trang nào.** Màn hình của chính công cụ đang được nói tới (trang giới thiệu, trang tính năng có giao diện thật) đứng trước. Trang trợ giúp toàn chữ đứng sau, chỉ dùng khi câu nói đúng điều trang đó viết. Bảng đếm hình tách hai loại: trang chữ không tính là ảnh sinh động. Quá 10 giây liền không có hình thật nào thì máy nhắc, không chặn.

Máy chụp ở khổ điện thoại 390. Chữ ở đoạn đang nói (đoạn có `den`) còn nhỏ thì máy tự phóng vào đoạn đó. Mép khung, đường máy quay và khung tô sáng tự rơi vào khe giữa hai dòng chữ, nhờ file `<ảnh>.dong.json` ghi chỗ từng dòng lúc chụp; ảnh chép tay vào không có file này thì đứng đúng số đã khai. Khi tự khai thì giữ trọn bề ngang: `soi` không quá 1.15 lần, vùng `phong` rộng từ 0.85, đưa đúng đoạn vào khung bằng `web.den`; phóng hơn thì câu chữ bị cắt mép và `--validate` báo lỗi. Mục trên thanh đầu trang bị mép phải cắt nửa chừng thì máy ẩn mục đó. Cú Diễn tập mới (`"ne_chu"`): ảnh chụp cao, đoạn phim không phóng, máy tự khoanh dòng đang nói ([`KHUON_V6.md`](KHUON_V6.md)). Bài trợ giúp công khai kiểu `support.<tên>/accounts/answer/…` chụp được; trang đăng nhập thì không. Chụp giữa trang thì máy tự ẩn thanh dính ở đầu trang và canh mép trên vào khe giữa hai dòng chữ. Nguồn ghi trên một dải riêng ở đáy cửa sổ, không đè lên chữ của trang.
Máy mở trang bằng trình duyệt trắng, chụp nét gấp 3, đưa máy nhìn chấm, rồi ghi nguồn. Trang đòi đăng nhập, không mở được hay bị máy nhìn loại thì bước asset dừng và nói rõ.
Rồi gọi ảnh trong cảnh: Cú Diễn dùng thẻ `anh_lon`, hai format hoạt hình dùng `trang_web` hoặc `anh_lon`, Phong cách 6 dùng kiểu cảnh `man_hinh` (khổ chụp dọc `390:600`, [`KHUON_THE_KE.md`](KHUON_THE_KE.md) mục 3). Cách khai cũ `"man_hinh": "<link>"` hay `"man_hinh": true` không nhận nữa, `--validate` chỉ cách đổi.
Chụp thử: `python scripts/doan_phim.py chup <link> <ra.png> --ti-le 3:2 --den "Bảng phí"`.

## 2. Đoạn phim tắt tiếng

Chiếu một đoạn quay màn hình hoặc phim thật dài 2–5 giây, không tiếng, trong khung điện thoại hoặc cửa sổ trình duyệt.
Dùng khi câu đang nói tới một trang hay một công cụ mà người xem nhìn thấy sẽ hiểu nhanh hơn nghe. Đây là lựa chọn thêm: tập không khai `doan` thì dựng y như cũ.

| Khuôn | Gọi trong cảnh |
|---|---|
| v6 (Cú Diễn) | thẻ `{"kieu": "doan_phim", "doan": "trang_gia"}` |
| cu_ke (Cú Kể Chuyện), cu_ga (Cú và Gà) | lớp `{"doan": "trang_gia"}`, thêm được `x`, `y`, `rong`, `cao`, `luc` |
| the_ke (Phong cách 6) | **chưa hỗ trợ**: dùng ảnh màn hình, kiểu cảnh `man_hinh` |
| v5 (Cú Soi Ảnh) | **chưa hỗ trợ**: khai vào là máy báo lỗi và chỉ cách đổi |

### Khai báo

Trong `canh.json`, mục `doan` (ví dụ bịa):

```json
"doan": {
  "trang_gia": {
    "quay": {"url": "https://vi-du.example/bang-gia", "den": "Gói cơ bản"},
    "dai": 3.5,
    "khung": "trinh_duyet",
    "phong": {"x": 0.3, "y": 0.4, "to": 1.6, "luc": 1.5},
    "mo_ta": "bảng giá các gói trên trang của dịch vụ",
    "nguon": "https://vi-du.example/bang-gia",
    "quyen": "trang công khai, trích để minh hoạ, có ghi nguồn",
    "ghi": "Nguồn: vi-du.example"
  }
}
```

| Trường | Nghĩa |
|---|---|
| `file` hoặc `quay` | đúng một trong hai. `file`: phim có sẵn, tính từ thư mục tập. `quay`: máy tự quay trang; `den` là chữ cần cuộn tới, `an` là bộ chọn CSS cần ẩn, `cho` là số giây chờ trang |
| `tu`, `dai` | giây bắt đầu trong file gốc (mặc định 0) và độ dài, 2 tới 5 giây |
| `cat` | vùng cắt `[trái, trên, rộng, cao]`, tính theo phần của khung hình, 0 tới 1. Phim máy tự quay: máy nới cho trọn bề ngang mọi dòng chữ và đúng tỉ lệ cửa sổ, `phong` cũng bị giới hạn theo bề ngang dòng chữ |
| `phong` | chỗ phóng vào: tâm `x`, `y` (0 tới 1), `to` số lần phóng (1,1 tới 3), `luc` và `ra` là giây tính từ đầu đoạn, hoặc mốc chữ như `"4:giá"` |
| `khung` | `trinh_duyet` (mặc định) hoặc `dien_thoai` |
| `loai` | `man_hinh` (mặc định) hoặc `phim` |
| `nguon`, `quyen` | **bắt buộc**. Thiếu, để trống hay ghi "chưa rõ" là chặn. Có `quay` mà không ghi `nguon` thì lấy địa chỉ trang |
| `mo_ta` | **bắt buộc**: trong phim thấy gì; máy nhìn chấm theo câu này |
| `ghi` | dòng ghi nguồn hiện trên hình, tối đa 40 ký tự |
| `cam` | điều cấm thêm cho máy nhìn |

## 3. Lệnh

```bash
# quay thử một trang công khai
python scripts/doan_phim.py quay https://vi-du.example/bang-gia <ra.mp4> --khung trinh_duyet --khuon v6 --dai 4 --den "Gói cơ bản"
# chuẩn bị mọi đoạn phim của tập
VH_MODE=edit python scripts/doan_phim.py lam  episodes/<id>/episode.json
# chỉ soát lại
python scripts/doan_phim.py kiem episodes/<id>/episode.json
# tìm phim Pixabay (cần PIXABAY_API_KEY)
python scripts/doan_phim.py tim "packing boxes" --tai <số> --ra <file.mp4>
```

Bước tạo asset (`asset_tap.py`) tự gọi `lam` và `kiem`, nên luồng một lệnh không cần thêm thao tác. Mã thoát: 0 đạt · 3 có lỗi · 6 máy nhìn lỗi hoặc hết hạn mức, chạy lại sau.

## 4. Khâu chuẩn bị

`ffmpeg` đổi về 30 hình/giây, cắt, bỏ tiếng, đổi màu `bt709`. File ra nằm ở `remotion-app/public/episodes/<id>/doan/` (ngoài git), kèm phiếu `.json` và 3 khung `.k1.jpg` `.k2.jpg` `.k3.jpg`. Khai báo và file gốc không đổi thì không cắt lại.

Mỗi khung của video lấy đúng một hình của đoạn phim (`Freeze` + `OffthreadVideo` của Remotion), và mỗi hình trong file tự đứng được một mình. Dựng lại lần nào cũng ra cùng khung hình. Hết phim mà cảnh còn thì đứng ở hình cuối, không chạy lại từ đầu.

## 5. Luật và cổng (số ở `config/bang_so.json`, mục `doan_phim`)

- **Chặn:** khung dưới 35 % màn hình; chạm phụ đề hoặc 14 % đầu màn hình; hiện dưới 2 giây; phim mờ, trống một màu hoặc quá ít điểm ảnh; file gốc ngắn hơn phần cần lấy; phim HDR; file đổi sau khi cắt; chưa qua máy nhìn; `credits.json` chưa ghi nguồn và quyền.
- **Chỉ nhắc:** phim và cảnh lệch nhau quá 0,5 giây; lúc phóng nằm ngoài cảnh; nhân vật che trên 20 % khung; phim đứng im.
- Máy nhìn là cổng ảnh hiện có, chấm cả 3 khung; một khung trượt là cả đoạn trượt. Thấy rõ mặt người thì trượt; bàn tay, người nhìn từ sau lưng hoặc cắt trên vai thì được. Đoạn quay màn hình được có chữ và logo của chính trang đó.
- 18 % đáy sạch, vị trí phụ đề không đổi.

## 6. Mở trang web an toàn

`scripts/quay_web.mjs` mở Chrome trên máy bằng hồ sơ trắng, dùng một lần. Không đăng nhập; chỉ cho lệnh đọc (GET, HEAD, OPTIONS) đi qua, còn lệnh gửi dữ liệu và trang theo dõi thì chặn. Chỗ dừng cuộn và mép trên của dải ghi nguồn tự rơi vào khe giữa hai dòng chữ, kể cả khi trang có thanh dính ở đầu. Từ chối trang có ô mật khẩu, địa chỉ đăng nhập, địa chỉ kèm khoá và máy trong mạng nội bộ.
Trang cần gửi dữ liệu mới hiện nội dung thì quay ra thiếu: xem lại phim trước khi dùng.
Trang công khai không có nghĩa là được dùng tuỳ ý: người khai chịu trách nhiệm câu `quyen`.
