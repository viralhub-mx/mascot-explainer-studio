# NHẬT KÝ VÒNG SỬA — 1 video (ep02) sửa dần, mỗi vòng tối ưu quy trình

Sếp chốt 17/12/2026: dựng **1 video (ep02)** theo `docs/QUY_TRINH_CHUAN.md`, sửa qua nhiều vòng tới khi tốt nhất;
mỗi vòng đồng thời sửa quy trình để tập sau không lặp lỗi.

Mỗi vòng ghi: (1) lỗi phát hiện + ai phát hiện (cổng tự động · chấm độc lập · Sếp), (2) gốc lỗi,
(3) đã chặn ở đâu (mẫu dựng · cổng kiểm · luật viết kịch bản · tài liệu), (4) thời gian từng khâu.
Lỗi chỉ riêng tập ghi **[riêng tập]**; còn lại là lỗi quy trình/mẫu, phải có chỗ chặn.

---

## Vòng 1 — ep02 bản đầu (mẫu ep01 cũ)
| # | Lỗi | Ai phát hiện | Gốc lỗi | Đã chặn ở |
|---|---|---|---|---|
| 1 | Ô đen trống ~3 s, "VS" đứng một mình, câu không có hình, nửa trên trống | Sếp xem video | Khuôn đóng cứng theo ep01, thẻ bật theo khung cố định, hình theo đoạn không theo câu | Mẫu: schema 2 (hình theo từng câu, neo chữ trong giọng), vùng thẻ tự giãn; cổng G1 (cảnh báo) |
| 2 | Ảnh trái nghĩa (dashboard tăng trưởng khi nói bị trừ phí), ảnh bị cắt mất vật chính | Sếp | Prompt ảnh không có ý câu/điều cấm/tỷ lệ ô | Mẫu: ô ảnh khai `aspect/meaning/forbid`; cổng C3 + G8 (AI thị giác kiểm ảnh trong ô) |
| 3 | "21" không có "%" | Sếp | Bộ đếm chỉ nhận số | Mẫu: `value` một khối tiền tố/hậu tố |
| 4 | Video 44,7 s; giọng đọc sai "ngành/gộp/thủ phạm" | Sếp | Lint đoán sai tốc độ đọc; VieNeu ngẫu nhiên | Cổng C2/G3 độ dài thật; 3 bản/câu + Whisper chọn; G4 WER |
| 5 | Lỗi lọt qua QA | Sếp | QA đo pixel bất kỳ, maker tự chấm | Checker độc lập + `RUBRIC_CHECKER.md` |

Thời gian từng khâu: không ghi lại.

## Vòng 2 — mẫu v2 + chấm độc lập (ep02 83/100, ep01 70/100)
Nguồn: `/Users/ViralHub-Universe/tmp/checker-kte/BAO_CAO_CHAM.md`.
| # | Lỗi | Ai phát hiện | Gốc lỗi | Đã chặn ở (vòng 3) |
|---|---|---|---|---|
| 1 | "khách mua ba món lẻ là ba đơn" sai đời thật | Chấm độc lập | Kịch bản không có bước soát logic trước khi dựng | Quy trình: **cổng soát kịch bản C0** (`script_review.py`, người khác người viết; thiếu QUA → không dựng) |
| 2 | "Gộp"→"Gục", "sao"→"sau", "sàn"→"sản", "mổ xẻ"→"màu xe", "đều"→"điệu", "chôn"→"trôn" | Chấm độc lập | Không có danh sách từ VieNeu đọc sai | Luật viết: `docs/VIENEU_TU_KHO.md` + `config/vieneu_hard_words.json`; `script_lint` cảnh báo kèm từ thay; người soát C0 kiểm |
| 3 | Thẻ bước ký hiệu − + = sai logic (20.000 − 1.200 + 3.000) | Chấm độc lập | Ký hiệu viết tay trong dữ liệu, không ai tính lại | Mẫu: bước khai `op` + `value`, compose **tính lại chuỗi và chặn** khi `=` sai (C1b) |
| 4 | Ô số đếm từ 0 hiện giá trị sai ("x2", "20%", "thiếu đúng 3") | Chấm độc lập | `countUpSec` 0,7 s đếm từ 0 cho mọi số | Mẫu: số nhỏ ≤ 20, %, x3, #4 hiện ngay giá trị cuối; chỉ tiền lớn đếm ≤ 0,3 s từ ≥ 85 % |
| 5 | Nửa dưới vùng thẻ trống ở câu hỏi; chỉ còn tiêu đề mờ/thẻ xám khi chuyển cảnh | Chấm độc lập | Thẻ đầu cảnh neo chữ muộn; câu hỏi chỉ có pill nhỏ | Mẫu: thẻ đầu cảnh mới hiện ngay đầu câu; câu hỏi bắt buộc 1 thẻ lớn (C1b) |
| 6 | Vế so sánh thứ hai chỉ hiện ở câu sau; hình nói ý khác câu đang đọc | Chấm độc lập | Neo `+1:` cho vế split | Mẫu: cấm `+N:` trên vế split; cổng **G10** AI xem 2 khung/câu |
| 7 | Số lạ trên màn hình | Chấm độc lập | Không có danh sách số hợp lệ | Cổng **G9** (`validNumbers`) |
| 8 | Chữ nhỏ khó đọc trên điện thoại | Chấm độc lập | Sàn chữ 28/24 px | Mẫu: thân 34 px, nhãn/pill/bước 30 px; cổng **G2b** đo chữ quy về màn 390 px |
| 9 | Thẻ x3 chỉ hiện ~0,4 s; tiêu đề "03" lạ | Chấm độc lập | **[riêng tập]** dữ liệu thẻ ep02 bản 1 | Kịch bản v2.1 bỏ x3 và tiêu đề "03" |
| 10 | Tờ 30 khung bỏ sót lỗi giữa các khung | Chấm độc lập | Tờ thưa (≈1,5 s/khung) | `qc_contact_1s.jpg` (mỗi giây 1 khung) |

