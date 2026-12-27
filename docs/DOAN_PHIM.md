# Đoạn phim tắt tiếng trong video (27/12/2026)

Chiếu một đoạn quay màn hình hoặc phim thật dài 2–5 giây, không tiếng, trong khung điện thoại hoặc cửa sổ trình duyệt.
Dùng khi câu đang nói tới một trang hay một công cụ mà người xem nhìn thấy sẽ hiểu nhanh hơn nghe. Đây là lựa chọn thêm: tập không khai `doan` thì dựng y như cũ.

| Khuôn | Gọi trong cảnh |
|---|---|
| v6 (Cú Diễn) | thẻ `{"kieu": "doan_phim", "doan": "trang_gia"}` |
| cu_ke (Cú Kể Chuyện), cu_ga (Cú và Gà) | lớp `{"doan": "trang_gia"}`, thêm được `x`, `y`, `rong`, `cao`, `luc` |
| v5 (Cú Soi Ảnh) | chưa có |

## 1. Khai báo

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
| `cat` | vùng cắt `[trái, trên, rộng, cao]`, tính theo phần của khung hình, 0 tới 1 |
| `phong` | chỗ phóng vào: tâm `x`, `y` (0 tới 1), `to` số lần phóng (1,1 tới 3), `luc` và `ra` là giây tính từ đầu đoạn, hoặc mốc chữ như `"4:giá"` |
| `khung` | `trinh_duyet` (mặc định) hoặc `dien_thoai` |
| `loai` | `man_hinh` (mặc định) hoặc `phim` |
| `nguon`, `quyen` | **bắt buộc**. Thiếu, để trống hay ghi "chưa rõ" là chặn. Có `quay` mà không ghi `nguon` thì lấy địa chỉ trang |
| `mo_ta` | **bắt buộc**: trong phim thấy gì; máy nhìn chấm theo câu này |
| `ghi` | dòng ghi nguồn hiện trên hình, tối đa 40 ký tự |
| `cam` | điều cấm thêm cho máy nhìn |

## 2. Lệnh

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

## 3. Khâu chuẩn bị

`ffmpeg` đổi về 30 hình/giây, cắt, bỏ tiếng, đổi màu `bt709`. File ra nằm ở `remotion-app/public/episodes/<id>/doan/` (ngoài git), kèm phiếu `.json` và 3 khung `.k1.jpg` `.k2.jpg` `.k3.jpg`. Khai báo và file gốc không đổi thì không cắt lại.

Mỗi khung của video lấy đúng một hình của đoạn phim (`Freeze` + `OffthreadVideo` của Remotion), và mỗi hình trong file tự đứng được một mình. Dựng lại lần nào cũng ra cùng khung hình. Hết phim mà cảnh còn thì đứng ở hình cuối, không chạy lại từ đầu.

## 4. Luật và cổng (số ở `config/bang_so.json`, mục `doan_phim`)

- **Chặn:** khung dưới 35 % màn hình; chạm phụ đề hoặc 14 % đầu màn hình; hiện dưới 2 giây; phim mờ, trống một màu hoặc quá ít điểm ảnh; file gốc ngắn hơn phần cần lấy; phim HDR; file đổi sau khi cắt; chưa qua máy nhìn; `credits.json` chưa ghi nguồn và quyền.
- **Chỉ nhắc:** phim và cảnh lệch nhau quá 0,5 giây; lúc phóng nằm ngoài cảnh; nhân vật che trên 20 % khung; phim đứng im.
- Máy nhìn là cổng ảnh hiện có, chấm cả 3 khung; một khung trượt là cả đoạn trượt. Mặt người và bàn tay vẫn cấm. Đoạn quay màn hình được có chữ và logo của chính trang đó.
- 18 % đáy sạch, vị trí phụ đề không đổi.

## 5. Quay trang web

`scripts/quay_web.mjs` mở Chrome trên máy bằng hồ sơ trắng, dùng một lần. Không đăng nhập; chỉ cho lệnh đọc (GET, HEAD, OPTIONS) đi qua, còn lệnh gửi dữ liệu và trang theo dõi thì chặn. Từ chối trang có ô mật khẩu, địa chỉ đăng nhập, địa chỉ kèm khoá và máy trong mạng nội bộ.
Trang cần gửi dữ liệu mới hiện nội dung thì quay ra thiếu: xem lại phim trước khi dùng.
Trang công khai không có nghĩa là được dùng tuỳ ý: người khai chịu trách nhiệm câu `quyen`.
