#!/usr/bin/env python3
"""
slots.py — image-slot geometry: layout signature, geometry cache, and the EARLY aspect check (before TTS).

The size of an image slot depends only on the card stack of its beat (cards, tokens, renderer code), never on
the voice timings. So:
  * layout_sig(beat)  = hash of the beat's cards without any timing field + design tokens + MascotExplainer.tsx
  * slot geometry is cached by (layout_sig, slot) in outputs/_cache/slotgeom/ (written by image_check.py and here)
  * precheck(ep) composes the episode with ESTIMATED timings (script words at voice_profile words/s), finds every
    slot's layout, renders Slot-Probe only for layouts never measured, and reports wrong "aspect" declarations
    at once — a wrong aspect no longer costs a full TTS + render round.

Usage: python scripts/slots.py episodes/<id>/episode.json      (exit 2 = some declared aspect is wrong)
"""
import json
import math
import subprocess
import sys
from pathlib import Path
import vh_paths  # noqa: E402  nơi ghi kết quả: $VH_JOB_DIR/work (item 47) hoặc outputs/

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vh_cache  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "remotion-app"
ASPECT_TOL = 0.15
TIME_KEYS = {"t", "vsT", "typeT", "sendT", "heartT", "followT", "newT", "afterT", "at", "typeAt", "heartAt", "followAt",
             "newAt", "afterAt", "_anchorT"}


def _strip(o):
    if isinstance(o, dict):
        return {k: _strip(v) for k, v in o.items() if k not in TIME_KEYS}
    if isinstance(o, list):
        return [_strip(v) for v in o]
    return o


def renderer_sig() -> str:
    return vh_cache.key(APP / "src" / "MascotExplainer.tsx", APP / "src" / "design_tokens.json", APP / "src" / "Root.tsx",
                        *sorted((APP / "src" / "khuon").glob("*.ts*")), APP / "src" / "khuon6" / "cu.tsx", ROOT / "config" / "bang_so.json")


def layout_sig(beat: dict, rsig: str | None = None) -> str:
    return vh_cache.key("layout-v1", rsig or renderer_sig(), _strip(beat["cards"]), beat.get("boCuc", ""))


def aspect_of(s: str) -> float:
    w, h = (float(v) for v in s.split(":"))
    return w / h


def aspect_error(slot: str, declared: str, w: int, h: int) -> str | None:
    m = w / h
    if abs(math.log(m / aspect_of(declared))) <= ASPECT_TOL:
        return None
    return f"{slot}: slot is {w}x{h} = {m:.2f}:1 but declared {declared} -> set \"aspect\": \"{round(m * 100)}:100\""


def fake_timings(ep: dict) -> dict:
    """Timings with every script word spread evenly at the profile reading speed (layout only, never rendered)."""
    from vi_text import align_caption, dem_ai, load_pron
    pron = load_pron(ep)
    prof = json.loads((ROOT / "config" / "voice_profile.json").read_text(encoding="utf-8"))
    from bang_so import BS, bua_dau_v5, nhip_uoc
    wps = nhip_uoc(ep)[0]
    cur = float(BS["cu"]["bua_dau"]["cau_1"] if bua_dau_v5(ep) else prof.get("lead_sec", 0.18))
    segs = []
    for seg in ep["segments"]:
        caps, s0 = [], cur
        for ph in seg["phrases"]:
            toks = ph["text"].split()
            dur = max(0.6, (len(toks) + dem_ai(ph["text"])) / wps)
            hyp = [(w, round(i * dur / len(toks), 3), round((i + 1) * dur / len(toks), 3)) for i, w in enumerate(toks)]
            words, _ = align_caption(ph["text"], hyp, dur, pron)
            caps.append({**({"noi": True} if ph.get("noi") else {}), "text": ph["text"], "hl": ph.get("hl", []), "pose": ph.get("pose", seg.get("pose")),
                         "start": round(cur, 3), "end": round(cur + dur, 3),
                         "words": [{**w, "start": round(cur + w["start"], 3), "end": round(cur + w["end"], 3)} for w in words]})
            cur += dur + float(ph.get("pauseAfter", 0))
        cur += float(seg.get("pause", 0.45))
        segs.append({"id": seg["id"], "pose": seg.get("pose"), "start": round(s0, 3), "end": round(cur, 3), "captions": caps})
    return {"totalDuration": cur + 2.5, "speechEnd": cur, "segments": segs}


