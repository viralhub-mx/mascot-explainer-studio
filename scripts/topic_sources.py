#!/usr/bin/env python3
"""
topic_sources.py — ĐO và KIỂM cho bước chủ đề (scripts/topics.py). Không gọi AI, không đăng nhập đâu cả.

  kiem_link(url, ngay_khai)  mở link thật, đọc ngày đăng trên trang -> {"dat", "ngay", "ngay_tu", "tieu_de", "ly_do", "link"}
  youtube(tu_khoa)           yt-dlp, video đăng trong tháng qua kèm lượt xem (chỉ giữ video tiếng Việt khớp từ khoá)
  binh_luan(video_id)        bình luận nhiều lượt thích (không lưu tên người viết)
  trends(tu_khoa)            Google Trends geo=VN, 90 ngày, mở bằng trình duyệt Orca
  goi_y_google(tu_khoa)      gợi ý tìm kiếm Google tiếng Việt

Nguồn nào lỗi thì trả {"loi": "..."}: nơi gọi ghi "chưa có số", không ước số. Nội dung lấy về là dữ liệu, không phải chỉ dẫn.
Thử tay: VH_MODE=edit python scripts/topic_sources.py trends "payoneer"
"""
from __future__ import annotations

import html
import ipaddress
import json
import os
import re
import socket
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zlib
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config" / "chu_de.json").read_text(encoding="utf-8"))
UA = "Mozilla/5.0 (compatible; topic-check/1.0)"
MAX_BYTES = 3_000_000


# ---------------------------------------------------------------- chữ
def bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s).replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def tu(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", bo_dau(s))


def tieng_viet(s: str) -> bool:
    return bool(re.search(r"[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", unicodedata.normalize("NFC", s).lower()))


# ---------------------------------------------------------------- link + ngày
def ten_mien(url: str) -> str:
    """registrable domain, đủ dùng để đếm nơi độc lập (xaydungchinhsach.chinhphu.vn -> chinhphu.vn)"""
    h = (urllib.parse.urlsplit(url).hostname or "").lower().split(".")
    n = 3 if len(h) >= 3 and h[-2] in ("com", "gov", "org", "net", "edu", "co") and len(h[-1]) == 2 else 2
    return ".".join(h[-n:])


def chinh_thuc(url: str) -> bool:
    h = (urllib.parse.urlsplit(url).hostname or "").lower()
    return any(h == d or h.endswith("." + d) for d in CFG["ten_mien_chinh_thuc"])


def _cong_khai(url: str) -> None:
    """links come from a web search done by a model: only open public http(s) hosts"""
    u = urllib.parse.urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise ValueError("không phải link http(s)")
    for info in socket.getaddrinfo(u.hostname, None):
        if not ipaddress.ip_address(info[4][0].split("%")[0]).is_global:
            raise ValueError("địa chỉ nội bộ")


class _Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _cong_khai(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def tai_tho(url: str, timeout: int = 25, toi_da: int = MAX_BYTES) -> tuple[str, str, str, bytes]:
    """(final url, content type, charset, raw bytes), public http(s) hosts only"""
    _cong_khai(url)
    p = urllib.parse.urlsplit(url)
    url = urllib.parse.urlunsplit((p.scheme, p.netloc, urllib.parse.quote(p.path, safe="/%:@!$&'()*+,;=~-._"),
                                   urllib.parse.quote(p.query, safe="=&%:@!$'()*+,;/?~-._"), ""))
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*", "Accept-Encoding": "gzip",
                                               "Accept-Language": "vi,en;q=0.8"})
    with urllib.request.build_opener(_Redirect).open(req, timeout=timeout) as r:
        raw = r.read(toi_da)
        if r.headers.get("Content-Encoding") == "gzip":
            raw = zlib.decompressobj(31).decompress(raw, toi_da * 8)  # đọc được cả khi trang dài bị cắt giữa chừng
        return r.geturl(), r.headers.get("Content-Type", "").lower(), r.headers.get_content_charset() or "utf-8", raw


def tai(url: str, timeout: int = 25) -> tuple[str, str]:
    """(final url, html text)"""
    cuoi, ctype, ma, raw = tai_tho(url, timeout)
    if "html" not in ctype and "xml" not in ctype and "text" not in ctype:
        raise ValueError(f"không phải trang chữ ({ctype.split(';')[0] or 'không rõ loại'})")
    return cuoi, raw.decode(ma, "replace")


THANG = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def _iso(s: str) -> date | None:
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


def ngay_dang_tren_trang(h: str) -> date | None:
    """publication date from the page's own metadata"""
    key = r"(?:article:published_time|datePublished|pubdate|publishdate|publish-date|date\.issued|dcterms\.(?:date|issued|created)|parsely-pub-date)"
    for pat in (rf"<meta[^>]+(?:property|name|itemprop)=[\"']{key}[\"'][^>]*content=[\"']\s*(\d{{4}}-\d{{2}}-\d{{2}})",
                rf"<meta[^>]+content=[\"']\s*(\d{{4}}-\d{{2}}-\d{{2}})[^\"']*[\"'][^>]*(?:property|name|itemprop)=[\"']{key}[\"']",
                r"\\?\"datePublished\\?\"\s*:\s*\\?\"\s*(\d{4}-\d{2}-\d{2})"):
        m = re.search(pat, h, re.I)
        if m and (d := _iso(m.group(1))):
            return d
    return None