Thời gian từng khâu: không ghi lại.

## Vòng 3 — mẫu v3 + kịch bản v2.1 (Sếp duyệt) — 17/12/2026
Kết quả: **FINAL** `outputs/ep02_phi_san_don_re/ep02_phi_san_don_re-FINAL.mp4` (48,3 s), mọi cổng chặn G2–G10 đạt, G1 không cảnh báo.
Tờ soát: `outputs/ep02_phi_san_don_re/qc/qc_contact_1s.jpg`, `qc_phone_390.jpg`, `g10_visual.json`. Chưa chấm độc lập.

| # | Lỗi | Ai phát hiện | Gốc lỗi | Đã chặn ở |
|---|---|---|---|---|
| 1 | 5 ô ảnh lệch tỷ lệ khai báo (chữ to hơn làm ô đổi cỡ) | Cổng C3 (`image_check`) | Đổi cỡ chữ mẫu làm đổi khung ô; `aspect` khai bằng tay | Đã có cổng C3 chặn; sửa `aspect` theo số đo. Ô combo chia phí (2,73:1) dùng `contain` để thấy trọn 3 đồng xu |
| 2 | G2b báo chữ 6,5 px trong pill "6% + 3.000Đ" | Cổng G2b | **Lỗi bộ đo**: lỗ trong chữ "0" (chữ trắng nền cam) bị tính là chữ | Bộ đo: bỏ mảnh nằm trọn trong mảnh khác (`qa_extra.py`); kiểm lại: ep02 qua, ep01 cũ (pill 26 px) vẫn bị bắt |
| 3 | @34,5 s ô số "19.997đ" (đang chạy tới 20.000đ) | Maker xem tờ 1 s (cổng không bắt: G9 chỉ đọc giá trị cuối) | Đếm số ≤ 0,3 s vẫn để lọt khung sai | Mẫu: **bỏ hẳn đếm số** (`countUpSec` 0), mọi số hiện giá trị cuối + nảy |
| 4 | Số tim CTA nhảy 1.262 → 1.516 | Maker xem tờ 1 s | Bộ đếm tim chạy và tăng dần mãi | Mẫu: tim hiện đúng `heartTarget` (1.500, có trong `validNumbers`), chỉ trái tim đập |
| 5 | @13,5–17,5 s thẻ split không ảnh chỉ cao nửa vùng, nửa dưới trống | Maker xem tờ 1 s | `grow` mặc định 0 cho thẻ không ảnh | Mẫu: `split/bars/strike/beforeafter` mặc định giãn đầy vùng |
| 6 | Câu 3 "cùng một" nghe thành "có/cũng một"; câu 11 "chung" thành "xung" (mọi bản) | Whisper (G4 vẫn đạt, WER 0,09) | Giọng VieNeu | Luật viết: thêm 2 từ vào `VIENEU_TU_KHO.md` + `vieneu_hard_words.json`. **Không tự đổi lời** — chờ Sếp |
| 7 | ep02 dữ liệu thẻ còn dạng v2 (`symbol`, câu hỏi chỉ có ô nhỏ) | Cổng C1b (compose) | **[riêng tập]** episode.json viết trước mẫu v3 | Chuyển dữ liệu thẻ sang v3 (không đổi lời): bước có `op`/`value`, câu 3 thêm thẻ `bars` 21%/11%, CTA thêm thẻ lớn "?", câu 11 thêm ảnh chia phí, `validNumbers` |

Còn thấy, chưa sửa (để vòng sau / người chấm): thẻ Shopee/TikTok (@13–17 s) giãn đầy nhưng bên trong nhiều khoảng trắng; @26,5 s ảnh combo vào sau thẻ bước ~0,1 s; @42–44 s khung CTA trống phần tim tới khi đọc "số hai".

Thời gian vòng 3 (17/12/2026):
| Khâu | Thời gian |
|---|---|
| Kịch bản | Sếp duyệt v2.1 trước vòng (không tính); soát kịch bản C0 + thử giọng từ "ngành" ~2 phút |
| Ảnh (1 ảnh mới) | 25 s |
| Giọng (13 câu × 3–6 bản + Whisper) | 2 phút 52 s |
| Ghép cảnh + kiểm ảnh (lần 1 trượt tỷ lệ, lần 2 đạt) | 1 phút 20 s + 1 phút 15 s |
| Render + trộn | ~1 phút |
| Cổng G1–G10 (G10 13 câu ~45 s) | ~1 phút 40 s |
| Sửa mẫu sau tờ 1 s + dựng lại (bỏ qua giọng) | ~3 phút 20 s |
| Chấm độc lập | chưa |

