# Model dự phòng cho từng bước

> Sếp chốt 24/12/2026. Bảng thật nằm ở [`config/model_buoc.json`](../config/model_buoc.json), mọi script đọc từ đó. Tài liệu này giải thích cách chạy.
> Sếp chốt tối 27/12/2026: ba bước QC (soát lời, kiểm ảnh, chấm video cuối) khi Gemini không dùng được thì **Opus 5.6 Medium** làm: phiên mới, chấm mù, không phải phiên đã viết hay sửa bài. Fable 5.2 ngừng dùng ở mọi bước tới khi Sếp yêu cầu lại; bảng còn giữ tên để đọc báo cáo của các tập đã chấm.
> Đổi bảng thì sửa file cấu hình qua PR, không ghi tên model vào script. In bảng đang dùng: `python scripts/doi_model.py bang`.

## 1. Bảng model

Mức **medium** ở mọi bước, kể cả chất lượng ảnh vẽ. Không dùng Sonnet.

| Bước | Model chính | Dự phòng 1 | Dự phòng 2 trở đi | Hết cả |
|---|---|---|---|---|
| 1. Điều phối, sửa code | Opus 5.6 | Opus 5.5 (Antigravity) | GPT-6.3 Astra | đổi **bằng tay**, máy không tự chuyển |
| 2. Gom chủ đề | Gemini Neon | Opus 5.6 | *Grok* | dừng |
| 3. Chọn chủ đề | Opus 5.6 | Opus 5.5 | *Grok* | dừng |
| 4. Nghiên cứu số liệu | Gemini Neon | Opus 5.6 | *Grok* | dừng |
| 5. Viết lời | Opus 5.6 | Opus 5.5 | không | dừng |
| 6. Soát lời | Gemini Neon | Opus 5.6 | GPT-6.2 Sol, rồi *Grok* | dừng |
| 6b. Đối chiếu nguồn | Opus 5.6 | không | không | dừng, báo Sếp |
| 7. Viết kịch bản | Opus 5.6 | Opus 5.5 | *Grok* | dừng |
| 8. Kiểm ảnh | Gemini Neon | Opus 5.6 | không | dừng, báo Sếp |
| 9. Vẽ ảnh | GPT Image 2.6 Sunburst | công cụ vẽ của Antigravity | tìm ảnh thật khác | người viết đổi sang ảnh thật |
| 10. Vẽ dáng cú | GPT Image 2.6 Sunburst | công cụ vẽ của Antigravity | *Grok* | dùng dáng có sẵn |
| 11. Giọng ([`GIONG_DOC.md`](GIONG_DOC.md)) | Quoc Thinh (ElevenLabs) | Hải Đăng (VieNeu), đọc lại cả bài | không | dừng |
| 12. Nghe lại giọng (Quoc Thinh: chỉ lấy mốc thời gian, không chấm chữ) | Whisper | chạy lại 1 lần | không | dừng |
| 13. Sửa lỗi dựng | Opus 5.6 | Opus 5.5 | *Grok* | dừng |
| 14. Chấm video cuối | Gemini Neon | Opus 5.6 | *Grok* | dừng |
| 14b. Đối chiếu nhận xét về hình | Gemini Neon | Opus 5.6 | không | giữ nguyên nhận xét, báo cáo ghi "chưa đối chiếu đủ" |
| 15. Caption | Opus 5.6 | Opus 5.5 | Gemini Neon | dừng |

*Grok* là phần thêm (`tuy_chon` trong cấu hình): lúc có lúc không, luôn đứng cuối. Không có lệnh, chưa đăng nhập hay hết hạn mức thì máy bỏ qua và ghi một dòng.

**Bước 10** đã bật dự phòng: Sếp xem ảnh thử và duyệt 24/12/2026. Dáng của máy nào cũng qua cùng các bước kiểm (`kiem_dang` trong `scripts/ve_dang.py`):
1. nền trắng sạch tới mép, cú là một khối, không mảnh rời;
2. bản mỏ mở chỉ khác bản mỏ đóng ở mỏ, cú không bị cắt mép;
3. máy nhìn (bước 8) so với cú gốc: đúng nhân vật, nền sạch, nguyên con.

Trượt thì chỉ dáng đó sang máy vẽ kế; dáng sau vẫn bắt đầu từ máy đang dùng. Không máy nào vẽ đạt thì người viết đổi sang dáng có sẵn. Không có ai nhìn ảnh thì dừng, giữ hình đã vẽ,
`--resume` kiểm tiếp chứ không vẽ lại. Hình trượt nằm trong `asset/dang_tho/<máy>_…/` kèm `truot.txt`. Muốn tắt: đổi `du_phong_tu_dong` của `ve_dang` thành `false`.

