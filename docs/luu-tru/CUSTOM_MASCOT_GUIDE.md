> **Lưu trữ 27/12/2026: trang này không còn hiệu lực**, chỉ để tra lịch sử. Quy trình đang dùng: [`docs/QUY_TRINH_CHUAN.md`](../QUY_TRINH_CHUAN.md).

# Hướng Dẫn 3 Bước Thay Linh Vật Mới Bất Kỳ

Repo đã đóng gói sẵn bộ **6 dáng Cú Học Giả Luật Sư** tại `remotion-app/public/mascot/`. Nếu muốn đổi sang linh vật khác *(Mèo, Cáo, Gấu, Robot, Nhân vật chibi thương hiệu...)*:

## Bước 1 — Vẽ 6 sheet 2 khung (mỗi dáng 1 ảnh) trên nền trắng tinh `#FFFFFF`
Mỗi dáng là **1 ảnh ngang 2 khung cạnh nhau, cùng 1 lần vẽ**: **khung TRÁI = mỏ/miệng KHÉP**, **khung PHẢI = mỏ/miệng HÉ** (hàm dưới hạ nhẹ, thấy chút miệng tối). Mọi chi tiết khác phải giống hệt nhau. Vẽ cả 2 trạng thái trong cùng 1 ảnh giúp mô hình giữ nét trùng khít; vẽ 2 lần riêng sẽ bị trôi nét (gọng kính, lông, áo lệch nhau).

Tên file phải chứa từ khoá của dáng: `curious`, `shocked`, `pointing`, `magnifier`, `eureka`, `sign`. Ví dụ: `owl_curious_sheet.png`.
1. **`curious`:** Tay chống cằm thắc mắc + dấu `?` vẽ tay.
2. **`shocked`:** Hai tay ôm má ngạc nhiên + dấu `!!` vẽ tay.
3. **`pointing`:** Một tay chỉ lên thuyết trình tự tin.
4. **`magnifier`:** Cầm kính lúp soi kỹ.
5. **`eureka`:** Chỉ tay lên trên + bóng đèn vàng lóe sáng.
6. **`sign`:** Hai tay giơ 1 **tấm bảng trắng trơn viền gỗ** trước ngực *(để trống, Remotion tự điền chữ tiếng Việt; vị trí chữ đo tự động)*.

Bộ sheet gốc của Cú Học Giả nằm ở `assets/mascot_owl_sheets/` (vẽ bằng gpt-image-2.6-sunburst qua 9router, 17/12/2026). Nếu đã có sẵn 12 ảnh rời thì dùng `--pairs` (tên file chứa từ khoá dáng + `closed`/`open`).

## Bước 2 — Chạy 1 lệnh tách nền, chuẩn hoá & KIỂM CẶP MỎ
```bash
python scripts/prepare_mascot.py --sheets path/to/sheets/      # hoặc: --pairs path/to/12_anh/
```
Script tự động:
- Tách sạch nền trắng ngoài viền (giữ tròng mắt trắng & tấm bảng trắng), cắt 2 khung của 1 dáng bằng **cùng 1 khung**, chuẩn hoá cao `1100px`.
- **Không còn cắt–dán mỏ giữa các dáng.** Mỗi dáng dùng đúng cặp mỏ vẽ thật của chính nó.
- **Kiểm cặp tự động** (`scripts/mascot_pair_qc.py`): căn 2 ảnh, chỉ chấp nhận khi phần khác nhau nằm gọn trong 1 ô nhỏ quanh mỏ (≤ 20% rộng × 14% cao nhân vật, ở nửa trên). Cặp trượt → script dừng (mã lỗi 1), vẽ lại dáng đó.
- Đo tấm bảng của dáng `sign` → ghi `remotion-app/src/mascot_meta.json` để chữ "Đến lượt bạn!" nằm giữa bảng.
- Xuất ảnh soi 6 cặp mỏ `remotion-app/public/mascot/mascot_beak_pairs_qc.jpg`.

`scripts/run_qa.py` (chạy cuối mỗi `build_episode.py`) cũng kiểm lại 6 cặp và xuất `outputs/<id>/qc_mascot_pairs.jpg`.

## Bước 3 — Chạy lại `build_episode.py`
Toàn bộ video tự động đổi sang linh vật mới và nhép mỏ theo độ to giọng (`librosa RMS`) mà không cần sửa 1 dòng code nào!
