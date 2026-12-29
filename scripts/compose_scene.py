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
  3  video length from the 120 s ceiling on (always), or under 45 s with VH_STRICT_RULES=1 (config/bang_so.json, scripts/ngoai_le.py)

Usage: python scripts/compose_scene.py episodes/<id>/episode.json
"""
import argparse
import json
import os
import math
import re
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import khuon  # noqa: E402  khuôn mới "khuon": "v5"
import ngoai_le as NL  # noqa: E402
from bang_so import la_khuon_moi  # noqa: E402
from vi_text import anchor_words, load_pron  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "remotion-app"
TOKENS = json.loads((APP / "src" / "design_tokens.json").read_text(encoding="utf-8"))
PROFILE = json.loads((ROOT / "config" / "voice_profile.json").read_text(encoding="utf-8"))
FPS = 30

# v4 (Sếp 18/12/2026, docs/QUY_TAC_HIEU_UNG.md phần 2): a sound follows the MEANING of the visual event, not the card
# type. Same meaning = same family for the whole video (files rotate only inside one family); the reference file is
# the loudness each family is matched to, so a new file cannot stick out.
#   family: (files, reference file, volume)
SFX_FAMILY = {
    "section": (["sfx/whoosh_1.wav", "sfx/whoosh_2.wav"], "sfx/move-zoom-in.wav", 0.30),   # new numbered header / part
    "card": (["sfx/move-zoom-in.wav"], "sfx/move-zoom-in.wav", 0.24),                       # a MAIN card / photo enters
    "pop": (["sfx/pop_1.wav", "sfx/pop_2.wav"], "sfx/appear-poof.wav", 0.28),               # a label / logo pops on its word
    "ting": (["sfx/ting_1.wav", "sfx/ting_2.wav"], "sfx/sfx_ding.wav", 0.26),               # a number shows / lands
    "mark": (["sfx/marker_swipe_1.wav", "sfx/marker_swipe_2.wav"], "sfx/move-zoom-in.wav", 0.30),  # highlight, circle
    "circle": (["sfx/marker_swipe_1.wav", "sfx/marker_swipe_2.wav"], "sfx/move-zoom-in.wav", 0.30),  # same family, the
    # circle is the point of its sentence ("một triệu đó") -> it wins over a highlight close before it
    "strike": (["sfx/marker_strike_1.wav", "sfx/marker_strike_2.wav"], "sfx/boom-hit-soft.wav", 0.34),  # red X, strike
    "check": (["sfx/check_2.wav"], "sfx/sfx_ding.wav", 0.30),                               # green tick
    "coin": (["sfx/coin_1.wav", "sfx/coin_2.wav"], "sfx/sfx_money.wav", 0.26),              # a coin flies
    "money": (["sfx/sfx_money.wav"], "sfx/sfx_money.wav", 0.30),                            # an invoice total
    "stamp": (["sfx/stamp_1.wav", "sfx/stamp_2.wav"], "sfx/boom-hit-soft.wav", 0.40),       # stamp + shake (max 2)
    "question": (["sfx/question_blip_1.wav", "sfx/question_blip_2.wav"], "sfx/appear-flip-quick.wav", 0.30),
    "vs": (["sfx/boom-hit-soft.wav"], "sfx/boom-hit-soft.wav", 0.42),                       # only with compare=true
    "type": (["sfx/data-tick.wav"], "sfx/data-tick.wav", 0.30),
    "send": (["sfx/click-button-firm.wav"], "sfx/click-button-firm.wav", 0.40),
    "heart": (["sfx/sfx_ding.wav"], "sfx/sfx_ding.wav", 0.36),
    "item": (["sfx/click-button-soft.wav"], "sfx/click-button-soft.wav", 0.24),
    # khuôn v5: mỗi việc của cú một họ tiếng (Sếp chê tiếng đơn điệu)
    "cu_go": (["sfx/click-button-medium.wav", "sfx/click-clip-soft.wav"], "sfx/click-button-firm.wav", 0.36),
    "cu_day": (["sfx/move-spring.wav"], "sfx/move-zoom-in.wav", 0.32),
    "cu_keo": (["sfx/move-bounce.wav"], "sfx/move-zoom-in.wav", 0.32),
    "cu_hat": (["sfx/appear-flip-quick.wav"], "sfx/move-zoom-in.wav", 0.36),
    "bua": (["sfx/stamp_1.wav"], "sfx/stamp_2.wav", 0.62),  # một nhát búa gỗ kết phiên: gọn, tắt trước khi vào lời
    "cu_xe": (["sfx/marker_strike_1.wav", "sfx/marker_strike_2.wav"], "sfx/boom-hit-soft.wav", 0.36),
}
# a list (logos / icons / checks read one by one) is ONE event: every item sounds, same family, 4-6 dB under a
# single cue, pitch rising with its place (file k of the list family); the 0.8 s rule does not split it
SFX_LIST = {"pop": ["sfx/list_pop_1.wav", "sfx/list_pop_2.wav", "sfx/list_pop_3.wav", "sfx/list_pop_4.wav"],
            "check": ["sfx/check_1.wav", "sfx/check_2.wav", "sfx/check_3.wav", "sfx/check_4.wav"]}
LIST_DB = -5.0
# card type -> the sound of its entrance (only main cards; a secondary card that builds up under a header is silent)
CARD_SFX = {"header": "section", "image": "card", "split": "card", "invoice": "card", "flow": "card", "calc": "card",
            "logos": "card", "icons": "card", "bars": "card", "bar_threshold": "card", "beforeafter": "card", "steps": "card",
            "boxes": "card", "stat": "ting", "bigstat": "ting", "strike": "card", "cta": "section", "question": "question",
            "kinetic": "card", "progress": None, "pills": None, "emphasis": None}
# when two cues of different kinds fall within SFX_GAP_SEC, the more meaningful one stays
SFX_PRIORITY = {"bua": 10, "cu_go": 8, "cu_day": 8, "cu_keo": 8, "cu_hat": 8, "cu_xe": 8, "stamp": 9, "strike": 8, "vs": 8, "section": 7, "circle": 7, "mark": 6, "question": 6, "check": 5, "money": 5, "ting": 4,
                "coin": 4, "pop": 3, "card": 2, "item": 1}
SFX_GAP_SEC = 0.8
SFX_FREE = ("type", "send", "heart")  # the CTA sequence keeps its own rhythm
# v3.9 r2 (Sếp: bớt giật): the default rotation is calm only; zoom_slam / flip_card only when a phrase asks ("enter")
ENTER_ANIMS = ["slide_left", "pop_up", "slide_right", "drop_in"]
ALL_ENTER = ("pop_up", "slide_left", "slide_right", "zoom_slam", "flip_card", "drop_in", "morph", "reveal", "match_wipe")


def hash_seed(s: str) -> int:
    """same as the upstream TSX hashSeed: (acc * 31 + charCode) >>> 0, start 7"""
    acc = 7
    for ch in s:
        acc = (acc * 31 + ord(ch)) & 0xFFFFFFFF
    return acc


_LEVEL: dict[str, float] = {}


def sfx_level_db(rel: str) -> float:
    """RMS (dB) of the audible part of a sound file (samples above -50 dBFS)."""
    if rel not in _LEVEL:
        import subprocess
        import numpy as np
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(APP / "public" / rel), "-ac", "1", "-ar", "24000", "-f", "f32le",
                              "pipe:1"], stdout=subprocess.PIPE, check=True).stdout
        a = np.frombuffer(raw, np.float32)
        a = a[np.abs(a) > 10 ** (-50 / 20)]
        _LEVEL[rel] = float(10 * np.log10(np.mean(a ** 2) + 1e-12)) if a.size else -60.0
    return _LEVEL[rel]


class SfxPicker:
    """file of a cue: rotates inside its family (never the same file twice in a row when the family has 2+)"""
    def __init__(self, ep_id: str):
        self.cursor, self.last = hash_seed(ep_id or "mau"), ""

    def __call__(self, kind: str, list_pos: int | None = None) -> tuple[str, float]:
        files, ref, vol = SFX_FAMILY[kind]
        if list_pos is not None and kind in SFX_LIST:
            cand = SFX_LIST[kind][min(list_pos, len(SFX_LIST[kind]) - 1)]
            gain = 10 ** ((sfx_level_db(ref) - sfx_level_db(cand) + LIST_DB) / 20)
            return cand, round(min(1.0, vol * gain), 3)
        cand = files[0]
        for k in range(len(files)):
            cand = files[(self.cursor + k) % len(files)]
            if cand != self.last or len(files) == 1:
                self.cursor += k + 1
                break
        self.last = cand
        gain = 10 ** ((sfx_level_db(ref) - sfx_level_db(cand)) / 20)
        if list_pos is not None:
            gain *= 10 ** (LIST_DB / 20)
        return cand, round(min(1.0, vol * gain), 3)


def follow_text(ep: dict) -> str:
    """Follow strip = '+ FOLLOW' + channel [+ ' · ' + tagline] on ONE line: measured with the real font at the
    label size; the tagline is dropped when it would not fit (v3.8: the strip wrapped to 2 lines in round 4)."""
    from PIL import ImageFont
    fdir = APP / "public" / "fonts"
    lab = TOKENS["font"]["label"]
    f_black = ImageFont.truetype(str(fdir / "BeVietnamPro-Black.ttf"), lab)
    f_xb = ImageFont.truetype(str(fdir / "BeVietnamPro-ExtraBold.ttf"), lab)
    z = TOKENS["zone"]
    avail = (1080 - z["left"] - z["right"]) - 2 * 26 - 2 * 3 - 14 - 24  # padding, border, gap, safety
    room = avail - f_black.getlength("+ FOLLOW")
    full = f"{ep['channelName']} · {ep['channelTagline']}" if ep.get("channelTagline") else ep["channelName"]
    if f_xb.getlength(full) <= room:
        return full
    print(f"[COMPOSE] follow strip: tagline dropped to keep one line ({f_xb.getlength(full):.0f} px > {room:.0f} px)")
    return ep["channelName"]


CARD_TYPES = ("header", "stat", "bigstat", "image", "steps", "split", "question", "boxes", "pills", "vs", "cta",
              "strike", "bars", "beforeafter", "bar_threshold", "calc", "flow", "logos", "invoice", "icons", "kinetic", "progress",
              "hienThi", "khungCuoi")  # khuôn v5 (scripts/khuon.py, docs/KHUON_V5.md)
# v3.9: cards that are a picture / logo / icon / motion graphic (Sếp: "mỗi câu có ảnh/logo/icon/động hoạ")
VISUAL_TYPES = ("image", "flow", "logos", "invoice", "icons", "kinetic", "progress", "hienThi", "khungCuoi")
# cards that never stand still while on screen (Ken Burns photo, coins loop, floating logos/icons)
LIVE_TYPES = ("flow", "logos", "icons", "invoice", "cta", "hienThi", "khungCuoi")  # cta: typing cursor + beating heart
BIG_TYPES = ("bigstat", "image", "stat", "bars", "beforeafter", "strike", "bar_threshold", "calc")  # cards that fill the middle of a twist scene
OPS = {"+": lambda a, b: a + b, "−": lambda a, b: a - b, "-": lambda a, b: a - b, "×": lambda a, b: a * b,
       "x": lambda a, b: a * b, "÷": lambda a, b: a / b}


def num_of(v) -> float | None:
    """20000, "20.000đ", "6%" (-> 0.06), "7,5%", "200 triệu" -> number (Vietnamese separators)."""
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"(\d[\d.,]*)", str(v))
    if not m:
        return None
    raw = m.group(1)
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", raw):
        raw = raw.replace(".", "")
    x = float(raw.replace(",", "."))
    tail = str(v)[m.end():].strip().lower()
    if tail.startswith("%"):
        x /= 100
    elif tail.startswith("triệu"):
        x *= 1e6
    elif tail.startswith(("nghìn", "ngàn", "k")):
        x *= 1e3
    return x


def check_steps(c: dict, w: str) -> None:
    """Steps: each item declares its operator 'op' (shown on screen) — nothing is hard-coded.
    If items carry numeric 'value's the chain is evaluated left to right and every '=' must hold."""
    items = c["items"]
    for k, it in enumerate(items):
        if "symbol" in it:
            rule(f"{w}: steps item uses old 'symbol'; declare 'op' ('+','−','×','÷','=','→') and 'value'")
        if k > 0 and it.get("op") not in ("+", "−", "-", "×", "x", "÷", "=", "→"):
            rule(f"{w}: steps item {k + 1} needs 'op' in + − × ÷ = →")
    vals = [num_of(it.get("value")) if it.get("value") is not None else None for it in items]
    if all(v is not None for v in vals):
        acc = vals[0]
        for k in range(1, len(items)):
            op, v = items[k].get("op", "+"), vals[k]
            if op == "=":
                if abs(acc - v) > max(0.5, abs(v) * 1e-6):
                    rule(f"{w}: steps arithmetic wrong at item {k + 1}: chain gives {acc:g}, card says {v:g}")
            elif op == "→":
                acc = v
            else:
                acc = OPS[op](acc, v)
    elif any(v is not None for v in vals):
        rule(f"{w}: steps give 'value' to some items but not all (all or none)")


class ComposeError(Exception):
    pass


# v3.8 (Sếp 18/12/2026): only the 6 run_qa gates block; the picture rules below ("luật hình", length) still run but
# WARN — collected here, printed, written to scene.json "_warnings" and shown by run_qa as W_compose_rules.
# VH_STRICT_RULES=1 turns them back into hard stops. Data errors (missing anchor/image/aspect, unknown card) still stop.
RULE_WARNINGS: list[str] = []


def warn(msg: str) -> None:
    """v3.9 motion/picture checks: always a warning (never blocks, even with VH_STRICT_RULES)"""
    RULE_WARNINGS.append(msg)
    print(f"[RULE WARN] {msg}")


def rule(msg: str) -> None:
    if os.environ.get("VH_STRICT_RULES") == "1":
        raise ComposeError(msg)
    RULE_WARNINGS.append(msg)
    print(f"[RULE WARN] {msg}")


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
    if khuon.la_the_khuon(c):
        return any(True for _ in khuon.anh_cua(c))
    return bool(c.get("image") or (c["type"] == "split" and (c["left"].get("image") or c["right"].get("image")))
                or (c["type"] == "beforeafter" and (c["before"].get("image") or c["after"].get("image"))))


def is_visual(c: dict) -> bool:
    if c["type"] in VISUAL_TYPES or has_image(c):
        return True
    if c["type"] == "header" and c.get("icon"):
        return True
    return c["type"] == "split" and any(c[sd].get(k) for sd in ("left", "right") for k in ("logo", "icon"))


def motion_times(c: dict) -> list[float]:
    """every moment this card starts a new movement (appear, item, VS, stamp, circle, coins ...)"""
    ts = [c["t"]] + [c[k] for k in ("endT", "vsT", "newT", "afterT", "resultT", "noteT", "amountT", "coinT", "totalT", "typeT", "sendT",
                                    "heartT", "followT") if c.get(k) is not None]
    ts += [c[k] for k in ("soT", "matT", "temT", "moiT", "guiT") if c.get(k) is not None] + ([c["buaT"]] if c.get("buaT") else [])
    ts += [it["t"] for it in c.get("items", [])] + [it[k] for it in c.get("items", []) for k in ("markT", "hlT", "circleT") if it.get(k) is not None]
    for sd in ("left", "right", "from", "to"):
        if isinstance(c.get(sd), dict) and c[sd].get("t") is not None:
            ts.append(c[sd]["t"])
    for k in ("stamp", "circle"):
        if isinstance(c.get(k), dict) and c[k].get("t") is not None:
            ts.append(c[k]["t"])
    return ts


def card_last_time(c: dict) -> float:
    ts = [c["t"]] + [x for x in (c.get("vsT"), c.get("followT"), c.get("newT"), c.get("afterT")) if x is not None]
    for k in ("items",):
        ts += [i["t"] for i in c.get(k, [])]
    if c["type"] == "split":
        ts += [c["left"]["t"], c["right"]["t"]]
    return max(ts)


def motion_warnings(beats: list[dict], tm: dict) -> None:
    """v3.9 (Sếp 18/12/2026, warnings only): (a) every sentence starts >= 1 new movement in the card zone;
    (b) the card zone never stands still > staticMaxSec (a photo with Ken Burns, coins, floating logos count as moving);
    (c) sentences whose cards are text only (no photo/logo/icon/motion graphic) <= textOnlyMaxFrac of all sentences."""
    still_max = float(tm.get("staticMaxSec", 1.5))
    text_only = []
    for b in beats:
        cards = [c for c in b["cards"] if c["type"] != "vs"]
        if not any(is_visual(c) for c in cards):
            text_only.append(b["id"])
        ev = sorted(t for c in b["cards"] for t in motion_times(c) if b["start"] - 1e-6 <= t < b["end"])
        if not ev:
            warn(f"{b['id']}: no new movement in this sentence (add an item/stamp/circle/photo/logo)")
        if any(c["type"] in LIVE_TYPES or has_image(c) for c in cards):
            continue
        pts = [b["start"]] + ev + [b["end"]]
        gap = max(y - x for x, y in zip(pts, pts[1:]))
        if gap > still_max:
            warn(f"{b['id']}: card zone stands still {gap:.1f}s > {still_max}s (add a photo, motion graphic or timed item)")
    emph = sorted({c["key"] for b in beats for c in b["cards"] if c.get("emphasis")})
    if len(emph) > 2:
        warn(f"emphasis on {len(emph)} cards {emph} > 2 — shake/slam/bounce only on the 1-2 strongest moments of the video")
    lim = float(tm.get("textOnlyMaxFrac", 0.25))
    if beats and len(text_only) > lim * len(beats):
        warn(f"text-only sentences {len(text_only)}/{len(beats)} > {lim:.0%}: {text_only} — give them a photo/logo/icon/motion graphic")


def compose(ep: dict, timings: dict) -> dict:
    from pixabay_media import fill_src
    fill_src(ep)  # "pixabay" slots without "src" -> episodes/<id>/px_<query>_<aspect>.jpg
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
    duration = round(last_end + float(ep.get("tailHoldSec", PROFILE.get("tail_hold_sec", 2.5))), 3)  # r3: an episode may shorten the end hold
    if duration - last_end > tm["tailHoldMaxSec"] + 1e-6:
        rule(f"tail hold {duration - last_end:.2f}s > {tm['tailHoldMaxSec']}s")

    moi = la_khuon_moi(ep)
    if moi:  # "kieu": "auto" -> máy xoay vòng chọn, tránh 2 tập trước
        import active
        import xoay_vong
        try:
            for cho, k in xoay_vong.dien(ep, active.src_dir(ep["id"]) / "xoay_vong.json").items():
                print(f"[XOAY VÒNG] {cho}: {k}")
        except khuon.KhuonError as e:
            raise ComposeError(str(e)) from e
    beats, sfx, shakes, probes = [], [], [], []
    extra_cues: list = []
    scene_no, enter_seed = -1, hash_seed(ep["id"])
    pick = SfxPicker(ep["id"])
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

        def mark(el: dict, anchor_key: str = "at"):
            """remember when the anchor word is spoken -> G11 checks nothing shows > 0.3 s before its word"""
            if el.get(anchor_key):
                el["_anchorT"] = round(at(el[anchor_key], start), 3)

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
                kc = known[key]
                # v4 overlays on a card that stays (same object, new emphasis on THIS sentence's word):
                #   "cross": {"at": "Không phải"}   big red X drawn over the whole card (negation of the group)
                #   "circleRow": i, "circleAt": w     hand-drawn circle round row i's value (invoice)
                if isinstance(spec.get("cross"), dict):
                    if not spec["cross"].get("at"):
                        rule(f"{w}: 'cross' needs 'at' = the negating words ('không phải', 'sai', 'bỏ')")
                    kc["cross"] = {"t": round(at(spec["cross"].get("at"), start, w), 3)}
                    extra_cues.append((kc["cross"]["t"], "strike"))
                if spec.get("circleRow") is not None:
                    it = kc["items"][int(spec["circleRow"])]
                    it["circleT"] = round(max(start, at(spec.get("circleAt"), start + 0.3, w)), 3)
                    extra_cues.append((it["circleT"], "circle"))
                built.append(kc)  # still on screen -> keep, no re-entry
                continue
            c = json.loads(json.dumps(spec))
            c["key"] = key
            if c.get("type") not in CARD_TYPES:
                raise ComposeError(f"{w}: unknown card type {c.get('type')!r} (a card that only names a key must still be on screen)")
            if c.get("at"):
                c["t"] = at(c["at"], start, w)
            else:
                # v4 sections layout: the part enters as ONE block (no header alone with an empty zone under it)
                c["t"] = round(start + (0 if ep.get("layout") == "sections" else stagger * tm["staggerSec"]), 3)
                stagger += 1
            mark(c)
            gap_it = {"logos": 0.22, "icons": 0.18, "invoice": 0.3, "kinetic": 0.35}.get(c["type"], 0.0)  # v3.9 one-by-one entrance
            for k_it, item in enumerate(c.get("items", [])):
                # an un-anchored first item is on with its card (no greyed-out empty row); an anchored item waits for its word
                # r3 (Sếp 18/12: khung gần trống khi thẻ đang vào): the FIRST item is on with its card even if anchored,
                # so a card never enters as an empty frame waiting for a word late in the sentence
                # logos/icons keep their word (Neon K5: a logo before its name is "early"); not-yet items there are
                # drawn as dashed placeholder slots instead, so the card is never near-empty either
                # v4: a pill/label waits for its word too (it says the point of the word; empty space is no placeholder)
                item["t"] = c["t"] if k_it == 0 and c["type"] not in ("logos", "icons", "pills") else max(c["t"], at(item.get("at"), round(c["t"] + gap_it * k_it, 3), w))
                if k_it == 0 and c["type"] in ("logos", "icons") and item.get("at"):
                    # v4.2 (G17: thẻ logo chỉ có tiêu đề 0,5 s): the first logo/icon may lead its word by
                    # 0.25 s (G11 allows 0.3 s), so the card is never text-only for 0.5 s at the sentence start
                    item["t"] = round(max(c["t"], item["t"] - 0.25), 3)
                mark(item)
                if c["type"] == "invoice":
                    # v4 (Sếp: hiệu ứng hợp nghĩa): the row being TALKED ABOUT is highlighted (marker under the row);
                    # a circle only round the value named ("một triệu đó"). Never a red line through a row.
                    if item.get("mark") or item.get("highlightAt"):
                        item["hlT"] = round(max(item["t"] + 0.15, at(item.get("highlightAt") or item.get("markAt"), item["t"] + 0.2, w)), 3)
                    if item.get("circleAt"):
                        item["circleT"] = round(max(item["t"] + 0.3, at(item["circleAt"], item["t"] + 0.35, w)), 3)
                if c["type"] == "logos" and item.get("check") and k_it == 0 and not item.get("at"):
                    pass
            if c["type"] == "flow":
                for sd in ("from", "to"):
                    if not isinstance(c.get(sd), dict):
                        raise ComposeError(f"{w}: flow needs 'from' and 'to' nodes")
                    # v4 (Sếp): both ends on with the card (no dashed empty target), then the arrow draws, then coins
                    c[sd]["t"] = c["t"] if sd == "from" or not c[sd].get("at") else max(c["t"], at(c[sd]["at"], c["t"], w))
                c["coinT"] = round(max(c["from"]["t"] + 0.35, c["to"]["t"] + 0.35, c["t"] + 0.8), 3)  # after the arrow is drawn
                if isinstance(c.get("tax"), dict):
                    # v4: after the coins reach B, part of a coin turns back to the tax node on "thu thuế"
                    c["tax"]["t"] = round(max(c["coinT"] + 0.8, at(c["tax"].get("at"), c["coinT"] + 0.8, w)), 3)
                c["amountT"] = max(c["coinT"], at(c.get("amountAt"), c["coinT"] + 0.4, w))
                if c.get("note"):
                    c["noteT"] = max(c["amountT"], at(c.get("noteAt"), c["amountT"] + 0.5, w))
            if c["type"] == "progress":
                c["endT"] = max(c["t"] + 0.5, at(c.get("endAt"), c["t"] + 2.0, w))
            if c["type"] == "invoice" and c.get("total"):
                c["totalT"] = max(c["items"][-1]["t"] + 0.3 if c.get("items") else c["t"], at(c.get("totalAt"), (c["items"][-1]["t"] if c.get("items") else c["t"]) + 0.5, w))
            if c["type"] == "steps":
                check_steps(c, w)
            if c["type"] == "bars":
                for it in c["items"]:
                    if num_of(it.get("value")) is None or num_of(it["value"]) <= 0:
                        raise ComposeError(f"{w}: bars item {it.get('label')!r} needs a positive numeric 'value'")
                    shown = num_of(it.get("display", it["value"]))
                    if shown is not None and abs(shown - num_of(it["value"])) > abs(num_of(it["value"])) * 0.01:
                        raise ComposeError(f"{w}: bars item {it.get('label')!r} shows {it.get('display')} but value is {it['value']}")
                mx = max(num_of(it["value"]) for it in c["items"])
                for it in c["items"]:
                    it["frac"] = round(num_of(it["value"]) / mx, 4)  # bar length = exact ratio
            if c["type"] == "bar_threshold":  # v3.8 upstream card, heights checked like bars
                vals = []
                for it in c["items"]:
                    v = num_of(it.get("value"))
                    if v is None or v <= 0:
                        raise ComposeError(f"{w}: bar_threshold item {it.get('label')!r} needs a positive numeric 'value'")
                    shown = num_of(it.get("display", it["value"]))
                    if shown is not None and abs(shown - v) > abs(v) * 0.01:
                        raise ComposeError(f"{w}: bar_threshold item {it.get('label')!r} shows {it.get('display')} but value is {it['value']}")
                    vals.append(v)
                th = num_of(c.get("threshold"))
                if th is None or th <= 0:
                    raise ComposeError(f"{w}: bar_threshold needs a positive numeric 'threshold'")
                top = num_of(c.get("max")) or 1.15 * max(vals + [th])
                for it, v in zip(c["items"], vals):
                    it["frac"] = round(v / top, 4)
                c["thresholdFrac"] = round(th / top, 4)
                if c.get("note"):
                    c["noteT"] = max(c["t"], at(c.get("noteAt"), max(it["t"] for it in c["items"]) + 0.6, w))
            if c["type"] == "calc":
                c["resultT"] = max(c["t"] + 0.4, at(c.get("resultAt"), max([it["t"] for it in c["items"]] + [c["t"]]) + 0.6, w))
                if c.get("morphFrom"):
                    # v4 morph = the SAME object goes on: the amount pill of the previous flow flies whole into the result
                    src = known.get(c["morphFrom"])
                    if not src or not src.get("amount"):
                        raise ComposeError(f"{w}: morphFrom {c['morphFrom']!r} must be an earlier flow card with an 'amount'")
                    if str(src["amount"]) != str(c.get("resultValue")):
                        raise ComposeError(f"{w}: morphFrom amount {src['amount']!r} != resultValue {c.get('resultValue')!r}")
                    c["morphIn"] = {"text": src["amount"], "t": c["t"]}
                    c["resultT"] = round(c["t"] + 0.55, 3)
            if c["type"] == "strike":
                if not c.get("reason"):
                    raise ComposeError(f"{w}: a red strike needs 'reason' (negation 'không phải/sai/bỏ' or old->new number); "
                                       f"to stress a correct line use a highlight or a circle")
                c["newT"] = max(c["t"] + 0.5, at(c.get("newAt"), c["t"] + 0.6, w))
            if c["type"] == "beforeafter":
                c["afterT"] = max(c["t"] + 0.4, at(c.get("afterAt"), c["t"] + 0.6, w))
                for side in ("before", "after"):
                    if c[side].get("image"):
                        c[side]["image"] = image_meta(c[side]["image"], f"{w}.{side}")
            if c["type"] == "split":
                for side in ("left", "right"):
                    if str(c[side].get("at", "")).startswith("+"):
                        rule(f"{w}.{side}: both sides of a comparison must appear in the sentence that talks "
                                           f"about them — no '+N:' anchors on split sides (move the split to that sentence)")
                c["left"]["t"] = max(c["t"], at(c["left"].get("at"), c["t"], w))
                c["right"]["t"] = max(c["t"], at(c["right"].get("at"), c["t"], w))
                mark(c["left"]), mark(c["right"])
                if isinstance(c.get("mid"), dict):  # v4: a group of 3 pictures (no compare)
                    if c.get("compare"):
                        raise ComposeError(f"{w}: a 3-picture group is a list, not a comparison (no 'compare' with 'mid')")
                    c["mid"]["t"] = max(c["t"], at(c["mid"].get("at"), c["t"], w))
                    mark(c["mid"])
                if c.get("compare") and abs(c["right"]["t"] - c["left"]["t"]) > 0.3:
                    rule(f"{w}: split sides appear {abs(c['right']['t'] - c['left']['t']):.2f}s apart — one side "
                                       f"would stand alone; both sides must land within 0.3 s (drop or move the 'at' of a side)")
                # v4 (Sếp): VS only when the sentence really compares A with B ("compare": true); a group of
                # pictures side by side (a list) never gets a VS
                if c.get("compare") and c.get("vs", True):
                    c["vsT"] = round(max(c["left"]["t"], c["right"]["t"]) + 0.15, 3)
                for side in ("left", "mid", "right"):
                    if isinstance(c.get(side), dict) and c[side].get("image"):
                        c[side]["image"] = image_meta(c[side]["image"], f"{w}.{side}")
            roll = float(tm.get("numPopSec", 0))
            if isinstance(c.get("circle"), dict):
                c["circle"]["t"] = max(c["t"] + roll, at(c["circle"].get("at"), c["t"] + roll + 0.1, w))
            if isinstance(c.get("stamp"), dict):
                c["stamp"]["t"] = max(c["t"] + 0.3, at(c["stamp"].get("at"), max(motion_times(c)) + 0.35, w))
            if khuon.la_the_khuon(c):
                try:
                    if not moi:
                        raise khuon.KhuonError(f"{w}: thẻ {c['type']} chỉ có ở khuôn mới (thêm \"khuon\": \"v5\" vào episode.json)")
                    khuon.moc_the(c, at, start, w, image_meta)
                except khuon.KhuonError as e:
                    raise ComposeError(str(e)) from e
            elif c.get("image"):
                c["image"] = image_meta(c["image"], w)
            if moi:
                try:
                    khuon.to_mau(c, w, warn)
                except khuon.KhuonError as e:
                    raise ComposeError(str(e)) from e
            if c["type"] == "cta":
                c["typeT"] = at(c.get("typeAt"), c["t"] + 0.4, w)
                c["sendT"] = round(c["typeT"] + 0.06 * len(c["commentSample"]) + 0.35, 3)
                c["heartT"] = max(c["sendT"] + 0.3, at(c.get("heartAt"), c["sendT"] + 0.5, w))
                c["followT"] = max(c["heartT"] + 0.3, at(c.get("followAt"), c["heartT"] + 1.2, w))
                c["followText"] = follow_text(ep)
            # cards that are a whole comparison/number block fill the zone too (no half-empty zone under a split)
            c["grow"] = c.get("grow", 1 if has_image(c) or c["type"] in ("split", "bars", "strike", "beforeafter", "bar_threshold", "calc",
                                                                         "flow", "logos", "invoice", "hienThi", "khungCuoi") else 0)
            known[key] = c
            built.append(c)
        for cue in ph.get("cues", []):  # v4: a sound tied to a word with no card event (e.g. a question)
            if cue.get("sfx") not in SFX_FAMILY:
                raise ComposeError(f"{where}: cue sfx {cue.get('sfx')!r} not in {sorted(SFX_FAMILY)}")
            extra_cues.append((round(at(cue.get("at"), start, where), 3), cue["sfx"]))
        main_seen = False
        for c in built:  # v4: the first new non-header card of a sentence is its main event; the rest build up silently
            if c.get("_first_beat", bi) == bi and "_secondary" not in c:
                c["_secondary"] = main_seen and c["type"] != "header"
                main_seen = main_seen or c["type"] != "header"
        if "cards" in ph:
            fresh = [c for c in built if c["type"] != "vs" and c.get("_first_beat", bi) == bi]
            kept = [c for c in built if c.get("_first_beat", bi) != bi]
            lead = next((c for c in built if c["type"] != "vs"), None)
            if not kept and lead is not None and lead["type"] in ("steps", "pills", "boxes"):
                rule(f"{where}: a new scene must open with a main card (image, bigstat, stat, split, bars, strike, "
                                   f"beforeafter, header, question) — not a row of {lead['type']} that starts greyed out")
            if fresh and not kept and fresh[0].get("at"):
                rule(f"{where}: the first card of a new scene always shows at the sentence start; remove its "
                                   f"'at' ({fresh[0]['at']!r}) or put an un-anchored card first")
            if fresh and not kept and min(c["t"] for c in fresh) > start + 1e-6:  # only when nothing stays on screen
                first = fresh[0]
                shift = first["t"] - start
                first["t"] = round(start, 3)  # the new scene opens with a card at once (old cards leave only now)
                if first.get("items") and not first["items"][0].get("at"):
                    first["items"][0]["t"] = first["t"]
                if first["type"] == "split":  # left side opens with the card; VS still waits for both sides
                    first["left"]["t"] = first["t"]
                    if first.get("vsT") is not None:
                        first["vsT"] = round(max(first["left"]["t"], first["right"]["t"]) + 0.15, 3)
                if first["type"] == "split" and abs(first["right"]["t"] - first["left"]["t"]) > 0.3:
                    rule(f"{where}: split sides would appear {abs(first['right']['t'] - first['left']['t']):.2f}s apart")
                print(f"[COMPOSE] {where}: first card {first['key']} moved {shift:.2f}s earlier to the sentence start")
        for c in built:
            c.setdefault("_first_beat", bi)
        stack = base + built if "addCards" in ph else (built if "cards" in ph else stack)
        if any(c["type"] == "question" for c in stack):
            big = [c for c in stack if (c["type"] in BIG_TYPES or has_image(c)) and c["t"] <= start + 0.25]
            if not big and any(c["type"] == "question" and c["_first_beat"] == bi for c in stack):
                rule(f"{where}: a question/twist scene needs one big card (bigstat, image, stat, bars, "
                                   f"beforeafter, strike) on screen from the start of the sentence")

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
                      "caption": {k: cap[k] for k in ("text", "hl", "pose", "start", "end", "noi") if k in cap} | {
                          "words": [{"w": x["w"], "start": x["start"], "end": x["end"]} for x in words]},
                      "cards": [dict(c) for c in stack]})
        if moi:
            ket = caps[bi + 1][3]["start"] - tm["beatLeadSec"] if bi + 1 < len(caps) else duration
            if bi + 1 < len(caps) and ph.get("cuLam") and khuon.la_go_bua(caps[bi + 1][2]):
                ket -= khuon.BUA_TRUOC + khuon.BUA_LAY  # cú còn phải lấy đà gõ búa
            try:
                viec, tieng = khuon.moc_cu(ph, stack, at, start, ket, where, warn)
            except khuon.KhuonError as e:
                raise ComposeError(str(e)) from e
            if viec:
                beats[-1]["cuLam"] = viec
                if viec["viec"] == "bua":
                    shakes.append(viec["t"])
            extra_cues += tieng
            beats[-1]["cards"] = [dict(c) for c in stack]  # mốc theo tay cú vừa điền
        # a new scene (fresh cards, none kept) enters with a transform-only stage transition; consecutive scenes
        # get consecutive indices into ENTER_ANIMS, so two adjacent scenes never share one
        if "cards" in ph and stack and all(c.get("_first_beat") == bi for c in stack) and not (moi and khuon.la_go_bua(ph)):  # thẻ câu trước ở lại để búa gõ vào
            scene_no += 1
            if ph.get("enter") and ph["enter"] not in ALL_ENTER:
                raise ComposeError(f"{where}: enter {ph['enter']!r} not in {ALL_ENTER}")
            # v4 (Sếp): in the "sections" layout a new scene IS a new part -> one entrance for every part change
            # ("đổi tiêu đề số"); no other transition inside an idea
            # khuôn mới: tôn trọng "enter" của tập, không khai thì xoay 4 kiểu; khuôn cũ giữ slide_left như lúc dựng
            sect = ep.get("layout") == "sections"
            beats[-1]["enter"] = {"anim": ((ph.get("enter") or ENTER_ANIMS[(enter_seed + scene_no) % len(ENTER_ANIMS)]) if moi else "slide_left") if sect else (ph.get("enter") or ENTER_ANIMS[(enter_seed + scene_no) % len(ENTER_ANIMS)]),
                                  "t": round(min(c["t"] for c in stack), 3)}
            if ph.get("morphFrom"):
                beats[-1]["enter"]["from"] = list(ph["morphFrom"])

    for k, b in enumerate(beats):
        b["end"] = beats[k + 1]["start"] if k + 1 < len(beats) else duration

    # v3.9 r3 (G15, 18/12/2026): a mask transition (morph / reveal / match_wipe) cuts through whatever it passes,
    # so a number in the old OR the new scene shows as a partial number ("00.000đ", "10.000..") for a few frames.
    # Mask transitions are kept only between number-free scenes; otherwise the calm transform entrance is used.
    from qa_extra import drawn_strings  # same "drawn text" walk as G9

    def has_digits(beat) -> bool:
        clean = [{k: v for k, v in c.items() if not k.startswith("_")} for c in beat["cards"]]
        return any(re.search(r"\d", v) for _, v in drawn_strings(clean))

    for k, b in enumerate(beats):
        e = b.get("enter")
        if k and e and e["anim"] in ("morph", "reveal", "match_wipe") and (has_digits(b) or has_digits(beats[k - 1])):
            new = ENTER_ANIMS[(enter_seed + k) % len(ENTER_ANIMS)]
            warn(f"{b['id']}: {e['anim']} -> {new} (a number in this or the previous scene: a mask would cut it, G15)")
            e["anim"] = new
            e.pop("from", None)

    # item 47 (G22, PySceneDetect lớp máy): 2 lần chuyển cảnh liền nhau không cùng hướng — đổi cảnh sau sang kiểu khác hướng
    from qa_cuts import fix_directions
    for note in [] if not moi else fix_directions(beats, ENTER_ANIMS + ["zoom_slam", "flip_card"]):
        warn(note)

    them = {}
    if moi:
        try:
            them = khuon.ap_dung(ep, beats, [c[2] for c in caps], warn)
        except khuon.KhuonError as e:
            raise ComposeError(str(e)) from e

    # sfx / shakes / image probes, once per card (first appearance)
    seen = set()
    for b in beats:
        for c in b["cards"]:
            if c["key"] in seen:
                continue
            seen.add(c["key"])
            roll = float(tm.get("numPopSec", 0))
            # v4: sound by MEANING (docs/QUY_TAC_HIEU_UNG.md phần 2). Entrance: only a main card of a scene/part;
            # a card that builds up under a kept header is silent unless it IS the sentence's main event.
            kind = CARD_SFX.get(c["type"], "card")
            if kind and not (c.get("_secondary")):
                sfx.append((c["t"], kind))
            if c["type"] == "bigstat" and c.get("emphasis"):  # v3.9 r2: shake only on the 1-2 emphasis cards
                shakes.append(c["t"])
            items = c.get("items", [])
            grp = f"{c['key']}.items"
            for k_it, it in enumerate(items):
                late = it["t"] > c["t"] + 0.05
                if c["type"] == "logos":
                    # a list read name by name: every logo sounds (pitch rising), a tick with a check
                    sfx.append((it["t"], "check" if it.get("check") else "pop", (grp, k_it)))
                elif c["type"] == "icons" and late:
                    sfx.append((it["t"], "pop", (grp, k_it)))
                elif c["type"] == "invoice" and late and not it.get("hlT"):
                    sfx.append((it["t"], "ting"))
                elif c["type"] in ("pills", "kinetic") and late and it.get("at"):
                    sfx.append((it["t"], "strike" if it.get("negate") else "pop"))
                if it.get("hlT") is not None:
                    sfx.append((it["hlT"], "mark"))
                if it.get("circleT") is not None:
                    sfx.append((it["circleT"], "circle"))
            if c["type"] == "invoice" and c.get("totalT") is not None:
                sfx.append((c["totalT"], "money"))
            if c["type"] == "flow":
                sfx.append((c["coinT"], "coin"))  # first coin only (the loop goes on silently)
                if c.get("tax"):
                    sfx.append((c["tax"]["t"], "coin"))
                if c.get("amount"):
                    sfx.append((c["amountT"], "ting"))
            if isinstance(c.get("circle"), dict):
                sfx.append((c["circle"]["t"], "mark"))
            if isinstance(c.get("stamp"), dict):
                sfx.append((c["stamp"]["t"], "stamp" if c.get("emphasis") else "pop"))
                if c.get("emphasis"):
                    shakes.append(c["stamp"]["t"])
            if c["type"] == "split" and c.get("vsT"):
                sfx.append((c["vsT"], "vs"))
                if c.get("emphasis"):
                    shakes.append(c["vsT"])
            if c["type"] == "cta":
                for j in range(4):
                    sfx.append((c["typeT"] + 0.3 * j, "type"))
                sfx += [(c["sendT"], "send"), (c["heartT"], "heart"), (c["followT"], "item")]
            if c["type"] == "strike":
                sfx.append((c["newT"], "strike"))
                if c.get("emphasis"):
                    shakes.append(c["newT"])
            if c["type"] == "beforeafter":
                sfx.append((c["afterT"], "item"))
            if c["type"] == "calc":
                if c.get("morphIn"):
                    sfx.append((c["morphIn"]["t"], "card"))
                sfx.append((c["resultT"], "ting"))
            if c["type"] in ("stat", "bigstat") and roll > 0 and re.search(r"\d", str(c.get("value", ""))):
                sfx.append((c["t"] + roll, "ting"))
            slots = []
            if khuon.la_the_khuon(c):
                # tờ che còn đậy thì chưa thấy ảnh: soi sau lúc cú làm xong
                lam = max([x["cuLam"]["t"] + 0.6 for x in beats if x.get("cuLam") and x["cuLam"]["viec"] in ("hat", "xe") and any(k["key"] == c["key"] for k in x["cards"])] + ([c["moiT"]] if c.get("kieu") == "go_bua" else []) + [c["t"]])
                slots = [(c["key"] + d, noi["image"], max(lam, noi.get("t", c["t"]) or c["t"])) for d, noi in khuon.anh_cua(c)]
            elif c.get("image"):
                slots.append((c["key"], c["image"], c["t"]))
            if c["type"] == "split":
                for side in ("left", "mid", "right"):
                    if isinstance(c.get(side), dict) and c[side].get("image"):
                        slots.append((f"{c['key']}.{side}", c[side]["image"], c[side]["t"]))
            if c["type"] == "beforeafter":
                for side, t_side in (("before", c["t"]), ("after", c["afterT"])):
                    if c[side].get("image"):
                        slots.append((f"{c['key']}.{side}", c[side]["image"], t_side))
            for slot, img, t0 in slots:
                t_probe = None
                cands = (max(card_last_time(c), t0) + 0.9, t0 + 0.6, t0 + 0.35)
                if khuon.la_the_khuon(c):  # soi lúc ảnh đã yên; muộn nhất là ngay trước khi thẻ rời màn hình
                    cands = (t0 + 0.6, t0 + 0.35, max(x["end"] for x in beats if any(k["key"] == c["key"] for k in x["cards"])) - 0.08)
                for cand in cands:
                    host = next((x for x in beats if x["start"] <= cand < x["end"]), None)
                    if host and any(k["key"] == c["key"] for k in host["cards"]):
                        t_probe, b_probe = cand, host
                        break
                if t_probe is None:
                    raise ComposeError(f"image slot {slot} is never on screen long enough (card replaced too early)")
                probes.append({"key": c["key"], "beat": b_probe["id"], "t": round(t_probe, 3), "slot": slot, "src": img["src"],
                               "aspect": img["aspect"], "sentence": b_probe["caption"]["text"], "meaning": img.get("meaning"),
                               "forbid": img.get("forbid", [])})
    for t, kind in extra_cues:
        sfx.append((t, kind))
    # v4: one sound per SFX_GAP_SEC between DIFFERENT events, the more meaningful one stays; a list (same group) is
    # one event and all its items sound; the CTA sequence keeps its own rhythm
    ev = sorted(((x[0], x[1], x[2] if len(x) > 2 else None) for x in sfx if x[0] < duration), key=lambda x: x[0])
    kept_ev: list = []
    for t, kind, grp in ev:
        if kind in SFX_FREE:
            kept_ev.append((t, kind, grp))
            continue
        clash = [k for k in kept_ev if k[1] not in SFX_FREE and abs(t - k[0]) < SFX_GAP_SEC
                 and not (grp and k[2] and grp[0] == k[2][0])]
        if grp:  # a list item always sounds (the list is one event, Sếp 18/12); it only pushes out weaker single cues
            for k in clash:
                if not k[2] and SFX_PRIORITY.get(k[1], 0) < SFX_PRIORITY.get(kind, 0):
                    kept_ev.remove(k)
            kept_ev.append((t, kind, grp))
        elif not clash:
            kept_ev.append((t, kind, grp))
        elif all(SFX_PRIORITY.get(kind, 0) > SFX_PRIORITY.get(k[1], 0) and not k[2] for k in clash):
            for k in clash:
                kept_ev.remove(k)
            kept_ev.append((t, kind, grp))
    if them.get("buaDau"):  # khoảng gõ búa chỉ có tiếng búa
        kept_ev = [k for k in kept_ev if k[0] >= them["buaDau"]["cau_1"] - 0.05]
    kept_ev.sort(key=lambda x: x[0])
    dedup = []
    for t, kind, grp in kept_ev:
        f, v = pick(kind, grp[1] if grp else None)
        dedup.append({"t": round(t, 3), "file": f, "vol": v, "kind": kind})
    motion_warnings(beats, tm)
    for b in beats:
        for c in b["cards"]:
            c.pop("_beat", None)
            c.pop("_first_beat", None)
            c.pop("_secondary", None)

    scene = {"schema": 2, "id": ep["id"], "internalSample": bool(ep.get("internalSample")),
             "validNumbers": ep.get("validNumbers", []), "fps": FPS, "durationSec": duration, "frames": int(math.ceil(duration * FPS)),
             "lastSpeechEnd": last_end, "channelName": ep["channelName"], "channelTagline": ep["channelTagline"],
             "signTextLines": ep.get("signTextLines", ["Đến lượt", "bạn!"]), "beats": beats, "sfx": dedup,
             "shakes": sorted(set(round(s, 3) for s in shakes)), "probes": probes, **them}
    if NL.loi_dai(duration):
        scene["_length_error"] = NL.loi_dai(duration)
    return scene


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("episode_json")
    ap.add_argument("--timings", help="mặc định <thư mục riêng của tập>/timings.json (scripts/active.py)")
    ap.add_argument("--out", help="mặc định <thư mục riêng của tập>/scene.json")
    a = ap.parse_args()
    ep = json.loads(Path(a.episode_json).read_text(encoding="utf-8-sig"))
    import active
    a.timings = a.timings or str(active.src_dir(ep["id"]) / "timings.json")
    a.out = a.out or str(active.src_dir(ep["id"]) / "scene.json")
    timings = json.loads(Path(a.timings).read_text(encoding="utf-8"))
    try:
        scene = compose(ep, timings)
    except ComposeError as e:
        print(f"[COMPOSE FAIL] {e}")
        sys.exit(2)
    if NL.nhac_dai(scene["durationSec"]):
        warn(f"video {NL.nhac_dai(scene['durationSec'])}")
    scene["_warnings"] = RULE_WARNINGS + ([scene["_length_error"]] if "_length_error" in scene else [])
    Path(a.out).write_text(json.dumps(scene, ensure_ascii=False, indent=1), encoding="utf-8")
    n_cards = len({c["key"] for b in scene["beats"] for c in b["cards"]})
    print(f"[COMPOSE] {len(scene['beats'])} beats, {n_cards} cards, {len(scene['probes'])} image slots, "
          f"{scene['durationSec']:.2f}s (last word {scene['lastSpeechEnd']:.2f}s) -> {a.out}")
    if "_length_error" in scene:
        msg = f"{scene['_length_error']}. Kịch bản cần sửa (thêm/bớt ý), không kéo giãn giọng hay khoảng lặng."
        if NL.qua_tran(scene["durationSec"]) or os.environ.get("VH_STRICT_RULES") == "1":
            print(f"[GATE FAIL] {msg}")
            sys.exit(3)
        print(f"[RULE WARN] {msg}")


if __name__ == "__main__":
    main()
