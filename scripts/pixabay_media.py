#!/usr/bin/env python3
"""
pixabay_media.py — REAL pictures for image slots (Sếp 18/12/2026: "thiếu ảnh thực tế"; 20/12/2026: "ảnh minh
hoạ phải chân thực, rõ ràng" + "tải Pixabay mất ~21 phút").

Thứ tự nguồn cho 1 ô ảnh (Sếp chốt 20/12/2026):
  0. Câu nhắc tên sàn, ứng dụng, công cụ, cơ quan (config/noi_chinh_thuc.json) hoặc ô khai "loai": "man_hinh" | "anh_chup":
     "webSrc" (mục 3a) lên TRƯỚC, không được mới xuống các nguồn dưới (27/12/2026)
  1. KHO ẢNH SẴN     assets/LIBRARY.json (asset_library.find_for_slot; bỏ ảnh đã dùng 10 tập gần, bỏ ảnh AI)
  2. ẢNH KHO MIỄN PHÍ Pixabay (PIXABAY_API_KEY) + Pexels (PEXELS_API_KEY — thiếu khoá thì bỏ qua êm), tìm song song
  3. NGUỒN THẬT TRÊN MẠNG
       a. "webSrc": ảnh từ trang chính thức / logo thật / ảnh chụp giao diện thật do người viết tìm — bắt buộc ghi
          "license" (vd "logo thương hiệu — dùng để gọi tên (nominative use)", "ảnh chụp giao diện công khai")
       b. Wikimedia Commons (không cần khoá) — CHỈ CC0 / CC BY (đúng sources_policy trong assets/LIBRARY.json; không BY-SA,
          ND, NC, GFDL, "public domain" chung chung), ghi tác giả + giấy phép; CC BY phải ghi nguồn ở caption (Khâu 6)
  4. "fallbackSrc" (ảnh AI đã duyệt) rồi mới tới gen_image.py vẽ bằng 9router (prompt hướng ảnh chụp thật).
Mỗi ảnh ứng viên (mọi nguồn) đều qua nhìn AI trên ĐÚNG phần cắt vào ô (vật chính rõ, trọn, khớp ý câu = test Che Chữ;
không rõ mặt người / chữ / thứ bị cấm) — rồi vẫn qua kiểm ảnh trong ô (image_check.py / G8) như cũ. Nguồn + giấy phép ghi vào
episodes/<id>/credits.json.

In episode.json:
    "image": {"pixabay": "calculator receipt desk", "pixabayAlt": ["..."], "aspect": "16:10",
              "meaning": "...", "subject": "...", "forbid": ["chữ tiếng Anh"],
              "webSrc": {"url": "https://…/image.png", "page": "https://…", "author": "…", "license": "…"},   # tuỳ chọn
              "wikimedia": "search words" | false,                                                          # tuỳ chọn
              "src": "episodes/<id>/px_may_tinh.jpg"}          # tuỳ chọn: suy ra từ từ khoá khi thiếu

Tốc độ (đo thật: 857 s + 400 s cho 8 ô mà 0 ảnh qua): trước đây mỗi ô chạy NỐI TIẾP, mỗi từ khoá tải NỐI TIẾP tới 40 ảnh xem
trước, chờ đủ 8 lượt nhìn AI (timeout 120 s), và KHÔNG nhớ gì — dry_fix đổi tỉ lệ ô là tìm + nhìn lại từ đầu rồi vẫn trượt.
Giờ: các nhóm từ khoá chạy song song (VH_IMG_PAR, mặc định 4), ảnh xem trước tải song song (timeout 8 s), nhìn AI theo lô
4 ảnh và dừng ngay khi có ảnh qua (tối đa VH_VISION_PAR lượt nhìn cùng lúc), timeout ngắn hơn; bộ đệm outputs/_cache/:
kết quả tìm (7 ngày), byte ảnh, phán quyết nhìn AI, và "nhóm từ khoá này đã trượt hết" (lần sau bỏ qua thẳng sang nguồn
kế; nhớ VH_IMG_NOHIT_TTL_H giờ, mặc định 24; khoá theo subject + từ khoá chính; --force hoặc VH_IMG_RETRY=1 để thử lại); trần thời gian cả khâu VH_IMG_BUDGET_SEC (mặc định 900 s: đo thật 6 ảnh 464 s, Gemini tối đa 2 lượt cùng lúc) — hết giờ thì ô
còn lại chuyển sang nguồn kế (không ghi "đã trượt"). VH_NO_CACHE=1 tắt mọi bộ đệm.

Keys: PIXABAY_API_KEY / PEXELS_API_KEY from the environment, else keys.local.json, else $VH_HOME/config/secrets.env
(read, never printed). Licences: https://pixabay.com/service/license-summary/ · https://www.pexels.com/license/ ·
Commons: per file (recorded).

Usage: python scripts/pixabay_media.py episodes/<id>/episode.json [--force] [--dry-run]
"""
from __future__ import annotations

import argparse
import colorsys
import hashlib
import html
import io
import json
import os
import re
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from subject_rule import main_subject  # noqa: E402  luật "subject" 1 vật chính (Sếp duyệt 20/12/2026)
import doi_model as DM  # noqa: E402  bảng model, tự sang dự phòng
import vh_cache  # noqa: E402
import vh_paths  # noqa: E402
from bang_so import BS  # noqa: E402
import noi_chinh_thuc  # noqa: E402  câu nhắc tên sàn, ứng dụng, cơ quan -> trang chính thức trước

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "remotion-app"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh) MascotExplainerStudio/1.0"}  # Pixabay's CDN refuses Python's default UA
LICENSE = {"license": "Pixabay Content License", "license_url": "https://pixabay.com/service/license-summary/"}
PEXELS_LICENSE = {"license": "Pexels License", "license_url": "https://www.pexels.com/license/"}
PEOPLE = {"people", "person", "woman", "man", "women", "men", "girl", "boy", "child", "children", "kid", "hand", "hands",
          "finger", "fingers", "face", "portrait", "businessman", "businesswoman", "human", "lady", "baby", "model", "couple", "team"}
TAY = {"hand", "hands", "finger", "fingers"}
MAT = {"face", "faces", "facial", "portrait", "portraits", "selfie", "headshot", "smile", "smiling"}  # tag nói thẳng là chụp mặt
KHONG_MAT = TAY | {"back", "behind", "silhouette", "arm", "arms"}
# Sếp chốt 27/12/2026: ảnh thật có bàn tay, hoặc người không rõ mặt (nhìn từ sau lưng, cắt trên vai) thì được; thấy rõ mặt vẫn cấm.
# Ảnh AI vẫn không vẽ người, không vẽ tay (hay sai ngón).
CAM_MAT = "người thấy rõ mặt"
_TEN_NGUOI = {"người", "có người", "người thật", "tay", "bàn tay", "ngón tay", "tay người", "mặt", "khuôn mặt", "mặt người", "người rõ mặt", CAM_MAT}
NGUOI_THAT = ("true CHỈ khi thấy rõ mặt người thật: nhìn ra mắt, mũi, miệng, kể cả mặt nghiêng, người ở hậu cảnh hay ảnh chân dung trên trang; false khi chỉ có bàn tay, cánh tay, "
              "người nhìn từ sau lưng, người bị cắt trên vai, mặt bị che hoặc nhoè không ra nét. Tay hay người không rõ mặt KHÔNG phải lý do để loại")
