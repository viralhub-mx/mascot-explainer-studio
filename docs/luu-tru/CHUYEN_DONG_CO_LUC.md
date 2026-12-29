> **Lưu trữ 27/12/2026: trang này không còn hiệu lực**, chỉ để tra lịch sử. Quy trình đang dùng: [`docs/QUY_TRINH_CHUAN.md`](../QUY_TRINH_CHUAN.md).

# Chuyển động có lực (khuôn v6)

Mục đích: vật trên hình có sức nặng, va vào nhau thì có phản ứng. Trang này bổ sung cho `QUY_TAC_HIEU_UNG.md` (hiệu ứng nào hợp nghĩa câu nào), không thay luật nào. Máy đã làm sẵn phần này cho khuôn v6 (`remotion-app/src/khuon6/luc.ts`, số ở `config/bang_so.json` mục `luc`). Người viết cảnh chỉ khai thêm khi cần: `chot` cho ý chốt, `nghiem` cho chuyện nghiêm túc (`KHUON_V6.md`, "Chuyển động có lực").

## Luật cũ vẫn đứng trên
- Mặc định mượt, không rung giật. Cú va mạnh chỉ 1–2 lần mỗi video, đúng ý chốt. Cú gõ búa, kể cả rung màn hình của nó, **không tính** vào giới hạn này vì là dấu riêng của kênh (Sếp chốt 24/12/2026).
- Số hiện đúng giá trị cuối từ khung đầu. Không bẹp, giãn hay làm nhoè số và chữ đang đọc.
- Cú là một ảnh nguyên con: chỉ dời, xoay, co giãn cả con, chân làm gốc.
- Cảnh gõ búa: giữ nguyên cách diễn theo `KHUON_V6.md`. Búa ở **đầu** video, gõ đúng 1 phát, cả màn gói trong 1 giây đầu rồi vào câu 1; tiếng búa bằng 120 % giọng đọc, không tiếng va nào to hơn (Sếp chốt 26/12/2026). Máy tự đặt búa, không khai trong `canh.json`.
- 18 % đáy sạch: giữ nguyên.

## Khuôn v6 đã có, không làm lại
Thẻ vào vọt nhẹ khoảng 5 % (`bo` 1.2), cú thở và bay theo đường cong, bóng cú nhỏ đi khi bay lên, làm mờ phần phụ ở vài thẻ.

## 5 điều đã thêm (30 khung/giây)

| Việc | Cách làm | Dùng khi |
|---|---|---|
| **1. Lấy đà** | Lùi ngược hướng 3–5 khung, khoảng 10 % quãng đi, rồi mới lao tới | Cú đẩy, kéo, đấm, nhảy; con dấu rơi |
| **2. Chạm đúng chữ** | Khung va chạm trùng từ khoá trong giọng. Lấy đà bắt đầu sớm hơn, không đẩy cú va muộn đi | Mọi cú va |
| **3. Vật bị chạm phải phản ứng** | Bắt đầu ngay khung va: lún 8–24 px trong 2 khung, về chỗ trong 6–8 khung. Chỉ ý chốt mới được dội lại, tối đa một lần | Thẻ bị đóng dấu, tờ tiền bị xén, cột bị đẩy |
| **4. Đáp xuống có sức nặng** | Cú: cao còn 0,92, ngang 1,05 trong 2–3 khung, về 1 trong 5–7 khung. Co cả cao (`sy`) lẫn ngang (`sx`), chân làm gốc; chữ và số không co | Cú đáp xuống đất hoặc lên thẻ |
| **5. Ra nhanh hơn vào** | Vào 0,42 giây thì ra khoảng 0,25 giây (mức ở `QUY_TAC_HIEU_UNG.md`, Phần 2 mục A), chậm rồi nhanh dần | Vật rời hình, mẩu giấy rơi |

Sau cú va chính, để hình yên 4–6 khung rồi mới có chuyển động mới. Mỗi lúc chỉ một thứ động mạnh.

## Chọn mức

| Cảnh | Mức |
|---|---|
| Thẻ, ảnh, nhãn thường | Giữ kiểu v6 hiện tại, không thêm gì |
| Cú làm trò | Điều 1, 2, 4; vật bị chạm phản ứng nhẹ (8–12 px), không dội |
| Ý chốt, 1–2 lần mỗi video | Đủ 5 điều; vật lún tới 24 px, làm mờ phần phụ nếu phần đó không có số đang đọc |
| Chuyện buồn, cảnh báo nghiêm túc | Không nảy, không bẹp; đi chậm và dừng hẳn |

## Ví dụ: đóng dấu "PHÍ 15 %" lên tờ 100 đô
Khung 0 là lúc giọng đọc tới chữ "phí".

| Khung | Hình |
|---|---|
| −7 đến −3 | Con dấu nhấc lên, tờ tiền nhích lên 10 px |
| −3 đến 0 | Dấu lao xuống, nhanh dần |
| 0 | Chạm, tiếng đóng dấu vang đúng khung này |
| 0 đến 2 | Tờ tiền lún 24 px |
| 2 đến 10 | Tờ tiền về chỗ, dội một lần |
| 10 đến 15 | Yên |
| Sau đó | Mẩu tiền bị xén rơi, xoay nhẹ, nhanh dần; số còn lại hiện nguyên khối |

## Tự soát trước khi dựng bản cuối
- [ ] Khung va trùng từ khoá, tiếng trùng khung va.
- [ ] Cú làm trò không che số cần đọc quá 0,2 giây.
- [ ] Vật bị chạm có phản ứng, không đứng trơ.
- [ ] Không quá 2 cú va mạnh trong video, không tính cú gõ búa.
- [ ] Số và chữ không méo, không nhoè, không sai ở khung nào.
- [ ] Không vật nào trượt đều đều một tốc độ (trừ nền trôi và thanh tiến độ).
- [ ] Tắt tiếng xem một lượt vẫn biết ai tác động vào cái gì.

Nguồn: chắt lọc từ LottieFiles Motion Design Skill (giấy phép MIT, commit `d77a9fc8cb`). Mức co giãn và số px đã giảm cho hợp luật "mượt" của kênh; mức đang chạy nằm trong `config/bang_so.json`.
