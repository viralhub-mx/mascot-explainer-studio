# QUY TẮC HIỆU ỨNG VÀ ÂM THANH THEO NGHĨA CÂU (v4 — Sếp giao 18/12/2026, tập mẫu tnt01 v4)

> Áp cho mọi tập từ tnt01 v4. Trước khi dựng: viết **bảng hiệu ứng từng câu** (`BANG_HIEU_UNG.md`: lời đọc · vào cảnh ·
> nhấn (từ khoá + thời điểm) · chuyển cảnh ra · SFX · lý do theo bảng dưới) và gửi soát. Checker chấm tiêu chí
> "hiệu ứng hợp nghĩa câu" (`docs/RUBRIC_CHECKER.md` X11, phần 7).

## 0. Cách khai trong `episode.json` (code đã chặn/hỗ trợ)

| Muốn | Khai | Code |
|---|---|---|
| VS giữa hai vế | thẻ `split` + `"compare": true` | không khai `compare` → **không có VS** (nhóm ảnh cạnh nhau, `"label"` ở trên, ví dụ "NHIỀU NGƯỜI TƯỞNG…"); lệch thời điểm 2 vế chỉ kiểm khi `compare` |
| Gạch đỏ số cũ → mới | thẻ `strike` + `"reason"` (phủ định / số cũ → mới) | thiếu `reason` → `ComposeError` |
| Nhấn dòng đúng | dòng hoá đơn `"highlightAt": "<từ>"` | bút dạ vàng quét dưới dòng, số đổi màu cam (không bao giờ gạch ngang). `"mark": true` cũ = highlight |
| Khoanh đúng chi tiết ở câu sau | `{"key": "inv", "circleRow": 1, "circleAt": "một triệu đó"}` (thẻ đang giữ) | khoanh tròn quanh **giá trị** của dòng đó, đúng chữ |
| Phủ định cả nhóm | `{"key": "<thẻ đang giữ>", "cross": {"at": "Không phải"}}` | dấu X đỏ lớn vẽ 2 nét phủ cả thẻ, tiếng `marker_strike` |
| Xác nhận | mục logo `"check": "Đã đăng ký"` + `"at": "<tên>"` | tích xanh + chữ xanh bật cùng logo, tiếng `check` tăng cao độ |
| Thu thuế trong dòng tiền | flow `"tax": {"label": "Thuế Việt Nam", "flag": "vn", "at": "thu thuế"}` | xu tới B rồi tách 1 xu nhỏ rẽ về ô cờ Việt Nam (cờ vẽ SVG, không dùng emoji cờ) |
| Morph cùng đối tượng | calc `"morphFrom": "<flow có amount>"` (câu liền sau) | nhãn số bay nguyên khối vào ô kết quả; `amount` phải bằng `resultValue` |
| Tiếng theo chữ không có thẻ | câu `"cues": [{"sfx": "question", "at": "ai đi nộp"}]` | |
| Bố cục theo phần | `"layout": "sections"` | mọi cảnh mới = đổi phần = **một** kiểu vào (`slide_left`); trong phần chỉ dựng dần |

Nguyên tắc: mỗi hiệu ứng mang một nghĩa. Chỉ dùng khi lời đọc đúng nghĩa đó, và xuất hiện đúng lúc giọng đọc tới từ khoá.

| Hiệu ứng | Nghĩa | Chỉ dùng khi | Không dùng khi |
|---|---|---|---|
| VS / chia đôi có chữ VS | So sánh hai thứ đối lập | Câu so A với B (rẻ hơn, khác nhau, trước/sau) | Hai ví dụ cùng loại, liệt kê, nhóm (VD: nhà ở + công trường đều là "nhà đất") → dùng lưới ảnh cạnh nhau không VS |
| Gạch ngang đỏ | Sai, bị huỷ, giá cũ bị thay | Lời nói "không phải", "sai", "bỏ", hoặc số cũ → số mới | Nhấn mạnh một dòng đúng (VD: dòng Thuế +1.000.000 trên hoá đơn) → dùng bút dạ highlight, gạch chân hoặc khoanh tròn |
| Dấu X đỏ lớn | Phủ định cả nhóm | Câu phủ định ("Không phải đâu") đúng lúc chữ "không phải" | Trước khi lời đọc phủ định |
| Khoanh đỏ / mũi tên chỉ | Chỉ vào chi tiết đang nói | Lời nhắc tới đúng chi tiết đó | Trang trí |
| Highlight / gạch chân | Nhấn mạnh thông tin đúng | Số, từ khoá đang được đọc | — |
| Dòng tiền, đồng xu bay | Tiền di chuyển | Lời nói trả, nộp, thu tiền; chiều mũi tên đúng chiều tiền | Khái niệm không có dòng tiền |
| Đóng dấu + rung | Kết luận, cảnh báo | Tối đa 1–2 lần/video, ở ý chốt | Mọi chỗ khác |
| Dấu hỏi, thẻ câu hỏi | Câu hỏi | Câu có "?" | — |
| Số phóng to / hiện số | Số được đọc | Đúng lúc giọng đọc con số | Trước khi đọc |
| Chữ bật (kinetic) | Từ khoá | Đồng bộ thời điểm từ được đọc | Cả câu nhảy loạn |
| Dựng dần (thêm hàng/ô) | Ý nối tiếp ý trước | Trong cùng một phần | — |
| Morph / phần tử chung | Cùng đối tượng đổi trạng thái | Logo, hoá đơn, số đi tiếp sang cảnh sau | Hai thứ không liên quan |
| Wipe / đổi tiêu đề số | Sang phần mới | Đầu phần 01, 02, 03, 04, Chốt | Giữa một ý |

