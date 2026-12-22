#!/usr/bin/env python3
"""
topics.py — BƯỚC CHỦ ĐỀ (Đợt 3, Sếp duyệt 20/12/2026). Chạy TRƯỚC bước viết, lệnh riêng; dừng chờ Sếp duyệt.

  VH_MODE=run .venv/bin/python scripts/topics.py [--series bh] [--hours 24] [--min 10] [--pick 3]

1. Neon (mức Med, neon.model_for("topics") — biến VH_NEON_MODEL_TOPICS) tìm tin ecom quốc tế trong 24 giờ qua (ít tin thì
   nới 48–72 giờ, hoặc chủ đề kiến thức nền), trả ≥ 10 chủ đề; mỗi chủ đề ≥ 2 link nguồn + ngày đăng, ưu tiên nguồn chính
   thức (sàn, IRS, cơ quan thuế). Neon được xem danh sách tập đã làm (episodes/ + outputs/) để loại chủ đề trùng.
2. Máy lọc: bỏ chủ đề < 2 nguồn có link + ngày, bỏ chủ đề Neon tự đánh dấu trùng tập cũ.
3. Opus (`claude -p --model opus --effort medium`, không công cụ) chọn 3 và viết: Tóm tắt · Vì sao nên chọn · Caption
   (≤ 5 hashtag đúng chủ đề, không bịa "hot"). Link nguồn lấy NGUYÊN từ kết quả Neon theo số thứ tự (Opus không gõ link).
Ra: outputs/_topics/<YYYYMMDD-HHMMSS>/
  CHU_DE.md     bản đọc cho Sếp: 3 chủ đề chọn + danh sách thô ≥ 10 chủ đề + thời gian/chi phí
  topics.txt    dòng `<episode_id> | <chủ đề>` cho make_batch.py (Sếp xoá dòng không duyệt / sửa id)
  topics.json   toàn bộ dữ liệu (thô, đã lọc, chọn, thời gian, chi phí)
Sau khi Sếp duyệt: `make_batch.py --batch <lô> --series <series> --khuon v6 --topics outputs/_topics/<ts>/topics.txt`
  -> mỗi tập chạy nghiên cứu + viết + C0 rồi dừng (--until c0) chờ Sếp duyệt kịch bản.
Thoát: 0 xong · 3 Neon không trả JSON · 4 lỗi đăng nhập/hạn mức agy (báo Sếp, không lách) · 5 lỗi agy khác
       · 6 lọc xong còn < số chủ đề cần chọn · 7 Opus lỗi
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

sys.path.insert(0, str(Path(__file__).resolve().parent))
import neon  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OPUS_TIMEOUT = 900

AUDIENCE = ("người Việt làm ecom quốc tế (Amazon, Etsy, Shopify, TikTok Shop US, POD, dropship), doanh nghiệp xuyên biên giới, "
            "game/app, SaaS, doanh nghiệp kinh doanh quốc tế. Ví dụ, sàn, tiền theo Mỹ (USD). KHÔNG làm chủ đề Shopee / "
            "TikTok Shop Việt Nam / thị trường nội địa Việt Nam")

NEON_PROMPT = """Bạn là BIÊN TẬP VIÊN TIN cho kênh video ngắn "Kiến thức Ecom" (Facebook Reels 45–60 giây, linh vật cú luật sư,
có nhóm hỏi đáp miễn phí về thuế và LLC Mỹ). Hôm nay: {today}.
Khán giả: {audience}.

Việc của bạn: TÌM WEB tin ecom quốc tế đăng trong {hours} giờ qua (tính tới {today}) hợp khán giả trên: thay đổi chính sách /
phí / luật của Amazon, Etsy, Shopify, TikTok Shop US, eBay, Walmart Marketplace, PayPal, Stripe, Payoneer, Wise; thuế Mỹ cho người
bán (IRS, sales tax, 1099-K, LLC, BOI/FinCEN, W-8BEN, thuế quan / de minimis, hải quan CBP); app store (Apple, Google Play) với
game/app; SaaS; thanh toán, quảng cáo, chống gian lận. Ưu tiên NGUỒN CHÍNH THỨC: trang sàn (sellercentral, sell.amazon.com,
etsy.com/news, shopify.com/news, seller-us.tiktok.com), IRS.gov, Treasury, FinCEN, CBP, USTR, Federal Register, cơ quan thuế các
bang; báo lớn (Reuters, AP, Bloomberg, CNBC, WSJ) và trang ngành (Marketplace Pulse, Modern Retail, eMarketer) làm nguồn thứ 2.