NGUOI_AI = "ảnh AI: true khi có người hoặc bất kỳ bộ phận cơ thể nào: tay, tóc, mặt"


def cam_nguoi(forbid, ai: bool = False) -> list[str]:
    """điều cấm về người theo luật hiện hành, thay cho "người", "bàn tay", "khuôn mặt" mà tập khai theo luật cũ; điều cấm khác giữ nguyên"""
    con = [x for x in forbid or [] if not all(t.strip().lower() in _TEN_NGUOI for t in re.split(r",|/| hoặc ", x))]
    return [*(["người", "bàn tay"] if ai else [CAM_MAT]), *con]


TEXTY = {"text", "sign", "letters", "letter", "words", "word", "logo", "typography", "font", "alphabet", "quote", "label", "signage"}

T_SEARCH, T_PREVIEW, T_WEB, T_LARGE = 12, 8, 20, 45
SEARCH_TTL = 7 * 86400
BATCH = 4  # candidates looked at per vision round (stop at the first round with a pass)
TOP = 8  # at most this many candidates per query reach the vision check
VISION_SEM = threading.Semaphore(int(os.environ.get("VH_VISION_PAR", "8")))
COMMONS_UA = {"User-Agent": "MascotExplainerStudio/1.0 (explainer-video image fetcher; python-urllib)"}  # Wikimedia UA policy
COMMONS_LOCK = threading.Lock()  # every wikimedia.org request: one at a time, >= 1 s apart (bursts got HTTP 429)
_commons_last = [0.0]


def _key(name: str = "PIXABAY_API_KEY") -> str:
    k = os.environ.get(name, "").strip()
    if k:
        return k
    lk = ROOT / "keys.local.json"
    if lk.exists():
        try:
            k = str(json.loads(lk.read_text(encoding="utf-8-sig")).get(name, "")).strip()
        except Exception:
            k = ""
        if k:
            return k
    env = vh_paths.vh_home() / "config" / "secrets.env"
    try:
        for line in env.read_text(encoding="utf-8").splitlines():
            m = re.match(rf"\s*(?:export\s+)?{name}\s*=\s*['\"]?([^'\"\s#]+)", line)
            if m:
                return m.group(1)
    except OSError:
        pass
    return ""


def slug(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:40] or "anh"


def default_src(ep_id: str, spec: dict) -> str:
    asp = str(spec.get("aspect", "16:9")).replace(":", "x")
    if spec.get("pixabay"):
        return f"episodes/{ep_id}/px_{slug(spec['pixabay'])}_{asp}.jpg"
    url = (spec.get("webSrc") or {}).get("url", "")
    name = slug(Path(urllib.parse.urlparse(url).path).stem or url)
    return f"episodes/{ep_id}/web_{name}_{asp}.jpg"


def is_real(spec: dict) -> bool:
    """slot that asks for a real picture (stock words or an official web image)"""
    return bool(spec.get("pixabay") or (spec.get("webSrc") or {}).get("url"))


def words_of(spec: dict) -> str:
    return spec.get("pixabay") or "web:" + spec["webSrc"]["url"]


def fill_src(ep: dict) -> dict:
    """give every real-picture slot without "src" its derived path (compose / gen_image / slots call this)."""
    for spec in iter_specs(ep):
        if is_real(spec) and not spec.get("src"):
            spec["src"] = default_src(ep["id"], spec)
    return ep


def iter_specs(ep: dict, with_sentence: bool = False):
    for seg in ep["segments"]:
        for ph in seg["phrases"]:
            for card in (ph.get("cards") or []) + (ph.get("addCards") or []):
                for spec in [card.get("image")] + [(card.get(sd) or {}).get("image") for sd in ("left", "mid", "right", "before", "after", "tu", "den")] + \
                        [it.get("image") for it in card.get("items") or [] if isinstance(it, dict)]:
                    if spec:
                        yield (spec, ph["text"]) if with_sentence else spec


# ---------------------------------------------------------------- network + caches
def _get(url: str, timeout=T_SEARCH, cache: bool = False, headers: dict | None = None) -> bytes:
    p = vh_cache.DIR / "img_bytes" / (hashlib.sha1(url.encode()).hexdigest()[:24] + ".bin")
    if cache and vh_cache.enabled() and p.exists():
        return p.read_bytes()
    wm = "wikimedia.org" in url
    if headers is None:
        headers = COMMONS_UA if wm else UA
    if wm:  # Wikimedia rate-limits bursts (HTTP 429): one request at a time, >= 1 s apart, one retry after 3 s
        data = None
        for attempt in range(2):
            with COMMONS_LOCK:
                time.sleep(max(0.0, 1.0 - (time.time() - _commons_last[0])))
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
                        data = r.read()
                except urllib.error.HTTPError as e:
                    if e.code != 429 or attempt:
                        raise
                finally:
                    _commons_last[0] = time.time()
            if data is not None:
                break
            time.sleep(3)
        if data is None:
            raise OSError("wikimedia 429")
    else:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
            data = r.read()
    if cache:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(f".{threading.get_ident()}.tmp")
        tmp.write_bytes(data)
        tmp.replace(p)
    return data


def _cached_search(ns: str, parts: tuple, fetch) -> list[dict]:
    k = vh_cache.key(*parts)
    hit = vh_cache.get(ns, k)
    if hit and time.time() - hit.get("at", 0) < SEARCH_TTL:
        return hit["hits"]
    hits = fetch()
    if hits is not None:
        vh_cache.put(ns, k, {"at": time.time(), "hits": hits})
    return hits or []


def search(query: str, aspect: float = 0.0, lang: str = "en", key: str = "") -> list[dict]:
    """Pixabay photos for the words (no orientation filter — crop loss is scored instead; r2)."""
    if not key:
        return []

    def fetch():
        params = {"key": key, "q": query[:100], "image_type": "photo", "safesearch": "true", "per_page": 40, "lang": lang}
        try:
            hits = json.loads(_get("https://pixabay.com/api/?" + urllib.parse.urlencode(params)).decode("utf-8")).get("hits", [])
        except Exception as e:  # never echo the URL (it carries the key)
            print(f"[PHOTO] pixabay search {query!r} failed: {type(e).__name__} {getattr(e, 'code', '')}")
            return None
        for h in hits:
            h["provider"] = "pixabay"
        return hits
    return _cached_search("px_search", ("pixabay", query, lang), fetch)


def search_pexels(query: str, key: str) -> list[dict]:
    if not key:
        return []

    def fetch():
        url = "https://api.pexels.com/v1/search?" + urllib.parse.urlencode({"query": query[:100], "per_page": 30})
        try:
            data = json.loads(_get(url, headers={"Authorization": key, **UA}).decode("utf-8"))
        except Exception as e:
            print(f"[PHOTO] pexels search {query!r} failed: {type(e).__name__} {getattr(e, 'code', '')}")
            return None
        out = []
        for p in data.get("photos", []):
            src = p.get("src") or {}
            out.append({"provider": "pexels", "id": f"pexels:{p['id']}", "pageURL": p.get("url"), "user": p.get("photographer"),
                        "tags": p.get("alt") or "", "previewURL": src.get("small") or src.get("tiny"),
                        "webformatURL": src.get("large") or src.get("medium"), "largeImageURL": src.get("large2x") or src.get("original"),
                        "imageWidth": p.get("width") or 1, "imageHeight": p.get("height") or 1, **PEXELS_LICENSE})
        return out
    return _cached_search("px_search", ("pexels", query), fetch)


