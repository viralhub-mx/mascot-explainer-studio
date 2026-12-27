# Giọng đọc: Quoc Thinh là chính, Hải Đăng là dự phòng

> Sếp chốt 26/12/2026: "Chốt phương án giọng Quoc Thinh với thông số như vừa test là ưu tiên số 1 về voice, Hải Đăng Vieneu dùng khi ko tạo đc voice Quoc Thịnh".
> Áp cho mọi khuôn. Thứ tự giọng: `config/model_buoc.json` bước `giong`. Số liệu từng giọng: `config/voice_profile.json` mục `giong_doc`. Code: `scripts/giong_eleven.py`, `scripts/build_audio.py`.

## 1. Hai giọng

| | Quoc Thinh (chính) | Hải Đăng (dự phòng) |
|---|---|---|
| Công cụ | ElevenLabs, `eleven_v4`, voice_id `BGS4eoyHvZl8Q64iv09T`, cài đặt mặc định của giọng | VieNeu chạy trên máy |
| Cách đọc | cả bài **một lượt**, rồi tăng tốc đúng 10 % (`atempo=1.1`), câu nào cũng vậy, lượt nào cũng vậy | từng câu, 1 phiên, mỗi câu 1–3 bản |
| Nhịp | giữ nhịp tự nhiên, không chỉnh từng câu | từng câu chỉnh về 4,46 tiếng/giây |
| Nghỉ | thiếu so với khuôn thì chèn thêm lặng; dài hơn thì để nguyên | theo `config/bang_so.json` |
| Trần một câu (cổng S3) | 5,2 tiếng/giây (Sếp chốt 26/12/2026) | 4,5 tiếng/giây |
| Ước độ dài | 4,4 tiếng/giây, **số tạm**, mới đo một bản mẫu | 4,46 tiếng/giây, đo thật |
| Tốn tiền | có, tính theo ký tự mỗi lượt đọc cả bài | không |

Thông số của Quoc Thinh là số Sếp đã nghe và duyệt, không tự đổi.

## 2. Khi nào chuyển sang Hải Đăng

Chỉ khi **không tạo được** giọng Quoc Thinh. Đã chuyển thì đọc lại **cả bài** bằng Hải Đăng, một video không bao giờ lẫn hai giọng.

| Chuyện xảy ra | Máy làm gì |
|---|---|
| Thiếu khoá `ELEVENLABS_API_KEY`, khoá sai | chuyển |
| Hết credit | chuyển, kể cả khi đang đọc lại giữa chừng |
| Mất kết nối, máy chủ đông hoặc lỗi | thử lại đúng 1 lần, vẫn lỗi thì chuyển |
| Sai voice_id, sai model, không có quyền (HTTP 400, 403, 404, 422) | **dừng**: đây là lỗi cấu hình, đổi giọng chỉ che lỗi |
| Máy nghe lại thấy sai chữ | **không chuyển**, đọc lại cả bài (mục 3) |
| Hải Đăng cũng lỗi | chạy lại 1 lần, vẫn lỗi thì dừng |

Tập đã chuyển thì các lần dựng sau vẫn dùng Hải Đăng, tới khi chạy `--fresh-tts`. `BAO_CAO.md` ghi giọng đã dùng, lý do chuyển và số credit của tập.

**Cả máy mỗi lúc chỉ một tiến trình nạp Hải Đăng** (VieNeu), tập khác thì xếp hàng. Khoá lấy trước khi nạp mô hình, nhả khi mô hình đã ra khỏi RAM; tiến
trình chết thì khoá tự nhả. Quoc Thinh gọi qua mạng nên không cần khoá, vẫn đọc được khi tập khác đang giữ khoá. Chi tiết: `docs/QUY_TRINH_CHUAN.md` mục 8.

### Máy mới: đủ đồ chưa

`python scripts/kiem_tieng.py` in từng món còn thiếu kèm lệnh phải chạy; `VH_MODE=run python scripts/kiem_tieng.py --tai` tải nhạc và mô hình (khoảng 4 GB).
Luồng tự kiểm bảng này trước bước asset và trước khi đọc, nên thiếu đồ thì dừng khi chưa tốn tiền ảnh hay credit giọng.

| Thiếu | Máy làm gì |
|---|---|
| `ffmpeg`, gói Python, gói của một trong hai mô hình nghe lại | dừng, in lệnh cài |
| Mô hình nghe lại | tự tải trước khi đọc; tải không được thì dừng, chưa gọi giọng |
| Khoá ElevenLabs | nhắc chỗ điền khoá, đọc cả bài bằng Hải Đăng |
| Cả khoá ElevenLabs lẫn gói `vieneu` | dừng: không còn giọng nào |
| Bài nhạc của tập, hoặc tập chưa chọn bài mà kho thiếu file | dừng, in lệnh tải |

## 3. Đọc lại và bộ đệm

