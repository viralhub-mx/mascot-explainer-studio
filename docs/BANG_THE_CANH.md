# BẢNG THẺ CẢNH — tóm tắt cho người viết `episode.json` (lời dặn Opus trong `make_episode.py`)

> Bảng thẻ của **Cú Giảng Bài**, đã ngừng cho tập mới, giữ để dựng lại tập cũ. Cú Soi Ảnh dùng chung các thẻ này, cộng thẻ `hienThi` ở [`KHUON_V5.md`](KHUON_V5.md) mục 5. Ba format còn lại không dùng bảng này.

Đọc bảng này thay cho code dựng cảnh (`MascotExplainer.tsx`, `compose_scene.py`) và các tập mẫu. Khung kênh cố định:
layout `"sections"`, nền giấy kẻ ô kem, nhấn cam đất; vùng thẻ ở giữa trên, phụ đề giữa, cú dưới. Mỗi câu = 1 phần tử của
`phrases`; `cards` là các thẻ trên màn trong câu đó, **từ trên xuống**. Viết `{"key": "<key cũ>"}` để GIỮ thẻ của câu trước
(không vào lại). Thẻ đầu của một phần mới luôn là `header`. Một câu thường có: header (giữ) + 1 thẻ chính + tuỳ chọn pills.

**Luật chung (lỗi hay gặp — mỗi lỗi tốn 1 vòng sửa):**
1. **Neo chữ** (`at`, `newAt`, `totalAt`, `afterAt`, `amountAt`, `typeAt`…): chữ NGUYÊN VĂN có trong lời CÂU ĐÓ, số viết bằng chữ như lời đọc
   ("năm mươi triệu", không "50 triệu"). Mục không có `at` hiện ngay đầu câu.
2. **Không khung chỉ có chữ > 0,5 s (G17):** mỗi câu phải có ít nhất 1 thẻ hình (image, logos, icons, flow, invoice, calc, bars,
   bar_threshold, bigstat, stat, steps, strike, boxes, beforeafter, split có icon/ảnh, cta) hiện NGAY đầu câu. Header + pills
   không tính là hình. Thẻ logos/icons mà mục đầu có `at` muộn → khung trống chờ: cho mục đầu tiên hiện ngay (bỏ `at`).
3. **Không lệch tâm khi dựng dần (G18):** steps/boxes/icons/logos hiện từng mục → mục đầu nên hiện ngay đầu câu, các mục sau
   cách nhau ≤ 1,5 s; không để thẻ 1 mục đứng một mình cả câu. bigstat/strike có pill phụ thì pill hiện ngay đầu câu.
4. **Chữ trong thẻ ngắn:** `value`/`old`/`new` của bigstat/strike ≤ 10 ký tự ("50 triệu", không "50.000.000đ");
   tiêu đề/nhãn ≤ 28 ký tự; giá trị trong split ≤ 12 ký tự mỗi bên. Dài hơn → tràn, bị cắt mép (Neon X5).
5. **Không ô chờ trống (G19):** calc có `resultValue` mà kết quả đọc muộn → ô "? ? ?" chờ: dùng `morphFrom` hoặc đổi sang invoice/bars;
   flow: `to` hiện cùng `from`; split `compare: true` hai vế hiện trong cùng câu, cách nhau < 1 s.
6. **Hiệu ứng theo nghĩa** (`docs/QUY_TAC_HIEU_UNG.md`): VS chỉ khi `split.compare: true`; gạch/X đỏ chỉ khi câu phủ định ("không phải",
   "sai", "bỏ") — `strike` cần `reason`, `cross.at` = chữ phủ định; khoanh (`circle`) đúng chi tiết đang nói; `stamp` + rung tối đa 2 lần/video;
   nhãn/tiêu đề không lộ đáp án trước lời đọc.
7. **Số trên màn:** mọi chuỗi số hiện ra phải có trong `validNumbers` và có nguồn trong `research.json`; số minh hoạ ghi "VÍ DỤ" trên thẻ.
8. **Ảnh:** chỉ cho đồ vật cụ thể; khái niệm trừu tượng dùng thẻ dữ liệu. Mỗi ảnh 1 lần/tập (và không trùng 10 tập gần — anti_repeat R4).
9. **Không dùng** (Worker B, 19/12/2026 — chữ to trên nền trơn, không hình; dry_check D8 cảnh báo): `kinetic`, `question`.
   Cũng không dùng `progress`; `emphasis` tối đa 2 lần/video. `tone: "dark"` cho pill được, KHÔNG cho cả thẻ lớn (nền tối phủ rộng — G16).