## Vòng 4 — tăng tốc quy trình + sửa theo chấm độc lập vòng 3 (79/100, 0 lỗi chặn) — 17/12/2026
Nguồn chấm: `/Users/ViralHub-Universe/tmp/checker-kte/BAO_CAO_CHAM_VONG3.md`. Sếp duyệt "sửa hết vòng 4" + lời câu 3/11 (kịch bản `scripts/v2_2_duyet.txt`).

### Phần A — tăng tốc (không đổi nội dung ep02)
Đã làm: bộ nhớ đệm theo nội dung (`scripts/vh_cache.py`, `outputs/_cache/`: giọng từng câu, chép lời, kiểm ảnh, G10; `--no-cache` bỏ hết) ·
giọng 1 bản/câu, chỉ câu lệch (WER > 0,05) đọc thêm ≤ 2 bản · Whisper mlx `large-v3-turbo` (`scripts/asr.py`) ·
kiểm ảnh và G10 chạy 5 luồng, cắt khung 6 luồng · vẽ ảnh song song với đọc giọng · soát tỷ lệ ô ảnh **trước** khi đọc giọng (`scripts/slots.py`) ·
`_work/timing.json` + bảng "THỜI GIAN TỪNG KHÂU".

Đo Whisper (26 đoạn, 83 s âm thanh, cùng ngưỡng): faster-whisper medium int8 CPU 111 s, WER tb 0,061 · mlx medium 31 s, 0,067 · **mlx large-v3-turbo 41,5 s, 0,036** → chọn turbo (nhanh 2,7 lần, đúng hơn).

| Khâu | Vòng 3 (trước) | Dựng đủ không đệm (`--no-cache`) | Sửa nhỏ 1 thẻ (bỏ huy hiệu thẻ chia phí) |
|---|---|---|---|
| Giọng (13 câu + Whisper) | 2 phút 52 s | 56,6 s | 6,7 s (giọng giữ nguyên từng byte) |
| Soát tỷ lệ ô sớm | — | 4,5 s (song song giọng) | 2,8 s |
| Ghép cảnh | (trong khâu kiểm ảnh) | 0,1 s | 0,1 s |
| Kiểm ảnh trong ô | 1 phút 20 s (+1 phút 15 s lần 2) | 11,3 s | 6,7 s |
| Render | ~50 s | 21,9 s | 22,6 s |
| Trộn nhạc | ~10 s | 5,1 s | 5,4 s |
| Cổng G1–G10 | ~1 phút 40 s | 31,5 s | 27,6 s |
| **Tổng** | **~7 phút 30 s** (chưa kể sửa mẫu) | **126,5 s** | **69,1 s** |

Kiểm "sửa nhỏ": video lần 2 so lần 1 giống từng khung ngoài 37–40 s (thẻ đã sửa); khác duy nhất ở 22,75 s là lệch ranh khung khi cắt (22,7/22,8 s giống hệt).
Lỗi tìm ra khi đo: G10 không bao giờ trúng đệm vì khung h264 giữa hai lần render không giống từng bit → khoá đệm G10 theo **dữ liệu thẻ của câu + chữ ký mẫu dựng** (g10-v2), không theo điểm ảnh.

### Phần B — nội dung (chấm độc lập vòng 3)
| # | Lỗi | Ai phát hiện | Gốc lỗi | Đã chặn ở |
|---|---|---|---|---|
| 1 | Câu 3 "cùng một" nghe "có/cũng một"; câu 11 "chung" nghe "xung" | Chấm độc lập (Whisper vòng 3 đã cảnh báo) | Giọng VieNeu | Sếp duyệt lời mới: câu 3 "Tại sao cùng biểu phí mà chênh gần gấp đôi?", câu 11 "Ba món trong một đơn, mỗi món chỉ gánh một nghìn." (`v2_2_duyet.txt`, soát C0 lại) |
| 2 | "trở lên" @45,1 s nghe lệch | Chấm độc lập | VieNeu đọc dính "trở lên nhé" | Từ điển phát âm: `tts_rewrite` "trở lên nhé" → "trở lên, nhé" (thử `pron_test`: gốc 1/3 bản đúng, viết lại 3/3) — không đổi lời |
| 3 | Pill 6% hiện @13,1 s trước khi đọc; ô 11% @30,2 s hiện trước 6.600đ | Chấm độc lập | Compose ép **bước/ô đầu tiên sáng cùng thẻ** bỏ qua `at`; ô kết quả không neo chữ kết quả | Compose: ô có `at` luôn chờ chữ, ghi `_anchorT`; **cổng G11** chặn mọi thứ hiện sớm hơn chữ neo > 0,3 s và thẻ kết quả hiện trước bước `=` |
| 4 | Thẻ Shopee/TikTok @13–17,9 s trắng, nhiều khoảng trống, chữ nhỏ | Chấm độc lập | Vế `split` không ảnh chỉ có logo nhỏ + 1 dòng | Mẫu: vế không ảnh căn giữa, logo 110 px, trường `lines` (chữ to cỡ tiêu đề, dòng đầu màu nhấn); ep02 câu 4 gộp thành 1 thẻ split đầy |
| 5 | @26,5 s gần trống, chỉ có hàng bước mờ | Chấm độc lập | Cảnh mới mở bằng hàng `steps` (các bước chưa sáng) | Compose chặn: cảnh mới phải mở bằng thẻ chính, thẻ đầu không có `at`; ep02 câu 5/7 đặt ảnh trước, bước sau |
| 6 | Vế "Đơn lẻ" đứng một mình 0,8 s @34,3 s | Chấm độc lập | Vế phải neo chữ muộn | Compose chặn: hai vế `split` hiện cách nhau ≤ 0,3 s |
| 7 | Cảnh CTA cuối ~6 s | Chấm độc lập | `tailHoldMaxSec` chỉ kiểm số khai, không đo file | G3 đo thật: thời lượng − chữ cuối Whisper ≤ 3 s; `tail_hold_sec` 2,0 s |
| 8 | "21%" lặp lại | Chấm độc lập | **[riêng tập]** thẻ `bars` câu 3 nhắc lại 21% của câu 2 | Câu 3 thay bằng ô "?" CÙNG MỘT BIỂU PHÍ |
| 9 | Phông Be Vietnam Pro không thật sự nạp (rơi về phông hệ thống) | Chấm độc lập | Token ghi tên phông nhưng không có file/`@font-face` | Mẫu: 5 file TTF trong `public/fonts/` (OFL), nạp bằng `delayRender`, lỗi → `cancelRender`; **cổng G2c** |
| 10 | PUBLISH.md còn dòng "chưa dựng", chưa có thời lượng thật | Chấm độc lập | Không có bước cập nhật gói đăng sau dựng | Cập nhật PUBLISH.md sau dựng (K6) |