def _commons_license_ok(name: str) -> bool:
    """sources_policy in assets/LIBRARY.json (Sếp duyệt 18/12/2026): Commons ONLY CC0 or CC BY — never CC BY-SA / ND / NC,
    GFDL, or files marked only 'public domain' (often 'in the US' only)"""
    n = re.sub(r"\s+", " ", name.lower().replace("-", " ")).strip()
    return n == "cc0" or n.startswith("cc0 ") or bool(re.fullmatch(r"cc by( \d(\.\d)?)?( [a-z]{2,3})?", n))


def search_commons(query: str) -> list[dict]:
    """Wikimedia Commons bitmaps for the words, only CC0 / CC BY (see _commons_license_ok)."""
    def fetch():
        params = {"action": "query", "format": "json", "generator": "search", "gsrsearch": f"{query[:100]} filetype:bitmap",
                  "gsrnamespace": 6, "gsrlimit": 20, "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime",
                  "iiurlwidth": 1280, "iiextmetadatafilter": "LicenseShortName|LicenseUrl|Artist|ImageDescription"}
        url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
        try:
            data = json.loads(_get(url).decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"[PHOTO] commons search {query!r} failed: {type(e).__name__} {getattr(e, 'code', '')}")
            return None
        out = []
        pages = sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
        for pg in pages:
            ii = (pg.get("imageinfo") or [{}])[0]
            md = ii.get("extmetadata") or {}
            lic = (md.get("LicenseShortName") or {}).get("value", "")
            if not ii.get("thumburl") or ii.get("mime") not in ("image/jpeg", "image/png", "image/webp") or not _commons_license_ok(lic):
                continue
            artist = re.sub(r"<[^>]+>", "", html.unescape((md.get("Artist") or {}).get("value", ""))).strip()
            desc = re.sub(r"<[^>]+>", " ", html.unescape((md.get("ImageDescription") or {}).get("value", ""))).strip()
            thumb = ii["thumburl"]
            out.append({"provider": "commons", "id": f"commons:{pg.get('title')}", "pageURL": ii.get("descriptionurl"),
                        "user": artist[:120] or None, "tags": (pg.get("title", "") + " " + desc)[:300],
                        # Wikimedia serves only standard thumb widths (320 -> HTTP 400; 330 ok)
                        "previewURL": thumb.replace("/1280px-", "/330px-"), "webformatURL": thumb, "largeImageURL": thumb,
                        "imageWidth": ii.get("width") or 1, "imageHeight": ii.get("height") or 1, "license": lic,
                        "license_url": (md.get("LicenseUrl") or {}).get("value"), "attribution_required": "cc0" not in lic.lower()})
        return out
    return _cached_search("px_search", ("commons", query), fetch)


# ---------------------------------------------------------------- scoring + vision
def tone_score(img) -> float:
    """0..1: light, softly saturated, warm (cream / terracotta) photos score high."""
    import numpy as np
    a = np.asarray(img.convert("RGB").resize((48, 48)), dtype=np.float32) / 255.0
    flat = a.reshape(-1, 3)
    hsv = np.array([colorsys.rgb_to_hsv(*p) for p in flat])
    h, s, v = hsv[:, 0] * 360, hsv[:, 1], hsv[:, 2]
    warm = float(np.mean(((h < 55) | (h > 340)) & (s > 0.08)))  # orange / beige / wood
    neutral = float(np.mean(s < 0.12))  # white / cream background counts as on-palette
    bright = float(np.mean(v))
    sat = float(np.mean(s))
    cold = float(np.mean((h > 170) & (h < 290) & (s > 0.25)))  # strong blue / purple clashes with the palette
    sc = 0.45 * min(1.0, warm + 0.5 * neutral) + 0.3 * (1 - min(1, abs(bright - 0.72) * 2.2)) + 0.25 * (1 - min(1, abs(sat - 0.28) * 2.5))
    return max(0.0, sc - 0.6 * cold)


# 22/12/2026: bản đồ, quả địa cầu, cờ, đường biên giới bị CẤM ở mọi tập, kể cả ảnh AI (nhạy cảm với người xem Việt: Pixabay #7510104 hiện một
# phần Biển Đông). Ảnh lộ thời cũ: năm khác năm nay, logo đã đổi (Twitter chim xanh #292988), lịch năm cũ (#1867752).
BAN_DO = {"globe", "globes", "map", "maps", "atlas", "atlases", "flag", "flags", "border", "borders", "frontier", "cartography", "geography",
          "continent", "continents", "earth", "worldmap"}
BAN_DO_VI = ("bản đồ", "địa cầu", "lá cờ", "quốc kỳ", "cờ các nước", "biên giới")
ANH_LOAI = {"7510104", "292988", "1867752"}  # ảnh đã bị loại đích danh: không bao giờ lấy lại
THOI_CU = {"twitter", "tweet", "google+", "vine", "myspace", "blackberry"}


def cam_ban_do(*chu) -> str | None:
    """chữ mô tả ảnh (tags, vật chính, từ khoá, ý) có nhắc bản đồ / địa cầu / cờ / biên giới không -> trả về chữ phạm"""
    s = " ".join(str(c) for c in chu if c).lower()
    return next((w for w in re.findall(r"[a-z+]+", s) if w in BAN_DO), None) or next((w for w in BAN_DO_VI if w in s), None)