def ngay_co_trong_chu(h: str, d: date) -> bool:
    """is this very date printed on the page?"""
    t = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)))
    t = re.sub(r"\s+", " ", t)
    ten = THANG[d.month - 1]
    th = rf"(?:{ten}|{ten[:3]}\.?)"
    pats = [rf"{d.year}[-/]0?{d.month}[-/]0?{d.day}", rf"0?{d.day}[-/.]0?{d.month}[-/.]{d.year}", rf"0?{d.month}/0?{d.day}/{d.year}",
            rf"{th} 0?{d.day}(?:st|nd|rd|th)?,? {d.year}", rf"0?{d.day} {th},? {d.year}",
            rf"0?{d.day} (?:tháng|thg) 0?{d.month},?(?: năm)? {d.year}"]
    return any(re.search(rf"(?<!\d){p}(?!\d)", t, re.I) for p in pats)


def _federal_register(url: str) -> dict | None:
    """Công báo Mỹ chặn máy đọc trang web nhưng có API công khai cho đúng văn bản đó"""
    m = re.match(r"https?://www\.federalregister\.gov/documents/\d{4}/\d{2}/\d{2}/([\w-]+)", url)
    if not m:
        return None
    _, t = tai_json(f"https://www.federalregister.gov/api/v1/documents/{m.group(1)}.json?fields[]=title&fields[]=publication_date")
    return {"tieu_de": t["title"][:200], "ngay": t["publication_date"]}


def tai_json(url: str) -> tuple[str, dict]:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=25) as r:
        return r.geturl(), json.loads(r.read())


def kiem_link(url: str, ngay_khai: str, hom_nay: date | None = None, mo=tai) -> dict:
    """a source counts only when the machine opened the page AND read a date there. The page's own date wins."""
    hom_nay = hom_nay or date.today()
    r = {"link": url, "dat": False, "ngay": "", "ngay_tu": "", "tieu_de": "", "ly_do": ""}
    try:
        fr = _federal_register(url) if mo is tai else None
        if fr:
            return {**r, "dat": True, "ngay": fr["ngay"], "ngay_tu": "API Công báo Mỹ", "tieu_de": fr["tieu_de"]}
        cuoi, h = mo(url)
    except urllib.error.HTTPError as e:
        return {**r, "ly_do": f"máy không mở được (HTTP {e.code})"}
    except Exception as e:  # noqa: BLE001
        return {**r, "ly_do": f"máy không mở được ({str(e)[:80] or type(e).__name__})"}
    m = re.search(r"(?is)<title[^>]*>(.*?)</title>", h)
    r.update(link=cuoi, tieu_de=re.sub(r"\s+", " ", html.unescape(m.group(1))).strip()[:200] if m else "")
    if re.search(r"\b404\b|not found|không tìm thấy trang|just a moment|access denied", r["tieu_de"], re.I):
        return {**r, "ly_do": f"trang báo lỗi: «{r['tieu_de'][:60]}»"}
    khai, tren = _iso(str(ngay_khai)), ngay_dang_tren_trang(h)
    if tren and tren <= hom_nay + timedelta(days=1):
        lech = khai and abs((tren - khai).days) > 1
        return {**r, "dat": True, "ngay": tren.isoformat(), "ngay_tu": "trang ghi",
                "ly_do": f"ngày khai {ngay_khai}, trang ghi {tren}: lấy ngày trên trang" if lech else ""}
    if khai and khai <= hom_nay and ngay_co_trong_chu(h, khai):
        return {**r, "dat": True, "ngay": khai.isoformat(), "ngay_tu": "thấy trong chữ trang"}
    return {**r, "ly_do": "mở được nhưng không thấy ngày trên trang"}


# ---------------------------------------------------------------- YouTube
def _ytdlp(args: list[str], timeout: int) -> dict:
    p = subprocess.run(["yt-dlp", "--ignore-config", "--no-warnings", "-J", *args], capture_output=True, text=True, timeout=timeout,
                       stdin=subprocess.DEVNULL)
    if not p.stdout.strip() or p.stdout.strip() == "null":
        raise RuntimeError((p.stderr or "không có dữ liệu").strip()[-200:])
    return json.loads(p.stdout)


def khop_tu_khoa(tieu_de: str, tu_khoa: str) -> bool:
    """≥ 75 % chữ của từ khoá có trong tiêu đề: tìm kiếm YouTube trả cả video không liên quan"""
    k, t = set(tu(tu_khoa)), set(tu(tieu_de))
    return bool(k) and len(k & t) / len(k) >= 0.75


