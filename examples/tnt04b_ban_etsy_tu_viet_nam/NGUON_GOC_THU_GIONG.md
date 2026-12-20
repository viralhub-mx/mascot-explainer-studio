# Bằng chứng thử giọng (VIENEU_TU_KHO.md) — tnt04b, câu 4 có từ «đều»

Lời câu 4 do Sếp duyệt, KHÔNG được đổi chữ: «Bạn làm nến thơm, tranh in hay áo in đều bán được.»
Thử: `scripts/pron_test.py "<câu>" --takes 3` (VieNeu Hải Đăng, faster-whisper medium), 20/12/2026.

| Lượt | Bản đọc | Whisper chép | «đều» nghe đúng? |
|---|---|---|---|
| 1a | câu gốc | Bạn làm nên thơm, tranh in hay ảo in đều bán được. | đúng |
| 1b | câu gốc | Bạn làm đến thơm, chanh in hay áo in để quán được. | SAI («để») |
| 1c | câu gốc | Bạn làm nến thơm chanh in hay áo in đều bán được. | đúng |
| 2a | câu gốc | Bạn làm đến thơm, tranh in hay áo in đều bán được. | đúng |
| 2b | câu gốc | bạn làm đến thơm, tranh in hay áo in đều bán được. | đúng |
| 2c | câu gốc | Bạn làm đến thơm, tranh in hay áo in đều bán được. | đúng |
| 3a | ttsText «Bạn làm Nến thơm, …» | Bạn làm nến thơm, tranh in hay áo in đều bán được. | đúng (WER 0) |
| 3b | ttsText | Bạn làm nến thơm, tránh in hay áo in đều bán được. | đúng |
| 3c | ttsText | Bạn làm đến thơm, tranh in hay áo in đều bán được. | đúng |

Kết luận: «đều» nghe đúng 8/9 bản (lượt 2: 3/3; lượt 3: 3/3). Lỗi còn lại nằm ở «nến»/«tranh», không ở «đều».
Khâu giọng của build_episode đọc mỗi câu nhiều bản và 2 mô hình Whisper chọn bản đúng 100 % chữ; cổng G4 chặn FINAL nếu sai.
Tập tnt04 cũ (cùng câu) đã qua cổng G4 với câu này.