Lỗi thấy ở bản xem trước tnt01 v4 14:39 (đã sửa):
- Hoá đơn (câu 2–3): gạch đỏ ngang dòng "Tiền quảng cáo" và "Thuế" → trông như bị huỷ. Phải là highlight dòng "+1.000.000đ" rồi khoanh tròn khi đọc "một triệu đó".
- Câu 4: "Nhà ở VS Công trường" → không phải so sánh. Dùng 2–3 ảnh cạnh nhau (nhà, công trường, sổ đỏ) dưới nhãn "Nhiều người tưởng…".
- Câu 5 "Không phải đâu": dấu X đỏ lớn phủ cả nhóm ảnh đúng lúc đọc "không phải"; nhãn đầu phần không được lộ "KHÔNG PHẢI NHÀ ĐẤT" từ câu 4.

---

## Phần 2 — Nghiên cứu: hiệu ứng và âm thanh theo nghĩa (bản đầy đủ)

## A. Nguyên tắc chung (từ Material Design, Fluent, A List Apart "semantic animation", Adobe)
1. Chuyển động là thông tin, không phải trang trí: nó cho biết quan hệ giữa các phần tử, cái gì vừa thay đổi, kết quả của hành động. Mỗi phần tử có nghĩa, trạng thái, vị trí; chuyển động phải phản ánh đúng 3 thứ đó.
2. Một lúc chỉ một điểm hút mắt. Nhiều thứ cùng động = rối. Trong 1 câu tối đa 1 nhấn chính + 1 nhấn phụ.
3. Đủ chậm để kịp thấy, đủ nhanh để không chờ: vào cảnh 0,3–0,45 s; nhấn 0,2–0,35 s; ra 0,25 s.
4. Chuyển cảnh cho biết người xem đang ở đâu: trong cùng một ý = dựng dần (không chuyển cảnh); sang phần mới = đổi tiêu đề số; cùng đối tượng đi tiếp = morph.
5. Hướng có nghĩa: trái → phải = tiến tới/nguyên nhân → kết quả; dưới lên = thêm vào; tiền đi theo chiều thật của dòng tiền.

## B. Bảng chọn hiệu ứng hình theo loại câu
| Loại câu | Hiệu ứng chính | Ví dụ trong tập |
|---|---|---|
| Mở vấn đề (hook) | Ảnh thật Ken Burns chậm + chữ khoá bật | câu 1 |
| Nêu số | Thẻ/hoá đơn, số hiện đúng lúc đọc + highlight | câu 2 |
| Chỉ vào chi tiết | Khoanh tròn vẽ nét / mũi tên | câu 3 |
| Liệt kê cùng loại | Lưới ảnh/logo hiện lần lượt theo lời | câu 4, 10 |
| Phủ định, đính chính | Dấu X / gạch vẽ nét đỏ | câu 5 |
| Định nghĩa A = B | Hai phần tử ghép lại (A morph vào nhãn B) | câu 6 |
| Tiền đi | Dòng tiền + đồng xu đúng chiều | câu 7, 11, 14 |
| Chia thành phần | Ô tách ra từ một khối (split) | câu 8 |
| So sánh A với B | VS / chia đôi (chỉ khi thật sự so sánh) | — |
| Xác nhận, đúng | Dấu tích xanh | câu 12 |
| Phép tính | Bảng tính dựng dòng, kết quả morph vào ô | câu 15 |
| Cảnh báo / ý chốt | Tem đóng + rung (tối đa 2/video) | câu 15, 16 |
| Câu hỏi | Linh vật dáng hỏi + nhãn "?" | câu 11, 17, 19 |
| Kêu gọi bình luận | Ô bình luận gõ chữ, nút gửi | câu 20 |

