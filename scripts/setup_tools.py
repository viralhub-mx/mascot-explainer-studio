#!/usr/bin/env python3
"""
setup_tools.py — One-command environment & research-skill setup for Mascot Explainer Studio v3.8.
- Verifies FFmpeg, FFprobe, Node.js, npm, and core Python packages (librosa, numpy, Pillow, vieneu).
- Downloads the 4 lightweight research & scriptwriting skill repos into ./tools/:
    1. mvanhorn/last30days-skill        (trend & pain-point discovery, last 30 days)
    2. TubeLabHQ/youtube-research-skills (comment mining & viral breakout analysis)
    3. blader/humanizer                 (remove AI-sounding prose)
    4. danielmiessler/fabric            (4 golden distillation patterns only — lightweight!)
Note: Rhubarb Lip Sync is NO LONGER required in v3.8 (replaced by librosa RMS Vietnamese lip-sync).
"""
import argparse
import io
import shutil
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = ROOT / "tools"
UA = {"User-Agent": "MascotExplainerStudio/3.8"}

SKILL_REPOS = [
    ("last30days", "mvanhorn/last30days-skill", "main"),
    ("youtube-research-skills", "TubeLabHQ/youtube-research-skills", "main"),
    ("humanizer", "blader/humanizer", "main"),
]

FABRIC_PATTERNS = [
    "extract_wisdom",
    "create_micro_summary",
    "improve_writing",
    "write_micro_essay",
]


def download_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return resp.read()


def install_zip_repo(folder_name: str, repo_slug: str, branch: str = "main") -> None:
    target = TOOLS_DIR / folder_name
    if target.exists() and any(target.iterdir()):
        print(f"  [OK] {folder_name} already installed -> {target}")
        return
    url = f"https://github.com/{repo_slug}/archive/refs/heads/{branch}.zip"
    print(f"  [DL] {repo_slug} ...")
    try:
        raw = download_bytes(url)
    except Exception as e:
        print(f"  [WARN] Could not download {repo_slug} ({e}). Install manually: git clone https://github.com/{repo_slug}.git {target}")
        return
    tmp = TOOLS_DIR / f"_{folder_name}_tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        zf.extractall(tmp)
    inner = next((p for p in tmp.iterdir() if p.is_dir()), tmp)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(inner), str(target))
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"  [OK] Installed {folder_name} -> {target}")


def install_fabric_patterns() -> None:
    target = TOOLS_DIR / "fabric-patterns"
    target.mkdir(parents=True, exist_ok=True)
    for pat in FABRIC_PATTERNS:
        out = target / f"{pat}.md"
        if out.exists():
            continue
        url = f"https://raw.githubusercontent.com/danielmiessler/fabric/main/data/patterns/{pat}/system.md"
        try:
            out.write_bytes(download_bytes(url))
        except Exception as e:
            print(f"  [WARN] Could not fetch fabric pattern '{pat}': {e}")
    print(f"  [OK] Fabric 4 golden patterns ready -> {target}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Setup Mascot Explainer Studio v3.8 tools")
    parser.add_argument("--skip-skills", action="store_true", help="Only check system commands, skip downloading skill repos")
    args = parser.parse_args()

    print("=== Mascot Explainer Studio v3.8 — Environment Check ===")
    for cmd in ("ffmpeg", "ffprobe", "node", "npm", "claude", "agy", "sqlite3"):
        found = shutil.which(cmd)
        print(f"  {cmd:8s}: {'OK -> ' + found if found else 'MISSING (install and add to PATH — xem README.md)'}")

    # repo DNA: active_episode/ is not in git -> empty template files so Remotion / tsc compile on a fresh clone
    tpl, act = ROOT / "remotion-app" / "src" / "active_episode.template", ROOT / "remotion-app" / "src" / "active_episode"
    act.mkdir(parents=True, exist_ok=True)
    (ROOT / "remotion-app" / "public" / "active_episode").mkdir(parents=True, exist_ok=True)
    made = [f.name for f in sorted(tpl.glob("*.json")) if not (act / f.name).exists() and shutil.copy2(f, act / f.name)]
    print(f"  active_episode: {'tạo từ mẫu ' + ', '.join(made) if made else 'OK'}")

    for mod in ("librosa", "numpy", "PIL", "vieneu", "mlx_whisper", "faster_whisper"):
        try:
            __import__(mod)
            print(f"  py:{mod:6s}: OK")
        except ImportError:
            print(f"  py:{mod:6s}: MISSING (pip install {mod if mod != 'PIL' else 'pillow'})")

    if not args.skip_skills:
        print("\n=== Installing 4 Research & Scriptwriting Skill Packs ===")
        TOOLS_DIR.mkdir(parents=True, exist_ok=True)
        for folder, slug, branch in SKILL_REPOS:
            install_zip_repo(folder, slug, branch)
        install_fabric_patterns()

    print("\nSetup complete! (Note: Rhubarb is no longer needed — v3.8 uses librosa RMS lip-sync.)")


if __name__ == "__main__":
    main()