Lỗi gặp khi dựng lại (các chốt chặn mới làm việc):
| # | Lỗi | Ai phát hiện | Gốc | Xử lý |
|---|---|---|---|---|
| a | Ảnh câu 5 tỷ lệ 2,13:1, khai 16:9 (do đổi thứ tự thẻ) | Soát tỷ lệ sớm (3 s sau khi bắt đầu đọc giọng) | Khai tay | Sửa `aspect` "213:100" |
| b | Hai vế split câu 1 cách nhau 0,33 s | Compose (luật mới ≤ 0,3 s) | Vế phải neo "combo" | Bỏ `at` vế phải |
| c | G2b báo chữ 6 px trong pill "GÁNH TRỌN 3.000Đ" | Cổng G2b | **Lỗi bộ đo**: pill cao 120 px bị lọc khỏi danh sách mảnh trước khi xét "lỗ nằm trong hình lớn" → lỗ chữ "0" bị tính là chữ | Bộ đo xét lỗ với **mọi** hình, kể cả hình quá cao để là chữ (`qa_extra.text_lines`) |

Còn lại (cảnh báo, không chặn): G1 @30,3–31,9 s vùng thẻ chỉ có hàng bước trong lúc chờ đọc "mười một phần trăm" — đúng theo yêu cầu #3 (ô 11% không hiện trước chữ). Câu 2 "chênh" Whisper nghe "Trinh/tranh" ở mọi bản (G4 vẫn đạt, WER 0,1) — báo Sếp, không tự đổi lời.

Thời gian vòng 4, phần nội dung (dựng lại sau mỗi lần sửa; giây, từ `_work/timing.json`):
| Lượt | Giọng | Ghép | Kiểm ảnh | Render | Trộn | Cổng | Tổng | Kết quả |
|---|---|---|---|---|---|---|---|---|
| 1 (lời câu 3/11 mới + thẻ mới) | ~3 (chặn sớm) | — | — | — | — | — | ~5 | thoát 2: tỷ lệ ô câu 5 (soát sớm) |
| 2 | — | 0,1 | — | — | — | — | — | thoát 2: hai vế split câu 1 cách 0,33 s |
| 3 | 6,2 | 0,1 | 10,9 | 21,3 | 5,0 | 31,1 | 74,5 | BLOCKED: G2b (lỗi bộ đo, mục c) |
| 4 (sửa bộ đo, chạy lại) | 6,0 | 0,1 | 0,1 | 21,5 | 5,0 | 16,9 | **49,6** | **FINAL**, mọi cổng chặn đạt |

FINAL vòng 4: `outputs/ep02_phi_san_don_re/ep02_phi_san_don_re-FINAL.mp4` (48,3 s) — bản sao để chấm độc lập: `/Users/ViralHub-Universe/tmp/kte-vong4/` (FINAL, `qc_contact_1s.jpg`, `qc_contact_30.jpg`, `qa_report.json`, `g10_visual.json`, `voice_report.json`).

## Đợt công cụ v3.8 — gộp repo gốc + quy trình v3.8 (Sếp duyệt) — 17/12/2026
Đợt sửa **công cụ** ngoài vòng video; sau đợt này khuôn dựng đóng băng cho các vòng video.

