# KHO CÔNG THỨC HOOK 3 GIÂY & LUẬT KHỬ MÙI VĂN AI (HUMANIZER)

> Tài liệu tham khảo nhanh cho **Khâu 2 (lời thuyết minh: mỗi tập 1 thân bài, 3 bản mở đầu khác kiểu, Sếp chọn 1)** — giúp sản xuất 50–100 tập video ngắn mà không bị lặp kiểu mở bài hay mang giọng điệu máy móc của AI.
> Tham khảo thêm khi viết lời: [`docs/THAM_KHAO_VIET_KICH_BAN.md`](THAM_KHAO_VIET_KICH_BAN.md), 10 ý kể chuyện; không phải cổng hay tiêu chí chấm, khác luật đang có thì theo luật.

---

## PHẦN 0: KHUNG KỂ CHUYỆN & GỢI Ý TƯ DUY *(THAM KHẢO — TÙY BIẾN THEO TỪNG VIDEO, KHÔNG BẮT CHƯỚC MÁY MÓC)*

1. **Tóm tắt 5 dòng `Before → Break → Climb → Turn → Land`** *(thiếu 1 dòng = người xem tụt đúng chỗ đó)*:
   - **`Before`:** Chọn cảnh kết trước, mở bằng trạng thái **NGƯỢC LẠI** hoàn toàn.
   - **`Break`:** Phá vỡ trạng thái bình thường trong **0–2 giây đầu** *(cấm để câu ăn tiền trôi sang giây 8–9)*.
   - **`Climb`:** **Leo thang áp lực** qua từng nhịp — ý sau căng/đau hơn ý trước *(cấm liệt kê 1–2–3–4 đều đều)*.
   - **`Turn`:** Người xem là **nhân vật chính**; linh vật & kiến thức là **người dẫn đường** xuất hiện đúng lúc gỡ nút.
   - **`Land`:** Vừa chạm *"trạng thái bình thường mới"* là **CẮT NGAY**, không chào tạm biệt lê thê.
2. **Bài test `"NHƯNG / BỞI VẬY"`:** Mọi chuyển ý phải nối bằng **"NHƯNG"** (xung đột) hoặc **"BỞI VẬY"** (hậu quả). **0 cảnh nối bằng *"và rồi..."***.
3. **2 Cổng 1.7 giây đầu & 1 câu nghĩ thật:** Tắt tiếng xem 1.7–2s đầu nên hiểu ngay đang xảy ra chuyện gì; chữ trên màn hình ở `0:00` mở vòng tò mò (**tránh lặp nguyên văn lời thoại**); chỉ chọn **1–2 hiệu ứng tâm lý** kèm đúng **1 câu nghĩ thật trong đầu người xem**.
4. **Cầu trượt (`Slippery Slide`), ngôn ngữ lớp 5 & `5-second moment`:** Mục đích của câu 1 là kéo người xem nghe câu 2; dùng từ đời thường *nghe phát hiểu ngay* + nhá nhẹ kết quả/cái giá ở 0–5s đầu; tạo **1 khoảnh khắc ~5s** lật ngược góc nhìn; hạn chế tính từ thừa (*"rất, cực kỳ, thực sự..."*), ưu tiên động từ mạnh.

---

## PHẦN 1: 8 KIỂU MỞ ĐẦU (CÂU 1–2 · MỖI CÂU 7–12 TỪ)

Danh sách gốc ở `config/bang_so.json`, mục `mo_dau.kieu` (Sếp duyệt 24/12/2026). Mỗi tập viết **1 thân bài + 3 bản mở đầu khác kiểu nhau**, trùng kiểu với tập trước cũng được (Sếp bỏ luật khác 3 tập gần nhất 24/12/2026); Sếp chọn 1 bản khi duyệt lời.

Luật chung: câu 1 nghe riêng là hiểu; câu 2 trả lời hoặc lật ý; **số nào cũng phải có nguồn**; hứa gì ở đây thì thân bài phải trả lời. Không dùng lối giật gân ("họ không muốn bạn biết", "không ai nói cho bạn"), không tự đặt tỉ lệ ("phần lớn người mới bỏ cuộc ở bước này").

1. **Câu hỏi** (`cau_hoi`): hỏi đúng nỗi lo đang có trong đầu người xem; câu 2 trả lời ngay.
   - *"Khách trả hàng thì phí ship ai chịu đây? Tuỳ lý do trả, và có một ngoại lệ."*
   - *"Bán trên hai sàn thì gộp doanh thu thế nào? Cộng hết lại, rồi mới trừ từng khoản phí."*
2. **Đập hiểu lầm** (`hieu_lam`): nói điều nhiều người đang tưởng, câu 2 lật lại bằng điều có nguồn.
   - *"Nhiều người tưởng đăng càng nhiều mẫu càng ra đơn. Thật ra trang bán rối thì khách thoát ra luôn."*
   - *"Bạn nghĩ hết tháng mới cần xem lãi lỗ à? Để tới lúc đó thì chỗ lỗ đã lớn rồi."*
