#!/usr/bin/env python3
"""
fetch_media.py — Color-Filtered Pexels & Pixabay Stock Photo Fetcher (0 Cost)
Reads API keys from environment variables (PEXELS_API_KEY / PIXABAY_API_KEY)
or an untracked local file: ./keys.local.json

Usage:
  python scripts/fetch_media.py pexels --query "minimalist retail shop" --color "#F5F1E8" --orientation landscape --limit 5 --out-dir ./remotion-app/public/sample_assets
  python scripts/fetch_media.py pixabay --query "calculator desk minimal" --colors "white,yellow" --limit 5 --out-dir ./remotion-app/public/sample_assets
"""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCAL_KEYS = ROOT / "keys.local.json"


def load_key(name: str) -> str:
    val = os.environ.get(name, "").strip()
    if val:
        return val
    if LOCAL_KEYS.exists():
        try:
            return str(json.loads(LOCAL_KEYS.read_text(encoding="utf-8-sig")).get(name, "")).strip()
        except Exception:
            return ""
    return ""


def get_json(url: str, headers: dict | None = None) -> dict:
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "MascotExplainerStudio/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "MascotExplainerStudio/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        dest.write_bytes(resp.read())


def search_pexels(query: str, color: str, orientation: str, limit: int, out_dir: str) -> None:
    key = load_key("PEXELS_API_KEY")
    if not key:
        print(json.dumps({"status": "MISSING_KEY", "message": "Set PEXELS_API_KEY env var or keys.local.json (free at https://www.pexels.com/api/)."}, indent=2))
        sys.exit(2)
    params = {"query": query, "per_page": min(max(limit, 1), 20)}
    if orientation in ("portrait", "landscape", "square"):
        params["orientation"] = orientation
    if color:
        params["color"] = color.lstrip("#")
    data = get_json("https://api.pexels.com/v1/search?" + urllib.parse.urlencode(params), {"Authorization": key, "User-Agent": "MascotExplainerStudio/1.0"})
    out_p = Path(out_dir) if out_dir else None
    if out_p:
        out_p.mkdir(parents=True, exist_ok=True)
    items = []
    for i, ph in enumerate(data.get("photos", []), 1):
        u = ph.get("src", {}).get("large2x") or ph.get("src", {}).get("large")
        local = ""
        if out_p and u:
            dest = out_p / f"pexels_{i:02d}_{ph.get('id')}.jpg"
            download(u, dest)
            local = str(dest)
        items.append({"id": ph.get("id"), "avg_color": ph.get("avg_color"), "alt": ph.get("alt", ""), "url": u, "local_file": local})
    return items


def search_pixabay(query: str, colors: str, orientation: str, limit: int, out_dir: str) -> None:
    key = load_key("PIXABAY_API_KEY")
    if not key:
        print(json.dumps({"status": "MISSING_KEY", "message": "Set PIXABAY_API_KEY env var or keys.local.json (free at https://pixabay.com/api/docs/)."}, indent=2))
        sys.exit(2)
    params = {"key": key, "q": query, "image_type": "photo", "safesearch": "true", "per_page": min(max(limit, 3), 20)}
    if orientation in ("portrait", "vertical"):
        params["orientation"] = "vertical"
    elif orientation in ("landscape", "horizontal"):
        params["orientation"] = "horizontal"
    if colors:
        params["colors"] = colors
    data = get_json("https://pixabay.com/api/?" + urllib.parse.urlencode(params))
    out_p = Path(out_dir) if out_dir else None
    if out_p:
        out_p.mkdir(parents=True, exist_ok=True)
    items = []
    for i, hit in enumerate(data.get("hits", [])[:limit], 1):
        u = hit.get("largeImageURL") or hit.get("webformatURL")
        local = ""
        if out_p and u:
            dest = out_p / f"pixabay_{i:02d}_{hit.get('id')}.jpg"
            download(u, dest)
            local = str(dest)
        items.append({"id": hit.get("id"), "tags": hit.get("tags", ""), "url": u, "local_file": local})
    return items