**Gộp `origin/main`** (ba16634, 80d2a43 — repo gốc còn dựa trên khuôn v1): giữ toàn bộ khuôn v3 (schema 2, token, thẻ strike/bars/beforeafter, phông thật, bộ đệm, song song, timing, cổng C0–G11), lấy từ repo gốc và chuyển vào khuôn v3:
| Lấy | Cách làm trong khuôn v3 | Ghi chú |
|---|---|---|
| 12 dáng cú | đăng ký trong `types.ts`, bản đồ dáng, `mascot_pair_qc.py` | **6 dáng mới chưa dùng được**: ảnh 349 px (dáng gốc 1100 px, hiện 525 px), 5/6 cặp mỏ đóng/mở giống hệt (mỏ không động), `warning` chỉ khác 58 px, nét vẽ khác bộ hiện tại. G5 chặn tập nào dùng |
| Kho SFX + xoay vòng không lặp liền (seed theo mã tập) | `compose_scene.py` `SFX_POOLS`: chọn theo thời gian **sau khi gộp tiếng gần nhau**, mỗi file chỉnh về đúng mức âm tiếng cũ cùng loại | ep02: 0 lần lặp liền |
| Chuyển cảnh xoay 6 kiểu, không trùng liền | `beat.enter` từ compose; TSX **chỉ trượt/phóng/lật, độ đục luôn 1** | bỏ phần mờ dần của bản gốc (đó chính là gốc khung mờ) |
| `--preview`, `--audio-only` | `build_episode.py`; `--audio-only` chỉ chạy khi bản render khớp chữ ký cảnh/giọng/ảnh hiện tại, rồi chạy cổng | `--every-nth-frame` của bản gốc chỉ dùng cho GIF → bỏ |
| `fetch_logo.py`, `anti_repetition_log.json` | lấy nguyên; log thêm dòng ep02 | |
| Kiểm nhép mỏ, dáng "?" trên câu khẳng định, dải nhép mỏ 2 s, ffprobe | thành **cổng** G5b, G5c (bản gốc chỉ cảnh báo); ffprobe đã có ở G6 | |
| `__pycache__/*.pyc` repo gốc commit | gỡ khỏi git (`git rm --cached`, file vẫn trên đĩa), thêm `.gitignore` | |

**Lỗi tìm thấy và chỗ chặn:**
| # | Lỗi | Ai phát hiện | Gốc | Chặn ở |
|---|---|---|---|---|
| 1 | Khung trống rồi khung mờ ~30 % ở mỗi lần đổi cảnh (3,5 / 13,2 / 26,5 / 36,8 s…) | Sếp (vòng 4) | Thẻ hiện bằng mờ dần từ độ đục 0: khung đầu trống, khung 2 mờ | Mẫu: thẻ đục từ khung đầu; **G12** soi 30 khung/giây quanh mọi lần đổi cảnh (bản vòng 4: 11 khung lỗi; bản mới: 0) |
| 2 | Đuôi CTA to hơn lặng giữa bài (đo: +2,4 dB) | Sếp (vòng 4) | (a) bản nhạc tự to dần (−17 dB đầu bài → −12 dB ở 46–48 s); (b) loudnorm 1 lượt chạy kiểu động; lượt 2 tuyến tính cũng tự lùi về kiểu động vì đỉnh vượt −2 dBTP | Trộn: đường cong mức nhạc chậm (cửa sổ 3 s, làm mượt ~6 s, ±6 dB, không theo giọng → không phải ducking) + giới hạn đỉnh −4 dBFS + loudnorm 2 lượt tuyến tính; **G13** ≤ 2 dB (bản mới −0,2 dB) |
| 3 | Dải follow vỡ 2 dòng | Sếp (vòng 4) | "+ FOLLOW · KIẾN THỨC ECOM · kiến thức bán hàng thực chiến" dài hơn ô ở 30 px | Compose đo bằng phông thật, quá dài bỏ khẩu hiệu (750 > 718 px); `nowrap`; **G2d** (cao 74 px, 1 dòng) |
| 4 | Mỏ mở liền > 0,28 s (19 lần, dài nhất 0,49 s) | Cổng mới G5b | Ảnh mỏ chỉ có đóng/mở, các âm mở liền nhau của Rhubarb thành 1 lần mở dài | `build_audio.py` chặt đoạn mở > 0,24 s bằng nhịp đóng 2 khung; **G5b** |
| 5 | Chữ lẻ dòng cuối | Sếp v3.8 | Ngắt dòng mặc định | `textWrap: balance` cho mọi khối chữ; cảnh báo `W_orphan_words` (ep02: 0) |
| 6 | Ảnh dùng lại ở nhiều cảnh | Sếp v3.8 | **[riêng tập]** ep02 dùng `s01_mon_re.jpg`, `s06_combo.jpg` ở 3 cảnh | Cảnh báo `W_duplicate_images`; luật bước 3 "mỗi ảnh 1 lần" cho tập mới |

**Kiểm hồi quy ep02** (dữ liệu tập không đổi, giọng từ bộ đệm): mọi cổng chặn đạt (G3 48,3 s, đuôi sau chữ cuối 2,2 s; G7 −14,4 LUFS; G12 0 khung lỗi / 156 khung; G13 −0,2 dB; G2d 74 px; G5b mở dài nhất 0,24 s). Cảnh báo: G1 30,3–31,9 s (như vòng 4), trùng ảnh.
Kết quả: `/Users/ViralHub-Universe/tmp/kte-v38-hoiquy/` (FINAL, `qc_contact_1s.jpg`, `qa_report.json`, `timing.json`, `qc_transitions.jpg`, `chuyen_canh_truoc_sau.jpg`, `stills_grid.jpg`, `voice_mix.mp3`).

| Lệnh (ep02, giọng có sẵn) | Thời gian |
|---|---|
| `--stills` (13 ảnh tĩnh + MP3 + lưới) | 10,8 s (render ảnh 1,9 s, MP3 2,4 s) |
| `--preview` (nửa cỡ, không cổng) | 26,5 s |
| `--audio-only` (trộn lại + mọi cổng) | 32,4 s (trộn 6,0 s, cổng 26,3 s) |
| Dựng đủ (giọng 6,1 · ghép 0,4 · kiểm ảnh 0,1 · render 21,7 · trộn 6,2 · cổng 20,3) | 54,8 s |