## C. Âm thanh (SFX) theo nghĩa
Nguyên tắc (tổng hợp từ các hướng dẫn sound design cho explainer):
- Giọng là lớp chính; nhạc và SFX luôn dưới giọng. Nhạc nên tự giảm (ducking) khi có giọng thay vì giữ một mức cố định — v4 đã bị chặn G4 vì nhạc lấn chữ "thuế".
- SFX đặt đúng khung hình của sự kiện hình (lệch tối đa 1–2 khung), ngắn (whoosh 0,3–0,5 s; pop/click < 0,15 s).
- Không phải chuyển động nào cũng có tiếng. Chỉ chuyển động mang nghĩa mới có tiếng; chuyển động phụ (parallax, Ken Burns, thẻ phụ trượt) im lặng. Mật độ: khoảng 1 tiếng mỗi câu + tiếng đổi phần; không quá 1 tiếng trong 0,8 s.
- **Cùng một nghĩa = cùng một họ âm thanh trong cả video** (người xem học được "tiếng ting = đúng"). Chỉ xoay giữa các biến thể gần giống của cùng họ, không xoay sang họ khác.
- Hai lớp không làm cùng một việc: khi tem đóng có rung + tiếng stamp thì không thêm whoosh.
- Mức: SFX thấp hơn giọng ~12–18 dB; whoosh -18 đến -12 dB; nhấn mạnh nhất (stamp) to nhất nhưng vẫn dưới giọng. Nghe thử trên loa điện thoại/laptop.

| Nghĩa hình | Họ âm thanh | Hiện có trong kho | Ghi chú |
|---|---|---|---|
| Đổi phần (tiêu đề số mới) | whoosh nhẹ + click UI | whoosh_1/2 | 1 lần mỗi phần |
| Thẻ/ảnh chính vào cảnh | whoosh ngắn | move-zoom-in | thẻ phụ dựng dần: im lặng hoặc click rất nhỏ |
| Logo/icon bật theo tên được đọc | pop | pop_1/2, appear-poof | cùng một họ pop cho mọi logo |
| Số hiện / số chốt | ting | ting_1/2 | |
| Khoanh tròn, highlight, gạch chân | tiếng bút dạ quẹt | **thiếu** — cần tạo marker_swipe | không dùng boom |
| Dấu X / gạch đỏ (phủ định) | tiếng bút gạch mạnh + "bụp" trầm nhẹ | **thiếu** — cần tạo marker_strike | hiện code dùng boom-hit cho strike: sai họ |
| Dấu tích xanh (xác nhận) | ding sáng, ngắn | sfx_ding | |
| Đồng xu bay | coin | coin_1/2 | chỉ vòng bay đầu |
| Tổng tiền/hoá đơn chốt | cash/chime | sfx_money | |
| Tem đóng + rung | stamp | stamp_1/2 | tối đa 2 |
| Câu hỏi | blip tò mò (lên giọng) | appear-flip-quick (tạm) | nên tạo question_blip |
| Gõ chữ CTA | data-tick | data-tick | |
| Nút gửi, tim | click-button-firm, ding | có | |

Lỗi trong code hiện tại (compose_scene.py): âm thanh gắn theo loại thẻ và xoay vòng ngẫu nhiên giữa các họ khác nhau (pool "slide" trộn spring/flip/zoom/bounce), "strike" và "vs" dùng boom; nhiều loại thẻ (flow, logos, invoice) cùng một whoosh. Cần đổi sang gắn âm thanh theo **nghĩa của hiệu ứng nhấn** trong bảng hiệu ứng từng câu.

## D. Ngoại lệ liệt kê (Sếp 18/12/2026)
Một chuỗi liệt kê (logo/icon/tích xanh hiện lần lượt theo tên được đọc) là **một sự kiện**: mỗi mục đều có tiếng cùng họ,
nhỏ hơn tiếng đơn 5 dB (4–6 dB), cao độ tăng dần theo thứ tự (`list_pop_1..4`, `check_1..4`). Quy tắc 0,8 s chỉ áp
giữa các tiếng **khác** sự kiện; khi chạm nhau, tiếng có nghĩa mạnh hơn được giữ (tem > X đỏ > đổi phần > khoanh/hỏi >
tích > số/xu > pop > thẻ vào). Chuỗi CTA (gõ, gửi, tim) giữ nhịp riêng.

## D2. Tiêu đề phần không lộ đáp án (Neon K5 tnt01 v4)
Pill và phụ đề của tiêu đề số chỉ nêu **chủ đề hoặc câu hỏi trung tính** ("KHÁI NIỆM · Hiểu đúng chữ "nhà thầu"",
"AI NỘP THUẾ? · Shop nộp hay hãng nước ngoài nộp?", "LƯU Ý · Một trường hợp ngoại lệ"). Đáp án chỉ hiện ở thẻ/tem
đúng lúc giọng đọc tới (tem "NỘP THAY", tích "Đã đăng ký").

## E. Code
- Họ âm: `SFX_FAMILY`, `SFX_LIST`, `CARD_SFX`, `SFX_PRIORITY` trong `scripts/compose_scene.py`; tiếng mới tạo bằng
  `scripts/make_sfx.py` (`marker_swipe_*`, `marker_strike_*`, `question_blip_*`, `list_pop_*`, `check_*`, CC0 tự tổng hợp).
- Thẻ phụ dựng dần dưới tiêu đề (thẻ mới thứ 2 trở đi trong một câu) im lặng.
- Nhạc nền hạ ~5 dB khi có giọng (`DUCK` sidechain theo giọng sạch trong `scripts/build_episode.py`, nhả 250 ms để
  khoảng nghỉ và đuôi cùng mức — G13). Tắt bằng `"musicDuck": false`.
