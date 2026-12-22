#!/usr/bin/env python3
"""
research.py — BƯỚC NGHIÊN CỨU CHỦ ĐỀ (luồng make_episode.py, đề xuất E bước 1). Neon Med (scripts/neon.py, model_for("research")
— biến VH_NEON_MODEL_RESEARCH) đọc nguồn
chính thống và trả "thẻ nghiên cứu" JSON; chỉ tra phần THIẾU so với bộ kiến thức series đã có.

  python scripts/research.py --topic '<chủ đề>' --series tnt --id tnt02_xxx [--force]

Bộ kiến thức series (đọc trước, đưa cho Neon để khỏi tra lại):
  episodes/_series/<series>/KIEN_THUC.md          (nếu có — tích luỹ sau mỗi tập)
  + episodes/<series>NN_*/BRIEF.md, NGUON_GOC*.md  (các tập trước của series)
Ra:
  episodes/<id>/research.json   thẻ nghiên cứu (facts[] kèm trích nguyên văn + điều khoản + link, hieu_lam[],
                                goc_mo_dau[], vi_du_so[], khong_duoc_noi[], thieu[])
  episodes/<id>/BRIEF.md        bản đọc được của thẻ (C0 và Neon K5 dùng)
  episodes/_series/<series>/KIEN_THUC.md   nối thêm các sự thật MỚI (mã nguồn R<tập>-<n>)
Thoát: 0 xong · 4/5 lỗi Neon (xem neon.py; 4 = đăng nhập/hạn mức -> báo Sếp, không lách) · 3 Neon không trả JSON.
"""
import argparse
import json
import sys
import time
from datetime import date
from pathlib import Path
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

sys.path.insert(0, str(Path(__file__).resolve().parent))
import neon  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

PROMPT = """Bạn là NGƯỜI NGHIÊN CỨU cho kênh video ngắn "Kiến thức Ecom" (Facebook Reels 45–60 giây, linh vật cú luật sư).
Người xem (Đợt 3, Sếp duyệt 20/12/2026): người Việt làm ecom quốc tế (Amazon, Etsy, Shopify, TikTok Shop US, POD, dropship),
doanh nghiệp xuyên biên giới, game/app, SaaS, doanh nghiệp kinh doanh quốc tế — nhiều người MỚI, KHÔNG rành thuế/luật. Ví dụ,
sàn, tiền theo Mỹ (USD); không lấy ví dụ Shopee / TikTok Shop Việt Nam. Cuối video kênh mời vào nhóm hỏi đáp miễn phí về thuế,
LLC Mỹ.

CHỦ ĐỀ TẬP NÀY: {topic}
Series: {series}. {series_ctx}

Việc của bạn:
1. Đọc các file kiến thức series có trong thư mục làm việc (nếu có). Sự thật nào ĐÃ có nguồn ở đó thì dùng lại, ghi
   "da_co": "<mã nguồn cũ>" — KHÔNG tra lại.
2. Chỉ tra thêm (tìm web) phần còn THIẾU cho chủ đề này. Ưu tiên nguồn gốc: luật/quy định Mỹ (IRS.gov, Treasury, FinCEN,
   CBP, Federal Register, cơ quan thuế bang), trang chính thức của sàn/nền tảng (Amazon Seller Central, Etsy, Shopify, TikTok
   Shop US, Apple, Google Play, Stripe, PayPal…); luật Việt Nam khi chủ đề chạm thuế/doanh nghiệp ở Việt Nam (thuvienphapluat.vn,
   vbpl.vn, chinhphu.vn, gdt.gov.vn, mof.gov.vn). Trang tin chỉ để tìm, không làm căn cứ duy nhất cho con số. Văn bản/chính
   sách phải CÒN HIỆU LỰC tại {today}; nếu có bản mới thay thế, ghi rõ.
3. Mỗi sự thật dùng được: trích NGUYÊN VĂN đoạn ngắn chứa số liệu/điều kiện (≤ 60 từ), số hiệu văn bản + Điều/khoản/điểm, link.
   Không chắc / không tìm được văn bản gốc -> đưa vào "thieu" hoặc "khong_duoc_noi", TUYỆT ĐỐI không bịa.
4. Nêu hiểu lầm phổ biến của người bán về chủ đề, 3 góc mở đầu khác đòn tâm lý (nỗi đau · đảo ngược niềm tin ·
   so sánh số liệu) — mỗi góc đủ mạnh làm hook 1–2 câu đầu, và ví dụ số minh hoạ theo USD (ghi rõ là VÍ DỤ, phép tính đúng).
5. Viết đời thường: người mới phải hiểu — mỗi thuật ngữ kèm 1 câu giải thích ("thuat_ngu"). Không khuyên lách thuế.

Trả về JSON đúng dạng:
{{"chu_de": "...", "tom_tat_1_cau": "...",
 "facts": [{{"ma": "R1", "su_that": "...", "trich_nguyen_van": "...", "van_ban": "IRS Pub ... / Amazon policy ... / Thông tư .../TT-BTC", "dieu_khoan": "mục / Điều .. khoản ..",
            "link": "https://...", "loai": "van_ban_goc|thong_bao_nen_tang|thu_cap", "hieu_luc": "...", "da_co": ""}}],
 "hieu_lam": [{{"hieu_lam": "...", "su_that": "...", "ma": ["R1"]}}],
 "goc_mo_dau": [{{"don": "noi_dau|dao_nguoc|so_sanh_so", "cau_mo": "...", "ma": ["R1"]}}],
 "vi_du_so": [{{"mo_ta": "...", "phep_tinh": "...", "ket_qua": "...", "ma": ["R1"]}}],
 "thuat_ngu": [{{"tu": "1099-K", "giai_thich": "1 câu đời thường"}}],
 "khong_duoc_noi": ["điều chưa đủ căn cứ, KHÔNG đưa vào kịch bản"],
 "thieu": ["câu hỏi còn bỏ ngỏ, cần Sếp/chuyên gia xác nhận"],
 "noi_tiep_tap_truoc": "câu nối với tập trước nếu có",
 "goi_y_tap_sau": "..."}}
"""


