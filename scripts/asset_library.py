#!/usr/bin/env python3
"""
asset_library.py — kho ảnh / video / logo của kênh (đề xuất KTE mục B "Kho hình ảnh, video" + mục C "Nguồn").

Danh mục: assets/LIBRARY.json (trong git, chỉ tài sản dùng chung: logo) + assets/LIBRARY.local.json (chỉ trên máy: ảnh của tập và
used_in, git bỏ qua). Mỗi file trong remotion-app/public (trừ mascot*, sfx, fonts, bgm, active*) có:
  file (đường dẫn tính từ remotion-app/public, đúng như "src" trong episode.json), kind (photo | video | logo | law_doc |
  ui | ai), tags (thẻ Việt + Anh), source {provider, id, url, author, model}, license, license_url,
  attribution_required, identity (provider:id hoặc sha1 — 2 bản cắt của cùng 1 ảnh gốc có cùng identity),
  derived_from, used_in (các tập đã dùng), note / TODO(Sếp).

Thứ tự lấy ảnh cho 1 ô (luồng tự động, mục C): KHO TRƯỚC (find_for_slot) -> Pixabay (scripts/pixabay_media.py, có
khoá) -> Pexels (chỉ khi có PEXELS_API_KEY; thiếu thì bỏ qua êm) -> nguồn thật trên mạng ("webSrc" trang chính thức / logo thật /
giao diện thật, bắt buộc ghi license; Wikimedia Commons chỉ CC0 / CC-BY, tự ghi tác giả — Sếp 20/12/2026) -> ảnh AI
(gen_image.py, hướng ảnh chụp thật). Mixkit (chỉ "Free License") vẫn tải TAY vào kho rồi chạy `build`.

Dùng trong code:
  from asset_library import find, find_for_slot, lookup, remote_providers, mark_used
  find(["hóa đơn", "invoice"], kinds={"photo"}, exclude_recent=True)    # danh sách mục, khớp thẻ nhiều nhất trước
  find_for_slot(image_spec, ep_id="<id>")                          # 1 mục hoặc None (bỏ ảnh đã dùng 10 tập gần)
  remote_providers()  -> {"pixabay": True, "pexels": False}             # không in khoá
CLI:
  python scripts/asset_library.py build                 # quét lại kho, giữ thẻ/ghi chú đã sửa tay
  python scripts/asset_library.py find hoa don invoice [--kind photo]
  python scripts/asset_library.py providers
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vh_paths  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "remotion-app" / "public"
LIB = ROOT / "assets" / "LIBRARY.json"
LIB_CUC_BO = ROOT / "assets" / "LIBRARY.local.json"  # .gitignore: *.local.json — lịch sử tập không vào git
CHUNG = ("logos",)                                      # thư mục con của public/ nằm trong git
EPISODES = ROOT / "episodes"
SKIP_DIRS = {"mascot", "mascot_new", "mascot_v6", "sfx", "fonts", "bgm", "active_episode", "active"}
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".svg", ".mp4", ".webm", ".mov"}
REUSABLE_KINDS = {"logo", "law_doc", "ui"}
STOP = {"the", "a", "an", "of", "on", "in", "and", "with", "for", "to", "px", "ai", "jpg", "png", "svg", "s01", "s02",
        "là", "của", "và", "có", "một", "các", "những", "trên", "trong", "cho", "với", "không", "được", "này", "đó", "the"}

SOURCES_POLICY = {
    "_doc": "Đề xuất KTE mục C (Sếp duyệt 18/12/2026). Thứ tự ưu tiên khi luồng tự động lấy ảnh cho 1 ô.",
    "order": [
        {"rank": 1, "source": "kho tự chụp giao diện thật (kind=ui)", "auto": True,
         "rule": "chụp sẵn 1 lần trên tài khoản kênh, che dữ liệu cá nhân + nội dung bên thứ ba; luồng tự động chỉ lấy từ kho"},
        {"rank": 2, "source": "văn bản luật, biểu mẫu nhà nước (kind=law_doc) từ vbpl.vn, chinhphu.vn, gdt.gov.vn",
         "auto": True, "rule": "văn bản QPPL không được bảo hộ (Điều 15 Luật SHTT); không lấy ảnh báo, đồ hoạ, bài viết trên trang chính phủ"},
        {"rank": 3, "source": "Pixabay (API, PIXABAY_API_KEY)", "auto": True, "license": "Pixabay Content License",
         "license_url": "https://pixabay.com/service/license-summary/", "rule": "tránh mặt người rõ, nhãn hiệu lọt khung"},
        {"rank": 3, "source": "Pexels (API, cần PEXELS_API_KEY — hiện CHƯA có: bỏ qua êm)", "auto": True,
         "license": "Pexels License", "license_url": "https://www.pexels.com/license/"},
        {"rank": 3, "source": "Unsplash", "auto": False, "rule": "tải tay vào kho rồi chạy build",
         "license_url": "https://unsplash.com/license"},
        {"rank": 4, "source": "Mixkit (video ngắn)", "auto": False, "rule": "chỉ video 'Free License'; tải tay vào kho trước",
         "license_url": "https://mixkit.co/license/"},
        {"rank": 5, "source": "Wikimedia Commons (tự động trong pixabay_media.py sau Pixabay/Pexels, Sếp 20/12/2026)", "auto": True,
         "rule": "chỉ CC0 hoặc CC-BY (ghi tên ảnh, tác giả, link, giấy phép, có chỉnh sửa không — ở mô tả + khung nguồn cuối video); "
                 "KHÔNG nhận CC-BY-SA, CC-BY-ND, CC-NC, GFDL, file chỉ ghi 'public domain in the US'"},
        {"rank": 6, "source": "logo từ trang nhận diện chính thức của hãng (kind=logo)", "auto": True,
         "rule": "chỉ để gọi tên đúng hãng; không biến dạng, không ngụ ý hợp tác, không đặt cạnh nhận định chưa kiểm"},
        {"rank": 7, "source": "ảnh AI (gen_image.py, kind=ai)", "auto": True,
         "rule": "không giả hoá đơn, văn bản luật, người thật; bật nhãn 'nội dung AI' khi ảnh trông như thật. "
                 "TODO(Sếp): xác nhận quyền dùng thương mại của mô hình vẽ + cổng 9router"},
    ],
    "never": ["Google Images", "Pinterest", "cắt từ video kênh khác"],
    "reuse": "ảnh/video minh hoạ (photo, video, ai) không dùng lại trong 10 tập gần nhất; logo, law_doc, ui được dùng lại "
             "(scripts/anti_repeat.py R4)",
}


def fold(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower()).replace("đ", "d")
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def words(s: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", fold(s)) if len(w) > 1 and w not in {fold(x) for x in STOP}]


def _sha1(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()[:16]


# ---------------------------------------------------------------- build
def _credits() -> dict:
    out = {}
    for p in EPISODES.glob("*/credits.json"):
        d = json.loads(p.read_text(encoding="utf-8"))
        for x in d.get("images", []) + d.get("videos", []):
            out[x["src"]] = x
    lc = PUBLIC / "logos" / "credits.json"
    if lc.exists():
        for k, x in json.loads(lc.read_text(encoding="utf-8")).items():
            out[x["file"]] = {"provider": x["source"].split(":")[0], "id": x["source"], "page_url": x.get("url"),
                              "license": "nhãn hiệu của chủ sở hữu — dùng để gọi tên (nominative use), không chỉnh sửa",
                              "note": x.get("note"), "name": k}
    return out


def _prompt(p: Path) -> tuple[str, str]:
    """(model, meaning) from gen_image's <file>.prompt.txt"""
    pt = p.with_suffix(".prompt.txt")
    if not pt.exists():
        return "", ""
    t = pt.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"model=(\S+)", t)
    mm = re.search(r"Meaning the picture must convey \(Vietnamese\):\s*(.+?)\.\s", t) or re.search(r"Illustrate this idea:\s*(.+?)\.\s", t)
    return (m.group(1) if m else ""), (mm.group(1) if mm else "")


