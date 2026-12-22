# Khuôn v5 (Sếp duyệt 22/12/2026)

Bật bằng **một dòng** trong `episode.json`: `"khuon": "v5"`. Tập không khai dòng này dựng y như trước.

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

Khuôn v5 (hoặc tập không khai `voiceTempo`) dùng **bộ chỉnh nhịp tập 3**: từng câu về đích 4,46 tiếng/giây, trần 4,5; nghỉ giữa câu
0,22 s, sang mục 0,52 s. Mã: `scripts/build_audio.py` → `chinh_nhip`. Số: `bang_so.json` mục `giong`.

## 3. Máy tự kiểm `scripts/qa_safe.py`

Chạy tự động trong `run_qa.py`. Khuôn v5: trượt là **chặn FINAL**. Khuôn cũ: chỉ cảnh báo. Chạy tay:

    VH_MODE=edit python scripts/qa_safe.py <video.mp4> --scene <scene.json> --episode <episode.json> --voice <voice_report.json>

| Cổng | Bắt lỗi gì | Chặn |
|---|---|---|
| S1 | có hình/chữ ở 18 % đáy | có |
| S2 | có chữ ở 14 % đầu | có |
| S3 | câu đọc quá 4,5 tiếng/giây | có |
| S3b | nghỉ sang mục không dài hơn nghỉ giữa câu | báo |
| S4 | ảnh hiện dưới 2,5 s | có |
| S4b | hình đổi dồn dập (≥ 2 lần cách nhau < 1,5 s) | có |
| S5 | chữ dưới 10 px trên màn hình rộng 390 px | có |
| S6 / S6b | thẻ gần trống quá 10 % thời lượng / vùng thẻ trống trơn > 0,2 s | có |
| S7 | phụ đề bị che hoặc chữ đè chữ > 0,3 s | có |
| S8 | ngoài 45–60 s | có |
| S9 | lặp với tập trước (chi tiết `anti_repeat.py`) | theo `chong_lap.chan` |
| S10 | khung cuối cũ hoặc giống tập trước | báo |
| S11 | ảnh không rõ nguồn, hoặc dưới 50 % ảnh thật | có |
| S12 | gần như chỉ một màu nhấn | báo |

Giới hạn đã biết: máy **không** chấm được "mở đầu yếu", "hiệu ứng đơn điệu", "tương tác gượng". Người chấm vẫn phải xem.

## 4. Chống lặp

Dấu vân tay mỗi tập nằm ở kho chung ngoài git (`$VH_HOME/data/kien-thuc-ecom/_dau-van-tay/`), mọi workspace đọc chung. `VH_MODE=edit`
chỉ ghi vào `data/_sandbox/`.
