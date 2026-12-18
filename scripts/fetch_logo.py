#!/usr/bin/env python3
"""
fetch_logo.py — Instant Official SVG Brand Logo Fetcher for Rocket (Khau 3)
Sources (0 cost, zero local bloat):
  - svgl (pheralb/svgl): https://api.svgl.app (brand logos)
  - lobe (lobehub/lobe-icons): 340+ AI/LLM brand SVGs
  - iconify (iconify/iconify): 200,000+ vector SVG icons (e.g. lucide:shopping-bag, ph:scales-bold)

  - brand (v3.9, Sếp 18/12/2026 "thiếu logo thực tế"): one command per brand -> remotion-app/public/logos/<brand>.svg,
    tries the colour logo from svgl, then thesvg-color / simple-icons (iconify), then Wikimedia Commons; the source is
    written to remotion-app/public/logos/credits.json. Logos are trademarks: use only to name the company in the
    explainer (nominative use), never altered.

Usage:
  python fetch_logo.py brand meta facebook google tiktok shopee lazada
  python fetch_logo.py svgl --search "tiktok" --out-dir ./assets
  python fetch_logo.py lobe --name "claude-color" --out-dir ./assets
"""
import argparse
import json
import urllib.parse
import urllib.request
from pathlib import Path

HEADERS = {"User-Agent": "StudioVideoAI/1.0"}


def get_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read()


def fetch_svgl(search: str, out_dir: str, limit: int) -> None:
    url = f"https://api.svgl.app?search={urllib.parse.quote(search)}"
    data = json.loads(get_bytes(url).decode("utf-8"))
    out_p = Path(out_dir) if out_dir else None
    if out_p:
        out_p.mkdir(parents=True, exist_ok=True)
    results = []
    for item in data[:limit]:
        title = item.get("title", "logo")
        route = item.get("route", "")
        if isinstance(route, dict):
            route = route.get("light") or route.get("dark") or ""
        local = ""
        if out_p and route:
            safe = "".join(c.lower() if c.isalnum() else "_" for c in title).strip("_")
            dest = out_p / f"logo_{safe}.svg"
            dest.write_bytes(get_bytes(route))
            local = str(dest)
        results.append({"title": title, "category": item.get("category"), "url": route, "local_file": local})
    print(json.dumps({"source": "svgl", "count": len(results), "items": results}, ensure_ascii=False, indent=2))


def fetch_lobe(name: str, out_dir: str) -> None:
    slug = name.strip().lower().replace(".svg", "")
    url = f"https://unpkg.com/@lobehub/icons-static-svg@latest/icons/{urllib.parse.quote(slug)}.svg"
    raw = get_bytes(url)
    out_p = Path(out_dir or ".")
    out_p.mkdir(parents=True, exist_ok=True)
    dest = out_p / f"logo_ai_{slug}.svg"
    dest.write_bytes(raw)
    print(json.dumps({"source": "lobe-icons", "name": slug, "url": url, "local_file": str(dest), "bytes": len(raw)}, indent=2))


def fetch_iconify(query: str, out_dir: str, limit: int, color: str) -> None:
    url = f"https://api.iconify.design/search?query={urllib.parse.quote(query)}&limit={limit}&prefixes=lucide,ph,tabler"
    data = json.loads(get_bytes(url).decode("utf-8"))
    icons = data.get("icons", [])[:limit]
    out_p = Path(out_dir) if out_dir else None
    if out_p:
        out_p.mkdir(parents=True, exist_ok=True)
    results = []
    for ic in icons:
        prefix, name = ic.split(":", 1)
        svg_url = f"https://api.iconify.design/{prefix}/{name}.svg?color={urllib.parse.quote(color)}&width=64&height=64"
        local = ""
        if out_p:
            dest = out_p / f"icon_{prefix}_{name}.svg"
            dest.write_bytes(get_bytes(svg_url))
            local = str(dest)
        results.append({"icon": ic, "url": svg_url, "local_file": local})
    print(json.dumps({"source": "iconify", "count": len(results), "items": results}, ensure_ascii=False, indent=2))