**Chờ Sếp quyết:** thu giọng từng câu (hiện tại) hay cả bài 1 lần (v3.8); giữ EQ + loudnorm riêng của giọng không; file nhạc `bgm_pixabay_chill_piano.mp3` có trong kho duyệt không; đường cong làm phẳng nhạc (để đuôi không to hơn) có chấp nhận không; bỏ khẩu hiệu khỏi dải follow (hay rút khẩu hiệu ngắn hơn); vẽ lại 6 dáng mới cùng nét; cài các công cụ v3.8 chưa có (last30days, TubeLabHQ, humanizer, fabric, Nano Banana).

## Vòng 5 — chỉ sửa dữ liệu + chế độ giọng "cả bài" (Sếp quyết) — 17/12/2026

Mẫu v3.8 đóng băng; chỉ đổi `episode.json`, ảnh, giọng. Ngoại lệ duy nhất: chế độ giọng (`scripts/build_audio.py`, `scripts/asr.py`, `config/voice_profile.json`).

| # | Lỗi | Sửa |
|---|---|---|
| 1 | Giọng thu từng câu (v3.8 yêu cầu cả bài 1 lần) | `voice_mode: "whole"` mặc định: đọc cả bài 1 lượt ở 1 tốc độ, cắt theo câu ở 10 ms lặng nhất; mỗi câu soát chữ khoá (`keywords`) + mọi con số bằng **2 mô hình** (mlx large-v3-turbo + faster-whisper medium); câu lệch đọc lại riêng cùng tốc độ, ≤ 3 bản/câu; vẫn lệch → giữ chữ, cờ `all_takes_deviate` |
| 2 | 30,2–32,8 s: ảnh combo tắt trước thẻ 11 %, nửa dưới vùng thẻ trống | Thử A (giữ thẻ ảnh + steps + bigstat) hỏng: ô bigstat chưa hiện vẫn giữ chỗ → ảnh bị ép thành dải mỏng. Chốt B: `bigstat` → `beforeafter` (trước = ảnh combo + 60.000đ hiện từ đầu câu; sau = 11 % hiện ở "mười một phần trăm"). Ảnh combo nằm liền 24,2–31,4 s; khai `aspect 161:100` theo đo ô thật (slots báo 396×246) |
| 3 | Ảnh chia phí (~36–40 s) khác đồ vật ảnh combo | Vẽ lại `s08_chia_phi.jpg` bằng 9router đúng 3 món (kẹp càng cua hồng vân đá, chun vải kem hoa nhí, gương hồng viền lượn sóng) trong hộp kraft + 3 đồng xu; G8 đạt |
| 4 | Thẻ Shopee / TikTok Shop trắng dưới chữ, nhãn nhỏ | Bỏ dòng mô tả nhỏ 2 vế → `pill` ("PHÍ HẠ TẦNG" / "ĐƠN GIAO THÀNH CÔNG"); thêm thẻ `boxes` "CẢ HAI SÀN ĐỀU THU · 6% giá bán + 3.000đ mỗi đơn" lấp nửa dưới |
| 5 | Dải follow bỏ khẩu hiệu | `channelTagline` "Bán hàng thực chiến" → "KIẾN THỨC ECOM · Bán hàng thực chiến", 1 dòng (G2d 74 px) |

**Chữ khoá (bản chọn — mlx / faster-whisper):**

| Câu | Chữ khoá | Số bản | Bản chọn | Nghe được |
|---|---|---|---|---|
| 3 | gấp đôi | 3 | bản cả bài | mlx "…mà tranh gần gấp đôi" / fw "…mà tranh gần **cấp đôi**" — cả 3 bản fw đều "cấp đôi", "chênh" → "tranh"; **không đổi chữ, báo Sếp** |
| 7 | giá bán | 3 | đọc lại 2 | "tức là 21% giá bán bay mất…" / như nhau — đúng |
| 8 | Combo ba món | 3 | đọc lại 2 | "Combo 3 món giá 60.000, 6% là 3.600" / như nhau — đúng |
| 13 | trở lên | 3 | bản cả bài | "…từ 50.000 trở lên nha" / như nhau — đúng |

Các câu khác: 1 bản (câu 1, 4–6, 9–10), câu 2 và 12: 2 bản, câu 11: 3 bản (số đều đúng ở bản chọn). WER trung bình 0,029; G4 đạt.

**Thời gian thật:** thử chế độ giọng (đọc cả bài 41,9 s + 6 lần đọc lại + nạp faster-whisper) 166,7 s · vẽ lại ảnh chia phí 34 s · `--stills` lần 1 12,4 s, lần 2 (sau beforeafter) 12,1 s · dựng Full HD 108,2 s (giọng 7,9 · ghép 0,4 · kiểm ảnh 18,1 · render 19,9 · trộn 5,8 · cổng 56,2, trong đó G10 32,2). Tổng từ lúc nhận spec đến bản cuối: ~12 phút.

**Cổng:** mọi cổng chặn đạt — G3 45,18 s (đuôi 2,0 s), G4 0,029, G5b mở dài nhất 0,24 s, G7 −14,4 LUFS, G8 10 ô, G9 0 số lạ, G10 13/13, G11 0, G12 0/156 khung, G13 −9,0 dB, G2d 74 px. Cảnh báo: trùng ảnh (`s01_mon_re.jpg`, `s06_combo.jpg` 3 cảnh — cố ý giữ cùng đồ vật).
Kết quả: `/Users/ViralHub-Universe/tmp/kte-vong5/`.

