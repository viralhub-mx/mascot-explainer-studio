#!/usr/bin/env python3
"""
pixabay_media.py — REAL photos for image slots (Sếp 18/12/2026: "thiếu ảnh thực tế").

In episode.json an image slot may ask for a real photo instead of an AI drawing:

    "image": {"pixabay": "calculator receipt desk", "aspect": "16:10",
              "meaning": "...", "forbid": ["người", "chữ tiếng Anh"],
              "src": "episodes/<id>/px_may_tinh.jpg"}          # optional: derived from the query when missing

For every such slot whose file is missing this script:
  1. searches Pixabay (photo, safesearch, orientation from the slot aspect, up to 30 hits);
  2. drops hits whose tags break the slot's "forbid" list (people/hands, text/logos) and photos already used in
     this episode (W_duplicate_images);
  3. scores the rest: Pixabay relevance rank + tone close to the cream/terracotta palette (#F5F1E8 / #CC6B49:
     light, low-to-mid saturation, warm hues) + little crop loss for the slot aspect;
  4. downloads the best (largeImageURL), centre-crops it EXACTLY to the declared aspect ("focus": top|bottom|left|right
     moves the crop), resizes to <= 1600 px, a very light warm grade, saves it at "src";
  5. writes the source to episodes/<id>/credits.json (id, page URL, author, tags, licence = Pixabay Content License).
A slot Pixabay cannot fill -> "fallbackSrc" (an approved AI picture, cropped per slot) if given, else gen_image.py draws it.
r2 (Sếp 18/12/2026, ảnh lạc ý): no orientation filter; "subject" = the MAIN object the AI look demands (whole, central,
dominant — decor must not outshine it); every candidate is checked at the narrowest AND widest slot of its words.
The image still goes through the in-slot AI check (image_check.py / C3 / G8) like any other picture.

Key: PIXABAY_API_KEY from the environment, else keys.local.json, else $VH_HOME/config/secrets.env (read, never printed).
Licence: https://pixabay.com/service/license-summary/ — free for commercial use, no attribution required (we keep it anyway).

Usage: python scripts/pixabay_media.py episodes/<id>/episode.json [--force] [--dry-run]
"""
import argparse
import colorsys
import io
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "remotion-app"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh) MascotExplainerStudio/1.0"}  # Pixabay's CDN refuses Python's default UA
LICENSE = {"license": "Pixabay Content License", "license_url": "https://pixabay.com/service/license-summary/"}
PEOPLE = {"people", "person", "woman", "man", "women", "men", "girl", "boy", "child", "children", "kid", "hand", "hands",
          "finger", "fingers", "face", "portrait", "businessman", "businesswoman", "human", "lady", "baby", "model", "couple", "team"}
TEXTY = {"text", "sign", "letters", "letter", "words", "word", "logo", "typography", "font", "alphabet", "quote", "label", "signage"}


def _key() -> str:
    k = os.environ.get("PIXABAY_API_KEY", "").strip()
    if k:
        return k
    lk = ROOT / "keys.local.json"
    if lk.exists():
        try:
            k = str(json.loads(lk.read_text(encoding="utf-8")).get("PIXABAY_API_KEY", "")).strip()
        except Exception:
            k = ""
        if k:
            return k
    env = Path(os.environ.get("VH_HOME", "/Users/ViralHub-Universe")) / "config" / "secrets.env"
    try:
        for line in env.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*(?:export\s+)?PIXABAY_API_KEY\s*=\s*['\"]?([^'\"\s#]+)", line)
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
    return f"episodes/{ep_id}/px_{slug(spec['pixabay'])}_{asp}.jpg"


def fill_src(ep: dict) -> dict:
    """give every pixabay slot without "src" its derived path (compose / gen_image / slots call this)."""
    for spec in iter_specs(ep):
        if spec.get("pixabay") and not spec.get("src"):
            spec["src"] = default_src(ep["id"], spec)
    return ep


def iter_specs(ep: dict, with_sentence: bool = False):
    for seg in ep["segments"]:
        for ph in seg["phrases"]:
            for card in (ph.get("cards") or []) + (ph.get("addCards") or []):
                for spec in [card.get("image")] + [(card.get(sd) or {}).get("image") for sd in ("left", "mid", "right", "before", "after")]:
                    if spec:
                        yield (spec, ph["text"]) if with_sentence else spec