Luật:
1. Cần ÍT NHẤT {min} chủ đề khác nhau. Nếu tin {hours} giờ không đủ, nới ra 48–72 giờ; vẫn thiếu thì thêm chủ đề KIẾN THỨC NỀN
   (vd LLC Mỹ là gì, 1099-K, sales tax nexus) có nguồn chính thức. Ghi rõ "loai": "tin_moi" hoặc "kien_thuc_nen".
2. MỖI chủ đề ≥ 2 nguồn, mỗi nguồn có link thật đã mở được + ngày đăng (YYYY-MM-DD; trang không ghi ngày thì ghi ngày cập nhật
   trên trang và "ngay_la": "cap_nhat"). KHÔNG bịa link, KHÔNG bịa ngày. Không đủ 2 nguồn -> bỏ chủ đề đó.
3. LOẠI chủ đề trùng các tập đã làm (file DA_LAM.md trong thư mục làm việc). Nghi trùng -> ghi vào "trung_tap" (id tập).
4. Viết tiếng Việt đời thường; tên riêng/thuật ngữ giữ tiếng Anh và giải thích ngắn.

Trả về JSON:
{{"ngay_tim": "{today}", "khung_gio_da_dung": "24h|48-72h|co_kien_thuc_nen",
 "chu_de": [{{"stt": 1, "ten": "...", "loai": "tin_moi|kien_thuc_nen", "tom_tat": "2–3 câu: chuyện gì, ai bị ảnh hưởng, từ khi nào",
            "anh_huong_ai": ["Amazon seller", "..."], "con_so_chinh": "con số có nguồn (nếu có)",
            "nguon": [{{"tieu_de": "...", "don_vi": "IRS|Amazon|Reuters|...", "chinh_thuc": true, "link": "https://...",
                       "ngay_dang": "YYYY-MM-DD", "ngay_la": "dang|cap_nhat"}}],
            "trung_tap": ""}}]}}
"""

OPUS_PROMPT = """Bạn là BIÊN TẬP chọn chủ đề cho kênh video ngắn "Kiến thức Ecom" (Facebook Reels 45–60 giây, linh vật cú luật sư;
CTA cuối mỗi video mời vào nhóm ở bình luận để được hỏi đáp miễn phí về thuế, LLC Mỹ).
Khán giả: {audience}.
Các tập đã làm (không chọn chủ đề trùng): {done}

Dưới đây là {n} chủ đề do người tìm tin (Neon) đưa, kèm nguồn đã kiểm có link + ngày. Chọn ĐÚNG {pick} chủ đề tốt nhất để làm
video tiếp theo. Tiêu chí: ảnh hưởng thật tới tiền/tài khoản của khán giả; mới và có nguồn chính thức; giải thích được cho
người mới trong 50 giây; có con số/hạn chót cụ thể làm hook; nối được sang hỏi đáp thuế / LLC Mỹ; 3 chủ đề khác nhau rõ.

Với mỗi chủ đề chọn, viết:
- "stt": số thứ tự trong danh sách (để máy lấy NGUYÊN nguồn; bạn KHÔNG gõ link).
- "chu_de": tên chủ đề tiếng Việt, ngắn, rõ (≤ 14 từ).
- "tom_tat": 2–3 câu, đời thường, chỉ dùng thông tin trong danh sách (không thêm số).
- "vi_sao_chon": 2–3 câu: ai bị ảnh hưởng, vì sao đáng làm bây giờ, góc hook gợi ý.
- "caption": caption Facebook 1–3 câu + TỐI ĐA 5 hashtag đúng chủ đề (không dùng #hot, #trending, #viral, không nói "hot"
  hay "gây bão" khi nguồn không nói thế; không bịa số).
Trả về DUY NHẤT một khối JSON: {{"chon": [{{"stt": 1, "chu_de": "...", "tom_tat": "...", "vi_sao_chon": "...", "caption": "..."}}]}}

