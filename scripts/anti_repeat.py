#!/usr/bin/env python3
"""
anti_repeat.py — "dấu vân tay" từng tập + cổng CHỐNG LẶP (đề xuất KTE mục A, Sếp duyệt 18/12/2026).

Mỗi tập ghi episodes/<id>/fingerprint.json:
  hook_type    kiểu mở đầu, 1 trong các kiểu ở config/bang_so.json mục mo_dau.kieu (episode.json "hookType")
  bgm          bài nhạc nền (episode.json "bgmFile")
  body_scenes  cảnh thân bài (bỏ phần mở đầu và phần kết): mỗi thẻ chính (khác header/pills) = 1 cảnh,
               mã "cảnh mẫu:biến thể" = "<type>:<variant>" (card "variant" | "template", mặc định "a")
  transitions  kiểu chuyển cảnh theo thứ tự (scene.json beats[].enter.anim)
  media        ảnh / video minh hoạ: src, kind (photo | video | logo | law_doc | ui | ai), id (nhà cung cấp:id
               hoặc sha1 nội dung — cùng 1 ảnh gốc cắt 2 tỉ lệ vẫn là 1 ảnh)

Luật (so với các tập TRƯỚC tập này, xếp theo "made_at"):
  R1 kiểu mở đầu không trùng 3 tập gần nhất (Sếp chốt 23/12/2026, mọi khuôn)
  R2 bài nhạc không trùng 2 tập liền trước (chỉ cảnh báo khi remotion-app/public/bgm có < 3 bài)
  R3 độ trùng cảnh thân bài = số cảnh thân bài của tập mới có mã cảnh mẫu:biến thể xuất hiện ở tập cũ / số cảnh thân
     bài tập mới; <= 50 % với TỪNG tập trong 5 tập gần nhất (<= 65 % khi thư viện cảnh mẫu còn < 12 cảnh × 2 biến thể)
  R4 ảnh / video minh hoạ không dùng lại trong 10 tập gần nhất (logo, ảnh văn bản luật, ảnh giao diện được dùng lại)
  R5 không quá 2 lần liền cùng kiểu chuyển cảnh trong 1 tập (layout "sections": slide_left cố định khi đổi phần không tính)

  R6 (22/12/2026) kiểu chuyển cảnh: so CẢ dãy với 2 tập trước (kể cả layout "sections"), trùng <= bang_so chong_lap
  R7 dáng cú: 1 dáng không chiếm quá 40 % số câu
  R8 khung cuối khác 2 tập trước
  R10, R11 (khuôn v6) kiểu mở đầu, bộ trò cú, nhạc, khung kết so với 3 tập gần nhất
  R9 kiểu hiển thị ảnh/logo trùng 2 tập trước <= 50 %; hiệu ứng lớn không lặp lại nguyên bộ của tập liền trước

  R0 (23/12/2026) chạy thật mà kho thật rỗng trong khi kho thử có tập: báo trượt, vì so với kho rỗng thì tập nào cũng "đạt"

Bổ sung kho (mặc định chỉ in ra, thêm --ghi mới ghi; không bao giờ ghi đè cái đã có):
  dong-bo                      chép các tập kho thật còn thiếu từ kho thử (tập làm ở VH_MODE=edit chỉ nằm ở kho thử)
  bo-sung <id> ...             thêm kiểu mở đầu, khung kết, trò cú cho dấu vân tay ghi trước khi có ba mục này

KHO DẤU VÂN TAY CHUNG (22/12/2026): nằm NGOÀI git để mọi workspace cùng thấy —
  VH_FP_DIR, nếu không có: $VH_HOME/data/kien-thuc-ecom/_dau-van-tay/ (VH_MODE=run) hoặc
  $VH_HOME/data/_sandbox/kien-thuc-ecom/_dau-van-tay/ (VH_MODE=edit). Bản edit ĐỌC cả hai kho, chỉ GHI vào kho sandbox.
  episodes/<id>/fingerprint.json cũ trong workspace vẫn được đọc.

Dùng trong code (trước render — Worker A / make_episode):
  from anti_repeat import fingerprint_from, check
  fp = fingerprint_from(episode_dict, scene_dict)          # scene = scene.json đã compose (chưa cần render)
  r = check(fp)                                            # {"pass": bool, "rules": {...}, "fails": [...]}
CLI:
  python scripts/anti_repeat.py check <episode_id> [--scene path/scene.json]     # in kết quả, exit 1 nếu trượt
  python scripts/anti_repeat.py write <episode_id> [--scene ...] [--hook ...] [--made-at ...] [--transitions a,b,..]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bang_so import BS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EPISODES = ROOT / "episodes"
PUBLIC = ROOT / "remotion-app" / "public"
LOG_MAU, LOG_CUC_BO = ROOT / "anti_repetition_log.json", ROOT / "anti_repetition_log.local.json"
HOOK_TYPES = tuple(BS["mo_dau"]["kieu"])  # tập cũ chỉ có 4 kiểu đầu, vẫn đọc được
FP_REL = Path("kien-thuc-ecom") / "_dau-van-tay"
REUSABLE_KINDS = {"logo", "law_doc", "ui"}
SECTION_ENTER = "slide_left"               # compose_scene: fixed part-change entrance of the "sections" layout
BGM_DIR = PUBLIC / "bgm"
BGM_MIN_FOR_RULE = 3                       # R2 only blocks once >= 3 approved tracks exist (else it can never pass)
NOT_SCENES = {"header", "pills"}           # chrome of a scene, not a scene template
MEDIA_KEYS = ("src", "video", "videoSrc")  # "logo" is collected as kind=logo
LIMITS = {"hook_prev": int(BS["chong_lap"]["mo_dau_khac"]), "bgm_prev": 2, "overlap_window": 5, "overlap_max": 0.50, "overlap_max_small_lib": 0.65,
          "small_lib_templates": 12 * 2, "media_window": 10, "transition_run_max": 2}


# ---------------------------------------------------------------- kho chung (ngoài git)
def kho_doc() -> list[Path]:
    if os.environ.get("VH_FP_DIR"):
        return [Path(os.environ["VH_FP_DIR"])]
    data = Path(os.environ.get("VH_HOME", "/Users/ViralHub-Universe")) / "data"
    run, edit = data / FP_REL, data / "_sandbox" / FP_REL
    return [run, edit] if os.environ.get("VH_MODE") == "edit" else [run]


def kho_ghi() -> Path:
    return kho_doc()[-1]


KHOA_V6 = ("mo_dau", "ket", "tro")  # dấu vân tay ghi trước 22/12/2026 không có


def _ma_trong(d: Path) -> set[str]:
    return {p.stem for p in d.glob("*.json") if not p.stem.startswith("zz_")} if d.is_dir() else set()  # zz_ = tập thử máy


def thieu_kho(bo: str | None = None) -> tuple[bool, list[str]]:
    """chạy thật: (kho thật rỗng?, các tập chỉ có ở kho thử). Kho thật chỉ được ghi khi VH_MODE=run, nên tập làm ở edit không tự sang."""
    if os.environ.get("VH_FP_DIR") or os.environ.get("VH_MODE") == "edit":
        return False, []
    run = kho_doc()[0]
    co = _ma_trong(run) - {bo}
    return not co, sorted(_ma_trong(run.parents[1] / "_sandbox" / FP_REL) - co - {bo})


def _la_v6(f: dict) -> bool:
    return f.get("khuon") != "cu"  # "cu" = đã xác nhận là khuôn cũ (bo-sung --khuon-cu), không có ba mục này để so


def canh_bao(ep_id: str | None = None) -> list[str]:
    """điều làm cổng chống lặp so thiếu mà không ai thấy"""
    rong, thieu = thieu_kho(ep_id)
    out = [f"kho dấu vân tay chạy thật thiếu {len(thieu)} tập so với kho thử: {', '.join(thieu)}. Xem trước: anti_repeat.py dong-bo"] if thieu else []
    for f in previous({"id": ep_id})[:int(BS["chong_lap"]["v6"]["so_tap_truoc"])]:
        t = [k for k in KHOA_V6 if not f.get(k)]
        if t and _la_v6(f):
            out.append(f"dấu vân tay {f['id']} thiếu {', '.join(t)} nên chưa so được phần đó. Bổ sung: anti_repeat.py bo-sung {f['id']}")
    return out


def dong_bo(ghi: bool = False) -> list[Path]:
    """chép tập còn thiếu từ kho thử sang kho thật; không đụng tập đã có"""
    if os.environ.get("VH_MODE") != "run" or os.environ.get("VH_FP_DIR"):
        raise SystemExit("[anti_repeat] dong-bo cần VH_MODE=run và không đặt VH_FP_DIR")
    run = kho_doc()[0]
    out = []
    for i in thieu_kho()[1]:
        q = run / f"{i}.json"
        if ghi:
            run.mkdir(parents=True, exist_ok=True)
            with q.open("x", encoding="utf-8") as f:
                f.write((run.parents[1] / "_sandbox" / FP_REL / f"{i}.json").read_text(encoding="utf-8"))
        out.append(q)
    return out


def bo_sung(ep_id: str, them: dict, ghi: bool = False) -> tuple[Path, dict]:
    """thêm các mục còn thiếu vào dấu vân tay cũ; mục đã có thì giữ nguyên -> (file, phần được thêm)"""
    f = next((x for x in all_fingerprints() if x.get("id") == ep_id), None)
    if not f:
        raise SystemExit(f"[anti_repeat] không có dấu vân tay {ep_id} trong {', '.join(map(str, kho_doc()))}")
    import khuon6
    tro = khuon6.doc_kho("tro")["tro"]
    la = [x for x in (them.get("tro") or []) if x not in tro] + [x for x in (them.get("mo_dau"),) if x and x not in khuon6.MO_DAU] + [x for x in (them.get("ket"),) if x and x not in khuon6.KET]
    if la:
        raise SystemExit(f"[anti_repeat] tên không có trong kho: {', '.join(la)}")
    q = kho_ghi() / f"{ep_id}.json"
    moi = {k: v for k, v in them.items() if v and not f.get(k)}
    if ghi and moi:
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(json.dumps({**f, **moi}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return q, moi


# ---------------------------------------------------------------- fingerprint
def _sha1(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()[:16] if p.exists() else ""


def _beat_segment(beat_id: str) -> str:
    """beat ids are b<NN>_<segment id>_<k> (compose_scene)"""
    m = re.fullmatch(r"b\d+_(.+)_\d+", beat_id)
    return m.group(1) if m else beat_id


def _credits(ep_id: str) -> dict:
    out = {}
    for p in (EPISODES / ep_id / "credits.json",):
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            for x in d.get("images", []) + d.get("videos", []):
                out[x["src"]] = x
    return out


def media_kind(src: str, credit: dict | None = None) -> str:
    """photo | video | logo | law_doc | ui | ai. Library entry (assets/LIBRARY.json) wins, then credits, then path."""
    try:
        from asset_library import lookup
        e = lookup(src)
        if e and e.get("kind"):
            return e["kind"]
    except Exception:
        pass
    if credit and credit.get("kind"):
        return credit["kind"]
    s = src.lower()
    if s.startswith("logos/") or "/logo_" in s or s.split("/")[-1].startswith("logo_"):
        return "logo"
    if s.endswith((".mp4", ".webm", ".mov")):
        return "video"
    if (PUBLIC / src).with_suffix(".prompt.txt").exists():
        return "ai"
    return "photo"


def media_id(src: str, credit: dict | None = None) -> str:
    if credit and credit.get("provider") and credit.get("id"):
        return f"{credit['provider']}:{credit['id']}"
    if not (PUBLIC / src).exists():  # ảnh chưa tải về: đừng để mọi ảnh thiếu chung một mã rồi báo nhầm "dùng lại"
        return "chua_co:" + src
    return "sha1:" + _sha1(PUBLIC / src)


def _walk_media(o, out: list):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in MEDIA_KEYS and isinstance(v, str) and "." in v:
                out.append(v)
            elif k == "logo" and isinstance(v, str) and "." in v:
                out.append(v)
            else:
                _walk_media(v, out)
    elif isinstance(o, list):
        for v in o:
            _walk_media(v, out)


def fingerprint_from(episode: dict, scene: dict, made_at: str | None = None, hook_type: str | None = None,
                     transitions: list[str] | None = None) -> dict:
    """Fingerprint of one episode from its episode.json + composed scene.json (no render needed)."""
    ep_id = episode.get("id") or scene.get("id")
    beats = scene.get("beats", [])
    segs = list(dict.fromkeys(_beat_segment(b["id"]) for b in beats))
    opening, ending = (segs[0], segs[-1]) if len(segs) >= 3 else ("", "")
    body, seen = [], set()
    for b in beats:
        if _beat_segment(b["id"]) in (opening, ending):
            continue
        for c in b.get("cards", []):
            if c.get("type") in NOT_SCENES or c.get("type") in ("cta", "khungCuoi") or c["key"] in seen:
                continue
            seen.add(c["key"])
            body.append(f"{c['type']}:{c.get('variant') or c.get('template') or c.get('kieu') or 'a'}")
    # layout "sections" (luật v4 Sếp): mọi lần đổi phần compose ép slide_left = nhận diện cố định của kênh, không phải
    # kiểu chuyển cảnh xoay vòng -> không tính vào R5 (chỉ tính hiệu ứng vào cảnh được chọn thật)
    sections = episode.get("layout") == "sections" and not scene.get("v6")
    tr = transitions if transitions is not None else [b["enter"]["anim"] for b in scene.get("beats", [])
                                                    if isinstance(b.get("enter"), dict) and b["enter"].get("anim")
                                                    and not (sections and b["enter"]["anim"] == SECTION_ENTER)]
    cred = _credits(ep_id)
    srcs: list[str] = []
    for b in scene.get("beats", []):
        _walk_media(b.get("cards", []), srcs)
    media, seen_src = [], set()
    for s in srcs:
        if s in seen_src or s.startswith("mascot/"):
            continue
        seen_src.add(s)
        c = cred.get(s)
        media.append({"src": s, "kind": media_kind(s, c), "id": media_id(s, c)})
    cards = {c["key"]: c for b in beats for c in b.get("cards", [])}
    if scene.get("v6"):  # khuôn v6: mỗi thẻ là 1 "kieu"; mở đầu và khung kết so riêng (R10, R11)
        body = [f"v6:{x}" for x in scene["v6"]["than"]]
    kc = next((c for c in cards.values() if c.get("type") == "khungCuoi"), None)
    last = [c["type"] for c in (beats[-1].get("cards", []) if beats else []) if c.get("type") not in NOT_SCENES]
    return {"schema": 2, "id": ep_id, "made_at": made_at or datetime.now().strftime("%Y-%m-%dT%H:%M"),
            "hook_type": hook_type or episode.get("hookType"), "bgm": episode.get("bgmFile"),
            "opening_segment": opening, "ending_segment": ending, "body_scenes": body, "transitions": tr, "media": media,
            # 22/12/2026: những thứ mắt người xem nhận ra là "lặp" mà dấu vân tay cũ bỏ sót
            "transitions_all": [b["enter"]["anim"] for b in beats if isinstance(b.get("enter"), dict) and b["enter"].get("anim")],
            "poses": [b["caption"].get("pose") or "pointing" for b in beats if b.get("caption")],
            "sfx": dict(Counter(x.get("kind") or Path(x["file"]).stem for x in scene.get("sfx", []))),
            "fx": [x.get("code") or x.get("ma") for x in (scene.get("fx") or scene.get("hieuUngLon") or [])],
            "end_frame": (f"v6:{scene['v6']['ket']}" if scene.get("v6") else f"khungCuoi:{kc.get('kieu')}" if kc else "+".join(last) or None),
            "cu_viec": [b["cuLam"]["viec"] for b in beats if b.get("cuLam") and b["cuLam"].get("cu") is not False],
            "displays": [c.get("kieu") for c in cards.values() if c.get("type") == "hienThi"],
            "bo_cuc": [b.get("boCuc") for b in beats if b.get("boCuc")],
            **({"khuon": "v6", "mo_dau": scene["v6"]["mo_dau"], "ket": scene["v6"]["ket"], "tro": scene["v6"]["tro"]} if scene.get("v6") else {})}


# ---------------------------------------------------------------- library of previous episodes
def all_fingerprints() -> list[dict]:
    seen: dict[str, dict] = {}
    files = sorted(EPISODES.glob("*/fingerprint.json"))
    for d in kho_doc():
        files += sorted(d.glob("*.json")) if d.is_dir() else []
    for p in files:  # kho chung thắng bản cũ trong workspace
        try:
            f = json.loads(p.read_text(encoding="utf-8"))
            cu = seen.get(f["id"], {})  # bản ghi sau thắng, nhưng không làm mất mục đã bổ sung ở bản kia
            seen[f["id"]] = {**{k: cu[k] for k in (*KHOA_V6, "khuon") if cu.get(k)}, **{k: v for k, v in f.items() if v or not cu.get(k)}}
        except (OSError, json.JSONDecodeError, KeyError):
            pass
    out = list(seen.values())
    return sorted(out, key=lambda f: (f.get("made_at", ""), f.get("id", "")))


def log_tay() -> list[dict]:
    """dòng ghi tay khi đăng tập: anti_repetition_log.local.json (cục bộ, không vào git); file mẫu rỗng trong git là anti_repetition_log.json"""
    out = []
    for f in (LOG_CUC_BO, LOG_MAU):
        try:
            out += [e for e in json.loads(f.read_text(encoding="utf-8")).get("recent_episodes", []) if isinstance(e, dict)]
        except (OSError, json.JSONDecodeError, AttributeError):
            pass
    return out


def lich_su_gon(bo: str | None = None, n: int = 5) -> list[dict]:
    """n tập gần nhất, gọn để đưa vào lời dặn người viết: dấu vân tay máy ghi + dòng ghi tay. Chưa có tập nào -> []"""
    fps = [f for f in all_fingerprints() if f.get("id") != bo][-n:]
    out = [{k: v for k, v in (("id", f.get("id")), ("hook_type", f.get("hook_type")), ("mo_dau", f.get("mo_dau") or f.get("opening_segment")),
                              ("ket", f.get("end_frame")), ("bgm", f.get("bgm")), ("canh", f.get("body_scenes")), ("tro", f.get("tro")),
                              ("dang", f.get("poses"))) if v} for f in reversed(fps)]
    co = {e["id"] for e in out}
    out += [{k: e.get(k) for k in ("id", "hook_type", "cta_type") if e.get(k)} for e in log_tay()[:n] if e.get("id") not in co | {bo}]
    return out


def previous(fp: dict, fps: list[dict] | None = None) -> list[dict]:
    """episodes made before fp, most recent first (the episode itself excluded)"""
    fps = all_fingerprints() if fps is None else fps
    prev = [f for f in fps if f.get("id") != fp.get("id") and f.get("made_at", "") <= fp.get("made_at", "9999")]
    return sorted(prev, key=lambda f: (f.get("made_at", ""), f.get("id", "")), reverse=True)


def kieu_gan_day(ep_id: str, tap: Path | None = None) -> list[str]:
    """kiểu mở đầu của các tập gần nhất (mới trước), tính cả tập đã khoá lời mà chưa dựng xong nên chưa có dấu vân tay. tap = thư mục episodes"""
    moc = {f["id"]: (str(f.get("made_at", "")), f.get("hook_type")) for f in all_fingerprints()}
    for lk in (EPISODES if tap is None else Path(tap)).glob("*/narration.lock.json"):
        try:
            nar = json.loads(lk.with_name("narration.json").read_text(encoding="utf-8"))
            moc.setdefault(lk.parent.name, (str(json.loads(lk.read_text(encoding="utf-8")).get("approved_at", "")), nar.get("hookType")))
        except (OSError, ValueError, AttributeError):
            pass
    moc.pop(ep_id, None)
    return [k for _, k in sorted(moc.values(), key=lambda x: x[0], reverse=True)[:LIMITS["hook_prev"]]]


def template_count() -> int:
    """distinct scene templates × variants known so far (assets/SCENE_LIBRARY.json if Worker A ships one, else what
    the fingerprints have used)"""
    lib = ROOT / "assets" / "SCENE_LIBRARY.json"
    if lib.exists():
        try:
            d = json.loads(lib.read_text(encoding="utf-8"))
            items = d.get("scenes", d) if isinstance(d, dict) else d
            n = sum(max(1, len(s.get("variants", []))) for s in (items.values() if isinstance(items, dict) else items) if isinstance(s, dict))
            if n:
                return n
        except (OSError, json.JSONDecodeError, AttributeError):
            pass
    return len({s for f in all_fingerprints() for s in f.get("body_scenes", [])})


# ---------------------------------------------------------------- rules
def check(fp: dict, fps: list[dict] | None = None) -> dict:
    prev = previous(fp, fps)
    L = LIMITS
    rules, fails = {}, []
    rong, thieu = thieu_kho(fp.get("id")) if fps is None else (False, [])
    if thieu:
        rules["R0_kho"] = {"pass": not rong, "thieu": thieu}
    # R1 hook
    last = [p.get("hook_type") for p in prev[:L["hook_prev"]]]
    if not fp.get("hook_type"):
        rules["R1_hook"] = {"pass": False, "detail": f"thiếu hookType trong episode.json (một trong {HOOK_TYPES})"}
    else:
        ok = fp["hook_type"] not in last
        rules["R1_hook"] = {"pass": ok, "hook_type": fp["hook_type"], "previous": last}
    # R2 bgm
    lastb = [p.get("bgm") for p in prev[:L["bgm_prev"]]]
    n_bgm = len([p for p in BGM_DIR.glob("*") if p.suffix.lower() in (".mp3", ".m4a", ".wav", ".ogg")]) if BGM_DIR.exists() else 0
    same = fp.get("bgm") in lastb
    rules["R2_bgm"] = {"pass": not same or n_bgm < BGM_MIN_FOR_RULE, "bgm": fp.get("bgm"), "previous_2": lastb, "tracks_in_library": n_bgm,
                       **({"warning": f"trùng bài nhạc nhưng kho chỉ có {n_bgm} bài (< {BGM_MIN_FOR_RULE}): chỉ cảnh báo tới khi Sếp duyệt thêm bài"}
                          if same and n_bgm < BGM_MIN_FOR_RULE else {})}
    # R3 body-scene overlap
    n_lib = template_count()
    cap = L["overlap_max_small_lib"] if n_lib < L["small_lib_templates"] else L["overlap_max"]
    body = fp.get("body_scenes", [])
    rows = []
    for p in prev[:L["overlap_window"]]:
        old = set(p.get("body_scenes", []))
        same = [s for s in body if s in old]
        ratio = len(same) / len(body) if body else 0.0
        rows.append({"vs": p["id"], "overlap": round(ratio, 3), "same": sorted(set(same)), "pass": ratio <= cap + 1e-9})
    rules["R3_body_overlap"] = {"pass": all(r["pass"] for r in rows), "cap": cap, "library_templates": n_lib,
                                "body_scenes": len(body), "vs": rows}
    # R4 media reuse
    window = prev[:L["media_window"]]
    used = {}
    for p in window:
        for m in p.get("media", []):
            if m.get("kind") not in REUSABLE_KINDS:
                used.setdefault(m["id"], p["id"])
    reused = [{"src": m["src"], "kind": m["kind"], "used_in": used[m["id"]]} for m in fp.get("media", [])
              if m.get("kind") not in REUSABLE_KINDS and m["id"] in used]
    rules["R4_media_reuse"] = {"pass": not reused, "window": len(window), "reused": reused}
    # R5 transition runs
    tr, runs, k = fp.get("transitions", []), [], 0
    while k < len(tr):
        j = k
        while j + 1 < len(tr) and tr[j + 1] == tr[k]:
            j += 1
        if j - k + 1 > L["transition_run_max"]:
            runs.append({"anim": tr[k], "times_in_a_row": j - k + 1, "from_index": k})
        k = j + 1
    rules["R5_transition_runs"] = {"pass": not runs, "max_in_a_row": L["transition_run_max"], "runs": runs, "sequence": tr}
    rules.update(luat_moi(fp, prev))
    if fp.get("khuon") == "v6":
        rules.update(luat_v6(fp, prev))
    fails = [k for k, r in rules.items() if not r["pass"]]
    return {"pass": not fails, "id": fp.get("id"), "compared_with": [p["id"] for p in prev], "fails": fails, "rules": rules}


def _trung(a: list, b: list) -> float:
    """phần của a (tính cả số lần) cũng có trong b"""
    if not a:
        return 0.0
    ca, cb = Counter(a), Counter(b)
    return sum(min(n, cb[k]) for k, n in ca.items()) / len(a)


def luat_moi(fp: dict, prev: list[dict]) -> dict:
    L = BS["chong_lap"]
    gan = prev[:int(L["so_tap_truoc"])]
    out = {}
    tr = fp.get("transitions_all") or fp.get("transitions") or []
    rows = [{"vs": p["id"], "overlap": round(_trung(tr, p.get("transitions_all") or p.get("transitions") or []), 2)} for p in gan]
    top = Counter(tr).most_common(1)[0] if tr else ("", 0)
    don = len(tr) >= 4 and top[1] / len(tr) > L["chuyen_canh_trung_toi_da"]
    # trùng tập trước chỉ tính khi tập đó cũng dồn vào cùng 1 kiểu; xoay đều 4 kiểu ở cả hai tập là đa dạng, không phải lặp
    out["R6_transitions"] = {"pass": not don, "most_used": top[0], "share": round(top[1] / len(tr), 2) if tr else 0,
                             "max": L["chuyen_canh_trung_toi_da"], "vs": rows}
    ps = fp.get("poses") or []
    tp = Counter(ps).most_common(1)[0] if ps else ("", 0)
    out["R7_poses"] = {"pass": not ps or tp[1] / len(ps) <= L["dang_cu_toi_da"], "most_used": tp[0],
                       "share": round(tp[1] / len(ps), 2) if ps else 0, "max": L["dang_cu_toi_da"]}
    ends = [p.get("end_frame") for p in gan]
    out["R8_end_frame"] = {"pass": not fp.get("end_frame") or fp["end_frame"] not in ends, "end_frame": fp.get("end_frame"), "previous": ends}
    ds, cap = fp.get("displays") or [], L["kieu_hien_thi_trung_toi_da"]
    rows = [{"vs": p["id"], "overlap": round(_trung(ds, p.get("displays") or []), 2)} for p in gan]
    fx = sorted(x for x in fp.get("fx") or [] if x)
    lap_fx = bool(fx) and bool(gan) and fx == sorted(x for x in gan[0].get("fx") or [] if x)
    out["R9_displays_fx"] = {"pass": all(x["overlap"] <= cap + 1e-9 for x in rows) and not lap_fx, "max": cap, "vs": rows, "same_fx_set": lap_fx}
    return out


def luat_v6(fp: dict, prev: list[dict]) -> dict:
    """khuôn v6 (Sếp chốt 22/12/2026): so với 3 tập gần nhất — kiểu mở đầu, bộ trò cú, nhạc, khung kết (ảnh: R4)"""
    L = BS["chong_lap"]["v6"]
    gan = prev[:int(L["so_tap_truoc"])]
    ket = [f"v6:{p['ket']}" if p.get("ket") and not str(p.get("end_frame")).startswith("v6:") else p.get("end_frame") for p in gan]
    chua = lambda k: {"chua_so_duoc": x} if (x := [p["id"] for p in gan if not p.get(k) and _la_v6(p)]) else {}  # noqa: E731
    out = {"R2_bgm": {"pass": fp.get("bgm") not in [p.get("bgm") for p in gan], "bgm": fp.get("bgm"), "previous": [p.get("bgm") for p in gan]},
           "R8_end_frame": {"pass": fp.get("end_frame") not in ket, "end_frame": fp.get("end_frame"), "previous": ket, **chua("ket")},
           "R10_mo_dau": {"pass": fp.get("mo_dau") not in [p.get("mo_dau") for p in gan], "mo_dau": fp.get("mo_dau"), "previous": [p.get("mo_dau") for p in gan], **chua("mo_dau")}}
    rows = []
    for p in gan:
        cu = set(p.get("tro") or [])
        same = [t for t in fp.get("tro") or [] if t in cu]
        rows.append({"vs": p["id"], "overlap": round(len(same) / max(1, len(fp.get("tro") or [])), 2), "same": same})
    tr = Counter(fp.get("transitions_all") or [])  # v6 chỉ có 2 hướng đổi thẻ (ngang, dọc): chặn khi dồn hẳn về 1 hướng
    tren = max(tr.values()) / sum(tr.values()) if tr else 0
    out["R6_transitions"] = {"pass": tren <= L["chuyen_canh_trung_toi_da"], "share": round(tren, 2), "max": L["chuyen_canh_trung_toi_da"]}
    ds, dai, dem = fp.get("transitions") or [], 0, 0
    for i, x in enumerate(ds):
        dem = dem + 1 if i and x == ds[i - 1] else 1
        dai = max(dai, dem)
    out["R5_transition_runs"] = {"pass": dai <= 3, "max_in_a_row": 3, "runs": dai}  # bản gốc khuôn v6 Sếp duyệt có 3 lần liền
    out["R11_tro"] = {"pass": all(r["overlap"] <= L["tro_trung_toi_da"] + 1e-9 for r in rows), "max": L["tro_trung_toi_da"], "vs": rows, **chua("tro")}
    return out


def mo_ta(ma: str, r: dict) -> str:
    """1 dòng tiếng Việt cho luật bị trượt"""
    if ma == "R0_kho":
        return f"kho dấu vân tay chạy thật đang rỗng, chưa so với tập nào, trong khi kho thử có {', '.join(r['thieu'])}. Xem rồi chép sang: anti_repeat.py dong-bo [--ghi]"
    if ma == "R1_hook":
        return f"kiểu câu mở đầu {r.get('hook_type')} trùng 1 trong {len(r.get('previous') or [])} tập gần nhất {r.get('previous')}" if r.get("hook_type") else "thiếu hookType"
    if ma == "R2_bgm":
        return f"bài nhạc {r['bgm']} đã dùng ở các tập gần nhất"
    if ma == "R3_body_overlap":
        return "loại thẻ thân bài trùng " + ", ".join(f"{x['overlap']:.0%} với {x['vs']}" for x in r["vs"] if not x["pass"])
    if ma == "R4_media_reuse":
        return "ảnh dùng lại: " + ", ".join(f"{x['src']} (ở {x['used_in']})" for x in r["reused"][:5])
    if ma == "R8_end_frame":
        return f"khung kết {r['end_frame']} trùng tập trước"
    if ma == "R10_mo_dau":
        return f"kiểu mở đầu {r['mo_dau']} trùng tập trước"
    if ma == "R11_tro":
        return "bộ trò cú trùng " + ", ".join(f"{x['overlap']:.0%} với {x['vs']} ({', '.join(x['same'])})" for x in r["vs"] if x["overlap"] > r["max"])
    return f"{ma}: " + json.dumps({k: v for k, v in r.items() if k in ("most_used", "share", "runs", "vs", "same_fx_set")}, ensure_ascii=False)[:160]


def write(fp: dict) -> Path:
    """ghi vào workspace (như cũ) VÀ kho chung ngoài git (mọi workspace cùng thấy); trả về đường dẫn kho chung"""
    body = json.dumps(fp, ensure_ascii=False, indent=1) + "\n"
    p = EPISODES / fp["id"] / "fingerprint.json"
    q = kho_ghi() / f"{fp['id']}.json"
    for f in (p, q):
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8")
    return q


def load_pair(ep_id: str, scene_path: str | None) -> tuple[dict, dict]:
    ep = json.loads((EPISODES / ep_id / "episode.json").read_text(encoding="utf-8-sig"))
    import active
    sp = Path(scene_path) if scene_path else active.src_dir() / "scene.json"
    scene = json.loads(sp.read_text(encoding="utf-8"))
    if scene.get("id") != ep_id:
        raise SystemExit(f"scene {sp} is for {scene.get('id')}, not {ep_id} (pass --scene)")
    return ep, scene


def gate_for_run_qa(ep_id: str | None, scene: dict) -> dict:
    """run_qa gate: fingerprint of the rendered scene vs earlier episodes (does not write)"""
    if not ep_id or not (EPISODES / ep_id / "episode.json").exists():
        return {"pass": True, "detail": "no episode.json -> skipped"}
    ep = json.loads((EPISODES / ep_id / "episode.json").read_text(encoding="utf-8-sig"))
    old = EPISODES / ep_id / "fingerprint.json"
    made_at = json.loads(old.read_text(encoding="utf-8")).get("made_at") if old.exists() else None
    hook = json.loads(old.read_text(encoding="utf-8")).get("hook_type") if old.exists() else None
    fp = fingerprint_from(ep, scene, made_at=made_at, hook_type=ep.get("hookType") or hook)
    r = check(fp)
    return {"pass": r["pass"], "fails": r["fails"], "compared_with": r["compared_with"],
            "rules": {k: {kk: vv for kk, vv in v.items() if kk != "sequence"} for k, v in r["rules"].items()}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("check", "write", "show", "nap", "dong-bo", "bo-sung"))
    ap.add_argument("episode_id", nargs="?")
    ap.add_argument("--scene")
    ap.add_argument("--hook", choices=HOOK_TYPES)
    ap.add_argument("--episode-json")
    ap.add_argument("--end-frame")
    ap.add_argument("--made-at")
    ap.add_argument("--transitions", help="comma list (for old episodes whose scene.json has no enter anims)")
    ap.add_argument("--mo-dau")
    ap.add_argument("--ket")
    ap.add_argument("--tro", help="các trò cú, cách nhau bằng dấu phẩy")
    ap.add_argument("--tu-van-tay", type=Path, help="lấy ba mục trên từ một fingerprint.json khác của cùng tập")
    ap.add_argument("--khuon-cu", action="store_true", help="tập dựng bằng khuôn cũ, không có ba mục này")
    ap.add_argument("--ghi", action="store_true", help="ghi thật; không có thì chỉ in ra")
    a = ap.parse_args()
    if a.cmd == "dong-bo":
        ds = dong_bo(a.ghi)
        print("\n".join(f"[anti_repeat] {'đã chép' if a.ghi else 'sẽ chép'} {q}" for q in ds) or "[anti_repeat] kho thật không thiếu tập nào")
        return
    if not a.episode_id:
        ap.error("thiếu mã tập")
    if a.cmd == "bo-sung":
        g = json.loads(a.tu_van_tay.read_text(encoding="utf-8")) if a.tu_van_tay else {}
        them = {"khuon": "cu"} if a.khuon_cu else {"khuon": "v6", "mo_dau": a.mo_dau or g.get("mo_dau"), "ket": a.ket or g.get("ket"), "tro": a.tro.split(",") if a.tro else g.get("tro")}
        if not any(them.get(k) for k in KHOA_V6) and not a.khuon_cu:
            ap.error("bo-sung cần --mo-dau, --ket, --tro, --tu-van-tay hoặc --khuon-cu")
        q, moi = bo_sung(a.episode_id, them, a.ghi)
        print(f"[anti_repeat] {q}: " + (f"{'đã thêm' if a.ghi else 'sẽ thêm'} {json.dumps(moi, ensure_ascii=False)}" if moi else "không thiếu gì"))
        return
    if a.cmd == "show":
        print((EPISODES / a.episode_id / "fingerprint.json").read_text(encoding="utf-8"))
        return
    if a.cmd == "nap":  # nạp 1 tập đã dựng (ở workspace khác, chỉ đọc) vào kho chung: nap <id> --scene <scene.json> [--episode-json f]
        scene = json.loads(Path(a.scene).read_text(encoding="utf-8"))
        ep = json.loads(Path(a.episode_json).read_text(encoding="utf-8-sig")) if a.episode_json else {}
        fp = fingerprint_from({"id": a.episode_id, **ep}, scene, made_at=a.made_at, hook_type=a.hook)
        if a.end_frame:
            fp["end_frame"] = a.end_frame
        q = kho_ghi() / f"{a.episode_id}.json"
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(json.dumps(fp, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"[anti_repeat] nạp {q}")
        return
    ep, scene = load_pair(a.episode_id, a.scene)
    old = EPISODES / a.episode_id / "fingerprint.json"
    prev = json.loads(old.read_text(encoding="utf-8")) if old.exists() else {}
    fp = fingerprint_from(ep, scene, made_at=a.made_at or prev.get("made_at"), hook_type=a.hook or prev.get("hook_type"),
                          transitions=a.transitions.split(",") if a.transitions else None)
    if a.cmd == "write":
        print(f"[anti_repeat] wrote {write(fp)}")
    r = check(fp)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r["pass"] else 1)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