def thoi_cu(*chu, nam: int | None = None) -> str | None:
    """tags có năm khác năm nay hoặc tên mạng / máy đã đổi logo"""
    s = " ".join(str(c) for c in chu if c).lower()
    nam = nam or time.localtime().tm_year
    return next((y for y in re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", s) if int(y) != nam), None) or next((w for w in re.findall(r"[a-z+]+", s) if w in THOI_CU), None)


def banned(hit: dict, forbid: list[str], cham: str | None = None) -> str | None:
    if str(hit.get("id")).split(":")[-1] in ANH_LOAI and hit.get("provider", "pixabay") in ("pixabay", "library"):
        return "loai"
    if cam_ban_do(hit.get("tags")):
        return "map"
    if cham == "mat_thuong" and thoi_cu(hit.get("tags")):
        return "old"
    if cham == "mat_thuong" and re.search(r"\bai[ -]generated\b", f"{hit.get('tags', '')} {hit.get('page_url', '')}".lower()):
        return "ai"  # kho ảnh có cả ảnh do AI vẽ: không được tính là ảnh thật
    tags = {t.strip().lower() for t in str(hit.get("tags", "")).split(",")}
    words = {w for t in tags for w in re.split(r"[\s.;:()]+", t) if w}
    fb = " ".join(forbid).lower()
    if any(x in fb for x in ("người", "bàn tay", "tay", "mặt người")) and (tags | words) & MAT:
        return "people"  # chỉ loại theo tag khi tag nói thẳng là mặt; còn lại để máy nhìn quyết
    if any(x in fb for x in ("chữ", "logo")) and (tags | words) & TEXTY:
        return "text"
    return None


VISION_Q = """Bạn là người kiểm ảnh KHÓ TÍNH cho video giải thích (khán giả Việt Nam). Ảnh đính kèm là ĐÚNG phần sẽ hiện trong ô.
Câu thoại: "{sentence}"
Ý ảnh phải thể hiện: {meaning}
VẬT CHÍNH bắt buộc: {subject}
Điều cấm: {forbid}
Chấm nghiêm: vật chính phải nhìn thấy ngay, nằm trọn (không bị cắt), là tâm điểm, chiếm phần lớn khung; đồ trang trí / nền
(hoa, lá, giấy, đạo cụ) không được nổi hơn vật chính; người xem nhìn 1 giây phải hiểu đúng ý câu. Ảnh đẹp nhưng lạc ý = LOẠI.
Trả lời JSON một dòng: {{"main_subject": true/false (vật chính đúng như yêu cầu, rõ, trọn, là tâm điểm), "matches": true/false (khớp ý câu), "people": true/false ({nguoi}), "text": true/false (có chữ/số/logo đọc được), "forbidden": true/false, "why": "<= 15 từ"}}"""


# 22/12/2026 (khuôn v6): bước tạo asset, máy chỉ loại cái SAI (lạc ý, rõ mặt người, chữ Anh to),
# không loại ảnh thật chỉ vì vật chính bị cắt mép tự nhiên. Bật bằng spec["cham"] == "mat_thuong"; tập cũ không khai -> chấm như cũ.
VISION_Q_NHE = """Bạn chọn ảnh thật minh hoạ cho video giải thích (khán giả Việt Nam). Ảnh đính kèm là ĐÚNG phần sẽ hiện trong ô.
Câu thoại: "{sentence}"
Ảnh cần cho thấy: {meaning} (vật chính: {subject})
Điều cấm: {forbid}
Người xem liếc 1 giây phải nhận ra ngay vật chính. Vật bị cắt mép tự nhiên hoặc có đồ vật khác bên cạnh vẫn ĐƯỢC.
LOẠI khi: không thấy vật chính, vật chính quá nhỏ hoặc mờ, ảnh dễ gây hiểu sang ý khác, có người rõ mặt.
Trả lời JSON một dòng: {{"main_subject": true/false (nhận ra ngay vật chính), "matches": true/false (hợp với câu, không gây hiểu sai), "people": true/false ({nguoi}), "text": true/false (có chữ tiếng Anh TO, nổi bật, đọc được ngay; chữ li ti hoặc số thì là false), "map": true/false (có bản đồ, quả địa cầu, lá cờ hoặc đường biên giới, dù chỉ một phần hay ở hậu cảnh), "old": true/false (lộ thời cũ, kể cả chữ nhỏ: thấy năm cụ thể khác {nam}, vd lịch hoặc giấy tờ ghi 2016; logo thương hiệu đã đổi, vd Twitter chim xanh; màn hình điện thoại hiện biểu tượng hoặc giao diện app đời cũ; laptop mở phần mềm hay dòng mã chung chung thì false), "forbidden": true/false, "why": "<= 15 từ"}}"""


def ket_luan_nhin(v: dict, spec: dict) -> bool:
    """phán quyết của máy nhìn -> nhận hay loại (tách riêng để kiểm được không cần mạng)"""
    fb = " ".join(spec.get("forbid") or []).lower()
    bad = (not v.get("matches")) or (not v.get("main_subject")) or v.get("forbidden") or v.get("people") or \
          (v.get("text") and ("chữ" in fb or "logo" in fb)) or v.get("map") or v.get("old")
    return not bad


CHUA_CHAM = "không nhận ảnh chưa chấm"  # có câu này trong lý do = máy nhìn lỗi, KHÔNG phải ảnh bị chê
VISION_ERRORS = [0]  # lượt nhìn lỗi (mạng, hết hạn mức) trong tiến trình này
_VERR_LOCK = threading.Lock()


def vision_ok(img, spec: dict, sentence: str = "", cache_id: str | None = None) -> tuple[bool, str]:
    """AI look at the CROPPED candidate: right meaning, no recognisable face (AI pictures: no people / hands at all), no readable text, nothing forbidden.
    Model lấy ở bước "kiem_anh" của config/model_buoc.json (doi_model.nhin). Không model nào nhìn được
    -> (False, ...): a picture nobody looked at is never taken (20/12/2026).
    cache_id (source url + crop) -> the verdict is remembered in outputs/_cache/px_vision/, theo model đã chấm."""
    q = (VISION_Q_NHE if spec.get("cham") == "mat_thuong" else VISION_Q).format(meaning=spec.get("meaning") or spec.get("pixabay") or "", forbid=", ".join(cam_nguoi(spec.get("forbid"), spec.get("ai"))), nguoi=NGUOI_AI if spec.get("ai") else NGUOI_THAT,
                        subject=main_subject(spec.get("subject") or "") or spec.get("meaning") or spec.get("pixabay") or "",
                        sentence=sentence or "(không có)", nam=time.localtime().tm_year)
    for m in DM.ma_nhin() if cache_id else []:
        v = vh_cache.get("px_vision", vh_cache.key(m, q, cache_id))
        if v:
            return v["ok"], v["why"] + " (nhớ)"
    try:
        with VISION_SEM:
            v = DM.nhin(q, [img], canh=(1280 if spec.get("cham") == "mat_thuong" else 768,), ten=str(spec.get("subject") or "")[:60])  # đủ to để đọc được năm in nhỏ trên lịch
        loi = v.get("error")
    except DM.DungModel as e:
        loi = str(e)
    if loi:
        # chưa nhìn được = KHÔNG nhận, không nhớ phán quyết, và nhóm từ khoá không bị ghi "đã trượt" (pick() xem VISION_ERRORS).
        with _VERR_LOCK:
            VISION_ERRORS[0] += 1
        return False, f"chưa nhìn được ({loi}) — {CHUA_CHAM}"
    ok, why = ket_luan_nhin(v, spec), str(v.get("why", ""))
    if not ok:  # ghi rõ loại vì mục nào, để người đọc nhật ký biết đổi từ khoá hướng nào
        ten = dict(map="bản đồ/cờ", old="lộ thời cũ", text="chữ to", people="ảnh AI có người hoặc tay" if spec.get("ai") else "rõ mặt người", forbidden="phạm điều cấm")
        cho = [n for k, n in ten.items() if v.get(k)] + [n for k, n in dict(main_subject="không rõ vật chính", matches="không khớp câu").items() if not v.get(k)]
        why = f"[{', '.join(cho)}] {why}"
    if cache_id:
        vh_cache.put("px_vision", vh_cache.key(v["_model"], q, cache_id), {"ok": ok, "why": why})
    return ok, why


def open_rgb(src):
    """path or bytes -> RGB image; transparent logos / UI PNGs go on white (convert("RGB") alone turns them black)"""
    from PIL import Image
    im = Image.open(io.BytesIO(src) if isinstance(src, (bytes, bytearray)) else src)
    if im.mode in ("RGBA", "LA", "P") and (im.mode != "P" or "transparency" in im.info):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.getchannel("A"))
        return bg
    return im.convert("RGB")


def crop_to(img, aspect: float, focus: str = "center"):
    w, h = img.size
    if w / h > aspect:  # too wide -> cut the sides
        nw = int(round(h * aspect))
        x = {"left": 0, "right": w - nw}.get(focus, (w - nw) // 2)
        return img.crop((x, 0, x + nw, h))
    nh = int(round(w / aspect))
    y = {"top": 0, "bottom": h - nh}.get(focus, (h - nh) // 2)
    return img.crop((0, y, w, y + nh))


def pad_to(img, aspect: float, margin: float = 0.06):
    """logos / UI shots ("webSrc"): never cut — centre them on white at the slot aspect with a small margin"""
    from PIL import Image
    w, h = img.size
    W, H = (w * (1 + 2 * margin), h * (1 + 2 * margin))
    if W / H < aspect:
        W = H * aspect
    else:
        H = W / aspect
    bg = Image.new("RGB", (round(W), round(H)), (255, 255, 255))
    bg.paste(img, ((round(W) - w) // 2, (round(H) - h) // 2))
    return bg


def fit(img, aspect: float, hit: dict, focus: str = "center"):
    return pad_to(img, aspect) if hit.get("provider") == "web" else crop_to(img, aspect, focus)


def warm_grade(img):
    """very light: 6 % cream overlay + 4 % less saturation, so stock photos sit in the paper palette."""
    from PIL import Image, ImageEnhance
    img = ImageEnhance.Color(img).enhance(0.96)
    return Image.blend(img, Image.new("RGB", img.size, (245, 241, 232)), 0.06)


# ---------------------------------------------------------------- picking (one group = all slots with the same words)
class Ctx:
    def __init__(self, ep_id: str, shapes: dict, sentences: dict, used: set, force: bool, budget: float):
        self.ep_id, self.shapes, self.sentences, self.used, self.force = ep_id, shapes, sentences, used, force
        self.deadline = time.time() + budget
        self.keys = {"pixabay": _key("PIXABAY_API_KEY"), "pexels": _key("PEXELS_API_KEY")}
        self.log_lock = threading.Lock()
        self.loi_nhin: set[str] = set()  # nhóm từ khoá có ảnh mà máy nhìn chưa chấm được

    def late(self) -> bool:
        return time.time() > self.deadline

    def log(self, msg: str):
        with self.log_lock:
            print(msg, flush=True)


def _screen(ctx: Ctx, spec: dict, words: str, cands: list[tuple], moi_dot: int = BATCH) -> list[tuple]:
    """vision check in rounds of moi_dot (BATCH) (parallel inside a round); stop after the first round that has a pass.
    Returns the passing candidates of that round in score order."""
    from PIL import Image
    shapes = sorted({min(ctx.shapes[words]), max(ctx.shapes[words])})

    def one(c):
        hit = c[1]
        try:
            if hit.get("_local"):
                im = open_rgb(hit["_local"])
            else:
                im = open_rgb(_get(hit["webformatURL"], timeout=T_WEB, cache=True))
        except Exception:
            return False, "download failed"
        whys = []
        for a_ in shapes:
            ok_, why_ = vision_ok(fit(im, a_, hit, spec.get("focus", "center")), spec, sentence=ctx.sentences.get(words, ""),
                                  cache_id=f"{hit.get('_local') or hit['webformatURL']}|{a_:.3f}|{spec.get('focus', 'center')}|{hit.get('provider')}")
            whys.append(f"{a_:.2f}: {why_}")
            if CHUA_CHAM in why_:
                ctx.loi_nhin.add(words)
            if not ok_:
                return False, " | ".join(whys)
        return True, " | ".join(whys)
    for i in range(0, len(cands), moi_dot):
        if ctx.late():
            break
        rnd = cands[i:i + moi_dot]
        with ThreadPoolExecutor(max_workers=len(rnd)) as ex:
            verdicts = list(ex.map(one, rnd))
        passed = []
        for c, (ok, why) in zip(rnd, verdicts):
            ctx.log(f"[PHOTO]   {c[1].get('provider', '?')} #{c[1]['id']} score {c[0]:.2f} {'OK' if ok else 'LOẠI'} {why}")
            if ok:
                passed.append(c)
        if passed:
            return passed
    return []


def de_lo_mat(hit: dict) -> bool:
    """tag nhắc người mà không nhắc tay hay góc sau lưng: nhiều khả năng thấy mặt"""
    w = set(re.findall(r"[a-z]+", str(hit.get("tags", "")).lower()))
    return bool(w & (PEOPLE - TAY)) and not w & KHONG_MAT


def _rank(ctx: Ctx, spec: dict, words: str, hits: list[dict], q: str) -> list[tuple]:
    """drop banned / already used hits, fetch previews in parallel, score rank + tone + crop loss; best TOP first"""
    from PIL import Image
    pool = [(rank, h) for rank, h in enumerate(hits) if (ctx.force or h["id"] not in ctx.used) and not banned(h, cam_nguoi(spec.get("forbid")), spec.get("cham"))]

    def prev(item):
        try:
            return Image.open(io.BytesIO(_get(item[1]["previewURL"], timeout=T_PREVIEW, cache=True)))
        except Exception:
            return None
    if pool and all(h.get("provider") == "commons" for _, h in pool):  # Commons: no preview burst (rate limit)
        pool = pool[:4]
        previews = [None] * len(pool)
    else:
        with ThreadPoolExecutor(max_workers=16) as ex:
            previews = list(ex.map(prev, pool))
    cands = []
    for (rank, hit), im in zip(pool, previews):
        if im is None and hit.get("provider") != "commons":
            continue
        r = hit["imageWidth"] / max(1, hit["imageHeight"])
        crop_keep = min(min(r, a_) / max(r, a_) for a_ in ctx.shapes[words])  # worst crop over all its slots
        score = 0.40 * (1 - rank / max(1, len(hits))) + 0.40 * (tone_score(im) if im is not None else 0.5) + 0.20 * crop_keep
        cands.append((score, hit, q))
    cands.sort(key=lambda x: (de_lo_mat(x[1]), -x[0]))  # ảnh dễ lộ mặt xếp sau, khỏi chiếm hết lượt nhìn
    return cands[:TOP]


_BO_CHU = set("a an the of on in with and to at for its it one from by no only into up down off is are".split())


def _goc_chu(s) -> set[str]:
    return {re.sub(r"(ing|es|s|ed)$", "", w) for w in re.findall(r"[a-z]+", str(s or "").lower())} - _BO_CHU


def trung_tag(hit: dict, q: str) -> float:
    """phần chữ của từ khoá có trong mô tả ảnh của kho. Đo 27/12/2026 trên 439 ảnh máy nhìn đã chấm: đoán đúng ảnh dùng được tốt hơn hẳn thứ tự tìm và tông màu (0,66 so với 0,54)"""
    w = _goc_chu(q)
    return len(w & _goc_chu(hit.get("tags"))) / max(1, len(w))


TO_HOI = """Ảnh đính kèm là một tờ ghép {n} ảnh ứng viên, mỗi ô có số ở góc trái trên. Cần chọn ảnh thật minh hoạ một câu trong video giải thích (khán giả Việt Nam).
Câu thoại: "{sentence}"
Ảnh cần cho thấy: {meaning} (vật chính: {subject})
Điều cấm: {forbid}
Chọn các ô mà người xem liếc 1 giây là nhận ra đúng vật chính và đúng ý câu, không thấy rõ mặt người, không bản đồ, cờ, chữ tiếng Anh to. Xếp ô hợp nhất trước, tối đa 4 ô. Không ô nào hợp thì để rỗng, đừng chọn cho có.
Trả lời JSON một dòng: {{"chon": [3, 7]}}"""


def _xem_to(ctx: "Ctx", spec: dict, words: str, cands: list[tuple]) -> list[tuple]:
    """một lượt nhìn cả tờ ghép ảnh nhỏ để xếp thứ tự; ảnh được chọn vẫn phải qua vision_ok từng ảnh như cũ. Máy nhìn lỗi thì giữ thứ tự lọc rẻ"""
    from PIL import Image, ImageDraw, ImageFont
    if len(cands) < 3:
        return cands
    a_, w = sum(ctx.shapes[words]) / len(ctx.shapes[words]), 320
    h, cot = round(w / a_), 4
    to, chu = Image.new("RGB", (cot * (w + 8), -(-len(cands) // cot) * (h + 8)), "#777"), ImageFont.load_default(34)
    for i, c in enumerate(cands):
        x, y = i % cot * (w + 8), i // cot * (h + 8)
        try:
            to.paste(fit(open_rgb(_get(c[1].get("webformatURL") or c[1]["previewURL"], timeout=T_WEB, cache=True)), a_, c[1], spec.get("focus", "center")).resize((w, h)), (x, y))
        except Exception:  # noqa: BLE001
            continue
        d = ImageDraw.Draw(to)
        d.rectangle([x, y, x + 52, y + 42], fill="black")
        d.text((x + 6, y), str(i + 1), fill="white", font=chu)
    q = TO_HOI.format(n=len(cands), sentence=ctx.sentences.get(words, "") or "(không có)", meaning=spec.get("meaning") or "", subject=main_subject(spec.get("subject") or "") or spec.get("meaning") or "",
                      forbid=", ".join(cam_nguoi(spec.get("forbid"))))
    try:
        with VISION_SEM:
            v = DM.nhin(q, [to], canh=(1400,), ten="to_ghep " + str(spec.get("subject") or "")[:50])
        chon = [cands[i - 1] for i in dict.fromkeys(v["chon"]) if isinstance(i, int) and 0 < i <= len(cands)]
    except (DM.DungModel, KeyError, TypeError):
        return cands
    ctx.log(f"[PHOTO] {words[:60]!r}: nhìn tờ ghép {len(cands)} ảnh, đáng xem kỹ {len(chon)}")
    return chon


def _pick_gon(ctx: "Ctx", spec: dict, words: str, web: bool = False) -> tuple[list[tuple], str]:
    """khuôn v6, cu_ke, cu_ga: gom ứng viên của MỌI từ khoá, lọc rẻ (điều cấm, chữ mô tả, tông màu, phần bị cắt), giữ tối đa anh.ung_vien_toi_da ảnh cho một ô rồi mới cho máy nhìn.
    Hết số đó mà không có ảnh qua thì thôi (ảnh AI, hoặc người viết đổi vật), không dò thêm từ khoá: từng có ô nhìn 33 ảnh.
    web: người viết có đưa ảnh trang chính thức mà chưa thử thì thử giữa hai kho"""
    qs = [spec["pixabay"], *spec.get("pixabayAlt", [])] if spec.get("pixabay") else []
    co_commons = spec.get("wikimedia", spec.get("pixabay"))
    con = int(BS["anh"]["ung_vien_toi_da"])
    stage = "không ảnh nào qua"
    for ten in ("stock", "commons"):
        if ten == "commons" and web and (ok := _trang_that(ctx, spec, words)):
            return ok, "web chính thức"
        ds = qs if ten == "stock" else ([str(spec["wikimedia"])] if spec.get("wikimedia") else qs[:2]) if co_commons else []
        if not ds or con <= 0 or ctx.late() or ten == "stock" and not (ctx.keys["pixabay"] or ctx.keys["pexels"]):
            continue
        nk = _nohit_key(spec, words, ctx.sentences.get(words, ""), f"gon-{ten}")
        if not (ctx.force or os.environ.get("VH_IMG_RETRY") == "1") and _nohit_fresh(nk):
            ctx.log(f"[PHOTO] {words!r}: {ten} đã trượt hết ở lần trước (bộ đệm) -> nguồn kế")
            continue
        loi0, gom = VISION_ERRORS[0], {}
        for q in ds:
            if ten == "stock":
                with ThreadPoolExecutor(max_workers=2) as ex:
                    f1, f2 = ex.submit(search, q, 0.0, spec.get("lang", "en"), ctx.keys["pixabay"]), ex.submit(search_pexels, q, ctx.keys["pexels"])
                    hits = _interleave(f1.result(), f2.result())
            else:
                hits = search_commons(q)
            for s, h, q_ in _rank(ctx, spec, words, hits, q):
                diem = trung_tag(h, q) + 0.3 * s
                if h["id"] not in gom or diem > gom[h["id"]][0]:
                    gom[h["id"]] = (diem, h, q_)
        cands = sorted(gom.values(), key=lambda x: (de_lo_mat(x[1]), -x[0]))[:con]
        con -= len(cands)
        ok = _screen(ctx, spec, words, _xem_to(ctx, spec, words, cands), moi_dot=2) if cands else []
        if ok:
            return ok, "pixabay/pexels" if ten == "stock" else "wikimedia"
        if cands and not ctx.late() and VISION_ERRORS[0] == loi0:
            vh_cache.put("img_nohit", nk, {"at": time.time(), "words": words})
    return [], LOI_NHIN if words in ctx.loi_nhin else "hết giờ" if ctx.late() else stage


def _interleave(*lists):
    out, seen = [], set()
    for i in range(max((len(x) for x in lists), default=0)):
        for x in lists:
            if i < len(x) and x[i]["id"] not in seen:
                seen.add(x[i]["id"])
                out.append(x[i])
    return out


NOHIT_TTL_H = float(os.environ.get("VH_IMG_NOHIT_TTL_H", "24"))


def _nohit_key(spec: dict, words: str, sentence: str, stage: str) -> str:
    """"this keyword group found nothing" is keyed on EVERYTHING the verdict depends on: the subject the judge sees
    (main_subject), the raw subject, the main + alt queries (v2 forgot spec["pixabay"]: a changed main query still hit the
    old "no hit"), meaning, forbid, sentence. Without it an old "no hit" made the real-photo stage skip every slot."""
    return vh_cache.key("nohit-v4", stage, words, spec.get("pixabay"), spec.get("pixabayAlt"), spec.get("meaning"),
                        spec.get("subject"), main_subject(spec.get("subject") or ""), spec.get("forbid"), sentence,
                        spec.get("wikimedia"), *([spec["cham"]] if spec.get("cham") else []))


def _nohit_fresh(nk: str, now: float | None = None) -> bool:
    """a remembered "no hit" counts only for NOHIT_TTL_H hours (VH_IMG_NOHIT_TTL_H, mặc định 24 h; 0 = không nhớ):
    stock sites add pictures and the judge prompt changes, so an old miss must not skip the stage forever"""
    v = vh_cache.get("img_nohit", nk)
    if not v or NOHIT_TTL_H <= 0:
        return False
    return ((now or time.time()) - float(v.get("at") or 0)) < NOHIT_TTL_H * 3600


LOI_NHIN = "máy nhìn lỗi, chưa chấm hết ảnh thật"


def _trang_that(ctx: Ctx, spec: dict, words: str) -> list[tuple]:
    """ảnh "webSrc" người viết đưa (trang chính thức, ảnh giao diện thật)"""
    ws = spec.get("webSrc") or {}
    if not ws.get("url") or ctx.late():
        return []
    if not ws.get("license"):
        ctx.log(f"[PHOTO] webSrc {ws['url']}: thiếu \"license\" (nguồn/giấy phép) -> bỏ qua")
        return []
    return _screen(ctx, spec, words, [(1.0, {"provider": "web", "id": "web:" + ws["url"], "webformatURL": ws["url"], "largeImageURL": ws["url"], "pageURL": ws.get("page") or ws["url"], "user": ws.get("author"),
                                             "tags": "", "license": ws["license"], "license_url": ws.get("license_url")}, "webSrc")])


def pick(ctx: Ctx, spec: dict, words: str) -> tuple[list[tuple], str]:
    """-> (passing candidates in preference order, stage name). Stages follow the source order in the header."""
    sentence = ctx.sentences.get(words, "")
    retry = ctx.force or os.environ.get("VH_IMG_RETRY") == "1"
    # 0 câu nhắc tên sàn, ứng dụng, công cụ, cơ quan (hoặc người viết khai ảnh thật): trang chính thức đứng trước kho và ảnh kho (27/12/2026)
    truoc = noi_chinh_thuc.web_truoc(sentence, spec.get("loai"))
    if truoc and (ok := _trang_that(ctx, spec, words)):
        return ok, "web chính thức"
    if spec.get("loai") in noi_chinh_thuc.THAT:  # khai là hình thật: không thay bằng ảnh kho
        return [], (LOI_NHIN if words in ctx.loi_nhin else "hết giờ" if ctx.late() else "ảnh thật khai trong webSrc không dùng được")
    # 1 library (real pictures only; AI pictures of the library are not "real")
    try:
        from asset_library import find_for_slot
        item = find_for_slot(spec, ep_id=ctx.ep_id)
    except Exception:  # noqa: BLE001
        item = None
    if item and item.get("kind") != "ai" and (APP / "public" / item["file"]).exists() and item.get("usable", True):
        src = item.get("source") or {}
        hit = {"provider": "library", "id": item.get("identity") or item["file"], "_local": str(APP / "public" / item["file"]),
               "from": item["file"], "pageURL": src.get("url"), "user": src.get("author"), "tags": " ".join(item.get("tags", [])),
               "license": item.get("license"), "license_url": item.get("license_url"), "lib_provider": src.get("provider")}
        ok = _screen(ctx, spec, words, [(1.0, hit, "library")])
        if ok:
            return ok, "kho"
    if spec.get("cham") == "mat_thuong":
        return _pick_gon(ctx, spec, words, web=not truoc)
    # 2 stock: Pixabay + Pexels (searched together, per query)
    if spec.get("pixabay") and (ctx.keys["pixabay"] or ctx.keys["pexels"]):
        nk = _nohit_key(spec, words, sentence, "stock")
        if not retry and _nohit_fresh(nk):
            ctx.log(f"[PHOTO] {words!r}: Pixabay/Pexels đã trượt hết ở lần trước (bộ đệm) -> nguồn kế")
        else:
            finished, screened = True, False  # "no hit" is remembered only after real vision verdicts
            verr0 = VISION_ERRORS[0]
            for q in [spec["pixabay"]] + list(spec.get("pixabayAlt", [])):
                if ctx.late():
                    finished = False
                    break
                with ThreadPoolExecutor(max_workers=2) as ex:
                    f1 = ex.submit(search, q, 0.0, spec.get("lang", "en"), ctx.keys["pixabay"])
                    f2 = ex.submit(search_pexels, q, ctx.keys["pexels"])
                    hits = _interleave(f1.result(), f2.result())
                cands = _rank(ctx, spec, words, hits, q)
                screened = screened or bool(cands)
                ok = _screen(ctx, spec, words, cands)
                if ok:
                    return ok, "pixabay/pexels"
            if finished and screened and not ctx.late() and VISION_ERRORS[0] == verr0:
                vh_cache.put("img_nohit", nk, {"at": time.time(), "words": words})
    # 3a official web picture given by the writer
    if not truoc and (ok := _trang_that(ctx, spec, words)):
        return ok, "web chính thức"
    # 3b Wikimedia Commons (free licences only)
    cq = spec.get("wikimedia", spec.get("pixabay"))
    if cq and not ctx.late():
        nk = _nohit_key(spec, words, sentence, "commons")
        if not retry and _nohit_fresh(nk):
            ctx.log(f"[PHOTO] {words!r}: Wikimedia đã trượt ở lần trước (bộ đệm) -> ảnh AI")
        else:
            # Commons full-text search ANDs every word: long stock phrases often find nothing -> also the alt phrases
            qs = [str(cq)] + ([] if spec.get("wikimedia") else list(spec.get("pixabayAlt", [])))
            screened = False
            verr0 = VISION_ERRORS[0]
            for q in qs[:3]:
                if ctx.late():
                    break
                cands = _rank(ctx, spec, words, search_commons(q), q)
                screened = screened or bool(cands)
                ok = _screen(ctx, spec, words, cands)
                if ok:
                    return ok, "wikimedia"
            if screened and not ctx.late() and VISION_ERRORS[0] == verr0:
                vh_cache.put("img_nohit", nk, {"at": time.time(), "words": words})
    return [], (LOI_NHIN if words in ctx.loi_nhin else "hết giờ" if ctx.late() else "không ảnh nào qua")


def _credit(spec: dict, hit: dict, q: str, score: float, size) -> dict:
    prov = hit.get("provider", "pixabay")
    c = {"src": spec["src"], "provider": prov if prov != "library" else (hit.get("lib_provider") or "library"),
         "id": hit["id"], "page_url": hit.get("pageURL"), "author": hit.get("user"), "tags": hit.get("tags"), "query": q,
         "query_spec": words_of(spec), "download_url": hit.get("largeImageURL") or hit.get("webformatURL"),
         "score": round(score, 3), "size": list(size)}
    if prov == "library":
        c["from"] = hit["from"]
    if prov == "pixabay":
        c.update(LICENSE)
    else:
        c["license"], c["license_url"] = hit.get("license"), hit.get("license_url")
    if hit.get("attribution_required") is not None:
        c["attribution_required"] = hit["attribution_required"]
    return c


def resolve(ep_path: Path, force: bool = False, dry: bool = False) -> dict:
    from PIL import Image
    t0 = time.time()
    ep = fill_src(json.loads(Path(ep_path).read_text(encoding="utf-8-sig")))
    folder = Path(ep_path).resolve().parent
    cred_p = folder / "credits.json"
    credits = json.loads(cred_p.read_text(encoding="utf-8")) if cred_p.exists() else {}
    imgs = credits.setdefault("images", [])
    used = {c.get("id") for c in imgs} | set(ep.get("tranhAnh", []))  # tranhAnh: ảnh các tập trước đã dùng (khuôn v6, asset_tap.py)
    done, failed, kept = [], [], []
    # photos already chosen for this episode (credits.json) are reused for the same words (re-cropped per slot)
    by_query: dict[str, tuple] = {}
    for c in imgs:
        if c.get("query_spec") and c.get("id") and c.get("provider") not in ("ai-fallback",):
            hit = {"provider": c.get("provider", "pixabay"), "id": c["id"], "pageURL": c.get("page_url"), "user": c.get("author"),
                   "tags": c.get("tags"), "largeImageURL": c.get("download_url"), "webformatURL": c.get("download_url"),
                   "license": c.get("license"), "license_url": c.get("license_url")}
            if c.get("from"):
                hit.update(provider="library", _local=str(APP / "public" / c["from"]), **{"from": c["from"]})
            by_query.setdefault(c["query_spec"], ([(c.get("score", 0), hit, c.get("query"))], "đã chọn"))
    # every slot shape that uses the same words: a candidate must pass the AI look at its NARROWEST and WIDEST crop
    shapes: dict[str, list[float]] = {}
    sentences: dict[str, str] = {}
    first_spec: dict[str, dict] = {}
    for sp, sent in iter_specs(ep, with_sentence=True):
        if is_real(sp):
            aw_, ah_ = (float(x) for x in str(sp["aspect"]).split(":"))
            w = words_of(sp)
            shapes.setdefault(w, []).append(aw_ / ah_)
            sentences.setdefault(w, sent)
            first_spec.setdefault(w, sp)
    # which word groups still need a picture
    need: list[str] = []
    for sp in iter_specs(ep):
        if not is_real(sp):
            continue
        w = words_of(sp)
        if (force or not (APP / "public" / sp["src"]).exists()) and w not in need and (force or w not in by_query or sp.get("cham") == "mat_thuong"):
            by_query.pop(w, None)  # khuôn v6: ảnh từng chọn ở lần trước phải tìm và chấm lại theo luật ảnh hiện hành, không dùng lại thẳng
            need.append(w)
    ctx = Ctx(ep["id"], shapes, sentences, used, force, float(os.environ.get("VH_IMG_BUDGET_SEC", "900")))
    results: dict[str, tuple] = dict(by_query) if not force else {}
    if need:
        print(f"[PHOTO] {len(need)} nhóm từ khoá cần ảnh thật, song song {os.environ.get('VH_IMG_PAR', '4')}, "
              f"trần {ctx.deadline - time.time():.0f} s", flush=True)
        with ThreadPoolExecutor(max_workers=int(os.environ.get("VH_IMG_PAR", "4"))) as ex:
            for w, res in zip(need, ex.map(lambda w_: pick(ctx, first_spec[w_], w_), need)):
                results[w] = res
    # write files in episode order (one picture per word group; first unused passing candidate)
    seen_src, choice, no_photo = set(), {}, {}
    for spec in iter_specs(ep):
        if not is_real(spec) or spec["src"] in seen_src:
            continue
        seen_src.add(spec["src"])
        dest = APP / "public" / spec["src"]
        if dest.exists() and not force:
            kept.append(spec["src"])
            continue
        w = words_of(spec)
        if w not in choice:
            cands, stage = results.get(w, ([], "không ảnh nào qua"))
            pickc = next((c for c in cands if c[1]["id"] not in used or c[2] is None or stage == "đã chọn"), None)
            choice[w] = (pickc, stage)
            if pickc and stage != "đã chọn":
                used.add(pickc[1]["id"])
        pickc, stage = choice[w]
        if not pickc:
            no_photo[w] = stage
            failed.append((spec["src"], stage))
            continue
        score, hit, q = pickc
        if dry:
            done.append((spec["src"], hit["id"], round(score, 3)))
            continue
        aw, ah = (float(x) for x in str(spec["aspect"]).split(":"))
        try:
            if hit.get("_local"):
                raw = open_rgb(hit["_local"])
            else:
                raw = open_rgb(_get(hit.get("largeImageURL") or hit["webformatURL"], timeout=T_LARGE, cache=True))
        except Exception as e:  # noqa: BLE001
            failed.append((spec["src"], f"tải ảnh lớn lỗi {type(e).__name__}"))
            continue
        out = fit(raw, aw / ah, hit, spec.get("focus", "center"))
        if hit.get("provider") in ("pixabay", "pexels", "commons"):  # logos / UI shots keep their true colours
            out = warm_grade(out)
        if max(out.size) > 1600:
            k = 1600 / max(out.size)
            out = out.resize((round(out.size[0] * k), round(out.size[1] * k)), Image.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        out.save(dest, quality=90)
        imgs[:] = [c for c in imgs if c.get("src") != spec["src"]]
        imgs.append(_credit(spec, hit, q, score, out.size))
        done.append((spec["src"], hit["id"], round(score, 3)))
        print(f"[PHOTO] {spec['src']} <- {hit.get('provider')} #{hit['id']} ({stage}, {q!r}, score {score:.2f}) {hit.get('pageURL') or ''}")
    if done and not dry:
        cred_p.write_text(json.dumps(credits, ensure_ascii=False, indent=1), encoding="utf-8")
    # r2: no real picture passed -> "fallbackSrc" (an AI picture already approved, e.g. from an earlier episode) cropped to
    # every slot of the same words, so all those scenes show ONE picture; without it gen_image.py draws each slot
    left, loi_nhin = [], [src for src, why in failed if why == LOI_NHIN]
    for src, why in failed:
        if why == LOI_NHIN:  # hết hạn mức / mất mạng không có nghĩa là thiếu ảnh thật: không vẽ AI, không lấy ảnh dự phòng
            print(f"[PHOTO] {src}: {why} -> chờ máy nhìn, KHÔNG chuyển sang ảnh AI")
            continue
        spec = next(sp for sp in iter_specs(ep) if sp.get("src") == src)
        fb = APP / "public" / spec["fallbackSrc"] if spec.get("fallbackSrc") else None
        if fb and fb.exists() and not dry:
            import math
            aw, ah = (float(x) for x in str(spec["aspect"]).split(":"))
            im = open_rgb(fb)
            # a crop that would cut > 25 % of the picture keeps it whole (compose shows it `contain` on its edge tone)
            far = abs(math.log((im.size[0] / im.size[1]) / (aw / ah))) > 0.25
            out = im if far else crop_to(im, aw / ah, spec.get("focus", "center"))
            dest = APP / "public" / src
            dest.parent.mkdir(parents=True, exist_ok=True)
            out.save(dest, quality=92)
            imgs[:] = [c for c in imgs if c.get("src") != src]
            imgs.append({"src": src, "provider": "ai-fallback", "from": spec["fallbackSrc"], "query": words_of(spec),
                         "why": f"no real picture passed the AI look ({why})"})
            print(f"[PHOTO] {src}: {why} -> fallbackSrc {spec['fallbackSrc']} (AI picture, cropped to the slot)")
            done.append((src, "fallback", 0))
        else:
            left.append((src, why))
            print(f"[PHOTO] {src}: {why} -> ảnh AI (gen_image.py, hướng ảnh chụp thật) sẽ vẽ")
    if failed and not dry:
        cred_p.write_text(json.dumps(credits, ensure_ascii=False, indent=1), encoding="utf-8")
    sec = time.time() - t0
    print(f"[PHOTO] xong khâu ảnh thật: {sec:.0f} s ({len(done)} lấy, {len(kept)} có sẵn, {len(left)} cần vẽ AI"
          + (f", {len(loi_nhin)} chờ máy nhìn" if loi_nhin else "") + ")", flush=True)
    return {"fetched": done, "kept": kept, "failed": left, "loi_nhin": loi_nhin, "sec": round(sec, 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json")
    ap.add_argument("--force", action="store_true", help="fetch again even if the file exists (also ignores the 'no hit' memory)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    r = resolve(Path(a.episode_json), a.force, a.dry_run)
    print(f"[PHOTO] fetched {len(r['fetched'])}, kept {len(r['kept'])}, not found {len(r['failed'])}")


if __name__ == "__main__":
    main()