DANH SÁCH:
{items}
"""


def done_episodes() -> list[dict]:
    """episodes already made / in progress: episodes/<id>/ and outputs/<id>/ (id + topic line from BRIEF.md / title)"""
    out, seen = [], set()
    for base in (ROOT / "episodes", ROOT / "outputs", vh_paths.out_root()):
        for d in sorted(base.iterdir()) if base.is_dir() else []:
            if not d.is_dir() or d.name.startswith(("_", ".", "zz_")) or d.name in seen or d.name in ("episodes", "mascot_v2", "plan_series"):
                continue
            seen.add(d.name)
            parts = []
            ep_d = ROOT / "episodes" / d.name
            b = ep_d / "BRIEF.md"
            if b.exists():  # "- Chủ đề: ..." line, else the "## Chủ đề" paragraph, else the first lines
                bt = b.read_text(encoding="utf-8")
                m = re.search(r"^- Chủ đề:\s*(.+)$", bt, re.M) or re.search(r"^## Chủ đề\s*\n+(.+)$", bt, re.M)
                parts.append(m.group(1).strip() if m else " ".join(ln.strip("#- ") for ln in bt.splitlines()[:4]))
            ej = ep_d / "episode.json"
            if ej.exists():
                try:
                    ti = json.loads(ej.read_text(encoding="utf-8-sig")).get("title", "")
                    parts += [f"tiêu đề video: {ti}"] if ti else []
                except Exception:  # noqa: BLE001
                    pass
            out.append({"id": d.name, "chu_de": " · ".join(parts)[:400]})
    from anti_repeat import all_fingerprints, log_tay
    for f in all_fingerprints() + log_tay():  # workspace sạch: tập dựng ở nơi khác chỉ còn dấu vân tay trong kho chung
        if f.get("id") and f["id"] not in seen:
            seen.add(f["id"])
            out.append({"id": f["id"], "chu_de": f["id"].replace("_", " ")})
    return out


def good_sources(t: dict) -> list[dict]:
    return [s for s in t.get("nguon") or [] if str(s.get("link", "")).startswith("http")
            and re.match(r"\d{4}-\d{2}-\d{2}$", str(s.get("ngay_dang", "")))]


def filter_topics(raw: list[dict]) -> tuple[list[dict], list[dict]]:
    keep, dropped = [], []
    for t in raw:
        src = good_sources(t)
        links = {s["link"].split("#")[0].rstrip("/") for s in src}
        why = []
        if len(links) < 2:
            why.append(f"chỉ {len(links)} nguồn có link + ngày")
        if str(t.get("trung_tap") or "").strip():
            why.append(f"trùng tập {t['trung_tap']}")
        if why:
            dropped.append({**t, "ly_do_loai": "; ".join(why)})
        else:
            keep.append({**t, "nguon": src})
    return keep, dropped


def call_opus(prompt: str, out_dir: Path) -> tuple[dict | None, dict]:
    cmd = ["claude", "-p", "--model", "opus", "--effort", "medium", "--output-format", "json", "--tools", "",
           "--no-session-persistence"]
    (out_dir / "opus.prompt.md").write_text(prompt, encoding="utf-8")
    t0 = time.time()
    try:
        p = subprocess.run(cmd, input=prompt, cwd=out_dir, capture_output=True, text=True, timeout=OPUS_TIMEOUT)
    except subprocess.TimeoutExpired:
        return None, {"sec": round(time.time() - t0), "error": f"quá {OPUS_TIMEOUT} s"}
    (out_dir / "opus.out.json").write_text(p.stdout or "", encoding="utf-8")
    info = {"sec": round(time.time() - t0), "rc": p.returncode}
    try:
        res = json.loads(p.stdout)
    except Exception:  # noqa: BLE001
        info["error"] = ((p.stdout or "")[-800:] + (p.stderr or "")[-800:]).strip()
        return None, info
    info.update({"usd": res.get("total_cost_usd"), "turns": res.get("num_turns"), "is_error": res.get("is_error")})
    return neon.extract_json(res.get("result", "")), info


def caption_issues(cap: str) -> list[str]:
    tags = re.findall(r"#\w+", cap)
    out = []
    if len(tags) > 5:
        out.append(f"{len(tags)} hashtag > 5")
    if re.search(r"#?(hot|trending|viral)\b|gây bão", cap, re.I):
        out.append("có chữ hot/trending/viral/gây bão")
    return out


def next_ids(series: str, n: int) -> list[str]:
    nums = [int(m.group(1)) for e in done_episodes() if (m := re.match(rf"{series}(\d+)", e["id"]))]
    start = max(nums, default=0) + 1
    return [f"{series}{start + i:02d}" for i in range(n)]


def slug(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    return "_".join(re.findall(r"[a-z0-9]+", s)[:6])


def write_md(path: Path, data: dict):
    L = [f"# CHỦ ĐỀ ĐỀ XUẤT — {data['ngay']} (chờ Sếp duyệt)", "",
         f"- Tìm tin: Neon `{data['neon']['model']}` · khung giờ đã dùng: {data['neon'].get('khung_gio')} · "
         f"{data['neon']['sec']:.0f} s",
         f"- Chọn + viết: Claude Opus (effort medium) · {data['opus'].get('sec', 0):.0f} s · ~${data['opus'].get('usd') or 0:.2f}",
         f"- Thô {len(data['raw'])} chủ đề → sau lọc (≥ 2 link + ngày, không trùng tập cũ) {len(data['kept'])} → chọn {len(data['picked'])}",
         f"- Duyệt xong: sửa/xoá dòng trong `topics.txt` cạnh file này rồi chạy "
         f"`VH_MODE=run .venv/bin/python scripts/make_batch.py --batch <lô> --series {data['series']} --khuon v6 --topics {data['topics_txt']}`",
         ""]
    for i, p in enumerate(data["picked"], 1):
        t = p["_raw"]
        L += [f"## {i}. {p['chu_de']}", f"`{p['id']}` · {t.get('loai', '')}", "",
              f"**Tóm tắt:** {p['tom_tat']}", "", f"**Vì sao nên chọn:** {p['vi_sao_chon']}", "", "**Nguồn:**"]
        L += [f"- [{s.get('tieu_de') or s['link']}]({s['link']}) — {s.get('don_vi', '')}{' (chính thức)' if s.get('chinh_thuc') else ''}"
              f" · {'cập nhật' if s.get('ngay_la') == 'cap_nhat' else 'đăng'} {s['ngay_dang']}" for s in t["nguon"]]
        L += ["", "**Caption:**", "", "> " + p["caption"].replace("\n", "\n> ")]
        if p.get("canh_bao"):
            L += ["", f"⚠️ {'; '.join(p['canh_bao'])}"]
        L.append("")
    L += ["---", "", f"## Danh sách thô ({len(data['raw'])} chủ đề Neon tìm)", ""]
    kept_ids = {t.get("stt") for t in data["kept"]}
    for t in data["raw"]:
        src = "; ".join(f"[{s.get('don_vi') or 'link'} {s.get('ngay_dang', '?')}]({s.get('link')})" for s in t.get("nguon") or [])
        drop = next((d["ly_do_loai"] for d in data["dropped"] if d.get("stt") == t.get("stt")), "")
        L.append(f"{t.get('stt')}. **{t.get('ten')}** ({t.get('loai', '')}) — {t.get('tom_tat', '')} — {src}"
                 + ("" if t.get("stt") in kept_ids else f" — **loại:** {drop}"))
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--series", default="tnt", help="tiền tố id tập đề xuất (mặc định tnt)")
    ap.add_argument("--hours", type=int, default=24)
    ap.add_argument("--min", type=int, default=10, help="số chủ đề thô tối thiểu")
    ap.add_argument("--pick", type=int, default=3)
    ap.add_argument("--neon-json", type=Path, help="dùng lại kết quả Neon đã có (bỏ qua bước tìm)")
    a = ap.parse_args()
    if not os.environ.get("VH_MODE"):
        sys.exit("[TOPICS] thiếu VH_MODE (run | edit) — xem ~/.claude/CLAUDE.md")
    t_all = time.time()
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = vh_paths.out_root() / "_topics" / ts
    out_dir.mkdir(parents=True, exist_ok=True)
    done = done_episodes()
    da_lam = out_dir / "DA_LAM.md"
    da_lam.write_text("# Các tập đã làm / đang làm (KHÔNG đề xuất chủ đề trùng)\n" +
                      "\n".join(f"- {d['id']}: {d['chu_de']}" for d in done) + "\n", encoding="utf-8")
    today = datetime.now().strftime("%Y-%m-%d")
    model = neon.model_for("topics")

    # 1 Neon finds ≥ min topics
    if a.neon_json:
        found, nsec, nstem = json.loads(a.neon_json.read_text(encoding="utf-8")), 0.0, str(a.neon_json)
    else:
        from proc_slot import slot
        prompt = NEON_PROMPT.format(today=today, audience=AUDIENCE, hours=a.hours, min=a.min)
        print(f"[TOPICS] Neon {model} tìm ≥ {a.min} chủ đề ({a.hours} giờ)…", flush=True)
        with slot("neon"):
            code, r = neon.run("_topics", "topics", prompt, [da_lam], timeout=1800, model=model)
        nsec, nstem = r["seconds"], r["stem"]
        print(f"[TOPICS] Neon exit {code}, {nsec:.0f} s -> {nstem}.json", flush=True)
        if code:
            if code in (4, 5):
                print("[TOPICS] agy lỗi — nguyên văn:\n" + r["meta"].get("error_verbatim", ""), file=sys.stderr)
            sys.exit(code)
        found = r["parsed"]
    raw = found.get("chu_de", []) if isinstance(found, dict) else []
    for i, t in enumerate(raw, 1):
        t.setdefault("stt", i)
    kept, dropped = filter_topics(raw)
    print(f"[TOPICS] thô {len(raw)} · giữ {len(kept)} · loại {len(dropped)}", flush=True)
    if len(raw) < a.min:
        print(f"[TOPICS] CẢNH BÁO: Neon chỉ đưa {len(raw)} < {a.min} chủ đề", flush=True)
    if len(kept) < a.pick:
        (out_dir / "topics.json").write_text(json.dumps({"raw": raw, "dropped": dropped}, ensure_ascii=False, indent=1), encoding="utf-8")
        sys.exit(f"[TOPICS] sau lọc còn {len(kept)} < {a.pick} chủ đề — xem {out_dir / 'topics.json'}")

    # 2 Opus picks 3 (links come from Neon by number, never typed by Opus)
    items = "\n".join(f"{t['stt']}. {t.get('ten')} [{t.get('loai', '')}] — {t.get('tom_tat', '')} — ảnh hưởng: "
                      f"{', '.join(t.get('anh_huong_ai') or [])} — số chính: {t.get('con_so_chinh') or '-'} — nguồn: "
                      + "; ".join(f"{s.get('don_vi')} {s.get('ngay_dang')}{' (chính thức)' if s.get('chinh_thuc') else ''}"
                                  for s in t["nguon"]) for t in kept)
    done_txt = "; ".join(f"{d['id']} ({d['chu_de'][:80]})" for d in done)
    print(f"[TOPICS] Opus (effort medium) chọn {a.pick}…", flush=True)
    picked_raw, oinfo = call_opus(OPUS_PROMPT.format(audience=AUDIENCE, done=done_txt, n=len(kept), pick=a.pick, items=items), out_dir)
    print(f"[TOPICS] Opus {oinfo}", flush=True)
    by_stt = {t["stt"]: t for t in kept}
    picked = []
    for p in (picked_raw or {}).get("chon", []) if isinstance(picked_raw, dict) else []:
        t = by_stt.get(p.get("stt"))
        if not t or any(q["stt"] == t["stt"] for q in picked):
            continue
        picked.append({**p, "stt": t["stt"], "_raw": t, "canh_bao": caption_issues(p.get("caption", ""))})
    if len(picked) < a.pick:
        (out_dir / "topics.json").write_text(json.dumps({"raw": raw, "kept": kept, "opus": oinfo, "opus_parsed": picked_raw},
                                                        ensure_ascii=False, indent=1), encoding="utf-8")
        sys.exit(f"[TOPICS] Opus không trả đủ {a.pick} chủ đề hợp lệ (xem {out_dir}/opus.out.json)")
    for p, eid in zip(picked, next_ids(a.series, len(picked))):
        p["id"] = f"{eid}_{slug(p['chu_de'])}"
    topics_txt = out_dir / "topics.txt"
    topics_txt.write_text("# Sếp duyệt: giữ dòng muốn làm (sửa id/chủ đề nếu cần), xoá dòng không làm\n" + "\n".join(
        f"{p['id']} | {p['chu_de'].rstrip()}{'' if p['chu_de'].rstrip()[-1:] in '.?!' else '.'} {p['tom_tat']} Nguồn: " + ", ".join(s["link"] for s in p["_raw"]["nguon"])
        for p in picked) + "\n", encoding="utf-8")
    data = {"ngay": today, "series": a.series, "topics_txt": str(topics_txt.relative_to(ROOT)),
            "neon": {"model": model, "sec": nsec, "file": nstem + ".json", "khung_gio": (found or {}).get("khung_gio_da_dung")},
            "opus": oinfo, "raw": raw, "kept": kept, "dropped": dropped, "picked": picked,
            "total_sec": round(time.time() - t_all, 1)}
    (out_dir / "topics.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    write_md(out_dir / "CHU_DE.md", data)
    print(f"[TOPICS] xong {data['total_sec']:.0f} s · Neon {nsec:.0f} s · Opus {oinfo.get('sec')} s ~${oinfo.get('usd') or 0:.2f}"
          f"\n[TOPICS] {out_dir / 'CHU_DE.md'}\n[TOPICS] {topics_txt}")


if __name__ == "__main__":
    main()