def _get_openverse_headers() -> dict:
    hdr = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    cid = load_key("openverse_client_id")
    csec = load_key("openverse_client_secret")
    if cid and csec:
        try:
            form = urllib.parse.urlencode({"client_id": cid, "client_secret": csec, "grant_type": "client_credentials"}).encode("utf-8")
            req = urllib.request.Request(
                "https://api.openverse.org/v1/auth_tokens/token/",
                data=form,
                headers={"Content-Type": "application/x-www-form-urlencoded", "User-Agent": hdr["User-Agent"]},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as r:
                tok = json.loads(r.read().decode("utf-8")).get("access_token", "")
            if tok:
                hdr["Authorization"] = f"Bearer {tok}"
        except Exception:
            pass
    return hdr


def search_openverse(query: str, media_type: str, limit: int, out_dir: str) -> None:
    """Zero-CAPTCHA commercial-safe search via Openverse API (uses OAuth2 keys if present; defaults audio to CC0/PDM)."""
    ep = "audio" if media_type == "audio" else "images"
    if ep == "audio":
        params = {"q": query, "license": "cc0,pdm", "duration": "short,medium", "page_size": min(max(limit, 1), 20)}
    else:
        params = {"q": query, "license_type": "commercial", "page_size": min(max(limit, 1), 20)}
    data = get_json(f"https://api.openverse.org/v1/{ep}/?" + urllib.parse.urlencode(params), _get_openverse_headers())
    out_p = Path(out_dir) if out_dir else None
    if out_p:
        out_p.mkdir(parents=True, exist_ok=True)
    items = []
    ext = "mp3" if ep == "audio" else "jpg"
    for i, r in enumerate(data.get("results", [])[:limit], 1):
        u = r.get("url")
        local = ""
        if out_p and u:
            safe_id = str(r.get("id", i))[:12]
            dest = out_p / f"openverse_{i:02d}_{safe_id}.{ext}"
            try:
                download(u, dest)
                local = str(dest)
            except Exception:
                local = ""
        items.append({"id": r.get("id"), "title": r.get("title", ""), "license": r.get("license", ""), "url": u, "local_file": local})
    return items


def score_image(path: Path) -> tuple[float, float, bool]:
    """Return (sharpness_laplacian, warm_cream_harmony_0_100, is_blurry) using OpenCV/PIL."""
    try:
        import cv2
        import numpy as np
        im = cv2.imread(str(path))
        if im is None:
            return (0.0, 0.0, True)
        small = cv2.resize(im, (320, 180))
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        sharp = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        is_blur = sharp < 65.0
        # Distance to warm cream palette (#F5F1E8, #D9C8B2, #CC6B49, #6D8C54, #5A4A3A) in RGB
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB).reshape(-1, 3).mean(axis=0)
        palette = np.array([[245, 241, 232], [217, 200, 178], [204, 107, 73], [109, 140, 84], [140, 115, 90]], dtype=np.float32)
        min_dist = float(np.linalg.norm(palette - rgb, axis=1).min())
        harmony = max(0.0, min(100.0, round(100.0 - (min_dist / 180.0) * 100.0, 1)))
        return (round(sharp, 1), harmony, is_blur)
    except Exception:
        return (100.0, 50.0, False)


def build_contact_sheet(items: list[dict], out_p: Path) -> str:
    """Sort downloaded items by (not blurry, harmony + sharpness) and save numbered contact_sheet.jpg."""
    for it in items:
        lf = it.get("local_file", "")
        if lf and Path(lf).exists() and not lf.endswith(".mp3"):
            sharp, harm, is_blur = score_image(Path(lf))
            it["sharpness"] = sharp
            it["color_harmony"] = harm
            it["is_blurry"] = is_blur
            it["_rank"] = (0 if is_blur else 1000) + harm * 5.0 + min(sharp, 400.0) * 0.5
        else:
            it["_rank"] = -1.0
    items.sort(key=lambda x: x.get("_rank", -1.0), reverse=True)
    for it in items:
        it.pop("_rank", None)

    valid = [it for it in items if it.get("local_file") and Path(it["local_file"]).exists() and not it["local_file"].endswith(".mp3")]
    if not valid:
        return ""
    try:
        from PIL import Image, ImageDraw
        tw, th = 420, 260
        cols = 2 if len(valid) <= 4 else 3
        rows = (len(valid) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tw, rows * th), (245, 241, 232))
        draw = ImageDraw.Draw(sheet)
        for idx, it in enumerate(valid, 1):
            it["grid_num"] = idx
            im = Image.open(it["local_file"]).convert("RGB")
            im.thumbnail((tw, th), Image.LANCZOS)
            r, c = (idx - 1) // cols, (idx - 1) % cols
            ox = c * tw + (tw - im.width) // 2
            oy = r * th + (th - im.height) // 2
            sheet.paste(im, (ox, oy))
            tag = "[MO]" if it.get("is_blurry") else f"M:{int(it.get('color_harmony',0))} N:{int(it.get('sharpness',0))}"
            bg = (200, 50, 40) if it.get("is_blurry") else (31, 31, 31)
            draw.rectangle([c * tw + 6, r * th + 6, c * tw + 185, r * th + 34], fill=bg)
            draw.text((c * tw + 14, r * th + 13), f"#{idx}  {tag}", fill=(255, 255, 255))
        sp = out_p / "contact_sheet.jpg"
        sheet.save(sp, quality=90)
        return str(sp)
    except Exception:
        return ""


def main():
    parser = argparse.ArgumentParser(description="Color-filtered Pexels, Pixabay & Openverse stock fetcher")
    sub = parser.add_subparsers(dest="provider", required=True)
    for name in ("pexels", "pixabay", "openverse"):
        p = sub.add_parser(name)
        p.add_argument("--query", required=True)
        p.add_argument("--limit", type=int, default=5)
        p.add_argument("--out-dir", default="")
        p.add_argument("--grid", action="store_true", help="Auto-score blur/color & save numbered contact_sheet.jpg")
        if name == "pexels":
            p.add_argument("--color", default="")
            p.add_argument("--orientation", default="landscape")
        elif name == "pixabay":
            p.add_argument("--colors", default="")
            p.add_argument("--orientation", default="landscape")
        else:
            p.add_argument("--type", choices=("image", "audio"), default="image")
    args = parser.parse_args()
    if args.provider == "pexels":
        items = search_pexels(args.query, args.color, args.orientation, args.limit, args.out_dir)
    elif args.provider == "pixabay":
        items = search_pixabay(args.query, args.colors, args.orientation, args.limit, args.out_dir)
    else:
        items = search_openverse(args.query, args.type, args.limit, args.out_dir)
    sheet_path = ""
    if args.grid and args.out_dir:
        sheet_path = build_contact_sheet(items, Path(args.out_dir))
    print(json.dumps({"provider": args.provider, "count": len(items), "contact_sheet": sheet_path, "items": items}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
