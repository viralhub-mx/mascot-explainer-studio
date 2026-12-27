> **Lưu trữ 27/12/2026: trang này không còn hiệu lực**, chỉ để tra lịch sử. Quy trình đang dùng: [`docs/QUY_TRINH_CHUAN.md`](../QUY_TRINH_CHUAN.md).

# Từ giọng VieNeu hay đọc sai (giọng "Hải Đăng")

Hải Đăng là giọng dự phòng ([`GIONG_DOC.md`](../GIONG_DOC.md)). Danh sách này vẫn áp khi viết lời, để tập nào phải chuyển giọng cũng đọc được.

Dữ liệu máy đọc: [`config/vieneu_hard_words.json`](../../config/vieneu_hard_words.json) — `script_lint.py` cảnh báo
khi kịch bản có các từ này (kèm từ thay), `script_review.py --prompt` đưa danh sách cho người soát.

Bằng chứng: Whisper chép lại audio cuối (G4) + người chấm nghe.

| Từ | Máy đọc / nghe thành | Dùng thay | Hay sai khi |
|---|---|---|---|
| gộp | gục, góp | "chung một đơn", "gom lại", "ghép" | đầu câu; không sửa được bằng dấu phẩy hay từ điển phát âm |
| sàn | sản, san | "nền tảng", "chợ online"; tên riêng Shopee / TikTok Shop | "sàn online", "phí sàn" |
| mổ xẻ | màu xe | "soi kỹ", "phân tích" | — |
| sao (đứng một mình; "tại sao" đọc đúng) | sau | "tại sao", "vì đâu", "lý do gì" | "Nhưng sao…" |
| đều | điệu | "ổn định", "liên tục" | "có đơn đều" |
| thủ phạm | (cần ngắt "Thủ phạm, là") | "lý do", "nguyên nhân" | — |
| ngành | ngàn, nghành | "lĩnh vực", "nhóm hàng" | — |
| chôn | trôn | "bỏ ra", "giam (vốn)" | — |
| chung | xung | "cùng trong", "trong một" | "chung một đơn" (3/3 bản) |
| cùng một | có một | "cùng là một", "giống nhau" | "cùng một biểu phí" (mọi bản) |

## Cách dùng
- Người viết: chạy `script_lint.py` — có `[CANH BAO]` thì đổi từ, trừ khi đã thử bằng
  `scripts/pron_test.py "câu" --takes 3` và cả 3 bản Whisper nghe đúng (ghi bằng chứng vào phiếu soát).
- Người soát (K2b): câu còn từ trong bảng mà không có bằng chứng → `KHONG_QUA`.
- Thêm từ mới: sửa cả `config/vieneu_hard_words.json` và bảng này (kèm câu hay sai, không ghi tên tập), qua PR.
