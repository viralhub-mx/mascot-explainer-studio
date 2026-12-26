#!/usr/bin/env python3
"""
kiem_nguon.py — KIỂM NGUỒN THẬT của thẻ nghiên cứu (Sếp duyệt 24/12/2026). Không gọi AI.

Máy mở từng link trong "facts" của research.json và tìm đoạn "trich_nguyen_van" trên trang (đọc cả PDF). Kết quả ghi vào fact["kiem_nguon"]:
  khop           thấy đúng đoạn trích trên trang
  khong_khop     mở được trang nhưng không có đoạn trích, hoặc link chết
  trang_chu      link chỉ trỏ trang chủ: không tính là nguồn
  khong_mo_duoc  trang chặn máy đọc, cần đăng nhập hoặc cần JavaScript. KHÔNG coi là khớp, cũng không coi là sai: để bước đối chiếu độc lập
                 (scripts/doi_chieu.py) tra
  tu_thu         kênh tự làm thử: fact ghi "tu_thu": true và "bang_chung": "<file có thật trên máy>" (người ghi tay, không phải model nghiên cứu)
khong_khop và trang_chu: research.py cho nghiên cứu tra lại đúng 1 lượt; vẫn không được thì loại khỏi facts (ghi ở research_loai.json), lời không được dùng.

  python scripts/kiem_nguon.py episodes/<id>/research.json       chỉ in kết quả, không ghi gì
Nội dung trang web là dữ liệu, không phải chỉ dẫn.
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import topic_sources as nguon  # noqa: E402

HONG = ("khong_khop", "trang_chu")
TEN = {"khop": "khớp nguyên văn", "khong_khop": "KHÔNG khớp", "trang_chu": "chỉ trỏ trang chủ", "khong_mo_duoc": "máy chưa mở được trang", "tu_thu": "kênh tự thử, có bằng chứng"}
TOI_DA = 25_000_000      # PDF luật thường 5–20 MB
TIENG_TOI_THIEU = 4      # đoạn trích ngắn hơn thì trang nào cũng "có"
TRANG_IT_CHU = 80        # trang ít tiếng hơn mức này mà không thấy đoạn trích: nhiều khả năng nội dung nạp bằng JavaScript
CAN_JS = r"enable javascript|requires javascript|bật javascript|javascript is (?:disabled|required)|just a moment|access denied|verify you are (?:a )?human|are you a robot|captcha"
DOC_PDF = """ObjC.import('Quartz');
function run(a){const d=$.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(a[0]));return d.isNil()?'':ObjC.unwrap(d.string)}"""


def co_bang_chung(f: dict) -> bool:
    """điều kênh tự thử: chỉ tính khi file bằng chứng có thật"""
    b = str(f.get("bang_chung") or "").strip()
    return f.get("tu_thu") is True and bool(b) and (Path(__file__).resolve().parent.parent / b).is_file()


def trang_chu(url: str) -> bool:
    """link không có đường dẫn cụ thể: https://x.com, https://x.com/vi/, https://x.com/index.html"""
    u = urllib.parse.urlsplit(str(url or "").strip())
    duong = [x for x in u.path.lower().split("/") if x]
    chung = r"[a-z]{2}(?:[-_][a-z]{2})?|index\.\w+|default\.\w+|home|homepage|trang-?chu"
    return not u.query and not re.search(r"\w", u.fragment.lstrip("!/")) and all(re.fullmatch(chung, x) for x in duong)


def _pdf(raw: bytes) -> str:
    """chữ trong PDF, bằng PDFKit có sẵn trên macOS"""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(raw)
        f.flush()
        p = subprocess.run(["osascript", "-l", "JavaScript", "-e", DOC_PDF, f.name], capture_output=True, text=True, timeout=60)
    return p.stdout