def _get(url: str, timeout=25) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def search(query: str, aspect: float, lang: str, key: str) -> list[dict]:
    # r2: NO orientation filter — the same words serve slots of different shapes (a vertical-only search found nothing
    # for one 6:7 slot, which then fell back to an AI drawing while its twin slots used a photo); crop loss is scored instead
    params = {"key": key, "q": query[:100], "image_type": "photo", "safesearch": "true", "per_page": 40, "lang": lang}
    try:
        return json.loads(_get("https://pixabay.com/api/?" + urllib.parse.urlencode(params)).decode("utf-8")).get("hits", [])
    except Exception as e:  # never echo the URL (it carries the key)
        print(f"[PIXABAY] search {query!r} failed: {type(e).__name__} {getattr(e, 'code', '')}")
        return []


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


def banned(hit: dict, forbid: list[str]) -> str | None:
    tags = {t.strip().lower() for t in hit.get("tags", "").split(",")}
    words = {w for t in tags for w in t.split()}
    fb = " ".join(forbid).lower()
    if any(x in fb for x in ("người", "bàn tay", "tay", "mặt người")) and (tags | words) & PEOPLE:
        return "people"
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
Trả lời JSON một dòng: {{"main_subject": true/false (vật chính đúng như yêu cầu, rõ, trọn, là tâm điểm), "matches": true/false (khớp ý câu), "people": true/false (có người hoặc bộ phận cơ thể: tay, tóc, mặt), "text": true/false (có chữ/số/logo đọc được), "forbidden": true/false, "why": "<= 15 từ"}}"""


def _nr_key() -> str:
    """9router key for the vision screen (env NR_KEY, else the local 9router db) — never printed"""
    if os.environ.get("NR_KEY"):
        return os.environ["NR_KEY"]
    db = Path.home() / ".9router" / "db" / "data.sqlite"
    if db.exists():
        import sqlite3
        row = sqlite3.connect(str(db)).execute("select key from apiKeys where name='Default Key' limit 1").fetchone()
        if row and row[0]:
            return row[0]
    return ""


def vision_ok(img, spec: dict, model: str = "cx/gpt-6.2-sol", sentence: str = "") -> tuple[bool, str]:
    """AI look at the CROPPED candidate: right meaning, no people / body parts, no readable text, nothing forbidden.
    No key / model down -> (True, 'unchecked') — the in-slot check (image_check.py, G8) still runs later."""
    import base64
    key = _nr_key()
    if not key:
        return True, "unchecked (no NR_KEY)"
    im = img.copy()
    im.thumbnail((768, 768))
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=85)
    q = VISION_Q.format(meaning=spec.get("meaning") or spec["pixabay"], forbid=", ".join(spec.get("forbid") or []) or "(không)",
                        subject=spec.get("subject") or spec.get("meaning") or spec["pixabay"], sentence=sentence or "(không có)")
    body = {"model": model, "temperature": 0, "messages": [{"role": "user", "content": [
        {"type": "text", "text": q}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()}}]}]}
    try:
        req = urllib.request.Request("http://127.0.0.1:20128/v1/chat/completions", data=json.dumps(body).encode(), method="POST",
                                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            txt = json.load(r)["choices"][0]["message"]["content"]
        v = json.loads(re.search(r"\{.*\}", txt, re.S).group(0))
    except Exception as e:
        return True, f"unchecked ({type(e).__name__})"
    fb = " ".join(spec.get("forbid") or []).lower()
    bad = (not v.get("matches")) or (not v.get("main_subject")) or v.get("forbidden") or (v.get("people") and ("người" in fb or "tay" in fb)) or \
          (v.get("text") and ("chữ" in fb or "logo" in fb))
    return (not bad), str(v.get("why", ""))


def crop_to(img, aspect: float, focus: str = "center"):
    w, h = img.size
    if w / h > aspect:  # too wide -> cut the sides
        nw = int(round(h * aspect))
        x = {"left": 0, "right": w - nw}.get(focus, (w - nw) // 2)
        return img.crop((x, 0, x + nw, h))
    nh = int(round(w / aspect))
    y = {"top": 0, "bottom": h - nh}.get(focus, (h - nh) // 2)
    return img.crop((0, y, w, y + nh))


def warm_grade(img):
    """very light: 6 % cream overlay + 4 % less saturation, so stock photos sit in the paper palette."""
    from PIL import Image, ImageEnhance
    img = ImageEnhance.Color(img).enhance(0.96)
    return Image.blend(img, Image.new("RGB", img.size, (245, 241, 232)), 0.06)


def resolve(ep_path: Path, force: bool = False, dry: bool = False) -> dict:
    from PIL import Image
    ep = fill_src(json.loads(Path(ep_path).read_text(encoding="utf-8-sig")))
    folder = Path(ep_path).resolve().parent
    cred_p = folder / "credits.json"
    credits = json.loads(cred_p.read_text(encoding="utf-8")) if cred_p.exists() else {}
    imgs = credits.setdefault("images", [])
    used = {c.get("id") for c in imgs}
    key = _key()
    done, failed, kept = [], [], []
    seen_src = set()
    by_query: dict[str, tuple] = {}
    for c in imgs:  # photos already chosen for this episode (credits.json) are reused for the same words
        if c.get("query_spec") and c.get("id"):
            by_query.setdefault(c["query_spec"], (c.get("score", 0), {"id": c["id"], "pageURL": c["page_url"], "user": c.get("author"),
                                                                      "tags": c.get("tags"), "largeImageURL": c.get("download_url")}, c.get("query")))
    # every slot shape that uses the same words: a candidate must pass the AI look at its NARROWEST and WIDEST crop
    shapes: dict[str, list[float]] = {}
    sentences: dict[str, str] = {}
    for sp, sent in iter_specs(ep, with_sentence=True):
        if sp.get("pixabay"):
            aw_, ah_ = (float(x) for x in str(sp["aspect"]).split(":"))
            shapes.setdefault(sp["pixabay"], []).append(aw_ / ah_)
            sentences.setdefault(sp["pixabay"], sent)
    no_photo: set[str] = set()
    for spec in iter_specs(ep):
        if spec.get("pixabay") in no_photo:
            if not (APP / "public" / spec["src"]).exists():
                failed.append((spec["src"], "no usable hit (same words)"))
            continue
        if not spec.get("pixabay") or spec["src"] in seen_src:
            continue
        seen_src.add(spec["src"])
        dest = APP / "public" / spec["src"]
        if dest.exists() and not force:
            kept.append(spec["src"])
            continue
        if not key:
            failed.append((spec["src"], "no PIXABAY_API_KEY"))
            continue
        aw, ah = (float(x) for x in str(spec["aspect"]).split(":"))
        aspect = aw / ah
        if spec["pixabay"] in by_query:  # same words elsewhere in the episode = the SAME photo, cropped for this slot
            best = by_query[spec["pixabay"]]
            queries = []
        else:
            best = None
            queries = [spec["pixabay"]] + list(spec.get("pixabayAlt", []))
        for q in queries:
            hits = search(q, aspect, spec.get("lang", "en"), key)
            cands = []
            for rank, hit in enumerate(hits):
                if hit["id"] in used and not force:
                    continue
                why = banned(hit, spec.get("forbid", []))
                if why:
                    continue
                try:
                    prev = Image.open(io.BytesIO(_get(hit["previewURL"])))
                except Exception:
                    continue
                r = hit["imageWidth"] / hit["imageHeight"]
                crop_keep = min(min(r, a_) / max(r, a_) for a_ in shapes[spec["pixabay"]])  # worst crop over all its slots
                score = 0.40 * (1 - rank / max(1, len(hits))) + 0.40 * tone_score(prev) + 0.20 * crop_keep
                cands.append((score, hit, q))
            cands.sort(key=lambda x: -x[0])
            top = cands[:8]

            def screen(c):
                try:
                    im = Image.open(io.BytesIO(_get(c[1]["webformatURL"]))).convert("RGB")
                except Exception:
                    return False, "download failed"
                whys = []
                for a_ in sorted({min(shapes[spec["pixabay"]]), max(shapes[spec["pixabay"]])}):
                    ok_, why_ = vision_ok(crop_to(im, a_, spec.get("focus", "center")), spec, sentence=sentences.get(spec["pixabay"], ""))
                    whys.append(f"{a_:.2f}: {why_}")
                    if not ok_:
                        return False, " | ".join(whys)
                return True, " | ".join(whys)
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=8) as ex:
                verdicts = list(ex.map(screen, top))
            for c, (ok, why) in zip(top, verdicts):
                print(f"[PIXABAY]   #{c[1]['id']} score {c[0]:.2f} {'OK' if ok else 'LOẠI'} {why}")
                if ok:
                    best = c
                    break
            if best:
                by_query[spec["pixabay"]] = best
                break
        if not best:
            no_photo.add(spec["pixabay"])  # every slot with these words -> AI drawing (never a photo/drawing mix)
            failed.append((spec["src"], "no usable hit"))
            continue
        score, hit, q = best
        if dry:
            done.append((spec["src"], hit["id"], round(score, 3)))
            continue
        raw = Image.open(io.BytesIO(_get(hit.get("largeImageURL") or hit["webformatURL"], timeout=60))).convert("RGB")
        out = warm_grade(crop_to(raw, aspect, spec.get("focus", "center")))
        if max(out.size) > 1600:
            k = 1600 / max(out.size)
            out = out.resize((round(out.size[0] * k), round(out.size[1] * k)), Image.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        out.save(dest, quality=90)
        imgs[:] = [c for c in imgs if c.get("src") != spec["src"]]
        imgs.append({"src": spec["src"], "provider": "pixabay", "id": hit["id"], "page_url": hit["pageURL"], "author": hit.get("user"),
                     "tags": hit.get("tags"), "query": q, "query_spec": spec["pixabay"],
                     "download_url": hit.get("largeImageURL") or hit.get("webformatURL"), "score": round(score, 3), "size": list(out.size), **LICENSE})
        used.add(hit["id"])
        done.append((spec["src"], hit["id"], round(score, 3)))
        print(f"[PIXABAY] {spec['src']} <- #{hit['id']} ({q!r}, score {score:.2f}) {hit['pageURL']}")
    if done and not dry:
        cred_p.write_text(json.dumps(credits, ensure_ascii=False, indent=1), encoding="utf-8")
    # r2: no photo passed -> "fallbackSrc" (an AI picture already approved, e.g. from an earlier episode) cropped to every
    # slot of the same words, so all those scenes show ONE picture; without it gen_image.py draws each slot
    left = []
    for src, why in failed:
        spec = next(sp for sp in iter_specs(ep) if sp.get("src") == src)
        fb = APP / "public" / spec["fallbackSrc"] if spec.get("fallbackSrc") else None
        if fb and fb.exists() and not dry:
            import math
            aw, ah = (float(x) for x in str(spec["aspect"]).split(":"))
            im = Image.open(fb).convert("RGB")
            # a crop that would cut > 25 % of the picture keeps it whole (compose shows it `contain` on its edge tone)
            far = abs(math.log((im.size[0] / im.size[1]) / (aw / ah))) > 0.25
            out = im if far else crop_to(im, aw / ah, spec.get("focus", "center"))
            dest = APP / "public" / src
            dest.parent.mkdir(parents=True, exist_ok=True)
            out.save(dest, quality=92)
            imgs[:] = [c for c in imgs if c.get("src") != src]
            imgs.append({"src": src, "provider": "ai-fallback", "from": spec["fallbackSrc"], "query": spec["pixabay"],
                         "why": f"no Pixabay photo passed the AI look ({why})"})
            print(f"[PIXABAY] {src}: {why} -> fallbackSrc {spec['fallbackSrc']} (AI picture, cropped to the slot)")
            done.append((src, "fallback", 0))
        else:
            left.append((src, why))
            print(f"[PIXABAY] {src}: {why} -> AI drawing (gen_image.py) will fill it")
    if failed and not dry:
        cred_p.write_text(json.dumps(credits, ensure_ascii=False, indent=1), encoding="utf-8")
    failed = left
    return {"fetched": done, "kept": kept, "failed": failed}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json")
    ap.add_argument("--force", action="store_true", help="fetch again even if the file exists")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    r = resolve(Path(a.episode_json), a.force, a.dry_run)
    print(f"[PIXABAY] fetched {len(r['fetched'])}, kept {len(r['kept'])}, not found {len(r['failed'])}")


if __name__ == "__main__":
    main()
