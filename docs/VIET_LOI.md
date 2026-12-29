# VIẾT LỜI THUYẾT MINH

Trang duy nhất về cách viết lời (Sếp chốt 26/12/2026). Trang nào khác nói khác thì theo trang này.

## Đề cho người viết

Người viết mở phiên mới và chỉ nhận: khối dưới đây, ai đang nói (tối đa 2 câu tuỳ khuôn), chủ đề, người nghe, chừng 6–8 sự thật chính đã có nguồn, lời của reel mẫu nếu có, một bài mẫu để nghe giọng nếu có. Bản gốc máy dùng là `DE_VIET` trong `scripts/viet_loi.py`.

> Kể cho một người bạn nghe điều này, như đang nói chuyện, không phải đọc bài.
> Câu đầu chạm đúng việc người nghe đang muốn làm, sắp làm hoặc đang vướng: hỏi thẳng, hoặc cản lại một tiếng. Câu hai cho thấy liền là có cách, hoặc họ được gì. Rồi vào việc luôn, không chào, không giới thiệu, không úp mở.
> Sau đó nói ngay cái họ cần, theo thứ tự tự nhiên nhất. Cách làm thì chỉ từng bước. Tin thì nói chuyện gì xảy ra, ai làm, ra sao. Chỉ kể chuyện khi chuyện đó có thật.
> Mỗi câu một ý, dài ngắn tuỳ hơi nói, nghe một lần là hiểu. Câu sau nối câu trước như đang kể: "Muốn vậy thì…", "Xong rồi thì…", "Mà…", "Nên…".
> Dùng chữ hằng ngày, nói việc cụ thể: gõ, bấm, dán, tra, trừ tiền hàng. Không ví von, không khen, không câu tổng kết cho hay.
> Tên lạ, từ lạ thì nói luôn nó là gì, để làm gì, bằng chữ thường.
> Chỗ nào người nghe dễ hiểu nhầm thì nói lại cho rõ. Cách nào còn chỗ chưa ổn thì nói thật, như dặn bạn mình.
> Kết bằng một chuyện thật người nghe hay vướng, rồi mời vào nhóm ở bình luận, nhẹ như sực nhớ ra. Nhóm giải đáp về luật, thuế, pháp lý và ecom, chỉ hứa đúng chừng đó.
> Khoảng 45 đến 60 giây khi đọc lên, cần thì dài hơn, dưới 120 giây.

Giọng và cách mở đầu trong đề Sếp chốt 28/12/2026, dùng cho mọi chủ đề, mọi khuôn. Đó là giọng để bắt chước, không phải danh sách để chấm hay đếm, và không đòi nội dung nào: chủ đề có con số hay ví dụ thật thì dùng, không có thì thôi.

Ví dụ giả, tự đặt để thấy khác nhau ở đâu:

| Nghe như đọc bài | Nghe như nói chuyện |
|---|---|
| Đóng gói cây cảnh là khâu quan trọng mà mọi người bán đều cần nắm vững. | Sắp gửi chậu cây đi xa mà sợ vỡ giữa đường hả bạn? Có cách gói bằng mấy thứ sẵn trong nhà thôi. |
| Đóng gói cẩn thận chính là chìa khoá giúp chậu cây đến tay khách an toàn. | Bạn chèn giấy kín bốn góc thùng, rồi lắc thử. Còn nghe lọc xọc thì chèn thêm. |
| Hãy sử dụng màng PE để tối ưu khả năng giữ ẩm. | Xong rồi thì quấn màng PE, là loại màng bọc trong suốt, để đất khỏi rơi ra. |
| Thời gian vận chuyển tối ưu là hai ngày. | Cây chịu được hai ngày trong thùng. Hai ngày thôi nha, không phải hai tuần. |

Không thêm luật vào đề này. Không đưa danh sách từ cấm, bản nháp cũ, bài nào khác ngoài reel mẫu và một bài mẫu nghe giọng, hay điểm chấm cho người viết.

**Bài mẫu để nghe giọng** (Sếp duyệt 28/12/2026): các file `.txt` ở thư mục ghi trong `config/chu_de.json`, mục `giong_mau`, nằm ngoài repo vì là lời thật của kênh; không chép vào repo, test, docs hay PR. Máy chọn một bài khác chủ đề, đưa cho người viết và lượt đọc lại: học nhịp nói, độ gọn, độ dài; không chép câu, không lấy sự thật. Không có thư mục thì viết như thường.

## Bốn điều bắt buộc

1. Đúng sự thật, có nguồn. Không bịa trải nghiệm, con số, chuyện "mình bị thế này".
2. Hai câu đầu chạm việc của người nghe, rồi cho thấy có cách.
3. Người mới nghe một lần là hiểu.
4. Video dưới 120 giây. Lời mời hứa gì thì trong nhóm phải có thật.

Không có luật về số từ mỗi câu, số câu, câu giữ người xem ở giây nào, thứ tự kết bài, hay phải có mấy bản mở đầu.

## Máy làm gì