def _episode_meanings() -> dict:
    """src -> meaning / subject / pixabay query written in the episode.json slot (good Vietnamese tags)"""
    out = {}

    def walk(o):
        if isinstance(o, dict):
            src = o.get("src")
            if isinstance(src, str):
                out.setdefault(src, []).extend(str(o.get(k, "")) for k in ("meaning", "subject", "pixabay", "badge", "caption") if o.get(k))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    for p in EPISODES.glob("*/episode*.json"):
        try:
            walk(json.loads(p.read_text(encoding="utf-8-sig")))
        except (OSError, json.JSONDecodeError):
            pass
    return out


def _used_in() -> dict:
    out = {}
    for p in EPISODES.glob("*/fingerprint.json"):
        fp = json.loads(p.read_text(encoding="utf-8"))
        for m in fp.get("media", []):
            out.setdefault(m["src"], set()).add(fp["id"])
    # episodes without a fingerprint yet: their episode.json names the file
    for p in EPISODES.glob("*/episode.json"):
        t = p.read_text(encoding="utf-8-sig", errors="ignore")
        for src in re.findall(r'"(?:src|logo)"\s*:\s*"([^"]+)"', t):
            out.setdefault(src, set()).add(p.parent.name)
    return {k: sorted(v) for k, v in out.items()}