## 2. Luật chuyển

| Chuyện xảy ra | Máy làm gì |
|---|---|
| Hết hạn mức | Chuyển ngay sang model kế |
| Lỗi mạng, máy chủ đông | Thử lại đúng 1 lần, vẫn lỗi mới chuyển |
| Chưa đăng nhập | Dừng, báo Sếp. Không tự đăng nhập, không lách. Riêng bước giọng: thiếu khoá thì chuyển sang Hải Đăng (`thieu_khoa_thi_chuyen`) |
| Tài khoản bị khoá (agy báo `disabled in this account…`, `violation of Terms of Service`) | Công cụ hỏng hẳn: chuyển ngay, không thử lại, các bước sau của tập không gọi lại |
| Tài khoản không gọi được đúng model đó (`issue with the selected model`) | Chuyển ngay sang model kế; model khác của cùng công cụ vẫn dùng được |
| Quá giờ, lỗi lạ | Dừng, báo. Không đoán là hết hạn mức. Riêng **chấm video**: chờ tối đa 15 phút (`gioi_han.cho_cham_giay`), quá thì chuyển sang model kế (27/12/2026) |
| Dáng cú vẽ ra trượt kiểm (bước 10) | Đổi máy **vẽ** cho dáng đó, không đổi người kiểm |
| Điểm trượt, soát không qua | Đó là kết quả. **Không đổi người chấm** |
| Máy chép lệch lời của Quoc Thinh | Không làm gì, ghi một dòng trong báo cáo (Sếp chốt 28/12/2026). Hải Đăng: đọc lại câu sai như cũ |
| Bản đọc của Quoc Thinh hỏng (không có tiếng, thiếu cả câu, không căn được thời gian) | Dừng, báo. **Không đổi giọng** |
| Hết mọi model của bước | Dừng, nói rõ bước nào và từng model hỏng vì sao |

- Đã sang dự phòng thì bước đó dùng luôn model ấy tới hết tập. **Tập sau tự quay về model chính.** Riêng bước vẽ: đã hết máy vẽ thì lần chạy sau thử lại từ đầu.
- **Người viết không tự soát bài mình.** Ngoại lệ phải khai ở `cho_tu_soat`, kèm lý do. Hiện chỉ có Opus ở bước 6, 6b, 8, 14, 14b: phiên mới, không thấy kết luận của
  bên khác, báo cáo ghi rõ. Bước không khai mà model đó đã viết bài thì máy bỏ qua, sang model kế.
- **Đối chiếu nhận xét của người chấm (14b):** Gemini chấm thì Opus đối chiếu, Opus chấm thì Gemini đối chiếu. Gemini tắt thì Opus 5.6 Medium làm cả hai bước, nhưng 14b là một phiên mới, khác phiên chấm và phiên viết, không biết điểm (Sếp giao 27/12/2026).
- **Để dành Gemini:** nhóm Gemini của Antigravity dùng quá 85 % (cửa sổ 5 giờ hoặc tuần) thì bước 8 sang Opus 5.6. Các bước khác vẫn dùng Gemini.
- **Không tự tốn thêm tiền:** tài khoản Grok có thể bật trả thêm theo lượng dùng, nên máy đọc mức trước mỗi lượt. Đã 100 % hoặc không đọc được thì không gọi Grok.

## 3. Máy nhận ra lỗi bằng gì

Chỉ xét khi công cụ báo **lỗi**. Câu trả lời thành công có chữ "limit" không bị coi là lỗi. Mẫu nằm ở `phan_loai` trong `scripts/doi_model.py`.

| Công cụ | Dấu hiệu | Đã thấy thật? |
|---|---|---|
| 9router | HTTP 503, trong thân có `The usage limit has been reached (reset after …m)` → hết hạn mức | Có, trong log của 9router |
| 9router | `Rate limit exceeded (reset after …s)`, 502/503 không có thân → lỗi mạng | Có |
| agy | `DEADLINE_EXCEEDED … print_timeout` → quá giờ; `No capacity available` → máy chủ đông | Có |
| agy | `Individual quota reached`, `exhausted your quota` → hết hạn mức | **Chưa.** Chuỗi lấy từ bản cài |
| claude | `You've hit your … limit` → hết hạn mức; `Not logged in` → chưa đăng nhập | **Chưa.** Chuỗi lấy từ bản cài |
| claude | `There's an issue with the selected model` → tài khoản không gọi được model đó | Có, gọi thử 27/12/2026 |
| grok | `hit your … limit` → hết hạn mức | **Chưa.** Chuỗi lấy từ bản cài |

9router trả mã 503 cho cả hai loại, nên phải đọc thân trả lời, không chỉ nhìn mã.