**Chưa sửa được:** (1) câu 3 "gấp đôi" — faster-whisper nghe "cấp đôi" cả 3 bản (mlx nghe đúng ở bản chọn), "chênh" cả 2 mô hình nghe "tranh"; theo luật không đổi chữ. (2) Thẻ Shopee/TikTok: cột `split` giãn theo chiều cao vùng thẻ nên vẫn còn khoảng trắng dưới pill — chỉ sửa được bằng mẫu (để nguyên). (3) Ô "sau" của beforeafter trống 28,2–30,6 s cho tới chữ "mười một phần trăm" (mẫu giữ chỗ). (4) Câu 13: vùng CTA trái tim trống tới "số hai" (mẫu, ngoài spec). (5) Video 45,18 s sát ngưỡng 45 s.

**Bài học vòng 5 (chấm độc lập 82/100, CHƯA ĐẠT):** đọc cả bài 1 lượt với VieNeu **kém hơn** đọc từng câu — VieNeu đọc dồn (4,25 từ/s), 6/12 chỗ chuyển câu không có lặng > 0,12 s (sau câu hỏi chỉ 0,26 s), sinh 5 chữ cả 2 mô hình cùng nghe lệch (chênh→tranh, Cộng→cốc, Cộng→tổng, lên→liền, nhé→nha). G4 không chặn vì chấm theo WER câu (≤ 0,20) — 1 chữ sai trong câu 10 chữ chỉ là 0,10. Bỏ chế độ `whole` làm mặc định.

## Vòng 6 — giọng đọc từng câu + G4 chặn theo chữ (Sếp duyệt) — 17/12/2026

Mẫu đóng băng; chỉ đổi giọng + cổng G4 (`scripts/build_audio.py`, `scripts/run_qa.py`, `scripts/vi_text.py`, `config/voice_profile.json`).

| # | Lỗi (vòng 5) | Sửa |
|---|---|---|
| 1 | Đọc cả bài 1 lượt: dồn nhịp, 5 chữ lệch | `voice_mode: "sentence"` mặc định: từng câu, **cùng 1 tốc độ** (0,99), 3 bản/câu; bản sạch = cả mlx large-v3-turbo lẫn faster-whisper medium nghe đúng mọi chữ; chưa sạch → đọc thêm ≤ 3 bản; vẫn lệch → bản ít chữ "cả 2 cùng sai" nhất, báo, không đổi chữ |
| 2 | Gần như không lặng giữa câu | Mỗi bản cắt mép theo đo năng lượng (−38 dB so với đỉnh, chừa 0,05 s trước / 0,08 s sau; không `silenceremove`), chèn lặng để mỗi chỗ chuyển câu đúng **0,45 s** (sau câu hỏi 0,45 s) |
| 3 | G4 chấm theo WER câu, lọt lỗi 1 chữ | G4 cắt **từng câu** từ bản trộn cuối, chép bằng **2 mô hình**; **chặn** khi có chữ cả 2 cùng nghe sai cùng vị trí (`vi_text.both_wrong`, bỏ qua `g4_accept`); thêm đo lặng giữa câu trên `voice.mp3` ≥ 0,30 s; chữ khoá mặc định (số, gấp, chênh, cộng, món, giá bán, trở lên, Shopee, TikTok) ghi riêng trong báo cáo |

**Từng câu (bản chọn — mlx / faster-whisper):**

| Câu | Số bản | Bản chọn | Chữ khoá nghe được | Ghi chú |
|---|---|---|---|---|
| 1 | 3 | 0 | 20 nghìn, 21% — cả 2 đúng | sạch |
| 2 | 3 | 0 | ba món, 11% — cả 2 đúng | sạch (bản trộn: fw ghi "10-1%" nhưng vẫn khớp) |
| 3 | 6 | 3 | mlx "**tranh** gần gấp đôi" / fw "chênh gần gấp đôi" | 6 bản không bản nào sạch cả 2; "chênh" chỉ mlx sai, "gấp" cả 2 đúng |
| 4 | 3 | 0 | 3.000 — đúng | sạch |
| 5 | 3 | 0 | Shopee, TikTok, cộng, 6%, 3.000 — đúng | sạch |
| 6 | 6 | 0 | mlx đúng hết ("cộng 3.000"); fw "Đơn 20.600 là…" (gộp "hai mươi nghìn sáu phần trăm") | chỉ 1 mô hình lệch |
| 7 | 3 | 2 | "21% giá bán" — cả 2 đúng | sạch |
| 8 | 3 | 1 | "Combo 3 món giá 60.000, 6% là 3.600" — cả 2 đúng | sạch |
| 9 | 3 | 0 | "Cộng 3.000 … 6.600 … 11%" — cả 2 đúng | sạch |
| 10 | 3 | 2 | "**lên** gấp 3 … 3.000" — cả 2 đúng | sạch |
| 11 | 3 | 2 | "3 món trong 1 đơn … 1.000" — cả 2 đúng | sạch |
| 12 | 3 | 0 | đúng | sạch |
| 13 | 6 | 0 | mlx "trở lên nhé" / fw "**trả** lên" (bản trộn: "trả lên nhé") | chỉ fw lệch; 5 bản khác có "nhé" bị cả 2 nghe sai |

