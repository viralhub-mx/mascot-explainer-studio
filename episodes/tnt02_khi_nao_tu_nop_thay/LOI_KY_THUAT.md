# Lỗi kỹ thuật renderer — tnt02 (Neon K5 lần 1: 79/100)

Người viết file cảnh không sửa code; các lỗi dưới đây nằm ở `remotion-app/src/MascotExplainer.tsx`.
Riêng tập này đã né trong `episode.json`, nhưng tập sau vẫn có thể gặp lại.

1. **Phụ đề ngắt dòng giữa một từ ghép** (câu 7, 17.5 s: "Đủ hai điều kiện, công / ty tự kê khai, nộp thay.").
   Khối phụ đề chỉ dùng `textWrap: 'balance'` nên có thể ngắt giữa các từ ghép như "công ty", "mã số thuế".
   Đề xuất: khi dựng phụ đề, nối các cụm cố định bằng dấu cách không ngắt (U+00A0), ví dụ "công ty", "Việt Nam", "mã số thuế".
   `episode.json` không có trường riêng cho phụ đề nên không né được mà không đổi lời. Lời câu 7 vẫn giữ nguyên.
2. **`strike` và `bigstat` không tự co chữ** (`StrikeView` `F.stat` / `F.bigstat*0.8`, `BigStatView` `F.bigstat`, nowrap).
   Chuỗi từ khoảng 12 ký tự trở lên sẽ tràn khỏi thẻ và bị cắt ở mép video. Cách `StatView` đang làm (dòng 664) tự co theo độ dài chuỗi; nên áp dụng giống vậy.
   Tập này đã né bằng cách rút ngắn chữ: sk3 "Chuyển là xong" → "Chưa xong", bs4 "50 triệu".
3. **`split` compare: vòng VS đè chữ của giá trị** (`F.stat*0.75`, không có lề hai bên vòng VS).
   Hai bên cũng lệch kiểu hiển thị: `logo` hiện trần, còn `icon` hiện trong ô xanh.
   Tập này đã né: giá trị ngắn ("Meta" / "Công ty") + `desc`, hai bên cùng kiểu (bỏ logo và icon).
5. **G18 lệch tâm, lần 2 (Neon 91)**: báo lỗi ở câu 1 (sk0 lúc chưa có số mới) và câu 4 (bs1 "2") trong suốt câu, nhưng trên `qc_phone_390.jpg` hai thẻ trông vẫn ở giữa. Người viết không có quyền chạy script đo lại nên **chưa xác định được nguyên nhân**.
   Hai chỗ nghi ngờ trong `StrikeView`: (a) đoạn gạch có `width: calc(0% + 16px)` nên lúc chưa gạch vẫn hiện một mẩu 16 px bên trái số cũ; (b) ô số mới và dòng phụ ẩn bằng opacity nhưng vẫn giữ chỗ, làm nửa dưới thẻ trống.
   Lần này đã đổi trong `episode.json`: sk0 chuyển sang `morph` (số cũ và số mới cùng một ô, không còn mẩu gạch), bỏ `sub` và đưa "10.000.000đ" vào nhãn. Số cũ rút còn "+1 triệu" để không tràn cỡ chữ `bigstat*0.8`. Pill pl_du ở câu 4 hiện sớm hơn (`cần đủ`).
   **Cần render lại để xác nhận G18 đã qua.** Nếu bs1 vẫn trượt thì lỗi nằm ở renderer hoặc ở cách `qa_v4.g18_centre` đo, cần người sửa code xem lại.
6. **Phụ đề tách "công / ty" (câu 7)**: lần này né bằng cách đổi lời thành "Khi đủ cả hai điều kiện này, công ty tự kê khai, nộp thay.". Hai nửa câu dài gần bằng nhau nên chỗ ngắt cân bằng nhất rơi đúng sau dấu phẩy. Cách sửa gốc vẫn là nối cụm từ bằng U+00A0 (mục 1).
7. **G4 "shop"**: VieNeu nuốt âm cuối của "shop", cả hai mô hình Whisper đều nghe sai. Đã đổi lời câu 2 thành "người bán". Nên thêm "shop" vào `docs/VIENEU_TU_KHO.md`.

4. Script lint còn một cảnh báo "Ít nhịp giữ chân (3 < 4)". Cảnh báo này thuộc về lời; lần này giữ nguyên lời theo yêu cầu.
