# VIẾT LỜI THUYẾT MINH

Trang duy nhất về cách viết lời (Sếp chốt 26/12/2026). Trang nào khác nói khác thì theo trang này.

## Đề cho người viết

Người viết mở phiên mới và chỉ nhận: khối dưới đây, ai đang nói (tối đa 2 câu tuỳ khuôn), chủ đề, người nghe, chừng 6–8 sự thật chính đã có nguồn, lời của reel mẫu nếu có. Bản gốc máy dùng là `DE_VIET` trong `scripts/viet_loi.py`.

> Kể cho một người bạn nghe điều này, như đang nói chuyện, không phải đọc bài.
> Hai câu đầu nói thẳng vấn đề của người nghe hoặc kết quả họ được, nghe xong là muốn nghe tiếp. Không rào đón, không úp mở, không giới thiệu.
> Sau đó nói ngay cái họ cần, theo thứ tự tự nhiên nhất. Cách làm thì chỉ từng bước. Tin thì nói chuyện gì xảy ra, ai làm, ra sao. Chỉ kể chuyện khi chuyện đó có thật.
> Câu dài ngắn tuỳ hơi nói. Từ lạ thì giải thích luôn trong câu.
> Cuối bài mời vào nhóm ở bình luận. Nhóm giải đáp về luật, thuế, pháp lý và ecom, chỉ hứa đúng chừng đó, và nối cho tự nhiên từ chuyện đang nói.
> Khoảng 45 đến 60 giây khi đọc lên, cần thì dài hơn, dưới 120 giây.

Không thêm luật vào đề này. Không đưa danh sách từ cấm, bài tham khảo, bản nháp cũ hay điểm chấm cho người viết.

## Bốn điều bắt buộc

1. Đúng sự thật, có nguồn. Không bịa trải nghiệm, con số, chuyện "mình bị thế này".
2. Hai câu đầu đi thẳng vào vấn đề.
3. Người mới nghe một lần là hiểu.
4. Video dưới 120 giây. Lời mời hứa gì thì trong nhóm phải có thật.

Không có luật về số từ mỗi câu, số câu, câu giữ người xem ở giây nào, thứ tự kết bài, hay phải có mấy bản mở đầu.

## Máy làm gì

1. Chọn chừng 6–8 sự thật chính trong `research.json` (số ở `config/bang_so.json`, `loi.y_chinh`): thứ người nghe cần nhất để hiểu và làm theo, cùng một mạch. Sự thật chỉ đúng khi kèm điều kiện hay ngoại lệ thì lấy cả hai hoặc bỏ cả hai. Chỉ các ý này vào đề viết. Đây là khâu chọn đầu vào, không chặn: chọn hỏng thì đưa đủ. Người soát vẫn đối chiếu với toàn bộ sự thật; bảng trình Sếp ghi ý đã dùng và ý để lại. Lời nạp sẵn và tập dùng `BRIEF.md` viết tay không qua khâu này.
2. Viết liền một mạch, rồi đọc lại cả bài đúng một lượt: câu nào không ai nói ngoài đời thì nói lại. Danh sách `config/ai_style_patterns.json` chỉ để nhắc ở lượt này, không chặn.
3. Đo độ dài và tìm chữ giọng không đọc được.
4. Người soát (C0) và người tra nguồn (Opus tự tra web) làm cùng lúc. C0 chỉ chặn năm lỗi: không có nguồn hoặc lệch nguồn, bịa, người mới không hiểu, hai câu đầu vòng vo, lời mời hứa điều không có.
5. Hỏng cách viết hoặc quá dài thì viết lại cả bài. Sai dữ kiện thì chỉ sửa đúng câu đó. Tối đa 3 vòng, vẫn hỏng thì dừng báo.
6. Một lượt nghe thử: phiên mới, đóng vai người xem, chỉ nghe một lần, ghi chỗ khó theo và chỗ muốn lướt. Ghi vào bảng cho Sếp đọc, không chấm điểm, không chặn, không sửa lời.
7. Ra `episodes/<id>/narration.md`, dừng chờ Sếp duyệt. Duyệt xong thì khoá, không đổi một chữ nào nữa.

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