def scan() -> list[dict]:
    cred, means, used = _credits(), _episode_meanings(), _used_in()
    old = {e["file"]: e for e in load().get("items", [])}
    items = []
    for p in sorted(PUBLIC.rglob("*")):
        rel = p.relative_to(PUBLIC).as_posix()
        if not p.is_file() or p.suffix.lower() not in EXTS or rel.split("/")[0] in SKIP_DIRS or ".prev" in p.name:
            continue
        c = cred.get(rel, {})
        model, meaning = _prompt(p)
        prov = c.get("provider") or ("ai" if model else "")
        if rel.startswith("logos/") or p.name.startswith("logo_"):
            kind = "logo"
        elif p.suffix.lower() in (".mp4", ".webm", ".mov"):
            kind = "video"
        elif prov in ("ai", "ai-fallback"):
            kind = "ai"
        elif prov in ("pixabay", "pexels", "unsplash", "commons", "mixkit"):
            kind = "photo"
        else:
            kind = "photo"
        derived = c.get("from")
        if derived and (PUBLIC / derived).exists():
            ident = "sha1:" + _sha1(PUBLIC / derived)
        elif c.get("provider") and c.get("id") and prov not in ("ai", "ai-fallback"):
            ident = f"{c['provider']}:{c['id']}"
        else:
            ident = "sha1:" + _sha1(p)
        tagsrc = [p.stem.replace("_", " "), c.get("query", ""), c.get("tags", ""), meaning, *means.get(rel, [])]
        tags = ["logo"] if rel.startswith("logos/") or p.name.startswith("logo_") else []
        for w in words(" ".join(tagsrc)):
            if w not in tags and not re.fullmatch(r"\d+x\d+|\d+|s\d+", w):
                tags.append(w)
        e = {
            "file": rel, "kind": kind, "tags": tags[:40],
            "source": {k: v for k, v in {"provider": prov or "unknown", "id": c.get("id"), "url": c.get("page_url"),
                                          "author": c.get("author"), "model": model or None}.items() if v},
            "license": c.get("license") or ("Pixabay Content License" if prov == "pixabay" else None),
            "license_url": c.get("license_url"),
            "attribution_required": False if prov in ("pixabay", "pexels", "ai", "ai-fallback") or kind == "logo" else None,
            "identity": ident, "derived_from": derived, "used_in": used.get(rel, []),
        }
        if kind == "ai":
            e["license"] = f"ảnh AI tự tạo (gen_image.py, {model or '9router'})"
            e["note"] = "TODO(Sếp): xác nhận quyền dùng thương mại của mô hình vẽ + cổng 9router (DE_XUAT mục C hàng 7)"
        if prov == "unknown" or not prov:
            e["note"] = "TODO(Sếp): chưa rõ nguồn/giấy phép (file có từ trước khi ghi credits) — chưa dùng cho tập mới khi chưa rõ"
            e["usable"] = False
        if kind == "logo":
            e["note"] = c.get("note") or "logo hãng: chỉ để gọi tên đúng hãng (nominative use), không chỉnh sửa"
        prev = old.get(rel)
        if prev:  # keep hand edits: extra tags, kind override, notes, usable flag
            for k in ("kind", "note", "usable", "license", "license_url", "attribution_required"):
                if prev.get("_manual", {}).get(k):
                    e[k] = prev[k]
            e["tags"] = list(dict.fromkeys(prev.get("tags_manual", []) + e["tags"]))
            if prev.get("tags_manual"):
                e["tags_manual"] = prev["tags_manual"]
            if prev.get("_manual"):
                e["_manual"] = prev["_manual"]
        items.append({k: v for k, v in e.items() if v is not None})
    return items