3. **Con số** (`con_so`): một con số CÓ NGUỒN trong research.json; không có nguồn thì chọn kiểu khác.
   - *"Phí sàn kỳ này là [số có nguồn] phần trăm. Bạn cộng khoản đó vào giá bán chưa đấy?"*
   - *"Còn đúng [số có nguồn] ngày là hết hạn. Việc cần làm chỉ mất một lần mở máy thôi."*
4. **Tình huống** (`tinh_huong`): một lúc cụ thể người xem hay gặp, nói thẳng với «bạn».
   - *"Bạn mở máy buổi sáng, gian hàng bị khoá. Việc đầu tiên không phải là gửi đơn kháng ngay."*
   - *"Đơn vừa giao xong thì khách nhắn đòi hoàn tiền. Lúc này bạn cần đúng một thứ trong máy."*
5. **So sánh** (`so_sanh`): hai vế cùng loại, khác đúng một điều; hợp bố cục 2 thẻ.
   - *"Cùng một cái áo, hai shop bán cùng giá. Shop này có lãi, shop kia bán càng nhiều càng lỗ."*
   - *"Tự gói hàng ở nhà hay gửi kho ngoài? Chọn sai thì tiền lời mỗi đơn bay mất."*
6. **Kể chuyện** (`ke_chuyen`): một nhân vật, một khoảnh khắc; nói rõ là ví dụ, không nói hay ám chỉ là chuyện có thật.
   - *"Thử tưởng tượng chị Lan bán nến thơm ở nhà. Đơn đầu tiên đi Mỹ, hộp nến tới nơi vỡ."*
   - *"Ví dụ anh Nam mở máy lúc gần nửa đêm. Một dòng thông báo làm anh tỉnh ngủ hẳn."*
7. **Sai lầm** (`sai_lam`): một việc cụ thể nhiều người làm sai, câu 2 nói vì sao sai; không ghi tỉ lệ người mắc khi không có nguồn.
   - *"Nhiều người đặt giá bán trước rồi mới tính phí. Làm ngược vậy nên đơn nào cũng thiếu tiền."*
   - *"Đừng xoá bài đăng cũ khi vừa đổi giá. Khách cũ mất luôn đường quay lại chỗ bạn."*
8. **Kết quả trước** (`ket_qua_truoc`): nói thứ người xem cầm được, rồi mới kể cách làm.
   - *"Cuối bài này bạn tự tính được tiền lời mỗi đơn. Bắt đầu từ khoản nhiều người hay quên nhất."*
   - *"Một trang giấy là đủ nhìn ra đơn nào lỗ. Kẻ ba cột như thế này là xong."*

---

## PHẦN 2: BỘ LUẬT KHỬ MÙI VĂN AI (VIETNAMESE HUMANIZER)

Mọi kịch bản trước khi đưa vào `episode.json` **BẮT BUỘC** lọc qua 5 luật sau (và kiểm bằng `python scripts/script_lint.py`):

1. **Xóa sạch cụm từ sáo rỗng của AI:** Cấm dùng *"trong thời đại số"*, *"trong bối cảnh hiện nay"*, *"chìa khóa thành công"*, *"hãy cùng tìm hiểu"*, *"đột phá vượt bậc"*, *"tối ưu hóa trải nghiệm"*, *"tóm lại là"*, *"trên hành trình"*.
2. **Cấm cấu trúc lặp "Không chỉ X mà còn Y":** Đổi sang câu nói trực diện ngắn gọn (ví dụ thay *"không chỉ tiết kiệm vốn mà còn bán toàn quốc"* → *"vốn 0 đồng, bán khắp cả nước"*).
3. **Viết để ĐỌC BẰNG MIỆNG, không viết để đọc mắt:**
   - Mỗi câu `7–12 từ` (câu cuối tối đa `14 từ`), cả bài `15–20 câu` (bài 45–60 giây; dài hơn thì thêm câu, `docs/LUONG_MOT_LENH.md`).
   - Ưu tiên động từ đời thường sắc nét: *chôn vốn, trừ sạch, ôm kho, đứng đơn, mổ xẻ, kéo khách* thay vì từ văn bản hành chính (*vốn khởi điểm, tối ưu chuyển đổi, đo lường phản hồi*).
4. **Cài nhịp giữ chân (Re-hook) mỗi 20–25 giây:** Dùng các từ chuyển mạch tự nhiên (*"Nhưng sao..."*, *"Nhưng khoan..."*, *"Sai lầm nằm ở..."*) để kéo người xem ở lại. Video 45–60 giây bắt buộc có 1 câu như vậy quanh giây 20–25, bài dài hơn thì cứ 20–25 giây một câu; câu đó phải mang tin mới hoặc lật ý, không phải câu đệm (cổng G5, G7). Đây là luật của **lời**; nhịp đổi **hình** là số riêng: quá 12 giây không đổi cảnh thì cổng G21 cảnh báo (`config/bang_so.json`, `video.hinh_dung_toi_da_giay`).
5. **Kết bài theo đúng thứ tự:** câu tóm ý → câu gợi một trường hợp riêng để người xem muốn hỏi → lời mời vào nhóm ở bình luận (tối đa 2 câu). **Không** kết bằng gõ số hay gõ từ khoá.
