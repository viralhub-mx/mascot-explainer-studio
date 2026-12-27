# Cú Kể Chuyện: khuôn cu_ke (Sếp chốt 25/12/2026)

Hoạt hình một nhân vật: **cú luật sư là người kể, tự kể, tự chốt**. Tên hiển thị nằm ở đúng một chỗ: `assets/kho/cu_ke.json`, mục `ten_hien_thi`.
Bật bằng `"khuon": "cu_ke"` trong `episode.json`. Tập mới:

```bash
make_episode.py --topic '…' --series … --id <id> --khuon cu_ke
```

Cùng bộ dựng (`scripts/khuon_cu_ga.py`), luồng, cổng và kho tiếng với khuôn cu_ga (`docs/KHUON_CU_GA.md`). File này đủ để viết một tập.

## 1. Cố định và thay đổi

| Cố định ở mọi tập | Khác nhau từng tập |
|---|---|
| Mở màn: cú gõ búa đúng 1 phát; câu 1 trong 1 giây, tiếng búa bằng 120 % giọng. Khung 0 đã có bảng chữ chủ đề hoặc vật chính | chữ chủ đề (`chu_de`), vật trên bàn (`vat`) hoặc vật rơi (`roi`) |
| Cú luật sư là con cú duy nhất, là nhân vật chính | chuyện, cảm xúc, dáng, đồ vật, nền |
| Vai phụ là con vật hay đồ vật khác, không phải cú; không có gà | vai nào, làm gì |
| Kết: lời mời vào nhóm (cảnh `moi_nhom`): bình luận được ghim, cú chỉ đúng nút bấm | dáng cú, bên cú đứng |
| Không có câu chữ ký, không dùng «Đúng là gà» | |

## 2. Lời

- Cách viết lời: `docs/VIET_LOI.md`. Cú luật sư là người kể.
- Chỉ kể chuyện khi chuyện đó có thật. Tình huống dựng để minh hoạ thì nói rõ là ví dụ; luật, phí, hạn chót phải có nguồn.
- Phần cuối của `segments` là lời mời nhóm.

## 3. `canh.json`

Hai ví dụ đủ một bài: `examples/mau_cu_ke_anh_mien_phi/` (nhiều ảnh thật, ảnh màn hình: đọc trước) và `examples/mau_cu_ke_quay_banh/` (chuyện diễn bằng vai và đồ vật). Bảng tra (kiểu cảnh, lớp, dáng, đồ vật, tiếng): `python scripts/khuon_cu_ga.py bang --khuon cu_ke`.

- **`"doi": 2`** ở đầu file, bắt buộc với tập mới (`docs/KHUON_CU_GA.md` mục 3a). Cảnh `bua_mo` khai `"chu_de": "Ảnh mạng, dùng được?"` (3–5 tiếng, có sẵn từ khung 0) và/hoặc
  `"vat": {"do": "khay_banh"}` | `{"anh": "…"}`. Cảnh `moi_nhom` chỉ khai `cu` (`go_bang`, `bung`, `choc`) và `ben`; tên nhóm, link máy lấy ở `config/kenh.json`.
- **Cảnh màn hình**: `anh_lon`, `trang_web`, `chat`, `lenh`, `hai_cot`, `cong_cu`. Câu nhắc tới thứ có thật (công cụ, trang web, văn bản, món hàng) thì dùng các kiểu này cho ảnh thật chiếm từ 35 % màn hình,
  phóng đúng chỗ đang nói bằng `phong`. Cách khai: bảng tra và `docs/KHUON_CU_GA.md` mục 3b.