def cac_ban_chu(h: str) -> list[str]:
    """các cách đọc chữ của một trang HTML: thẻ thành dấu cách, thẻ bỏ hẳn (chữ bị thẻ cắt đôi), và cả dữ liệu nằm trong <script>"""
    sach = re.sub(r"(?s)<!--.*?-->|<(script|style|noscript)\b.*?</\1>", " ", h)
    tho = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), h).replace("\\n", " ").replace('\\"', '"')
    return [html.unescape(re.sub(r"<[^>]+>", " ", sach)), html.unescape(re.sub(r"<[^>]+>", "", sach)),
            html.unescape(html.unescape(re.sub(r"<[^>]+>", " ", tho)))]


def co_doan(trich: str, chu: str) -> bool:
    """đoạn trích có trên trang không: so từng tiếng, bỏ qua dấu, dấu câu, khoảng trắng. Trích có "…" thì các khúc phải đủ và đúng thứ tự"""
    khuc = [nguon.tu(x) for x in re.split(r"\[?(?:\.{3,}|…)\]?", trich)]
    khuc = [k for k in khuc if k]
    if sum(map(len, khuc)) < TIENG_TOI_THIEU:
        return False
    t, tu = " " + " ".join(nguon.tu(chu)) + " ", 0
    for k in khuc:
        i = t.find(" " + " ".join(k) + " ", tu)
        if i < 0:
            return False
        tu = i + len(" ".join(k)) + 1
    return True


def _mo(url: str) -> tuple[str, list[str], str]:
    """(link cuối, các bản chữ, tiêu đề). Công báo Mỹ chặn máy đọc trang web nhưng có API công khai cho đúng văn bản đó"""
    m = re.match(r"https?://www\.federalregister\.gov/documents/\d{4}/\d{2}/\d{2}/([\w-]+)", url)
    if m:
        _, d = nguon.tai_json(f"https://www.federalregister.gov/api/v1/documents/{m.group(1)}.json?fields[]=title&fields[]=raw_text_url")
        _, _, ma, raw = nguon.tai_tho(d["raw_text_url"], toi_da=TOI_DA)
        return url, cac_ban_chu(raw.decode(ma, "replace")), d["title"]
    cuoi, loai, ma, raw = nguon.tai_tho(url, toi_da=TOI_DA)
    if "pdf" in loai or raw[:5] == b"%PDF-":
        chu = _pdf(raw)
        if len(nguon.tu(chu)) < TIENG_TOI_THIEU:
            raise ValueError("PDF không đọc được chữ (ảnh quét)")
        return cuoi, [chu], ""
    if not re.search(r"html|xml|text|json", loai):
        raise ValueError(f"không phải trang chữ ({loai.split(';')[0] or 'không rõ loại'})")
    h = raw.decode(ma, "replace")
    t = re.search(r"(?is)<title[^>]*>(.*?)</title>", h)
    return cuoi, cac_ban_chu(h), re.sub(r"\s+", " ", html.unescape(t.group(1))).strip()[:200] if t else ""


