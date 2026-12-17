#!/usr/bin/env python3
"""
compose_scene.py — episode.json (schema v2) + timings.json (word times) -> scene.json for Remotion.

Every card / item / VS badge gets an appear time from the VOICE:
  * "at": "<words of this phrase>"  -> appears when those words are spoken
  * no "at"                         -> appears at the start of its phrase (small stagger)
  * a card whose "key" is already on screen keeps its time (no re-entry)
  * VS appears only once BOTH compared sides are on screen

Gates (exit code != 0, nothing rendered):
  2  an anchor is not found in its phrase / bad card spec / VS without two sides
  3  video length outside [target_min_sec, target_max_sec] (config/voice_profile.json)

Usage: python scripts/compose_scene.py episodes/<id>/episode.json
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vi_text import anchor_words, load_pron  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "remotion-app"
TOKENS = json.loads((APP / "src" / "design_tokens.json").read_text(encoding="utf-8"))
PROFILE = json.loads((ROOT / "config" / "voice_profile.json").read_text(encoding="utf-8"))
FPS = 30

SFX = {
    "header": ("sfx/move-spring.wav", 0.34), "stat": ("sfx/appear-poof.wav", 0.30), "bigstat": ("sfx/boom-hit-soft.wav", 0.42),
    "image": ("sfx/move-zoom-in.wav", 0.30), "question": ("sfx/appear-flip-quick.wav", 0.30), "boxes": ("sfx/move-bounce.wav", 0.30),
    "pills": ("sfx/data-tick.wav", 0.28), "split": ("sfx/move-spring.wav", 0.34), "steps": ("sfx/move-spring.wav", 0.32),
    "cta": ("sfx/move-spring.wav", 0.34), "item": ("sfx/click-button-soft.wav", 0.30), "vs": ("sfx/boom-hit-soft.wav", 0.42),
    "type": ("sfx/data-tick.wav", 0.30), "send": ("sfx/click-button-firm.wav", 0.40), "heart": ("sfx/sfx_ding.wav", 0.36),
    "money": ("sfx/sfx_money.wav", 0.34),
}


class ComposeError(Exception):
    pass


def find_anchor(anchor: str, words: list[dict], where: str, pron: dict) -> float:
    target = anchor_words(anchor, pron)
    if not target:
        raise ComposeError(f"{where}: empty anchor {anchor!r}")
    flat, owner = [], []
    for i, w in enumerate(words):
        for n in w["n"]:
            flat.append(n)
            owner.append(i)
    for s in range(len(flat) - len(target) + 1):
        if flat[s:s + len(target)] == target:
            return words[owner[s]]["start"]
    spoken = " ".join(w["w"] for w in words)
    raise ComposeError(f"{where}: anchor {anchor!r} not found in the spoken words of this phrase: «{spoken}». "
                       f"Write the anchor exactly as it is spoken (numbers in words).")


def image_meta(spec: dict, where: str) -> dict:
    p = APP / "public" / spec["src"]
    if not p.exists():
        raise ComposeError(f"{where}: image not found: {p}")
    if "aspect" not in spec:
        raise ComposeError(f"{where}: image {spec['src']} has no declared slot 'aspect' (e.g. \"16:9\")")
    aw, ah = (float(x) for x in str(spec["aspect"]).split(":"))
    im = Image.open(p).convert("RGB")
    w, h = im.size
    fit = spec.get("fit", "auto")
    if fit == "auto":
        fit = "cover" if abs(math.log((w / h) / (aw / ah))) < 0.25 else "contain"
    small = im.resize((64, 64))
    px = [small.getpixel((x, y)) for x in range(64) for y in (0, 63)] + [small.getpixel((x, y)) for y in range(64) for x in (0, 63)]
    bg = "#%02x%02x%02x" % tuple(sorted(c[i] for c in px)[len(px) // 2] for i in range(3))
    return {**spec, "w": w, "h": h, "fitResolved": fit, "bg": bg}


def has_image(c: dict) -> bool:
    return bool(c.get("image") or (c["type"] == "split" and (c["left"].get("image") or c["right"].get("image"))))


def card_last_time(c: dict) -> float:
    ts = [c["t"]] + [x for x in (c.get("vsT"), c.get("followT")) if x is not None]
    for k in ("items",):
        ts += [i["t"] for i in c.get(k, [])]
    if c["type"] == "split":
        ts += [c["left"]["t"], c["right"]["t"]]
    return max(ts)


def compose(ep: dict, timings: dict) -> dict:
    pron = load_pron()
    tm = TOKENS["timing"]
    if ep.get("schema") != 2:
        raise ComposeError("episode.json must have \"schema\": 2 (see docs/QUY_TRINH_CHUAN.md)")
    caps = []
    for seg, tseg in zip(ep["segments"], timings["segments"]):
        if len(seg["phrases"]) != len(tseg["captions"]):
            raise ComposeError(f"{seg['id']}: timings.json does not match episode.json — rerun build_audio.py")
        for i, (ph, cap) in enumerate(zip(seg["phrases"], tseg["captions"])):
            if ph["text"] != cap["text"]:
                raise ComposeError(f"{seg['id']}#{i}: script changed since the voice was built — rerun build_audio.py")
            caps.append((seg, i, ph, cap))

    last_end = caps[-1][3]["end"]
    duration = round(last_end + float(PROFILE.get("tail_hold_sec", 2.5)), 3)
    if duration - last_end > tm["tailHoldMaxSec"] + 1e-6:
        raise ComposeError(f"tail hold {duration - last_end:.2f}s > {tm['tailHoldMaxSec']}s")

    beats, sfx, shakes, probes = [], [], [], []
    stack: list[dict] = []
    known: dict[str, dict] = {}
    prev_start = 0.0
    for bi, (seg, i, ph, cap) in enumerate(caps):
        where = f"{seg['id']}#{i}"
        start = 0.0 if bi == 0 else max(prev_start, cap["start"] - tm["beatLeadSec"])
        prev_start = start
        words = cap["words"]

        def at(anchor, default, w=where, bi=bi):
            if not anchor:
                return default
            ahead = 0
            m = re.match(r"^\+(\d+):\s*(.+)$", anchor)
            if m:
                ahead, anchor = int(m.group(1)), m.group(2)
                if bi + ahead >= len(caps):
                    raise ComposeError(f"{w}: anchor '+{ahead}:' points past the last phrase")
            src_words = caps[bi + ahead][3]["words"]
            return max(start, find_anchor(anchor, src_words, f"{w} (+{ahead})" if ahead else w, pron) - 0.05)

        if "cards" in ph:
            new_specs, base = ph["cards"], []
        elif "addCards" in ph:
            new_specs, base = ph["addCards"], list(stack)
        else:
            new_specs, base = [], list(stack)
        if bi == 0 and not new_specs:
            raise ComposeError(f"{where}: the first phrase must define 'cards'")

        built, stagger = [], 0
        for ci, spec in enumerate(new_specs):
            key = spec.get("key") or f"{seg['id']}_{i}_{ci}"
            w = f"{where} card {key}"
            if key in known and any(c["key"] == key for c in stack):
                built.append(known[key])  # still on screen -> keep, no re-entry
                continue
            c = json.loads(json.dumps(spec))
            c["key"] = key
            if c.get("type") not in ("header", "stat", "bigstat", "image", "steps", "split", "question", "boxes", "pills", "vs", "cta"):
                raise ComposeError(f"{w}: unknown card type {c.get('type')!r} (a card that only names a key must still be on screen)")
            if c.get("at"):
                c["t"] = at(c["at"], start, w)
            else:
                c["t"] = round(start + stagger * tm["staggerSec"], 3)
                stagger += 1
            for item in c.get("items", []):
                item["t"] = at(item.get("at"), c["t"], w)
                item["t"] = max(item["t"], c["t"])
            if c["type"] == "split":
                c["left"]["t"] = max(c["t"], at(c["left"].get("at"), c["t"], w))
                c["right"]["t"] = max(c["t"], at(c["right"].get("at"), c["t"] + 0.35, w))
                if c.get("vs", True):
                    c["vsT"] = round(max(c["left"]["t"], c["right"]["t"]) + 0.15, 3)
                for side in ("left", "right"):
                    if c[side].get("image"):
                        c[side]["image"] = image_meta(c[side]["image"], f"{w}.{side}")
            if c.get("image"):
                c["image"] = image_meta(c["image"], w)
            if c["type"] == "cta":
                c["typeT"] = at(c.get("typeAt"), c["t"] + 0.4, w)
                c["sendT"] = round(c["typeT"] + 0.06 * len(c["commentSample"]) + 0.35, 3)
                c["heartT"] = max(c["sendT"] + 0.3, at(c.get("heartAt"), c["sendT"] + 0.5, w))
                c["followT"] = max(c["heartT"] + 0.3, at(c.get("followAt"), c["heartT"] + 1.2, w))
            c["grow"] = c.get("grow", 1 if has_image(c) else 0)
            known[key] = c
            built.append(c)
        stack = base + built if "addCards" in ph else (built if "cards" in ph else stack)

        # VS badge between two cards: appears with the later of its neighbours
        for k, c in enumerate(stack):
            if c["type"] != "vs":
                continue
            if k == 0 or k == len(stack) - 1:
                raise ComposeError(f"{where}: 'vs' card needs a card above AND below it")
            if c.get("_beat") is None:
                c["t"] = round(max(card_last_time(stack[k - 1]), stack[k + 1]["t"]) + 0.15, 3)
                c["_beat"] = bi
        beats.append({"id": f"b{bi:02d}_{seg['id']}_{i}", "segment": seg["id"], "start": round(start, 3),
                      "caption": {k: cap[k] for k in ("text", "hl", "pose", "start", "end")} | {
                          "words": [{"w": x["w"], "start": x["start"], "end": x["end"]} for x in words]},
                      "cards": [dict(c) for c in stack]})

    for k, b in enumerate(beats):
        b["end"] = beats[k + 1]["start"] if k + 1 < len(beats) else duration

    # sfx / shakes / image probes, once per card (first appearance)
    seen = set()
    for b in beats:
        for c in b["cards"]:
            if c["key"] in seen:
                continue
            seen.add(c["key"])
            if c["type"] != "vs":
                sfx.append((c["t"], *SFX[c["type"]]))
            else:
                sfx.append((c["t"], *SFX["vs"]))
                shakes.append(c["t"])
            if c["type"] == "bigstat":
                shakes.append(c["t"])
            for it in c.get("items", []):
                if it["t"] > c["t"] + 0.05:
                    sfx.append((it["t"], *SFX["item"]))
            if c["type"] == "split":
                sfx.append((c["right"]["t"], *SFX["image"]))
                if c.get("vsT"):
                    sfx.append((c["vsT"], *SFX["vs"]))
                    shakes.append(c["vsT"])
            if c["type"] == "cta":
                for j in range(4):
                    sfx.append((c["typeT"] + 0.3 * j, *SFX["type"]))
                sfx += [(c["sendT"], *SFX["send"]), (c["heartT"], *SFX["heart"]), (c["followT"], *SFX["item"])]
            if c["type"] in ("stat", "bigstat"):
                sfx.append((c["t"] + tm["countUpSec"], *SFX["money"]))
            slots = []
            if c.get("image"):
                slots.append((c["key"], c["image"], c["t"]))
            if c["type"] == "split":
                for side in ("left", "right"):
                    if c[side].get("image"):
                        slots.append((f"{c['key']}.{side}", c[side]["image"], c[side]["t"]))
            for slot, img, t0 in slots:
                t_probe = None
                for cand in (max(card_last_time(c), t0) + 0.9, t0 + 0.6, t0 + 0.35):
                    host = next((x for x in beats if x["start"] <= cand < x["end"]), None)
                    if host and any(k["key"] == c["key"] for k in host["cards"]):
                        t_probe, b_probe = cand, host
                        break
                if t_probe is None:
                    raise ComposeError(f"image slot {slot} is never on screen long enough (card replaced too early)")
                probes.append({"key": c["key"], "beat": b_probe["id"], "t": round(t_probe, 3), "slot": slot, "src": img["src"],
                               "aspect": img["aspect"], "sentence": b_probe["caption"]["text"], "meaning": img.get("meaning"),
                               "forbid": img.get("forbid", [])})
    sfx.sort()
    dedup, last = [], -9.0
    for t, f, v in sfx:
        if t - last >= 0.18 and t < duration:
            dedup.append({"t": round(t, 3), "file": f, "vol": v})
            last = t
    for b in beats:
        for c in b["cards"]:
            c.pop("_beat", None)

    lo, hi = PROFILE["target_min_sec"], PROFILE["target_max_sec"]
    scene = {"schema": 2, "id": ep["id"], "fps": FPS, "durationSec": duration, "frames": int(math.ceil(duration * FPS)),
             "lastSpeechEnd": last_end, "channelName": ep["channelName"], "channelTagline": ep["channelTagline"],
             "signTextLines": ep.get("signTextLines", ["Đến lượt", "bạn!"]), "beats": beats, "sfx": dedup,
             "shakes": sorted(set(round(s, 3) for s in shakes)), "probes": probes}
    if not (lo <= duration <= hi):
        scene["_length_error"] = f"video {duration:.2f}s outside {lo}-{hi}s"
    return scene


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json")
    ap.add_argument("--timings", default=str(APP / "src" / "active_episode" / "timings.json"))
    ap.add_argument("--out", default=str(APP / "src" / "active_episode" / "scene.json"))
    a = ap.parse_args()
    ep = json.loads(Path(a.episode_json).read_text(encoding="utf-8-sig"))
    timings = json.loads(Path(a.timings).read_text(encoding="utf-8"))
    try:
        scene = compose(ep, timings)
    except ComposeError as e:
        print(f"[COMPOSE FAIL] {e}")
        sys.exit(2)
    Path(a.out).write_text(json.dumps(scene, ensure_ascii=False, indent=1), encoding="utf-8")
    n_cards = len({c["key"] for b in scene["beats"] for c in b["cards"]})
    print(f"[COMPOSE] {len(scene['beats'])} beats, {n_cards} cards, {len(scene['probes'])} image slots, "
          f"{scene['durationSec']:.2f}s (last word {scene['lastSpeechEnd']:.2f}s) -> {a.out}")
    if "_length_error" in scene:
        print(f"[GATE FAIL] {scene['_length_error']}. Kịch bản cần sửa (thêm/bớt ý), không kéo giãn giọng hay khoảng lặng.")
        sys.exit(3)


if __name__ == "__main__":
    main()
