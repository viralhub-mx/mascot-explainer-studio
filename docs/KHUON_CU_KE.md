# Khuôn cu_ke (Sếp chốt 25/12/2026)

Hoạt hình một nhân vật: **cú luật sư tự gặp chuyện, tự kể, tự chốt**; người xem thấy mình trong đó. Tên hiển thị nằm ở đúng một chỗ: `assets/kho/cu_ke.json`, mục `ten_hien_thi`.
Bật bằng `"khuon": "cu_ke"` trong `episode.json`. Tập mới:

```bash
make_episode.py --topic '…' --series … --id <id> --khuon cu_ke
```

Cùng bộ dựng (`scripts/khuon_cu_ga.py`), luồng, cổng và kho tiếng với khuôn cu_ga (`docs/KHUON_CU_GA.md`). File này đủ để viết một tập.

## 1. Cố định và thay đổi

| Cố định ở mọi tập | Khác nhau từng tập |
|---|---|
| Mở màn: cú gõ búa đúng 1 phát, một vật rơi xuống bàn; câu 1 trong 1 giây, tiếng búa bằng 120 % giọng | vật rơi xuống (`roi`) |
| Cú luật sư là con cú duy nhất, là nhân vật chính | chuyện, cảm xúc, dáng, đồ vật, nền |
| Vai phụ là con vật hay đồ vật khác, không phải cú; không có gà | vai nào, làm gì |
| Kết: câu chốt → câu gợi → lời mời vào nhóm (cảnh `moi_nhom`) | dáng cú, vai, vật ở cảnh mời |
| Không có câu chữ ký, không dùng «Đúng là gà» | |

## 2. Lời

- Cú xưng "mình". Chuyện là cái sai người mới bán hàng nào cũng từng có. "Bạn" là người xem, chỉ gọi ở câu chốt, câu gợi và lời mời.
- Cảm xúc phải đổi rõ: vui hay đắc ý → hoảng hoặc buồn → vỡ lẽ → làm lại cho đúng → câu chốt.
- Chuyện hoạt hình để minh hoạ, không nói như chuyện có thật; số tiền trong chuyện là ví dụ. Luật, phí, hạn chót vẫn phải có nguồn.
- **Cú hứa đầu video** (Sếp chốt 26/12/2026, chỉ khuôn này): lời hứa nằm trong chính chuyện kể. Trong 3 câu đầu cú kể thẳng một sự việc hay hậu quả còn bỏ ngỏ vì sao, không có
  câu hẹn "lát nữa mình kể", "xem đến cuối nhé". Cả bài chỉ một chỗ bỏ ngỏ. Quanh giây 20–25 có một việc mới hoặc lật ý cho thấy chuyện đó chưa gỡ được (chính là câu giữ người
  xem ở `giu`, không thêm câu thứ hai, không úp mở giả). Cuối thân bài, trước câu gợi và lời mời, nói thẳng vì sao ra chuyện đó. Mỗi tập vào chuyện một kiểu; giữa bài vẫn có ý
  hay; bớt câu thân bài để vẫn 45–60 giây; đúng nguồn, không thổi phồng.
- C0 chấm cú hứa trong cùng phiếu (mục `cu_hua`): lời viết mới thiếu chỗ nào thì viết lại, hết 3 vòng vẫn thiếu thì trình kèm cảnh báo; lời có từ trước hoặc có câu Sếp đã duyệt
  thì chỉ nhắc.
- Phần cuối của `segments` chỉ gồm câu gợi và lời mời nhóm; câu chốt đứng ngay trước.

## 3. `canh.json`

Ví dụ bịa, đủ một bài: `examples/mau_cu_ke_quay_banh/`. Bảng tra (kiểu cảnh, lớp, dáng, đồ vật, tiếng): `python scripts/khuon_cu_ga.py bang --khuon cu_ke`.

- `chu_de`, `khong_khi`, `nhac`, `anh`: như khuôn v6. `dinh`: các cụm từ không được tách dòng trong phụ đề.
- `canh`: cảnh đầu là `bua_mo`, cảnh cuối là `moi_nhom`, ở giữa là `dien` (mặc định). Câu nào cũng phải có cảnh.
- Cảnh khai `lop`, lớp sau đè lớp trước: `{"cu": [["nguoc_nhin", null], ["vo_le", "11:hiểu"]], "x": 290}` là cú đổi dáng đúng chữ "hiểu" của câu 11.
- Mốc neo vào chữ trong giọng: `"3:lấy"`, `"5:giật+0.3"`, `"S4"` (đầu câu 4), `"E4"` (hết câu 4).
- Cảnh có số phải khai `"viDu": true` (máy in nhãn VÍ DỤ) hoặc `"nguon": "<mã trong research.json>"`.
- Đồ vật phải nằm trên bàn (`{"ban": true}`), trên quầy, dưới đất hoặc trong tay, không lơ lửng. Tiền bay, tim bay đặt trước lớp cú để không che mặt.
- `vai`: vai phụ, đồ vật riêng của tập, `{"<tên>": {"src": "episodes/<id>/….png", "mo_ta": …}}`: PNG hoặc WebP nguyên con, nền trong suốt, có dòng nguồn trong
  `episodes/<id>/credits.json` (mục `images`). Thiếu ảnh thì bước asset dừng và ghi cần vẽ gì.
- Khoảng trống đứng yên 3 giây quá trần thì cổng S6 chặn: cho chữ hiện sớm hơn, thêm vật, hoặc tách cảnh.
- Cảnh viết riêng bằng mã (`rieng`): như `docs/KHUON_CU_GA.md` mục 3, máy viết không dùng.

## 4. Dáng cú

Dáng xếp theo cảm xúc ở `assets/kho/cu_ke.json`, mục `cam_xuc`. Bốn dáng vẽ thêm cho khuôn này, nguyên con: `hoang`, `ngoi_buon`, `vo_le`, `bung_khay`
(`remotion-app/public/cu_ke/`); còn lại dùng chung với các khuôn khác. Thêm dáng: vẽ và kiểm bằng `scripts/ve_dang.py ve`, rồi khai vào mục `cu` và `cam_xuc`.

## 5. Cổng máy

Như khuôn cu_ga, **cùng ngưỡng**, gồm cả `CG_nguon_hinh`. `V6_luat_khuon` soát thêm: cảnh cuối là `moi_nhom`, vai phụ không phải cú, lời không có «Đúng là gà»;
nhắc (không chặn) khi cả bài cú có dưới 3 cảm xúc. Khung kết (R8) **vẫn áp**: cảnh mời phải khác 3 tập gần nhất, nên đổi dáng cú, vai hay vật ở đó.

Không áp dụng, có lý do:

| Luật | Vì sao |
|---|---|
| Đếm lượt cú trong S13 (chỉ cảnh báo) | cú là nhân vật chính, cảnh nào cũng có mặt. Lặp động tác, hai câu liền cùng dáng, dồn một dáng vẫn soát |
| Luật lông và cảnh cốc đầu của cu_ga | không có gà |
| R5 chuyển cảnh; S4, S11 (ảnh chụp) | như khuôn cu_ga |
