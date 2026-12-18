# Soát kịch bản trước khi dựng — tnt01_thue_nha_thau_la_gi

Bạn là NGƯỜI SOÁT ĐỘC LẬP (không phải người viết). Chưa có phiếu QUA thì KHÔNG được dựng.
Mã lời thoại (script_sha): `3b61ead09e38` — ghi đúng mã này vào phiếu.

## Lời thoại từng câu
1. Mười triệu tiền quảng cáo, cộng thêm một triệu tiền thuế.
2. Khoản thuế một triệu này nay có thể đổi người nộp.
3. Nó nằm trong thuế nhà thầu, nghe lạ nhưng rất gần.
4. Bạn trả tiền cho công ty nước ngoài, ví dụ Meta.
5. Nhà nước thu thuế trên khoản tiền họ kiếm từ Việt Nam.
6. Họ không ở đây, nên bên Việt Nam trả tiền nộp thay.
7. Trước đây, hóa đơn Facebook đã cộng sẵn phần thuế này.
8. Meta thu của bạn, rồi Meta tự nộp.
9. Từ mười hai tháng mười năm hai không hai sáu, đã khác.
10. Doanh nghiệp xác thực mã số thuế với Meta, trả mười triệu.
11. Nhìn thì rẻ hơn, nhưng khoản thuế đó không biến mất.
12. Doanh nghiệp phải tự khai và nộp phần thuế này thay Meta.
13. Khai từng lần trả, trả nhiều lần trong tháng khai theo tháng.
14. Chưa xác thực mã số thuế, vẫn trả mười một triệu.
15. Thuế nhà thầu còn một phần nữa, cú để tập sau.
16. Shop bạn trả tiền quảng cáo đứng tên doanh nghiệp không?
17. Bình luận số một nếu có, số hai nếu không.

## Tài liệu kèm (BRIEF, nguồn số liệu)
# BRIEF — tnt01_thue_nha_thau_la_gi (Series "Thuế nhà thầu" · tập 1)
- Kênh: Kiến thức Ecom · Facebook Reels dọc · 45–55 giây · linh vật: cú luật sư.
- Sếp giao (18/12/2026): "làm 1 video về thuế nhà thầu dành cho người làm Ecom và chưa biết gì về thuế nhà thầu".
- Người xem: chủ shop / người làm Ecom Việt Nam **chưa biết gì** về thuế nhà thầu.
- Mục tiêu: sau 50 giây người xem (1) hiểu thuế nhà thầu là gì bằng 1 câu đời thường; (2) biết mình dính qua tiền quảng cáo Facebook;
  (3) biết thay đổi từ 12/10/2026 với Meta (doanh nghiệp đã khai mã số thuế phải tự khai, nộp); (4) biết khai theo lần hoặc theo tháng; (5) muốn xem tập sau.
- Bắt buộc: câu 7–12 từ; không thuật ngữ khó (hoặc giải thích ngay); mọi số/ngày có mã nguồn F trong NGUON_GOC.md; CTA bình luận số 1/2 (Sếp chốt);
  câu cuối được hứa tập sau. Không nêu: hạn ngày 10/20 (F9), TNDN 5% (F10), quy tắc riêng cho hộ/cá nhân (F11), TikTok/Google/phần mềm (F12–F13) — chưa đủ căn cứ.
- Không lặp ep01–ep03: hook không phải câu hỏi gọi đích danh kiểu ep03 nếu tránh được.


## Soát TỪNG CÂU — câu nào lỗi ghi rõ lỗi + cách sửa
1. **Số liệu & khẳng định**: mỗi con số, mỗi khẳng định sự thật phải có nguồn (link chính thức / văn bản / tính
   toán ghi rõ). Không có nguồn -> lỗi. Số chỉ là ví dụ minh hoạ -> trên hình phải ghi "VÍ DỤ".
2. **Lập luận đúng ngoài đời**: cách nền tảng vận hành thật (vd khách mua 3 món cùng 1 shop thì sàn gộp chung
   1 đơn hay tách đơn? phí tính trên đơn hay trên món?). Lập luận sai đời thật -> lỗi, dù câu nghe xuôi.
3. **Phép tính**: mọi phép cộng/trừ/nhân/chia nói trong câu hoặc vẽ trên thẻ phải đúng số học và đúng dấu.
4. **Lời hứa CTA đúng**: kênh có làm được điều hứa không (vd "tập sau" — đã có kế hoạch tập sau chưa).
5. **Không lặp ý**: hai câu nói cùng một ý -> gộp hoặc bỏ.
6. **Từ VieNeu hay đọc sai** (docs/VIENEU_TU_KHO.md) — kịch bản này đang có:
   - (không có)
   Câu có từ trên -> đề xuất từ thay (trừ khi tập đã thử giọng và Whisper nghe đúng — ghi bằng chứng).
7. **So sánh cùng loại**: hai vế VS/so sánh phải cùng đơn vị, cùng điều kiện.

## Trả kết quả
Ghi `episodes/tnt01_thue_nha_thau_la_gi/script_review.json` theo mẫu trong `scripts/script_review.py` (verdict "QUA" chỉ khi
mọi câu ok). Rồi người viết sửa -> mã lời thoại đổi -> soát lại.