- Có câu nghe sai, hoặc câu đọc quá trần 5,2 tiếng/giây, thì đọc lại cả bài. Tối đa **3 lượt cho một lời** (`tran_luot_doc`), tính cả bản chỉ thêm dấu phẩy, hết thì dừng và báo câu nào sai chữ gì, câu nào nhanh quá. Cùng một câu nhanh quá hai lượt liền thì thôi đọc lại (do câu chữ): khi lỗi còn lại toàn là đọc nhanh và chưa hết lượt, luồng tự thêm dấu phẩy ở bản gửi cho giọng (`ttsEleven`), máy kiểm không khác lời một chữ, rồi đọc lại; tối đa 2 lần (`gioi_han.sua_doc_nhanh`). Vẫn nhanh thì dừng: nối câu ngắn vào câu kế rồi duyệt lại lời.
- Đọc và nghe lại **ngay sau khi khoá lời**, trước khi viết cảnh và tìm ảnh; cùng trần 3 lượt. Chữ nào sai ở mọi lượt thì lượt sau máy đổi cách viết của riêng câu đó ở bản gửi giọng (chữ cuối câu thêm `...`, sai từ hai lượt thì viết hoa chữ đó); chữ thì vẫn nguyên, lời khoá và phụ đề không đổi. Các cách này tăng cơ hội chứ không chắc chữa được: chữ «sàn» đứng cuối câu ghi ba chấm mới đạt 1 trên 4 lượt. Cách viết đỡ sai nhất ghi ở `config/tts_lexicon.json`, mục `"when": "eleven"`.
- Máy nghe ra chữ khác thì coi là giọng đọc sai, không thêm `asr_alias` cho qua khi chưa có người nghe.
- So chữ khi nghe lại: hai kiểu đặt dấu thanh (`hoá`, `hóa`) là một; địa chỉ web đọc `a chấm b` và máy chép `a.b` là một. Khác thanh, thiếu chữ `chấm`, sai tên vẫn là đọc sai.
- Mỗi bản đọc lưu ở `outputs/_cache/eleven/` theo lời, giọng và model. Dựng lại, sửa hình, đổi nhạc không tốn credit. Đổi một chữ trong lời là một bản đọc mới.
- `--fresh-tts` và `--no-cache` đọc mới từ giọng chính, **tốn credit**; bản cũ vẫn giữ.
- Mỗi lượt gọi ghi một dòng credit trong sổ `model_dung.jsonl` của tập, lấy từ số máy chủ báo. Máy chủ không báo thì ghi là không biết.
- Mốc từng chữ lấy từ ElevenLabs, đối chiếu với mốc Whisper; thiếu hoặc lệch quá 0,4 giây thì dùng mốc Whisper.

## 4. Chữ «AI» đọc là «ây-ai»

Sếp chốt 26/12/2026, cho mọi giọng. Người viết cứ ghi `AI`; phụ đề và lời khoá giữ nguyên `AI`, máy tự đổi khi gửi cho giọng.

- Chỉ áp cho chữ `AI` viết hoa đứng riêng. Chữ "ai" tiếng Việt không đổi. Tên như OpenAI không đổi; cần thì viết cách đọc ở `ttsEleven` hoặc `ttsText`.
- Câu viết hoa toàn bộ thì máy không đoán được: dừng và yêu cầu khai `"docAI": "ây-ai"` hoặc `"docAI": "ai"` cho câu đó.
- `AI` tính là hai tiếng khi ước độ dài và khi đo tốc độ.
- **Cổng nghe lại không xác nhận được chỗ này.** Whisper viết "AI" cả khi giọng có thể đọc hụt thành "ai". Báo cáo tập liệt kê câu có `AI` để người nghe.

## 5. Khai trong `episode.json`

| Chỗ | Trường | Việc |
|---|---|---|
| tập | `asr_alias` | tên riêng giọng đọc đúng mà máy nghe chép sai, vd `{"máy chép ra": "chữ trong lời"}`. Chỉ khai sau khi có người nghe và xác nhận giọng đọc đúng. Chỉ có hiệu lực ở đúng vị trí lời có chữ đó, trong đúng tập này, mọi khuôn. Khai xong chạy lại, không tốn credit. Tên nhiều tập dùng thì đưa vào `config/pronunciation_vi.json`, mục `asr_alias_theo_loi` |
| tập | `voice` | bỏ trống hoặc `"Quoc Thinh"`: theo bảng thứ tự. Ghi tên một giọng VieNeu (vd `"Hải Đăng"`): dùng thẳng giọng đó, `--validate` cảnh báo |
| câu | `ttsEleven` | cách viết chỉ gửi cho Quoc Thinh, vd tên nước ngoài đọc sai |
| câu | `ttsText` | cách viết chỉ gửi cho VieNeu |
| câu | `docAI` | xem mục 4 |

`voiceSession`, `voiceTakes`, `voiceTempo`, từ điển `config/pronunciation_vi.json` (phần `tts_rewrite`) và danh sách từ khó ở mục 7 là của VieNeu.

## 6. Biến môi trường

| Biến | Việc |
|---|---|
| `ELEVENLABS_API_KEY` | khoá API. Không có biến này thì máy tự đọc dòng cùng tên trong `$VH_HOME/config/secrets.env`. Không in ra log, không ghi vào repo |
| `VH_ELEVEN_URL` | chỉ để chạy thử với máy chủ giả trên chính máy này (`http://127.0.0.1:<cổng>`); địa chỉ khác bị từ chối |

Test `tests/test_giong_eleven.py` dùng máy chủ giả, không tốn credit.

## 7. Từ giọng Hải Đăng hay đọc sai

Vẫn áp khi viết lời, để tập nào phải chuyển giọng cũng đọc được. Máy đọc danh sách từ `config/vieneu_hard_words.json`: `script_lint.py` nhắc người viết kèm từ thay, người soát lời cũng nhận danh sách này.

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

Giữ một từ trong bảng thì phải thử trước: `scripts/pron_test.py "câu" --takes 3`, cả 3 bản máy nghe đúng. Thêm từ mới: sửa cả file cấu hình và bảng này, không ghi tên tập.