- **Trang web có chữ để đọc**: cú và nhãn không đè lên chữ. Kiểu `trang_web`, `anh_lon` tự đặt cú cao 300, đừng khai `cuCao`; đặt trang tự do trong `lop` thì cú cao tối đa khoảng 270, nhãn nằm dưới khung hoặc ở chỗ trống. Máy đo chữ trên ảnh thật và chặn.
- **Phụ đề tối đa hai dòng**: máy tự thu chữ hoặc ngắt giữa cụm từ khoá để dòng đầu không chạm chân cú. Vị trí phụ đề không đổi.
- Ảnh màn hình tự chụp và đoạn phim 2–5 giây (lớp `{"doan": "<tên>"}`): [`DOAN_PHIM.md`](DOAN_PHIM.md).
- `chu_de`, `khong_khi`, `nhac`, `anh`: như khuôn v6. `dinh`: các cụm từ không được tách dòng trong phụ đề.
- `canh`: cảnh đầu là `bua_mo`, cảnh cuối là `moi_nhom`, ở giữa là `dien` (mặc định). Câu nào cũng phải có cảnh.
- Cảnh khai `lop`, lớp sau đè lớp trước: `{"cu": [["nguoc_nhin", null], ["vo_le", "11:hiểu"]], "x": 290}` là cú đổi dáng đúng chữ "hiểu" của câu 11.
- Mốc neo vào chữ trong giọng: `"3:lấy"`, `"5:giật+0.3"`, `"S4"` (đầu câu 4), `"E4"` (hết câu 4).
- **Mũi tên cạnh trang web**: khai `"chi": "chữ y như trên trang"`, máy tự đưa mũi tên tới đúng dòng. Không khai thì máy tìm dòng trùng chữ với câu đang đọc, câu đổi ý thì đi theo; không chắc thì bỏ mũi tên và nhắc.
- **Bảng chữ không lộ đáp án**: trùng cụm từ mà tới câu sau lời mới đọc thì `--validate` chặn, so theo mốc từng từ.
- Cảnh có số phải khai `"viDu": true` (máy in nhãn VÍ DỤ) hoặc `"nguon": "<mã trong research.json>"`.
- Đồ vật phải nằm trên bàn (`{"ban": true}`), trên quầy, dưới đất hoặc trong tay, không lơ lửng. Tiền bay, tim bay đặt trước lớp cú để không che mặt.
- `vai`: vai phụ, đồ vật riêng của tập, `{"<tên>": {"src": "episodes/<id>/….png", "mo_ta": …}}`: PNG hoặc WebP nguyên con, nền trong suốt, có dòng nguồn trong
  `episodes/<id>/credits.json` (mục `images`). Thiếu ảnh thì bước asset dừng và ghi cần vẽ gì.
- Ảnh chụp phải hiện hơn 2,5 giây. Câu dài đã cắt cụm thì một cụm thường không đủ: cho cảnh có ảnh kéo qua hai cụm, `"cau": [7, 8]`, chữ đổi theo từng cụm.
- Khoảng trống đứng yên 3 giây quá trần thì cổng S6 chặn: cho chữ hiện sớm hơn, thêm vật, hoặc tách cảnh.
- Cảnh viết riêng bằng mã (`rieng`): như `docs/KHUON_CU_GA.md` mục 3, máy viết không dùng.

## 4. Dáng cú

Dáng xếp theo cảm xúc ở `assets/kho/cu_ke.json`, mục `cam_xuc`. Bốn dáng vẽ thêm cho khuôn này, nguyên con: `hoang`, `ngoi_buon`, `vo_le`, `bung_khay`
(`remotion-app/public/cu_ke/`); còn lại dùng chung với các khuôn khác. Thêm dáng: vẽ và kiểm bằng `scripts/ve_dang.py ve`, rồi khai vào mục `cu` và `cam_xuc`.

## 5. Cổng máy

Như khuôn cu_ga, **cùng ngưỡng**, gồm cả `CG_nguon_hinh`. `V6_luat_khuon` soát thêm: cảnh cuối là `moi_nhom`, vai phụ không phải cú, lời không có «Đúng là gà»;
nhắc (không chặn) khi cả bài cú có dưới 3 cảm xúc. Khung kết (R8) **vẫn áp**: cảnh mời phải khác 3 tập gần nhất; tập mới trùng thì máy tự đổi dáng cú hoặc bên đứng.

Không áp dụng, có lý do:

| Luật | Vì sao |
|---|---|
| Đếm lượt cú trong S13 (chỉ cảnh báo) | cú là nhân vật chính, cảnh nào cũng có mặt. Lặp động tác, hai câu liền cùng dáng, dồn một dáng vẫn soát |
| Luật lông và cảnh cốc đầu của cu_ga | không có gà |
| R5 chuyển cảnh; S4, S11 (ảnh chụp) | như khuôn cu_ga |

Trước khi dựng cả bài, `scripts/hop_cau.py` cắt hai khung mỗi câu cho một lượt nhìn độc lập xem hình và nét mặt cú có đúng điều câu nói không. Câu lạc hình thì trả về cho người
viết cảnh sửa, không đổi lời. Số lượt ở `bang_so.json` → `gioi_han.soat_hop_cau`, `sua_hop_cau`; hết lượt hoặc máy nhìn hỏng thì dựng luôn, người chấm quyết định. Từ lần chấm đầu trở đi, máy soát trên chính video đang chấm; câu lạc đi chung một đề sửa với phiếu chấm, bản cuối thì chỉ ghi vào báo cáo.
Câu sau vẫn nói về vật vừa hiện thì kéo dài cảnh qua các câu (`"cau": [1, 2, 3]`), đừng thay bằng đồ kho khác.