1. Chọn chừng 6–8 sự thật chính trong `research.json` (số ở `config/bang_so.json`, `loi.y_chinh`): thứ người nghe cần nhất để hiểu và làm theo, cùng một mạch. Sự thật chỉ đúng khi kèm điều kiện hay ngoại lệ thì lấy cả hai hoặc bỏ cả hai. Chỉ các ý này vào đề viết. Đây là khâu chọn đầu vào, không chặn: chọn hỏng thì đưa đủ. Người soát vẫn đối chiếu với toàn bộ sự thật; bảng trình Sếp ghi ý đã dùng và ý để lại. Lời nạp sẵn và tập dùng `BRIEF.md` viết tay không qua khâu này.
2. Viết liền một mạch, rồi một phiên mới đọc lại cả bài đúng một lượt, chỉ tìm câu nghe một lần chưa hiểu và chữ không ai nói ngoài đời để nói lại; câu ổn thì để nguyên, không thêm câu giảng nghĩa. Danh sách `config/ai_style_patterns.json` chỉ để nhắc ở lượt này, không chặn.
3. Đo độ dài và tìm chữ giọng không đọc được.
4. Người soát (C0) và người tra nguồn (Opus tự tra web) làm cùng lúc. C0 chỉ chặn năm lỗi: không có nguồn hoặc lệch nguồn, bịa, người mới không hiểu, hai câu đầu vòng vo, lời mời hứa điều không có. Mở bằng câu hỏi, bằng "Khoan", hay mời vào nhóm thật nhẹ đều không phải lỗi.
5. Hỏng cách viết hoặc quá dài thì viết lại cả bài. Sai dữ kiện thì chỉ sửa đúng câu đó. Tối đa 3 vòng, vẫn hỏng thì dừng báo.
6. Qua soát rồi mà lời ước vẫn dài hơn mức ưu tiên (`video.dai_max`): kể lại gọn cả bài **đúng một lần**, máy đưa kèm số giây vừa đo. Giữ hai câu đầu, giọng, điều kiện, hạn, tên lạ là gì và lời mời; bỏ chỗ giảng thêm, nói lại, bên lề. Kể lại xong thì soát và tra nguồn lại từ đầu. Bản gọn không qua soát, hoặc không ngắn hơn, thì dùng bản dài đã qua. Vẫn dài hơn mức ưu tiên thì thôi, không ép; trần 120 giây như cũ. Lời nạp sẵn, lời Sếp sửa tay, lời viết từ trước và tập có ngoại lệ độ dài không qua khâu này.
7. Một lượt nghe thử: phiên mới, đóng vai người xem, chỉ nghe một lần, ghi câu chưa hiểu, chữ không ai nói ngoài đời và chỗ muốn lướt. Ghi vào bảng cho Sếp đọc, không chấm điểm, không chặn, không sửa lời.
8. Ra `episodes/<id>/narration.md`, dừng chờ Sếp duyệt. Duyệt xong thì khoá, không đổi một chữ nào nữa.

Sếp chỉ duyệt một bản:

```bash
VH_MODE=run .venv/bin/python scripts/make_episode.py --id <id> --approve-narration --by '<tên>'
VH_MODE=run .venv/bin/python scripts/make_episode.py --id <id> --resume
```

## Nạp lời đã viết sẵn

File chữ chỉ có lời đọc, đoạn cách nhau một dòng trống, đoạn cuối là lời mời. Máy chỉ tách câu, không đổi chữ nào, và không bước nào được viết lại.

```bash
# tập mới (máy tra nguồn trước, rồi nạp lời)
VH_MODE=run .venv/bin/python scripts/make_episode.py --id <id> --topic '<chủ đề>' --series <mã> --khuon cu_ke --loi <file.txt>
# tập đã có research.json
VH_MODE=run .venv/bin/python scripts/make_episode.py --id <id> --topic '<chủ đề>' --khuon cu_ke --loi <file.txt>
```

Lời vẫn qua C0 và tra nguồn. Có câu sai nguồn thì máy dừng (mã 3) và nói câu nào; sửa file rồi chạy lại đúng lệnh đó. Bản trước được giữ lại cạnh bản mới. Chê về cách viết thì chỉ ghi vào bảng cho Sếp biết.

Điều kênh tự làm thử thì ghi vào `research.json`, trong `facts`: `{"ma": "T1", "su_that": "…", "tu_thu": true, "bang_chung": "<đường dẫn file ảnh hoặc video>"}`. File phải có thật thì câu nói về điều đó mới được nhận mà không cần link.

## Câu dài

Người viết không phải canh câu. `scripts/chia_cau.py` cắt câu dài thành cụm có nghĩa cho phụ đề (dấu phẩy trước, rồi chỗ nghỉ hơi), không đổi chữ. Giọng vẫn đọc nguyên câu; phụ đề, thẻ và cảnh đổi theo từng cụm. Dùng chung cho cả năm khuôn. Xem trước cách cắt: `python scripts/chia_cau.py <file.txt>`.
