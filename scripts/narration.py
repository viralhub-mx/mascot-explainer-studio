#!/usr/bin/env python3
"""
narration.py — LỜI THUYẾT MINH tách trước KỊCH BẢN (item 37, Sếp chốt 20/12/2026). Phần máy thuần (không gọi AI);
make_episode.py dùng các hàm này cho bước "narration" và bước "script".

Luồng (chi tiết: docs/LUONG_MOT_LENH.md):
  1 narration  Opus 5.6 Med viết lời đọc liền mạch (hook -> thân -> CTA), chưa chia cảnh / thẻ / ảnh
               -> lint máy -> LỌC VĂN PHONG AI -> Neon Med C0 trên lời (≤ 3 vòng, Opus Med sửa giữa vòng)
               -> CỔNG NGƯỜI XEM (scripts/nguoi_xem.py, ≤ 3 vòng)
               -> episodes/<id>/narration.md (lời + nguồn từng số liệu + thời lượng ước tính) -> DỪNG (mã 9) chờ Sếp duyệt.
  2 duyệt      make_episode.py --id <id> --approve-narration --by '<tên>' -> episodes/<id>/narration.lock.json (sha của lời).
  3 script     Opus Med chia câu/cảnh, gắn thẻ, ảnh, hiệu ứng từ lời đã khoá; máy so khớp chữ 100 % (bỏ qua khoảng
               trắng / xuống dòng), lệch là CHẶN (mã 11), không tự sửa lời; C0 nhẹ bằng máy: số trên thẻ có nguồn.
               Không có cổng duyệt kịch bản: xong là đi thẳng sang giọng, ảnh, render, chấm.
  3 BẢN MỞ ĐẦU (Sếp duyệt 24/12/2026): Opus viết 1 thân bài + 3 bản câu 1–2 khác kiểu (hookType). "parts" luôn là lời đã ghép với bản đang
  chọn; "mo_dau" giữ cả 3. Duyệt bằng --approve-narration --hook 1|2|3 (không ghi thì lấy bản khuyên dùng); sha khoá tính trên lời đã ghép.
  Lời Sếp tự viết, hoặc sửa tay 2 câu mở đầu, thì chỉ còn đúng 1 bản, không ép có 3.
  ĐỐI CHIẾU ĐỘC LẬP (scripts/doi_chieu.py): mọi câu phải được Opus tự tra và xác nhận thì mới duyệt được.
  Sửa lời sau khi khoá (narration.md hoặc narration.json) -> khoá mất hiệu lực, quay lại bước 1 và duyệt lại.

File của tập (episodes/<id>/):
  narration.json       nguồn máy: {"id", "parts": [{"part": "hook"|"than"|"cta", "cau": [câu, …]}],
                       "nguon": [{"cau": n, "so": "...", "ma": "R3", "ghi_chu": "..."}], "hookType", "writer",
                       "mo_dau": {"khuyen_dung": 1, "chon": 1, "ban": [{"hookType", "cau": [2 câu], "nguon": [...], "vi_sao", "truot"?}]},
                       "giu": [số câu giữ người xem], "sep_viet": [câu Sếp sửa tay, máy không viết lại],
                       "giu_nguyen_van": "<nguyên văn lời Sếp dặn giữ y lời này>": máy không viết lại câu nào, lỗi chỉ báo}
  narration.md         bản cho Sếp đọc + SỬA (khối LOI:BAT_DAU … LOI:KET_THUC, mỗi dòng 1 câu)
  narration_review.json phiếu Neon C0 trên lời (narration_sha)
  doi_chieu.json       kết quả Opus tự tra từng câu (scripts/doi_chieu.py)
  nguoi_xem.json       phiếu đóng vai người xem và điểm từng vòng (scripts/nguoi_xem.py)
  narration.lock.json  khoá: {"sha", "cau", "approved_by", "approved_at"}

  python scripts/narration.py episodes/<id>/narration.json            in sha, số câu, thời lượng ước tính
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

import ngoai_le as NL
from bang_so import BS, giong_cua, giong_doc

ROOT = Path(__file__).resolve().parent.parent
PARTS = ("hook", "than", "cta")
PART_NAME = {"hook": "Hook", "than": "Thân", "cta": "Lời mời (CTA)"}
MD_BEGIN, MD_END = "<!-- LOI:BAT_DAU", "<!-- LOI:KET_THUC -->"
CONG = ("G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8")  # cổng lời; G7 giữ người xem, G8 trả lời điều câu mở đầu hứa (24/12/2026)
GIU = "giu_nguyen_van"  # narration.json: Sếp dặn giữ y lời này; chỉ người ghi tay, không lấy từ câu trả lời của model
MISMATCH_TAG = "lời lệch bản khoá"  # validate() / script_c0(): error prefix (also a "word error" after the word lock)


# ---------------------------------------------------------------- text + sha
def norm(s: str) -> str:
    """NFC + single spaces, trimmed (what a sentence is stored as)"""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s))).strip()


def squash(s: str) -> str:
    """compare form: NFC, every whitespace (space, newline, tab, NBSP…) removed — nothing else is forgiven"""
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", str(s)))


def sentences(nar: dict) -> list[str]:
    return [norm(c) for p in nar.get("parts", []) for c in p.get("cau", []) if norm(c)]


def sha_of(lines: list[str]) -> str:
    """same formula as script_review.script_sha on the same lines (one sentence per line)"""
    return hashlib.sha1("\n".join(lines).encode("utf-8")).hexdigest()[:12]


def narration_sha(nar: dict) -> str:
    return sha_of(sentences(nar))


# ---------------------------------------------------------------- 3 bản mở đầu
KIEU = BS["mo_dau"]["kieu"]
CAU_MO = int(BS["mo_dau"]["so_cau"])


def cac_ban(nar: dict) -> list[dict]:
    """các bản mở đầu; lời chỉ có 1 bản (Sếp viết, sửa tay, tập cũ) -> []"""
    return list(((nar or {}).get("mo_dau") or {}).get("ban") or [])


def ghep(nar: dict, k: int) -> dict:
    """lời ghép với bản mở đầu thứ k (từ 1): thay phần hook, hookType và nguồn của câu mở đầu; thân và lời mời giữ nguyên"""
    b = cac_ban(nar)[k - 1]
    return {**nar, "hookType": b.get("hookType"), "mo_dau": {**nar["mo_dau"], "chon": k},
            "parts": [{"part": "hook", "cau": [norm(c) for c in b["cau"]]}] + [p for p in nar.get("parts", []) if p.get("part") != "hook"],
            "nguon": list(b.get("nguon") or []) + [x for x in nar.get("nguon", []) if not (isinstance(x.get("cau"), int) and x["cau"] <= CAU_MO)]}


def chon_duoc(nar: dict) -> list[int]:
    return [i for i, b in enumerate(cac_ban(nar), 1) if not b.get("truot")]


def khuyen_dung(nar: dict) -> int:
    """bản lấy khi duyệt mà không ghi --hook: bản Sếp từng chọn, không thì bản máy khuyên; bản đó trượt thì bản đầu còn chọn được"""
    m, duoc = nar.get("mo_dau") or {}, chon_duoc(nar)
    return next((k for k in (m.get("sep_chon"), m.get("khuyen_dung")) if k in duoc), duoc[0] if duoc else 1)


def tach_phan(nar: dict) -> dict[str, list[str]]:
    """{"B1": câu bản 1, "B2": …, "C": thân + lời mời}; lời 1 bản: {"C": cả bài}"""
    ban = cac_ban(nar)
    if not ban:
        return {"C": sentences(nar)}
    return {**{f"B{i}": [norm(c) for c in b.get("cau", [])] for i, b in enumerate(ban, 1)},
            "C": sentences({"parts": [p for p in nar.get("parts", []) if p.get("part") != "hook"]})}


def sha_tat_ca(nar: dict) -> str:
    """mã của mọi chữ đang trình (thân + cả 3 bản); lời 1 bản thì bằng narration_sha"""
    return sha_of([c for v in tach_phan(nar).values() for c in v])


def co_dinh_cuoi(nar: dict) -> str:
    """câu cuối cố định của khuôn (cu_ga: câu chữ ký, máy tự đặt); khuôn khác: rỗng"""
    return norm(nar.get("chuKy") or "") if nar else ""


def bo_chu_ky(nar: dict) -> dict:
    """lời không kèm câu chữ ký: phần đưa cho người viết"""
    ky = co_dinh_cuoi(nar)
    return {**nar, "parts": [{**p, "cau": [c for c in p["cau"] if norm(c) != ky]} for p in nar.get("parts", [])]} if ky else nar


def gan_chu_ky(nar: dict, ky: str) -> dict:
    """đặt câu chữ ký làm câu cuối cùng của lời mời, đúng một lần (gọi lại bao nhiêu lượt cũng ra một kết quả)"""
    n = bo_chu_ky(bo_chu_ky(nar) | {"chuKy": norm(ky)})
    return {**n, "parts": [{**p, "cau": [*p["cau"], norm(ky)]} if p.get("part") == "cta" else p for p in n["parts"]]}


def clean(nar: dict) -> dict:
    """normalise what a writer returned: known parts in order, sentences trimmed, empty ones dropped"""
    parts = []
    for p in nar.get("parts") or []:
        name = str(p.get("part", "")).strip().lower().replace("â", "a")
        name = {"thân": "than", "body": "than", "loi_moi": "cta"}.get(name, name)
        cau = [norm(c) for c in (p.get("cau") or []) if norm(c)]
        if cau:
            parts.append({"part": name, "cau": cau})
    out = dict(nar)
    out["parts"] = parts
    out["nguon"] = [x for x in (nar.get("nguon") or []) if isinstance(x, dict)]
    return out


# ---------------------------------------------------------------- files
def paths(ep_dir: Path) -> dict[str, Path]:
    return {"json": ep_dir / "narration.json", "md": ep_dir / "narration.md", "review": ep_dir / "narration_review.json",
            "lock": ep_dir / "narration.lock.json", "txt": ep_dir / "scripts" / "narration.txt"}


def load(ep_dir: Path) -> dict | None:
    p = paths(ep_dir)["json"]
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def save(ep_dir: Path, nar: dict):
    p = paths(ep_dir)
    p["json"].write_text(json.dumps(nar, ensure_ascii=False, indent=1), encoding="utf-8")
    p["txt"].parent.mkdir(parents=True, exist_ok=True)  # one sentence per line: script_review.py C0 input
    p["txt"].write_text("\n".join(sentences(nar)) + "\n", encoding="utf-8")


def load_lock(ep_dir: Path) -> dict | None:
    p = paths(ep_dir)["lock"]
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def lock_valid(ep_dir: Path) -> dict | None:
    """the lock when it still matches the current narration.json, else None"""
    lk, nar = load_lock(ep_dir), load(ep_dir)
    if not lk or not nar:
        return None
    return lk if lk.get("sha") == narration_sha(nar) else None


def void_lock(ep_dir: Path) -> Path | None:
    """narration changed after the lock: keep the old lock beside it (no rm), the narration must be approved again"""
    p = paths(ep_dir)["lock"]
    if not p.exists():
        return None
    dst = p.with_name(f"narration.lock.void-{datetime.now():%Y%m%d-%H%M%S}.json")
    p.rename(dst)
    return dst


def review_ok(ep_dir: Path, nar: dict) -> dict | None:
    """Neon C0 phiếu QUA for exactly this narration (one of the reviewed openings), else None"""
    p = paths(ep_dir)["review"]
    if not p.exists():
        return None
    rv = json.loads(p.read_text(encoding="utf-8"))
    dat = {rv.get("narration_sha"), *((rv.get("ban_sha") or {}).get(str(k)) for k in rv.get("ban_dat") or [])}
    return rv if rv.get("verdict") == "QUA" and narration_sha(nar) in dat else None


def approve(ep_dir: Path, by: str, hook: int | None = None) -> tuple[bool, str]:
    """write narration.lock.json. Refused when: no narration, narration.md edited by hand and not re-checked, no
    Neon C0 QUA for this exact text, or a sentence the independent check (doi_chieu.py) has not confirmed.
    hook: opening version 1..3; None = the recommended one (an already locked narration keeps its version)."""
    import doi_chieu
    nar = load(ep_dir)
    if not nar:
        return False, f"chưa có {paths(ep_dir)['json']} — chạy bước lời trước (make_episode.py --topic … --id …)"
    md = paths(ep_dir)["md"]
    if md.exists() and md_edited(md.read_text(encoding="utf-8")):
        return False, ("narration.md đã được sửa tay sau lần soát — chạy lại `make_episode.py --id <id> --resume` để lời mới qua "
                       "lọc văn phong + C0 + đối chiếu, rồi mới duyệt")
    lk, ban = load_lock(ep_dir), cac_ban(nar)
    if ban and (hook or not lock_valid(ep_dir)):
        k = hook or khuyen_dung(nar)
        if k not in chon_duoc(nar):
            return False, f"bản mở đầu {k} không chọn được ({ban[k - 1]['truot'] if 1 <= k <= len(ban) else 'không có bản này'}); chọn được: {', '.join(map(str, chon_duoc(nar)))}"
        nar = ghep(nar, k)
        nar["mo_dau"]["sep_chon"] = k
    elif hook and not ban and hook != 1:
        return False, "lời này chỉ có 1 bản mở đầu, bỏ --hook"
    sha = narration_sha(nar)
    if lk and lk.get("sha") == sha:
        return True, f"lời đã khoá từ trước (sha {sha}, {lk.get('approved_by')}, {lk.get('approved_at')})"
    if not review_ok(ep_dir, nar):
        return False, "lời hiện tại chưa có phiếu C0 QUA (narration_review.json) — chạy --resume cho tới khi C0 QUA rồi duyệt"
    con = doi_chieu.chua_dat(ep_dir, nar)
    if con:
        return False, "còn câu chưa được đối chiếu độc lập xác nhận (doi_chieu.json) — chạy --resume rồi duyệt: " + "; ".join(con[:3])
    if lk:
        void_lock(ep_dir)
    save(ep_dir, nar)
    if md.exists():  # khối lời trong narration.md phải là đúng bản vừa khoá (phần còn lại được ghi lại ở lần --resume)
        t = md.read_text(encoding="utf-8")
        t = re.sub(re.escape(MD_BEGIN) + r".*?" + re.escape(MD_END), lambda _: "\n".join([f"{MD_BEGIN} sha={sha} -->", *_block(nar), MD_END]), t, count=1, flags=re.S)
        md.write_text(t, encoding="utf-8")
    lock = {"sha": sha, "cau": sentences(nar), "approved_by": by, "approved_at": datetime.now().isoformat(timespec="seconds"),
            "review": str(paths(ep_dir)["review"].name), **({"hook": nar["mo_dau"]["chon"]} if ban else {})}
    paths(ep_dir)["lock"].write_text(json.dumps(lock, ensure_ascii=False, indent=1), encoding="utf-8")
    hook_ghi = f", bản mở đầu {nar['mo_dau']['chon']}" if ban else ""
    import nguoi_xem  # Sếp duyệt thì khoá, kể cả khi chưa qua cổng người xem; chỉ nhắc điểm
    k = nar["mo_dau"]["chon"] if ban else 1
    return True, f"đã khoá lời sha {sha} ({len(lock['cau'])} câu{hook_ghi}) — người duyệt: {by} · người xem thử: {nguoi_xem.ket_luan(ep_dir, nar, k)}"


def da_duyet(ep_dir: Path, nar: dict) -> list[int]:
    """số thứ tự các câu máy không được viết lại: còn y nguyên như bản Sếp đã duyệt (khoá hiện tại, hoặc khoá gần nhất vừa mất hiệu lực vì
    sửa chỗ khác), hoặc Sếp vừa sửa tay trong narration.md. Sếp dặn giữ nguyên văn (GIU) thì là mọi câu"""
    if nar.get(GIU):
        return list(range(1, len(sentences(nar)) + 1))
    lk = load_lock(ep_dir)
    if not lk:
        cu = sorted(Path(ep_dir).glob("narration.lock.void-*.json"))
        lk = json.loads(cu[-1].read_text(encoding="utf-8")) if cu else {}
    duyet = {norm(c) for c in [*(lk.get("cau") or []), *(nar.get("sep_viet") or [])]}
    return [i for i, c in enumerate(sentences(nar), 1) if c in duyet]


# ---------------------------------------------------------------- match (script step)
def mismatch(locked: list[str], lines: list[str]) -> str | None:
    """None when the spoken lines of episode.json are the locked narration letter for letter (whitespace / line breaks
    ignored); else a short message pointing at the first difference (which episode sentence, what each side has)"""
    a, b = squash("".join(locked)), squash("".join(lines))
    if a == b:
        return None
    i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
    # which episode line holds character i of the squashed text
    pos, line_no = 0, len(lines)
    for n, t in enumerate(lines, 1):
        pos += len(squash(t))
        if pos > i:
            line_no = n
            break
    def ctx(src: list[str]) -> str:
        """context around squashed index i, shown with the real spaces"""
        t = unicodedata.normalize("NFC", " ".join(norm(x) for x in src))
        idx = [k for k, ch in enumerate(t) if not ch.isspace()]
        if i >= len(idx):
            return t[-25:] + "⟦hết⟧"
        k = idx[i]
        return t[max(0, k - 25):k] + "⟦" + t[k:k + 25] + "⟧"
    return (f"{MISMATCH_TAG} (so khớp chữ 100 %, bỏ qua khoảng trắng): khác từ ký tự {i + 1}, quanh câu {line_no} của "
            f"episode.json — lời khoá «…{ctx(locked)}…» / episode «…{ctx(lines)}…». Chép NGUYÊN VĂN lời khoá vào phrases[].text "
            "(chỉ được tách/gộp chỗ xuống câu; đổi chữ hay dấu là sai). Lời muốn đổi -> quay lại bước lời, Sếp duyệt lại.")


# ---------------------------------------------------------------- narration.md (for Sếp: read + edit)
def _block(nar: dict) -> list[str]:
    out = []
    for p in nar.get("parts", []):
        out.append(f"[{p['part']}]")
        out += [norm(c) for c in p["cau"]]
    return out


def parse_md(text: str) -> tuple[list[dict] | None, str | None]:
    """(parts, sha written in the BAT_DAU marker) from the edit block of narration.md; (None, None) if no block"""
    m = re.search(re.escape(MD_BEGIN) + r"(?:\s+sha=(\w+))?\s*-->(.*?)" + re.escape(MD_END), text, re.S)
    if not m:
        return None, None
    parts, cur = [], None
    for ln in m.group(2).splitlines():
        t = norm(ln)
        if not t:
            continue
        tag = re.fullmatch(r"\[(\w+)\]", t)
        if tag:
            cur = {"part": tag.group(1).lower(), "cau": []}
            parts.append(cur)
            continue
        t = re.sub(r"^\d+[.)]\s+", "", t)  # a numbered line still counts as the sentence
        if cur is None:
            cur = {"part": "than", "cau": []}
            parts.append(cur)
        cur["cau"].append(t)
    return [p for p in parts if p["cau"]], m.group(1)


def md_edited(text: str) -> bool:
    """True when the edit block no longer matches the sha the machine wrote into it (Sếp / someone edited by hand)"""
    parts, sha = parse_md(text)
    if parts is None or not sha:
        return False
    return sha_of([c for p in parts for c in p["cau"]]) != sha


def adopt_md(ep_dir: Path, nar: dict) -> tuple[dict, bool]:
    """hand edits in narration.md -> narration.json (sources kept, flagged for re-check). Returns (narration, changed)"""
    md = paths(ep_dir)["md"]
    if not md.exists():
        return nar, False
    text = md.read_text(encoding="utf-8")
    if not md_edited(text):
        return nar, False
    parts, _ = parse_md(text)
    if not parts:
        return nar, False
    new, cu, moi = dict(nar), sentences(nar), sentences({"parts": parts})
    new["parts"] = parts
    if new.get("mo_dau") and sentences({"parts": parts[:1]}) != sentences({"parts": nar["parts"][:1]}):
        new["mo_dau_cu"] = new.pop("mo_dau")  # sửa tay câu mở đầu: lời còn đúng 1 bản, là bản Sếp sửa
    new["sep_viet"] = [c for c in moi if c not in cu or c in (nar.get("sep_viet") or [])]
    if new.get("giu"):  # số câu có thể đã xê dịch: tìm lại theo chữ
        new["giu"] = [moi.index(cu[g - 1]) + 1 for g in new["giu"] if isinstance(g, int) and 0 < g <= len(cu) and cu[g - 1] in moi]
    new.setdefault("edits", []).append({"at": datetime.now().isoformat(timespec="seconds"), "from": "narration.md",
                                        "before_sha": narration_sha(nar), "after_sha": sha_of([c for p in parts for c in p["cau"]])})
    return new, True


def to_md(nar: dict, info: dict) -> str:
    """info: status, est_sec, words, review (dict|None), style (str), cost (str), errors (list), lock (dict|None), cmd_* (str)"""
    lines = sentences(nar)
    sha = narration_sha(nar)
    rv = info.get("review") or {}
    lk = info.get("lock")
    bd = rv.get("bon_diem") or {}
    kh, ban = NL.khoang(nar, bool(info.get("v6"))), cac_ban(nar)
    L = [f"# Lời thuyết minh — {nar.get('id')}", ""]
    if nar.get("topic"):
        L.append(f"- **Chủ đề:** {nar['topic']}")
    L.append(f"- **Trạng thái:** {info.get('status', '')}")
    if lk:
        L.append(f"- **Đã khoá:** sha `{lk['sha']}` · {lk.get('approved_by')} · {lk.get('approved_at')}")
    L.append(f"- **Lời:** sha `{sha}` · {len(lines)} câu · {info.get('words', 0)} từ · **ước tính {info.get('est_sec', '?')} s** "
             f"(giọng {giong_doc(giong_cua())['ten']}, tốc độ ở config/voice_profile.json; độ dài thật đo lại sau khi đọc)")
    if kh.khai:
        cp = nar[NL.KHOA]["choPhep"]
        L.append(f"- **⚠ NGOẠI LỆ CỦA TẬP:** lời ước **{info.get('est_sec', '?')} s**, {len(lines)} câu; video {NL.doan_dai(kh.dai)} s, câu {NL.doan(kh.tieng)} tiếng. "
                 f"Đã được phép: {cp.get('nguoi')}, {cp.get('ngay')}: «{cp.get('nguyenVan')}»")
    elif NL.nhac_dai(float(info.get("est_sec") or 0)):
        L.append(f"- **Dài hơn mức ưu tiên {NL.doan(NL.UU_TIEN)} s:** lời ước **{info['est_sec']} s**, {len(lines)} câu. Vẫn được (trần: dưới {NL.TRAN} s); nếu ôm nhiều ý thì nên tách tập")
    if rv:
        marks = " · ".join(f"{k} {'✓' if (bd.get(k) or {}).get('ok') else '✗'}" for k in ("nguoi_moi_hieu", "khan_gia", "cta_nhom"))
        cong = rv.get("cong") or {}
        gates = " ".join(f"{g}{'✓' if (cong.get(g) or {}).get('dat', (cong.get(g) or {}).get('ok')) else '✗'}" for g in CONG if g in cong or g in CONG[:6])
        L.append(f"- **Lớp LỜI (Neon, 1 lượt: C0 + cổng G1–{CONG[-1]}):** {rv.get('verdict')} · {gates} · {marks}"
                 + (f" · {rv.get('summary')}" if rv.get("summary") else ""))
        bad = [(g, cong.get(g) or {}) for g in CONG if (g in cong or g in CONG[:6]) and not (cong.get(g) or {}).get("dat", (cong.get(g) or {}).get("ok"))]
        for g, x in bad:
            L.append(f"  - {g} TRƯỢT: {x.get('ly_do', '(chưa chấm)')}" + (f" (câu {x.get('cau')})" if x.get("cau") else ""))
    kho = rv.get("canh_bao_doc_lai") or []
    if kho:
        L.append("- **⚠ Người mới có thể phải nghe lại** (đọc như người mới; chỉ báo, máy không đổi chữ" + (f"; {rv['ghi_chu_doc_lai']}" if rv.get("ghi_chu_doc_lai") else "") + "):")
        L += [f"  - {'bản ' + str(x['ban']) + ', ' if x.get('ban') else ''}câu {x.get('cau')} «{x.get('chu')}»: {x.get('ly_do') or x.get('vuong')}" + (f" → có thể viết: {x['de_xuat']}" if x.get("de_xuat") else "") for x in kho]
    ch = rv.get("cu_hua") or {}
    if ch:
        L.append("- **Cú hứa đầu video:** " + " · ".join(f"{ten} {'✓' if (ch.get(k) or {}).get('dat') else '✗'}" + (f" (câu {', '.join(map(str, ch[k]['cau']))})" if (ch.get(k) or {}).get("cau") else "")
                                                         for k, ten in (("hua", "chuyện bỏ ngỏ"), ("mot_cho", "chỉ một chỗ"), ("nhac", "nhắc"), ("tra_loi", "trả lời")) if k in ch))
        L += [f"  - **⚠ {x}**" for x in rv.get("cu_hua_thieu") or []]
    if info.get("doi_chieu") is not None:
        dc = info["doi_chieu"]
        L.append(f"- **Đối chiếu độc lập (Opus tự tra nguồn gốc, không xem kết luận của Neon):** {'ĐẠT' if not dc['chua_dat'] else 'CHƯA ĐẠT'} · "
                 f"{sum(x['ket_qua'] == 'dung' for x in dc['dong'])} điều đúng nguồn" + (f" · còn {len(dc['chua_dat'])} câu chưa xác nhận" if dc["chua_dat"] else ""))
    nx = info.get("nguoi_xem") or {}
    if nx.get("diem"):
        L.append("- **Người xem thử (chi tiết ở mục riêng bên dưới):** " + " · ".join((f"bản {k} " if ban else "") + v for k, v in nx["diem"].items()))
    if info.get("style"):
        L.append(f"- **Lọc văn phong AI:** {info['style']}")
    if info.get("van_ai"):
        L.append("- **Từ hay mang văn AI còn trong lời** (chỉ nhắc, dùng đúng nghĩa thường thì giữ): " + " · ".join(info["van_ai"]))
    if info.get("cost"):
        L.append(f"- **Chi phí / thời gian bước lời:** {info['cost']}")
    if info.get("errors"):
        L += ["", "## Lỗi máy còn lại (phải hết mới duyệt được)", ""] + [f"- {e}" for e in info["errors"]]
    if ban:
        kd = khuyen_dung(nar)
        L += ["", f"## {len(ban)} câu mở đầu, chọn 1", ""]
        for i, b in enumerate(ban, 1):
            dau = (" · ĐÃ CHỌN" if lk and i == nar["mo_dau"].get("chon") else "") + (" · **KHUYÊN DÙNG**" if i == kd else "") + (f" · **KHÔNG CHỌN ĐƯỢC:** {b['truot']}" if b.get("truot") else "")
            L += [f"**Bản {i}** · `{b.get('hookType')}` ({KIEU.get(b.get('hookType'), '?')}){dau}", "", "> " + " ".join(norm(c) for c in b["cau"]), ""]
            L += [f"Người xem thử: **{nx['diem'][i]}**", ""] if nx.get("diem") else []
            L += [f"Vì sao: {b['vi_sao']}", ""] if b.get("vi_sao") else []
        L.append(f"Thân bài dùng chung cho cả {len(ban)} bản. Phần dưới đang ghép với bản {nar['mo_dau'].get('chon') or kd}.")
    L += ["", "## Đọc liền", ""]
    for p in nar.get("parts", []):
        L += [f"**{PART_NAME.get(p['part'], p['part'])}.** " + " ".join(norm(c) for c in p["cau"]), ""]
    L += [*nx["muc"], ""] if nx.get("muc") else []
    L += ["## Lời từng câu — SỬA Ở ĐÂY", "",
          f"Mỗi dòng 1 câu ({NL.doan(kh.tieng)} từ, câu cuối ≤ {kh.cuoi:g}); giữ các dòng `[hook]` `[than]` `[cta]`. "
          + ("Sửa 2 câu ở `[hook]` thì lời chỉ còn 1 bản mở đầu là bản vừa sửa. " if ban else "") + f"Câu sửa tay máy giữ nguyên. Sửa xong chạy lại "
          f"`{info.get('cmd_resume', '')}`: lời mới qua lọc văn phong + C0 + đối chiếu rồi Sếp duyệt lại.", "",
          "```text", f"{MD_BEGIN} sha={sha} -->", *_block(nar), MD_END, "```", ""]
    L += ["## Nguồn từng số liệu / khẳng định", "", "| Câu | Số / khẳng định | Mã nguồn (research.json) | Ghi chú |", "|---:|---|---|---|"]
    L += [f"| {x.get('cau', '')} | {str(x.get('so', '')).replace('|', '/')} | {x.get('ma', '')} | {str(x.get('ghi_chu', '')).replace('|', '/')} |"
          for x in nar.get("nguon", [])] or ["| | (không có số liệu) | | |"]
    if info.get("doi_chieu") is not None:
        o = lambda x: str(x or "").replace("|", "/").replace("\n", " ")  # noqa: E731
        L += ["", "## Đối chiếu độc lập từng câu", "", "B1.2 = bản mở đầu 1, câu 2; C3 = câu 3 của lời.", "", "| Câu | Điều được tra | Kết quả | Nguồn gốc nói gì | Link |", "|---|---|---|---|---|"]
        L += [f"| {o(x['ma'])} | {o(x.get('khang_dinh'))} | {o(info['doi_chieu']['ten'].get(x['ket_qua'], x['ket_qua']))} | {o(x.get('thuc_te'))} | {o(x.get('link'))} |"
              for x in info["doi_chieu"]["dong"]] or ["| | (không có câu nào chứa điều phải tra) | | | |"]
    bad = [s for s in rv.get("sentences", []) if s.get("issues")]
    if bad:
        L += ["", "## Ghi chú của người soát C0 (không chặn nếu câu ok)", ""]
        L += [f"- câu {s.get('n')}: {'; '.join(s.get('issues') or [])}" + ("" if s.get("ok", True) else " — **LỖI**") for s in bad]
    L += ["", "## Duyệt", ""]
    if lk:
        L.append("Lời đã khoá. Bước kịch bản (chia cảnh, thẻ, ảnh) chạy tự động rồi đi thẳng sang giọng, ảnh, render, chấm.")
    else:
        L += ["Sếp đồng ý lời này thì chạy (khoá sha, rồi luồng chạy tiếp tự động tới video):", "", "```bash",
              info.get("cmd_approve", "") + (" --hook " + "|".join(map(str, chon_duoc(nar))) if ban else ""), info.get("cmd_resume", ""), "```"]
        L += [f"Bỏ `--hook` thì lấy bản khuyên dùng (bản {khuyen_dung(nar)})."] if ban else []
    return "\n".join(L) + "\n"


def main():
    sys.path.insert(0, str(ROOT / "scripts"))
    from script_lint import lint_script
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if not p or not p.exists():
        sys.exit(__doc__)
    nar = json.loads(p.read_text(encoding="utf-8"))
    lines = sentences(nar)
    est = lint_script("\n".join(lines)).get("estimated_duration_sec")
    lk = lock_valid(p.parent)
    print(f"sha {narration_sha(nar)} · {len(lines)} câu · ước tính {est} s · " + (f"ĐÃ KHOÁ ({lk.get('approved_by')})" if lk else "chưa khoá"))


if __name__ == "__main__":
    main()