def _doc(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def load() -> dict:
    """danh mục chung (git) + danh mục cục bộ (ảnh của tập, used_in); cục bộ thắng khi trùng file"""
    d = _doc(LIB)
    cuc_bo = {e["file"]: e for e in _doc(LIB_CUC_BO).get("items", [])}
    if cuc_bo:
        d["items"] = [cuc_bo.pop(e["file"], e) for e in d.get("items", [])] + list(cuc_bo.values())
    return d


def _ghi_cuc_bo(items: list[dict]) -> None:
    LIB_CUC_BO.write_text(json.dumps({"schema": 1, "_doc": "Cục bộ, git bỏ qua. Sinh bởi scripts/asset_library.py build.", "items": items},
                                     ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def build() -> dict:
    items = scan()
    chung = [{k: v for k, v in e.items() if k != "used_in"} for e in items if e["file"].split("/")[0] in CHUNG]
    d = {"schema": 1, "_doc": "Kho logo dùng chung của kênh. Sinh bởi scripts/asset_library.py build (ảnh của tập và used_in ghi ở LIBRARY.local.json, "
                              "không vào git); sửa tay: thêm 'tags_manual' và '_manual': {\"kind\": true, ...} để build sau giữ lại.",
         "sources_policy": SOURCES_POLICY, "items": chung}
    LIB.parent.mkdir(parents=True, exist_ok=True)
    LIB.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    _ghi_cuc_bo(items)
    return {**d, "items": items}


# ---------------------------------------------------------------- query
_cache: dict = {}


def _items() -> list[dict]:
    if "items" not in _cache:
        _cache["items"] = load().get("items", [])
    return _cache["items"]


def lookup(src: str) -> dict | None:
    return next((e for e in _items() if e["file"] == src), None)


def recent_identities(ep_id: str | None = None, window: int = 10) -> set[str]:
    """identities of photo/video/ai media used in the last `window` episodes (fingerprints), except ep_id itself"""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from anti_repeat import all_fingerprints
        fps = [f for f in all_fingerprints() if f.get("id") != ep_id][-window:]
    except Exception:
        return set()
    ids = {m["id"] for f in fps for m in f.get("media", []) if m.get("kind") not in REUSABLE_KINDS}
    # fingerprint ids are provider:id or sha1 of the file; map library identities of the same files too
    srcs = {m["src"] for f in fps for m in f.get("media", []) if m.get("kind") not in REUSABLE_KINDS}
    ids |= {e["identity"] for e in _items() if e["file"] in srcs}
    return ids


def find(tags, kinds=None, exclude_recent: bool = True, ep_id: str | None = None, min_hits: int = 1, limit: int = 10) -> list[dict]:
    """library items matching the tags (Vietnamese or English, accents ignored), best first. Items not cleared for use
    (usable=false: unknown source) are left out; photo/video/ai used in the last 10 episodes are left out."""
    q = set(words(" ".join(tags) if isinstance(tags, (list, tuple, set)) else str(tags)))
    if not q:
        return []
    skip = recent_identities(ep_id) if exclude_recent else set()
    out = []
    for e in _items():
        if kinds and e["kind"] not in kinds:
            continue
        if e.get("usable") is False:
            continue
        if e["kind"] not in REUSABLE_KINDS and e["identity"] in skip:
            continue
        et = set(e.get("tags", []))
        hits = len(q & et)
        if hits >= min_hits:
            out.append((hits / len(q), hits, e))
    out.sort(key=lambda x: (-x[0], -x[1], x[2]["file"]))
    return [dict(e, _score=round(s, 2)) for s, _, e in out[:limit]]


def find_for_slot(spec: dict, ep_id: str | None = None, min_score: float = 0.5) -> dict | None:
    """an image slot of episode.json ({"pixabay": "...", "meaning": "...", "subject": ..., "aspect": "16:9"}) -> best
    library item when enough of the slot's words match, else None (then Pixabay -> Pexels -> AI)"""
    text = " ".join(str(spec.get(k, "")) for k in ("pixabay", "meaning", "subject", "library_tags"))
    hits = find(text, kinds={"photo", "video", "ai", "ui", "law_doc"}, ep_id=ep_id, min_hits=2)
    want = set(words(spec.get("pixabay", "") + " " + " ".join(spec.get("library_tags", []))))
    for h in hits:
        if want and len(want & set(h["tags"])) / len(want) >= min_score:
            return h
    return None


def remote_providers() -> dict:
    """which online sources the automatic flow can use right now (never prints keys)"""
    def has(name):
        if os.environ.get(name, "").strip():
            return True
        lk = ROOT / "keys.local.json"
        if lk.exists():
            try:
                if str(json.loads(lk.read_text(encoding="utf-8")).get(name, "")).strip():
                    return True
            except Exception:
                pass
        env = vh_paths.vh_home() / "config" / "secrets.env"
        try:
            return any(re.match(rf"\s*(?:export\s+)?{name}\s*=\s*\S+", ln) for ln in env.read_text(encoding="utf-8").splitlines())
        except OSError:
            return False
    return {"pixabay": has("PIXABAY_API_KEY"), "pexels": has("PEXELS_API_KEY"),
            "wikimedia_commons": True, "manual_only": ["unsplash", "mixkit"]}


def mark_used(ep_id: str, srcs: list[str]) -> None:
    items = load().get("items", [])
    for e in items:
        if e["file"] in srcs and ep_id not in e.get("used_in", []):
            e["used_in"] = sorted(e.get("used_in", []) + [ep_id])
    _ghi_cuc_bo(items)
    _cache.clear()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("build", "find", "providers"))
    ap.add_argument("tags", nargs="*")
    ap.add_argument("--kind", action="append")
    ap.add_argument("--all", action="store_true", help="find: include media used in the last 10 episodes")
    a = ap.parse_args()
    if a.cmd == "build":
        d = build()
        from collections import Counter
        print(f"[library] {LIB.relative_to(ROOT)}: {len(d['items'])} items {dict(Counter(e['kind'] for e in d['items']))}; "
              f"unknown source: {sum(1 for e in d['items'] if e.get('usable') is False)}")
    elif a.cmd == "find":
        for e in find(a.tags, kinds=set(a.kind) if a.kind else None, exclude_recent=not a.all):
            print(f"{e['_score']:.2f}  {e['kind']:6s} {e['file']}  used_in={e.get('used_in')}  tags={e['tags'][:8]}")
    else:
        print(json.dumps(remote_providers(), ensure_ascii=False))


if __name__ == "__main__":
    main()