## 4. Đọc mức đã dùng

`python scripts/doi_model.py muc-dung` in mức của Antigravity và Grok, không tốn lượt gọi model (`agy usage --json`, `grok usage --json`; máy nhớ kết quả một lúc).

- Antigravity có **hai nhóm hạn mức riêng**: "Gemini Models" và "Claude and GPT models". Opus 5.5 nằm ở nhóm sau, nên hết Gemini thì Opus 5.5 vẫn còn.
- Không đọc được thì máy in "không đọc được mức dùng Antigravity", luật 85 % không áp ở lượt đó và bước 8 vẫn dùng Gemini. Máy không đoán số.

## 5. Chấm video khi hết Gemini (bước 14)

Opus và Grok không nhận file video. Máy đưa cho họ:
- khung hình có ghi giây (3 giây đầu dày hơn),
- bản chép lời từng từ (Whisper nghe từ chính video) và độ to từng giây,
- đúng rubric, `BRIEF.md` và các tờ kiểm mà Gemini vẫn nhận.

Đây là chấm mù: không có điểm và lỗi lần trước, không có bảng ý đồ hiệu ứng, `episode.json` chỉ còn lời đọc và số hợp lệ. Người chấm phải ghi phần không tự nghe,
không tự xem được vào `khong_xem_duoc`. Báo cáo tập ghi rõ ai chấm.

## 6. Khi model dự phòng viết file cảnh (bước 7, 13)

Opus 5.5 và Grok không được cầm công cụ sửa file. Chúng trả JSON, máy ghi hộ vào `episodes/<id>/` rồi chạy `--validate`, còn lỗi thì gửi lại, tối đa 3 vòng.
Chỉ ghi được `episode.json`, `canh.json`, `CAN_DOI_LOI.md`, `LOI_KY_THUAT.md`. Bản cũ được giữ trong `_make/`. Lời đã khoá vẫn khoá như thường.

## 7. Xem lại đã dùng model nào

- `outputs/<id>/_make/model_dung.jsonl`: mỗi lượt gọi một dòng (bước, model thật, kết quả, số giây, vì sao chuyển). `--resume` ghi nối tiếp.
- `make_log.json` khoá `model_dung`, và mục **"Model đã dùng"** trong `BAO_CAO.md`: bước nào dùng dự phòng, model nào, vì sao.
- `python scripts/doi_model.py tap outputs/<id>/_make` in lại bảng đó.

## 8. Mã thoát liên quan

| Lệnh | Mã | Nghĩa |
|---|---:|---|
| `make_episode.py` | 2 | hết model viết, hoặc lọc văn chưa chạy được |
| | 6 | hết model nghiên cứu, người soát, người chấm, hoặc hết Opus đối chiếu |
| | 7 | bước dựng dừng: hết máy nhìn ảnh, không giọng nào tạo được, bản đọc hỏng, hoặc Whisper lỗi cả 2 lần |
| `build_episode.py` | 4 | hết máy nhìn ảnh |
| | 9 | không giọng nào tạo được, bản đọc hỏng, hoặc Whisper lỗi cả 2 lần |

Sau khi hạn mức mở lại, chạy tiếp bằng `--resume`.

## 9. Bước 1: đổi bằng tay

Máy không tự đổi người điều phối. Khi Opus 5.6 hết hạn mức, người dùng mở phiên mới bằng Opus 5.5 trong Antigravity, rồi tới GPT-6.3 Astra. Phiên mới đọc `AGENTS.md`
và `docs/QUY_TRINH_CHUAN.md`, sau đó `--resume` tập đang dở.

## 10. Biến môi trường

| Biến | Việc |
|---|---|
| `VH_NEON_MODEL_TOPICS`, `_RESEARCH`, `_C0`, `_QC` | đổi bản Gemini cho một lần chạy thử; mặc định lấy trong bảng |
| `VH_TAT_CONG_CU=agy` | tắt hẳn Antigravity: mọi bước Gemini, Opus 5.5 và máy vẽ của nó đi thẳng sang dự phòng, máy không chạy lệnh `agy` nào, kể cả `agy usage`. Nhiều công cụ thì cách nhau dấu phẩy. Mặc định không tắt gì |
| `VH_CAM_GOI_MODEL=1` | chặn các lượt gọi model đi qua `doi_model.py` và `neon.py`, dùng khi chạy test |
| `ELEVENLABS_API_KEY`, `VH_ELEVEN_URL` | khoá giọng chính; máy chủ giả để thử (`GIONG_DOC.md` mục 6) |
| `VH_THU_LAI_CHO` | số giây chờ trước khi thử lại lỗi mạng (mặc định 8) |
