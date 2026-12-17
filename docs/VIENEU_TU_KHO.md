# Từ giọng VieNeu hay đọc sai (giọng "Hải Đăng")

Dữ liệu máy đọc: [`config/vieneu_hard_words.json`](../config/vieneu_hard_words.json) — `script_lint.py` cảnh báo
khi kịch bản có các từ này (kèm từ thay), `script_review.py --prompt` đưa danh sách cho người soát.

Bằng chứng: Whisper chép lại audio cuối (G4) + người chấm nghe (`/Users/ViralHub-Universe/tmp/checker-kte/BAO_CAO_CHAM.md`, 17/12/2026).

| Từ | Máy đọc / nghe thành | Dùng thay | Gặp ở |
|---|---|---|---|
| gộp | gục, góp | "chung một đơn", "gom lại", "ghép" | ep02 @30,8 — đầu câu không sửa được bằng dấu phẩy hay từ điển phát âm |
| sàn | sản, san | "nền tảng", "chợ online"; tên riêng Shopee / TikTok Shop | ep01 @4,3 "sàn online", @24,5 "phí sàn" |
| mổ xẻ | màu xe | "soi kỹ", "phân tích" | ep01 @42,5 |
| sao (đứng một mình; "tại sao" đọc đúng) | sau | "tại sao", "vì đâu", "lý do gì" | ep01 "Nhưng sao…", ep02 bản 1 |
| đều | điệu | "ổn định", "liên tục" | ep01 @39,8 "có đơn đều" |
| thủ phạm | (cần ngắt "Thủ phạm, là") | "lý do", "nguyên nhân" | ep02 bản 1 |
| ngành | ngàn, nghành | "lĩnh vực", "nhóm hàng" | ep02 bản 1 |
| chôn | trôn | "bỏ ra", "giam (vốn)" | ep01 @2 |
| chung | xung | "cùng trong", "trong một" | ep02 vòng 3, câu 11 "Ba món chung một đơn" (3/3 bản) |
| cùng một | có một | "cùng là một", "giống nhau" | ep02 vòng 3, câu 3 "cùng một biểu phí" (mọi bản) |

## Cách dùng
- Người viết: chạy `script_lint.py` — có `[CANH BAO]` thì đổi từ, trừ khi đã thử bằng
  `scripts/pron_test.py "câu" --takes 3` và cả 3 bản Whisper nghe đúng (ghi bằng chứng vào phiếu soát).
- Người soát (K2b): câu còn từ trong bảng mà không có bằng chứng → `KHONG_QUA`.
- Thêm từ mới: sửa cả `config/vieneu_hard_words.json` và bảng này (kèm tập + giây phát hiện), qua PR.