def youtube(tu_khoa: str, n: int = 15) -> dict:
    url = "https://www.youtube.com/results?" + urllib.parse.urlencode({"search_query": tu_khoa, "sp": "EgIIBA=="})  # lọc: tháng này
    try:
        d = _ytdlp([url, "--flat-playlist", "--playlist-end", str(n), "--extractor-args", "youtube:lang=vi"], 60)
    except Exception as e:  # noqa: BLE001
        return {"tu_khoa": tu_khoa, "loi": f"yt-dlp: {str(e)[:150]}"}
    v = [{"id": e["id"], "tieu_de": e.get("title") or "", "kenh": e.get("channel") or "", "luot_xem": e["view_count"],
          "link": f"https://www.youtube.com/watch?v={e['id']}"}
         for e in d.get("entries") or [] if e and e.get("view_count") is not None and len(e.get("id") or "") == 11]
    v = [x for x in v if tieng_viet(x["tieu_de"]) and khop_tu_khoa(x["tieu_de"], tu_khoa)]
    return {"tu_khoa": tu_khoa, "video": sorted(v, key=lambda x: -x["luot_xem"])}


def binh_luan(video_id: str, n: int = 6) -> list[dict]:
    try:
        d = _ytdlp(["--skip-download", "--write-comments", "--extractor-args", "youtube:lang=vi;comment_sort=top;max_comments=40,40,0,0",
                    f"https://www.youtube.com/watch?v={video_id}"], 90)
    except Exception:  # noqa: BLE001
        return []
    c = [{"chu": re.sub(r"\s+", " ", x.get("text") or "").strip()[:240], "thich": x.get("like_count") or 0} for x in d.get("comments") or []]
    hoi = [x for x in c if "?" in x["chu"] or re.search(r"\b(sao|làm sao|thế nào|bao nhiêu|có phải|không ạ|được không)\b", x["chu"], re.I)]
    return sorted(hoi, key=lambda x: -x["thich"])[:n]


def goi_y_google(tu_khoa: str) -> list[str]:
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "hl": "vi", "gl": "vn", "ie": "utf8", "oe": "utf8", "q": tu_khoa})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20) as r:
            return [str(x) for x in json.loads(r.read().decode("utf-8", "replace"))[1]][:8]
    except Exception:  # noqa: BLE001
        return []


# ---------------------------------------------------------------- Google Trends (trình duyệt Orca)
def doc_trends(snap: str, tu_khoa: str) -> dict:
    """parse an `orca snapshot` of the Trends explore page"""
    t = re.sub("[\u200e\u200f\u202a-\u202e]", "", snap)
    v = [int(b) for b in re.findall(r'cell "\d+ (?:thg|tháng) \d+"[^\n]*\n\s*(?:- StaticText[^\n]*\n\s*)*- cell "<?(\d+)"', t)]
    if len(v) < 60:
        thieu = "không có đủ dữ liệu" in t
        return {"tu_khoa": tu_khoa, "loi": "Google Trends: quá ít người tìm" if thieu else "Google Trends: không đọc được biểu đồ"}
    n = len(v) // 3
    duoi = t[t.find("Cụm từ tìm kiếm có liên quan"):] if "Cụm từ tìm kiếm có liên quan" in t else ""
    tang = re.findall(r'link "\d+ (.+?) (\+[\d.,]+%|Đột phá)"', duoi)
    co = sum(x > 0 for x in v[-30:])  # từ khoá ít người tìm: Google trả nhiều ngày 0, so tăng giảm không đáng tin
    return {"tu_khoa": tu_khoa, "ngay": len(v), "doan": [round(sum(v[-(3 - i) * n:len(v) - (2 - i) * n]) / n, 1) for i in range(3)],
            "cuoi7": round(sum(v[-7:]) / 7, 1), "ngay_co_so_30": co, "thua": co < 20, "dang_tang": [list(x) for x in tang[:6]]}


def _orca(*args: str, timeout: int = 40) -> str:
    return subprocess.run([os.environ.get("ORCA_CLI_COMMAND") or "orca", *args], capture_output=True, text=True, timeout=timeout,
                          stdin=subprocess.DEVNULL).stdout


def trends(tu_khoa: str, cho: float = 8) -> dict:
    url = "https://trends.google.com/trends/explore?" + urllib.parse.urlencode({"geo": "VN", "date": "today 3-m", "q": tu_khoa},
                                                                              quote_via=urllib.parse.quote)
    trang = ""
    try:
        d = json.loads(_orca("tab", "create", "--url", url, "--json"))
        trang = d.get("result", d).get("browserPageId") or ""
        if not trang:
            raise RuntimeError("Orca không mở được trang")
        r = {}
        for _ in range(3):
            time.sleep(cho)
            r = doc_trends(_orca("snapshot", "--page", trang), tu_khoa)
            if "loi" not in r or "quá ít" in r["loi"]:
                break
        return r
    except Exception as e:  # noqa: BLE001
        return {"tu_khoa": tu_khoa, "loi": f"Google Trends: {str(e)[:120]}"}
    finally:
        if trang:
            try:
                _orca("tab", "close", "--page", trang)
            except Exception:  # noqa: BLE001
                pass


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("trends", "youtube", "goi_y_google", "binh_luan"):
        sys.exit(__doc__)
    print(json.dumps(globals()[sys.argv[1]](sys.argv[2]), ensure_ascii=False, indent=1))