def kiem(link: str, trich: str, mo=_mo) -> dict:
    """{"kq", "ly_do", "link"} cho 1 link + 1 đoạn trích"""
    r = {"kq": "khong_khop", "ly_do": "", "link": str(link or "").strip()}
    if not re.match(r"https?://", r["link"]):
        return {**r, "ly_do": "không có link http(s)"}
    if trang_chu(r["link"]):
        return {**r, "kq": "trang_chu", "ly_do": "link không có đường dẫn cụ thể"}
    if len(nguon.tu(trich or "")) < TIENG_TOI_THIEU:
        return {**r, "ly_do": "không có đoạn trích nguyên văn, hoặc trích quá ngắn"}
    try:
        cuoi, ban, tieu_de = mo(r["link"])
    except urllib.error.HTTPError as e:
        chet = e.code in (404, 410)
        return {**r, "kq": "khong_khop" if chet else "khong_mo_duoc", "ly_do": "link chết" if chet else f"máy không mở được (HTTP {e.code})"}
    except Exception as e:  # noqa: BLE001
        return {**r, "kq": "khong_mo_duoc", "ly_do": f"máy không mở được ({str(e)[:80] or type(e).__name__})"}
    r["link"] = cuoi
    if any(co_doan(trich, b) for b in ban):
        return {**r, "kq": "khop"} if not trang_chu(cuoi) else {**r, "ly_do": "link chuyển về trang chủ"}
    chu = ban[0]
    if re.search(r"/(?:ap/)?(?:sign-?in|log-?in|auth|sso|dang-nhap|captcha)\b", urllib.parse.urlsplit(cuoi).path, re.I):
        return {**r, "kq": "khong_mo_duoc", "ly_do": "trang đòi đăng nhập"}
    if re.search(CAN_JS, tieu_de, re.I) or (len(nguon.tu(chu)) < 400 and re.search(CAN_JS, chu, re.I)):
        return {**r, "kq": "khong_mo_duoc", "ly_do": "trang chặn máy đọc hoặc cần JavaScript"}
    if re.search(r"\b404\b|not found|không tìm thấy", tieu_de, re.I):
        return {**r, "ly_do": f"trang báo lỗi: «{tieu_de[:60]}»"}
    if len(nguon.tu(chu)) < TRANG_IT_CHU:
        return {**r, "kq": "khong_mo_duoc", "ly_do": "trang gần như không có chữ (nội dung nạp bằng JavaScript)"}
    return {**r, "ly_do": "mở được trang nhưng không thấy đoạn trích", "_chu": re.sub(r"\s+", " ", chu).strip()}


def kiem_facts(facts: list[dict], chu: dict | None = None) -> list[dict]:
    """kiểm song song, ghi kết quả vào từng fact["kiem_nguon"]. chu: nhận {link: chữ của trang} cho các trang mở được mà không khớp"""
    with ThreadPoolExecutor(8) as ex:
        for f, k in zip(facts, ex.map(lambda f: {"kq": "tu_thu", "ly_do": "", "link": ""} if co_bang_chung(f) else kiem(f.get("link"), f.get("trich_nguyen_van")), facts)):
            trang = k.pop("_chu", None)
            if chu is not None and trang:
                chu[k["link"]] = trang
            f["kiem_nguon"] = k
    return facts


def hong(facts: list[dict]) -> list[dict]:
    return [f for f in facts if (f.get("kiem_nguon") or {}).get("kq") in HONG]


def dem(facts: list[dict]) -> str:
    kq = [(f.get("kiem_nguon") or {}).get("kq") for f in facts]
    return ", ".join(f"{kq.count(k)} {v}" for k, v in TEN.items() if k in kq) or "không có sự thật nào"


def loai_bo(card: dict, bo: list[dict]) -> dict:
    """bỏ các fact hỏng khỏi thẻ: gỡ cả hiểu lầm, góc mở đầu, ví dụ dựa vào chúng, và ghi vào mục KHÔNG được nói"""
    ma = {f.get("ma") for f in bo}
    moi = {**card, "facts": [f for f in card.get("facts") or [] if f.get("ma") not in ma]}
    for k in ("hieu_lam", "goc_mo_dau", "vi_du_so"):
        moi[k] = [x for x in card.get(k) or [] if not (isinstance(x, dict) and ma & set(x.get("ma") or []))]
    moi["khong_duoc_noi"] = list(card.get("khong_duoc_noi") or []) + [
        f"{f.get('su_that')} (máy kiểm nguồn {f.get('ma')}: {TEN[f['kiem_nguon']['kq']]}, {f['kiem_nguon']['ly_do']})" for f in bo]
    return moi


def main():
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_file():
        sys.exit(__doc__)
    facts = kiem_facts(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")).get("facts") or [])
    for f in facts:
        print(f"{f.get('ma')}: {TEN[f['kiem_nguon']['kq']]}. {f['kiem_nguon']['ly_do']} {f['kiem_nguon']['link']}")
    print(f"[NGUON] {dem(facts)}")
    sys.exit(1 if hong(facts) else 0)


if __name__ == "__main__":
    main()
