#!/usr/bin/env python3
"""
fetch_logo.py — Instant Official SVG Brand Logo Fetcher for Rocket (Khau 3)
Sources (0 cost, zero local bloat):
  - svgl (pheralb/svgl): https://api.svgl.app (brand logos)
  - lobe (lobehub/lobe-icons): 340+ AI/LLM brand SVGs
  - iconify (iconify/iconify): 200,000+ vector SVG icons (e.g. lucide:shopping-bag, ph:scales-bold)

Usage:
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


def main():
    p = argparse.ArgumentParser(description="Fetch crisp official SVG logos & icons (svgl, lobe-icons, iconify)")
    sub = p.add_subparsers(dest="src", required=True)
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
    if args.src == "svgl":
        fetch_svgl(args.search, args.out_dir, args.limit)
    elif args.src == "lobe":
        fetch_lobe(args.name, args.out_dir)
    else:
        fetch_iconify(args.search, args.out_dir, args.limit, args.color)


if __name__ == "__main__":
    main()