G4 trên bản trộn cuối: 0 chữ cả 2 mô hình cùng sai; chỉ 1 mô hình lệch ở câu 3 (mlx "tranh"), 6 (fw), 9 (mlx "phi"), 13 (fw "trả"). WER trung bình 0,013. Lặng giữa câu 0,44–0,49 s (ngắn nhất 0,44 s sau "Món bạn đang bán giá bao nhiêu?").

**Thời gian thật:** chạy thử giọng mới (45 bản mới + chép 2 mô hình, nạp faster-whisper) 334,6 s · `--stills` 20,1 s · Full HD 172,2 s (giọng 14,7 · render 20,9 · trộn 6,1 · cổng 130,0, trong đó G4 2 mô hình 72,8 s, G10 38,2 s). Độ dài 46,91 s (đuôi 2,01 s).
Kết quả: `/Users/ViralHub-Universe/tmp/kte-vong6/` (+ `nghe/`: wav các chữ từng lệch ở vòng 4–5, cắt từ bản cuối).

**Còn lại:** "chênh" (câu 3) mlx vẫn nghe "tranh" ở mọi bản trừ 1 bản mà fw lại sai chữ khác — giọng VieNeu đọc "chênh" chưa rõ; "trở lên" câu 13 fw nghe "trả". Độ dài 46,9 s, sát dưới mục tiêu 47–50 s (lặng đã ở trần 0,45 s; muốn dài hơn phải hạ `voiceTempo` hoặc kéo đuôi — chưa làm vì cần Sếp duyệt). G4 chậm thêm ~45 s vì chép 2 mô hình từng câu.

## Đợt v3.8b — kéo repo gốc `467b343` + quy trình gọn 6 cổng (Sếp giao) — 18/12/2026

Không render, không push. Gộp `origin/main` (`5a82b8a` v3.8: 12/12 mỏ thật, nhép mỏ RMS, Be Vietnam Pro offline, `bar_threshold`/`calcCard`; `467b343` setup_tools v3.8 + WINNING_STRUCTURES).

| Chỗ xung đột | Giữ / bỏ |
|---|---|
| `remotion-app/public/mascot/*` (24 ảnh) | **Lấy repo gốc** cho cả 24 file (bỏ bộ 6 dáng mình vẽ lại); đo lại khung bảng chữ `sign` → `src/mascot_meta.json` |
| `remotion-app/src/MascotExplainer.tsx`, `types.ts` | **Giữ khuôn schema 2 của mình** (khuôn repo gốc vẫn chạy theo `type` từng đoạn, không có `scene.json`/neo chữ/`--stills`/G12 — lấy nó là mất 3 điểm phải giữ). Ghép từ repo gốc: thẻ `bar_threshold`, `calc` (calcCard), `split` có `icon`/`iconLabel`/`divider` (split_compare), logo trên vế tối có ô trắng bo góc. Không ghép: `staticOriginalBeak`, link `be-vietnam-pro.css` (khuôn mình đã nạp `.ttf` bằng `delayRender`) |
| `scripts/build_audio.py` | Giữ chế độ đọc từng câu 3 bản + 2 mô hình; **thay Rhubarb bằng librosa RMS của repo gốc** (`rms_lipsync`); thêm `voiceSession` (1 phiên thu), `pauseAfter` kẹp 0,15–0,25 s, cấm `whole`; cảnh báo nhạc < 60 BPM của repo gốc giữ |
| `scripts/run_qa.py` | Giữ bộ kiểm của mình; **6 cổng ĐẠT/LOẠI** (`CORE_GATES`), mọi kiểm khác chỉ cảnh báo; G5 chấm theo luật repo gốc (đổi ≥ 350 px, không đổi ngoài mỏ), chiều cao ảnh < 350 px → cảnh báo; trùng ảnh thành cổng chặn `G14_duplicate_images` |
| `docs/PRODUCTION_RULES.md` | Lấy repo gốc; ghép lại luật 3 bản/câu + 2 mô hình, danh sách 6 cổng, Checker độc lập |
| `remotion-app/src/active_episode/*`, `public/active_episode/voice.mp3` | Lấy repo gốc (file sinh ra; bản ep02 vòng 6 của mình sao lưu ở `tmp/mx/active_backup_v6/`) |
| `scripts/compose_scene.py`, `build_episode.py` (không xung đột) | Luật hình C1b, độ dài C2, kiểm ảnh C3, lệch tỷ lệ ô → **cảnh báo** (`VH_STRICT_RULES=1` để dừng như cũ); lỗi dữ liệu vẫn dừng |

4 bộ công cụ tải vào `tools/` bằng `git clone --depth 1` (không chạy phần tải của `setup_tools.py` vì nó tự xoá thư mục tạm): nguồn + commit ở `docs/QUY_TRINH_CHUAN.md` mục 2. `last30days` và `TubeLabHQ` cần khoá/tài khoản chưa cấp.

Kiểm (không render): `py_compile` mọi script, `npx tsc --noEmit` 0 lỗi, `script_lint.py` ep02 chạy (2 nhắc), `compose_scene.py` ep02 trên timings vòng 6: 13 nhịp, 46,89 s, 0 cảnh báo luật hình; nhép mỏ RMS trên `voice.mp3` vòng 6: 306 nhịp / 37,5 s, mở dài nhất 0,20 s (G5b đạt); 12/12 cặp mỏ đạt cổng 3 (353–697 px). **ep02 hiện trượt cổng 5** (`s01_mon_re.jpg`, `s06_combo.jpg` mỗi ảnh 3 cảnh).