## Thẻ (trường bắt buộc **đậm**)

| Loại | Dùng khi | Trường | Ví dụ ngắn |
|---|---|---|---|
| `header` | mở mỗi phần (01–04), tập mở đầu `num: ""` | **key, num, title**, icon (emoji), pill, pillTone (accent/blue/green/dark), subtitle | `{"key":"h1","type":"header","num":"01","icon":"📱","title":"Diện thứ nhất","pill":"NỀN TẢNG SỐ","pillTone":"accent","subtitle":"Ai rơi vào diện này?"}` |
| `pills` | nhãn phụ bật theo chữ (không phải thẻ chính) | **key, items[{text, tone, at}]**; `negate: true` cho nhãn phủ định | `{"key":"pl7","type":"pills","items":[{"text":"ĐỦ 2 ĐIỀU KIỆN","tone":"dark","at":"hai điều kiện"}]}` |
| `bigstat` | 1 con số/1 chữ lớn là ý chính câu | **key, value** (≤ 10 ký tự), label, sub, tone, circle{at}, stamp{text,at,tone}, emphasis | `{"key":"bs4","type":"bigstat","label":"VÍ DỤ: QUẢNG CÁO META MỖI THÁNG","value":"50 triệu","sub":"công ty đã xác thực"}` |
| `stat` | số + ảnh minh hoạ nhỏ + pills | **value, title**, label, pills[], image{…}, badge | `{"type":"stat","value":"20%","title":"PHÍ SÀN"}` |
| `strike` | số cũ → số mới, hoặc phủ định 1 ý | **key, old, new, reason, newAt**, label, sub, `morph: true` (số cũ biến thành số mới, không gạch) | `{"key":"sk0","type":"strike","label":"VÍ DỤ: THUẾ TRÊN HÓA ĐƠN","old":"+1 triệu","new":"0đ","morph":true,"reason":"số cũ -> số mới (R5)","newAt":"mất dòng thuế"}` |
| `steps` | quy trình / điều kiện theo thứ tự (2–4 bước) | **key, items[{label, tone, at, op?, value?}]**, title; `op` "→" giữa các bước; phép tính: mọi mục có `value` + `op` | `{"key":"stp4","type":"steps","title":"TRÌNH TỰ NỘP THAY","items":[{"label":"TÍNH THUẾ","tone":"blue"},{"op":"→","label":"KHAI THUẾ","tone":"accent","at":"khai"}]}` |
| `boxes` | 2–3 ô thông tin song song (ai / cái gì / kết quả) | **items[{label, title, tone, at}]**, key | `{"key":"bx","type":"boxes","items":[{"label":"AI?","title":"Doanh nghiệp","tone":"blue"},{"label":"NỘP THAY","title":"Không","tone":"green","at":"không phải"}]}` |
| `icons` | 2–4 đối tượng có biểu tượng | **key, items[{icon, label, tone, at}]**, title | `{"key":"ic2","type":"icons","title":"CÁC TRƯỜNG HỢP KHÁC","items":[{"icon":"🏪","label":"Hộ kinh doanh","tone":"blue"}]}` |
| `logos` | tên hãng thật (logo có sẵn `remotion-app/public/logos/*.svg`) | **key, items[{logo, name, at?}]**, title | `{"key":"lg","type":"logos","title":"NHÀ THẦU NƯỚC NGOÀI","items":[{"logo":"logos/facebook.svg","name":"Facebook"}]}` |
| `flow` | dòng tiền / dòng nghĩa vụ A → B | **key, from{icon,label}, to{icon,label}**, title, amount, amountAt, coinSymbol, tone ("light"), note/noteAt, tax | `{"key":"fl","type":"flow","tone":"light","title":"CÔNG TY NỘP THAY","from":{"icon":"🏢","label":"Công ty"},"to":{"icon":"🏛️","label":"Cơ quan thuế"},"amount":"10%","amountAt":"nộp thuế thay","coinSymbol":"đ"}` |
| `invoice` | hoá đơn minh hoạ (luôn "VÍ DỤ") | **key, title, items[{label, value, at?, highlightAt?, mark?}]**, seller, total{label,value}, totalAt, circleRow, circleAt | `{"key":"inv","type":"invoice","title":"VÍ DỤ: HÓA ĐƠN","seller":"Meta","items":[{"label":"Tiền quảng cáo","value":"10.000.000đ"},{"label":"Thuế","value":"+1.000.000đ","at":"mười một triệu"}],"total":{"label":"Bạn trả","value":"11.000.000đ"},"totalAt":"mười một triệu"}` |
| `calc` | bảng tính có kết quả | **key, items[{label, value, highlight?, at?}], resultLabel, resultValue**, title, morphFrom (key flow có amount = resultValue), circle, stamp | `{"type":"calc","key":"t","items":[{"label":"Giá bán","value":"100 USD"},{"label":"Phí","value":"−20 USD","at":"phí"}],"resultLabel":"CÒN LẠI","resultValue":"80 USD"}` |
| `bars` | so 2–3 độ lớn (thanh ngang) | **key, items[{label, value (số), display?, tone, at?}]**, title | `{"key":"b","type":"bars","title":"VÍ DỤ: BỎ SÓT","items":[{"label":"1 tháng","value":"5.000.000đ"},{"label":"Cả năm","value":"60.000.000đ","tone":"accent","at":"sáu mươi triệu"}]}` |
| `bar_threshold` | cột so với 1 ngưỡng (vạch đỏ) | **items[{label, value, display?}], threshold, thresholdLabel**, title | ngưỡng doanh thu, ngưỡng phí |
| `split` | 2 vế (compare: true → có VS) hoặc 3 ảnh liệt kê (left/mid/right, KHÔNG compare) | **key, left{title, tone, image\|icon+iconLabel}, right{…}**, mid, label, compare, cross{at} (X đỏ phủ cả nhóm khi phủ định) | `{"key":"sp5","type":"split","compare":true,"label":"THUẾ 10%","left":{"title":"Chưa xác thực","tone":"light","icon":"🌐","iconLabel":"Meta nộp"},"right":{"title":"Đã xác thực","tone":"light","icon":"🏢","iconLabel":"Công ty nộp"}}` |
| `beforeafter` | trước → sau một hành động | **before{tag,label,value}, after{…}, afterAt**, title | `{"type":"beforeafter","before":{"tag":"TRƯỚC","label":"Chụp tối","value":"mờ"},"after":{"tag":"SAU","label":"Cạnh cửa sổ","value":"rõ"},"afterAt":"cửa sổ"}` |
| `image` | đồ vật cụ thể | **key, image{src\|pixabay, aspect, meaning, forbid[]}**, badge (≤ 26 ký tự), parallax, stamp | ảnh AI: `"src":"episodes/<id>/ai_<ten>_16x9.jpg"` + `"draw"`; Pixabay: `"pixabay":"laptop desk"` |
| `cta` | câu cuối, mời vào nhóm ở bình luận (không bắt gõ số hay từ khoá) | **key, question, commentSample, promptPill, typeAt, heartAt, followAt**, heartTarget (CHỈ khi có số thật, có trong validNumbers + nguồn; không khai → chỉ tim đập, không số) | `{"key":"cta","type":"cta","commentSample":"<1 câu hỏi mẫu về trường hợp riêng>","promptPill":"vào nhóm ở bình luận","question":"<lời mời>","typeAt":"<chữ trong câu>","heartAt":"<chữ trong câu>","followAt":"<chữ cuối câu>"}` |

**Trường của câu (phrase):** **text**, hl[] (cụm tô cam, nguyên văn), **pose**, cards[], cues[{sfx, at}] (sfx: question, check, coin,
money, stamp, mark, strike…), pauseAfter (0,22; sang mục 0,52, máy tự đặt), enter (chỉ khi cần: pop_up/slide_left/slide_right/drop_in),
`ttsText` (CHỈ khi cần viết khác cho giọng, theo `config/tts_lexicon.json`; phụ đề vẫn là `text`).
Không đặt `extraTakes` (luồng mới đọc 1 bản/câu).