def series_files(series: str, ep_id: str) -> list[Path]:
    out = []
    k = ROOT / "episodes" / "_series" / series / "KIEN_THUC.md"
    if k.exists():
        out.append(k)
    for d in sorted((ROOT / "episodes").glob(f"{series}[0-9]*")):
        if d.name == ep_id or not d.is_dir():
            continue
        for f in ["BRIEF.md", *sorted(p.name for p in d.glob("NGUON_GOC*.md"))]:
            if (d / f).exists():
                out.append(d / f)
    return out


def brief_md(card: dict, ep_id: str, topic: str, series: str) -> str:
    L = [f"# BRIEF — {ep_id} (series {series}) · thẻ nghiên cứu Neon {date.today().isoformat()}",
         f"- Chủ đề: {topic}", f"- Tóm tắt: {card.get('tom_tat_1_cau', '')}",
         "- Kênh: Kiến thức Ecom · Facebook Reels dọc · 45–60 giây · linh vật: cú luật sư · người xem: người Việt làm ecom quốc tế"
         " (Amazon, Etsy, Shopify, TikTok Shop US, POD, dropship), DN xuyên biên giới, game/app, SaaS — nhiều người mới; ví dụ theo Mỹ"
         " (USD) · CTA: mời vào nhóm ở bình luận hỏi đáp miễn phí về thuế, LLC Mỹ (không đọc tên nhóm).",
         f"- Nối tập trước: {card.get('noi_tiep_tap_truoc', '')}", "", "## Sự thật dùng được (mọi số trong kịch bản phải có mã)", "",
         "| Mã | Sự thật | Trích nguyên văn | Văn bản · điều khoản | Link | Loại |", "|---|---|---|---|---|---|"]
    cell = lambda s: str(s or "").replace("|", "/").replace("\n", " ")  # noqa: E731
    for f in card.get("facts", []):
        L.append(f"| {cell(f.get('ma'))}{' (=' + cell(f['da_co']) + ')' if f.get('da_co') else ''} | {cell(f.get('su_that'))} | "
                 f"\"{cell(f.get('trich_nguyen_van'))}\" | {cell(f.get('van_ban'))} {cell(f.get('dieu_khoan'))} | {cell(f.get('link'))} | {cell(f.get('loai'))} |")
    L += ["", "## Thuật ngữ (giải thích cho người mới)"] + [f"- {t.get('tu')}: {t.get('giai_thich')}" for t in card.get("thuat_ngu", [])]
    L += ["", "## Hiểu lầm phổ biến"] + [f"- {h.get('hieu_lam')} → {h.get('su_that')} ({', '.join(h.get('ma', []))})" for h in card.get("hieu_lam", [])]
    L += ["", "## Góc mở đầu"] + [f"- [{g.get('don')}] {g.get('cau_mo')}" for g in card.get("goc_mo_dau", [])]
    L += ["", "## Ví dụ số (trên hình ghi VÍ DỤ)"] + [f"- {v.get('mo_ta')}: {v.get('phep_tinh')} = {v.get('ket_qua')}" for v in card.get("vi_du_so", [])]
    L += ["", "## KHÔNG được nói (chưa đủ căn cứ)"] + [f"- {x}" for x in card.get("khong_duoc_noi", [])]
    L += ["", "## Còn thiếu (TODO Sếp)"] + [f"- TODO(Sếp): {x}" for x in card.get("thieu", [])]
    L += ["", f"- Gợi ý tập sau: {card.get('goi_y_tap_sau', '')}"]
    return "\n".join(L) + "\n"