ROOT = Path(__file__).resolve().parent.parent
LOGO_DIR = ROOT / "remotion-app" / "public" / "logos"
# brand -> ordered sources; "svgl:<file>" = https://svgl.app/library/<file>, "iconify:<prefix>:<name>",
# "commons:<File name>" = Wikimedia Commons original file
BRANDS = {
    "meta": ["svgl:meta.svg", "iconify:logos:meta-icon"],
    "facebook": ["svgl:facebook-icon.svg", "iconify:logos:facebook"],
    "google": ["svgl:google.svg", "iconify:logos:google-icon"],
    "tiktok": ["svgl:tiktok-icon-light.svg", "iconify:logos:tiktok-icon"],
    "shopee": ["iconify:thesvg-color:shopee", "iconify:simple-icons:shopee?color=%23EE4D2D"],
    "lazada": ["commons:Lazada (2019).svg", "commons:Lazada .svg"],
    "canva": ["svgl:canva.svg", "iconify:logos:canva", "iconify:simple-icons:canva?color=%2300C4CC"],
    "zalo": ["iconify:simple-icons:zalo?color=%230068FF"],
    "youtube": ["svgl:youtube.svg"],
    "instagram": ["svgl:instagram-icon.svg"],
}


def fetch_brand(names: list[str], force: bool = False) -> int:
    LOGO_DIR.mkdir(parents=True, exist_ok=True)
    cred_p = LOGO_DIR / "credits.json"
    cred = json.loads(cred_p.read_text(encoding="utf-8")) if cred_p.exists() else {}
    bad = 0
    for name in names:
        b = name.lower().strip()
        dest = LOGO_DIR / f"{b}.svg"
        if dest.exists() and not force:
            print(f"[LOGO] {b}: kept {dest.relative_to(ROOT)}")
            continue
        for src in BRANDS.get(b, [f"svgl-search:{b}"]):
            kind, _, ref = src.partition(":")
            try:
                if kind == "svgl":
                    url = f"https://svgl.app/library/{ref}"
                elif kind == "svgl-search":
                    data = json.loads(get_bytes(f"https://api.svgl.app?search={urllib.parse.quote(ref)}").decode("utf-8"))
                    hit = next(x for x in data if x.get("title", "").lower() == ref)
                    url = hit["route"] if isinstance(hit["route"], str) else hit["route"].get("light")
                elif kind == "iconify":
                    pre, _, rest = ref.partition(":")
                    nm, _, q = rest.partition("?")
                    url = f"https://api.iconify.design/{pre}/{nm}.svg?height=256" + (f"&{q}" if q else "")
                else:  # commons
                    url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(ref)
                raw = get_bytes(url)
                if b"<svg" not in raw[:4000]:
                    raise ValueError("not an svg")
                dest.write_bytes(raw)
                cred[b] = {"file": f"logos/{b}.svg", "source": src, "url": url,
                           "note": "trademark of its owner; used only to name the company (nominative use), unaltered"}
                print(f"[LOGO] {b}: {src} -> {dest.relative_to(ROOT)}")
                break
            except Exception as e:
                print(f"[LOGO] {b}: {src} failed ({type(e).__name__})")
        else:
            bad += 1
    cred_p.write_text(json.dumps(cred, ensure_ascii=False, indent=1), encoding="utf-8")
    return bad


def main():
    p = argparse.ArgumentParser(description="Fetch crisp official SVG logos & icons (svgl, lobe-icons, iconify)")
    sub = p.add_subparsers(dest="src", required=True)
    p0 = sub.add_parser("brand", help="official logo per brand name -> remotion-app/public/logos/<brand>.svg")
    p0.add_argument("names", nargs="+")
    p0.add_argument("--force", action="store_true")
    p1 = sub.add_parser("svgl")
    p1.add_argument("--search", required=True)
    p1.add_argument("--out-dir", default="")
    p1.add_argument("--limit", type=int, default=3)
    p2 = sub.add_parser("lobe")
    p2.add_argument("--name", required=True, help="e.g. openai, claude-color, gemini-color, deepseek-color, cursor")
    p2.add_argument("--out-dir", default=".")
    p3 = sub.add_parser("iconify")
    p3.add_argument("--search", required=True, help="e.g. scales, shopping-bag, calculator, shield-alert")
    p3.add_argument("--out-dir", default="")
    p3.add_argument("--limit", type=int, default=3)
    p3.add_argument("--color", default="#1F1F1F", help="Hex stroke color (default: #1F1F1F)")
    args = p.parse_args()
    if args.src == "brand":
        raise SystemExit(1 if fetch_brand(args.names, args.force) else 0)
    if args.src == "svgl":
        fetch_svgl(args.search, args.out_dir, args.limit)
    elif args.src == "lobe":
        fetch_lobe(args.name, args.out_dir)
    else:
        fetch_iconify(args.search, args.out_dir, args.limit, args.color)


if __name__ == "__main__":
    main()