def compose_estimated(ep: dict) -> dict:
    import compose_scene as cs
    real_meta = cs.image_meta

    def tolerant(spec, where):  # an image still being drawn: geometry does not depend on its pixels
        p = APP / "public" / spec["src"]
        if p.exists():
            return real_meta(spec, where)
        a = aspect_of(spec["aspect"])
        return {**spec, "w": 1000, "h": int(1000 / a), "fitResolved": "cover", "bg": "#F5F1E8"}
    cs.image_meta = tolerant
    try:
        return cs.compose(ep, fake_timings(ep))
    finally:
        cs.image_meta = real_meta


def render_probe(out_dir: Path) -> list[Path]:
    # v4 fix: a fresh sub-folder per render. Remotion pads frame names to the frame count, so with a different number of
    # probes the old frames ("element-3.png") stayed next to the new ones ("element-03.png") and the sorted list shifted
    # every slot onto another slot's frame (G8 judged the wrong picture).
    import time
    out_dir = out_dir / f"r{int(time.time() * 1000)}"
    out_dir.mkdir(parents=True, exist_ok=True)
    import active
    subprocess.run([*active.remotion("render", "src/index.ts", "Slot-Probe", out_dir), "--sequence", "--image-format=png",
                    "--concurrency=4", "--log=error", *active.props_args()], cwd=APP, check=True)
    return sorted(out_dir.glob("*.png"))


def geometry(scene: dict, work: Path, frames: list[Path] | None = None) -> dict:
    """{slot: [x, y, w, h]} for every probe; cached by layout; renders Slot-Probe only for unknown layouts.
    Needs `scene` to be the active scene.json when a render is required."""
    from PIL import Image
    from image_check import magenta_bbox
    rsig = renderer_sig()
    beats = {b["id"]: b for b in scene["beats"]}
    out, missing = {}, []
    for p in scene["probes"]:
        k = vh_cache.key(layout_sig(beats[p["beat"]], rsig), p["slot"], "geo3")
        hit = vh_cache.get("slotgeom", k)
        if hit:
            out[p["slot"]] = hit
        else:
            missing.append((p, k))
    if missing:
        frames = frames or render_probe(work)
        idx = {p["slot"]: i for i, p in enumerate(scene["probes"])}
        for p, k in missing:
            bb = magenta_bbox(Image.open(frames[2 * idx[p["slot"]] + 1]).convert("RGB"))
            if bb:
                geo = [bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1]]
                vh_cache.put("slotgeom", k, geo)
                out[p["slot"]] = geo
    return out


def precheck(ep_path: Path) -> list[str]:
    """Early aspect check with estimated timings. Returns a list of errors (empty = all declared aspects fit)."""
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    scene = compose_estimated(ep)
    if not scene["probes"]:
        return []
    beats = {b["id"]: b for b in scene["beats"]}
    rsig = renderer_sig()
    need_render = any(vh_cache.get("slotgeom", vh_cache.key(layout_sig(beats[p["beat"]], rsig), p["slot"], "geo3")) is None
                      for p in scene["probes"])
    if need_render:  # Slot-Probe reads the active scene.json: write the estimated one (the real compose overwrites it)
        import active
        active.ensure(ep["id"])
        (active.src_dir(ep["id"]) / "scene.json").write_text(json.dumps(scene, ensure_ascii=False), encoding="utf-8")
    geo = geometry(scene, vh_paths.out_root() / ep["id"] / "_work" / "probe_pre")
    errs = []
    for p in scene["probes"]:
        g = geo.get(p["slot"])
        if not g:
            errs.append(f"{p['slot']}: slot not visible in the probe frame")
            continue
        e = aspect_error(p["slot"], p["aspect"], g[2], g[3])
        if e:
            errs.append(e)
    return errs


def main():
    errs = precheck(Path(sys.argv[1]).resolve())
    for e in errs:
        print("[ASPECT]", e)
    print(f"[ASPECT PRECHECK] {'OK' if not errs else str(len(errs)) + ' wrong aspect(s)'}")
    sys.exit(2 if errs else 0)


if __name__ == "__main__":
    main()