def append_knowledge(series: str, ep_id: str, card: dict) -> int:
    k = ROOT / "episodes" / "_series" / series / "KIEN_THUC.md"
    k.parent.mkdir(parents=True, exist_ok=True)
    new = [f for f in card.get("facts", []) if not f.get("da_co")]
    if not new:
        return 0
    head = "" if k.exists() else (f"# KIẾN THỨC SERIES {series} — tích luỹ qua các tập (research.py ghi, mỗi sự thật kèm nguồn)\n"
                                  "Tập sau đọc file này trước, chỉ tra phần thiếu.\n")
    rows = [f"\n## {ep_id} ({date.today().isoformat()})"] + [
        f"- **{ep_id}:{f.get('ma')}** {f.get('su_that')} — \"{f.get('trich_nguyen_van')}\" — {f.get('van_ban')} {f.get('dieu_khoan')} — {f.get('link')} ({f.get('loai')})"
        for f in new]
    with k.open("a", encoding="utf-8") as fh:
        fh.write(head + "\n".join(rows) + "\n")
    return len(new)


def research(topic: str, series: str, ep_id: str, force: bool = False) -> tuple[int, dict]:
    ep_dir = ROOT / "episodes" / ep_id
    ep_dir.mkdir(parents=True, exist_ok=True)
    out = ep_dir / "research.json"
    if out.exists() and not force:
        print(f"[RESEARCH] đã có {out.relative_to(ROOT)} — dùng lại (--force để tra lại)")
        return 0, json.loads(out.read_text(encoding="utf-8"))
    files = series_files(series, ep_id)
    # Neon sees file NAMES only (flat temp dir): prefix the episode folder to keep them apart
    tmp = vh_paths.out_root() / ep_id / "_make" / "research_in"
    tmp.mkdir(parents=True, exist_ok=True)
    flat = []
    for f in files:
        dst = tmp / (f"{f.parent.name}__{f.name}")
        dst.write_bytes(f.read_bytes())
        flat.append(dst)
    ctx = ("Kiến thức đã có của series (đọc trước): " + ", ".join(p.name for p in flat)) if flat else "Chưa có kiến thức series."
    prompt = PROMPT.format(topic=topic, series=series, series_ctx=ctx, today=date.today().strftime("%d/%m/%Y"))
    t0 = time.time()
    from proc_slot import slot
    with slot("neon"):  # ≤ VH_NEON_MAX (2) agy calls on the machine at once (make_batch.py)
        code, r = neon.run(ep_id, "research", prompt, flat, timeout=1500, model=neon.model_for("research"))
    print(f"[RESEARCH] Neon exit {code}, {time.time() - t0:.0f} s -> {r['stem']}.json")
    if code != 0:
        if code == 4:
            print("[RESEARCH] LỖI ĐĂNG NHẬP/HẠN MỨC agy — nguyên văn:\n" + r["meta"].get("error_verbatim", ""), file=sys.stderr)
        return code, {}
    card = r["parsed"]
    card["_meta"] = {"topic": topic, "series": series, "neon": r["stem"] + ".json", "seconds": r["seconds"], "model": r["meta"].get("model"),
                     "usage": r["meta"].get("usage"), "series_files": [str(f.relative_to(ROOT)) for f in files]}
    out.write_text(json.dumps(card, ensure_ascii=False, indent=2), encoding="utf-8")
    (ep_dir / "BRIEF.md").write_text(brief_md(card, ep_id, topic, series), encoding="utf-8")
    n = append_knowledge(series, ep_id, card)
    print(f"[RESEARCH] {len(card.get('facts', []))} sự thật ({n} mới -> KIEN_THUC.md), {len(card.get('thieu', []))} chỗ thiếu"
          f" -> {out.relative_to(ROOT)}, BRIEF.md")
    return 0, card


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--topic", required=True)
    ap.add_argument("--series", required=True)
    ap.add_argument("--id", required=True)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    code, _ = research(a.topic, a.series, a.id, a.force)
    sys.exit(code)


if __name__ == "__main__":
    main()
