#!/usr/bin/env python3
"""giong_eleven.py — giọng chính của kênh: Quoc Thinh trên ElevenLabs (Sếp chốt 26/12/2026, docs/GIONG_DOC.md).

Đọc CẢ BÀI MỘT LƯỢT rồi tăng tốc giữ cao độ (atempo). Sau đó máy tìm chỗ lặng giữa các câu trên chính bản đọc và cắt ở đó để biết mốc từng câu;
tiếng không bị sửa. Chỗ nghỉ nào ngắn hơn khuôn cần thì chèn thêm lặng vào giữa chỗ nghỉ, chỗ nào dài hơn thì để nguyên.

API: POST /v1/text-to-speech/{voice_id}/with-timestamps, trả audio_base64 và alignment (giây bắt đầu, kết thúc của từng ký tự trong lời gửi đi):
https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps. alignment được phép rỗng, và tài liệu không nói sai số với eleven_v4,
nên máy luôn đối chiếu với mốc Whisper nghe được; lệch nhiều thì dùng mốc Whisper. Whisper ở đây để lấy mốc và bắt lỗi kỹ thuật, không để chấm chữ:
máy chép lệch lời chỉ ghi vào báo cáo (Sếp chốt 28/12/2026).

Bản đọc lưu ở <bộ đệm>/eleven/<khoá theo lời + giọng + model>/luot_<k>.mp3, .json: dựng lại không tốn thêm credit.
Khoá API: biến môi trường ELEVENLABS_API_KEY, không có thì dòng cùng tên trong $VH_HOME/config/secrets.env (Sếp cho dùng 26/12/2026). Không bao giờ in ra.
Số liệu của giọng: config/voice_profile.json mục "giong_doc". Thứ tự giọng, luật chuyển: config/model_buoc.json bước "giong".
"""
from __future__ import annotations

import base64
import difflib
import http.client
import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

import numpy as np

import doi_model as DM
import vh_cache
import vh_paths
from bang_so import chan_toc_do, giong_cua, giong_doc, so_tieng, ten_vieneu, tran_toc_do
from proc_slot import slot
from vi_text import align_caption, doc_ai, norm_display, timed_hyp

KHOA = "ELEVENLABS_API_KEY"
MAY_CHU = "https://api.elevenlabs.io"
NGUONG_LANG = -38.0  # dB dưới đỉnh, cùng ngưỡng với run_qa.pause_gate và build_audio.speech_bounds
KHUNG = 0.01


class GiongTruot(DM.DungModel):
    """lời khai sai, hoặc bản đọc hỏng thật (không có tiếng, thiếu cả câu, không căn được thời gian): dừng, báo. Không phải lý do đổi giọng"""

    def __init__(self, chu: str):
        Exception.__init__(self, f"{DM.ten_buoc('giong')}: {chu}")
        self.buoc, self.loi, self.loai, self.cach_khac = "giong", [], DM.KHONG_DAT, None


# ---------------------------------------------------------------- gọi máy chủ
def may_chu() -> str:
    """VH_ELEVEN_URL chỉ nhận máy chủ giả trên chính máy này: khoá API không được gửi đi nơi khác"""
    u = os.environ.get("VH_ELEVEN_URL", "").rstrip("/")
    if not u:
        return MAY_CHU
    if not re.fullmatch(r"http://(127\.0\.0\.1|localhost):\d+", u):
        raise ValueError("VH_ELEVEN_URL chỉ nhận http://127.0.0.1:<cổng> (máy chủ giả để thử)")
    return u


def khoa_api(goc: str) -> str:
    """khoá trong biến môi trường, không có thì trong secrets.env. Máy chủ giả không bao giờ nhận khoá thật từ file"""
    k = os.environ.get(KHOA, "").strip()
    f = DM.VH_HOME / "config" / "secrets.env"
    if k or goc != MAY_CHU or not f.is_file():
        return k
    try:
        chu = f.read_text(encoding="utf-8")
    except OSError:
        return ""
    m = re.search(rf"^[ \t]*(?:export[ \t]+)?{KHOA}[ \t]*=[ \t]*(\"[^\"\n]*\"|'[^'\n]*'|[^\s#]*)", chu, re.M)
    return m.group(1).strip("\"' \t") if m else ""


def loai_loi(http_ma: int, than: str) -> str:
    """mã HTTP + thân báo lỗi -> loại lỗi của doi_model (https://elevenlabs.io/docs/eleven-api/resources/errors)"""
    if http_ma == 402 or re.search(r"insufficient_credits|quota_exceeded", than):  # quota_exceeded: tên cũ, có thể đi kèm mã 401
        return DM.HET
    if http_ma == 401:
        return DM.DANG_NHAP
    if http_ma in (408, 429) or http_ma >= 500:
        return DM.MANG
    return DM.LA  # 400, 403, 404, 422: sai giọng, sai model, không có quyền… là lỗi cấu hình, đổi giọng chỉ che lỗi


def goi(loi: str, m: DM.Model, c: dict) -> tuple[bytes, dict]:
    """1 lượt đọc cả bài -> (mp3, {alignment, credit, request_id}). Không gửi voice_settings: dùng đúng cài đặt đang lưu của giọng"""
    goc = may_chu()
    if goc == MAY_CHU:
        DM._cam_goi()
    khoa = khoa_api(goc)
    if not khoa:
        raise DM.LoiModel(DM.DANG_NHAP, f"chưa có khoá ({KHOA})")
    rq = urllib.request.Request(f"{goc}/v1/text-to-speech/{c['voice_id']}/with-timestamps?output_format={c['output_format']}",
                                data=json.dumps({"text": loi, "model_id": m.id}, ensure_ascii=False).encode(),
                                headers={"xi-api-key": khoa, "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(rq, timeout=float(c["cho_giay"])) as r:
            dau, than = r.headers, r.read()
        d = json.loads(than)
        am = base64.b64decode(d["audio_base64"])
        if not am:
            raise ValueError("audio_base64 rỗng")
    except urllib.error.HTTPError as e:
        chu = e.read().decode("utf-8", "replace")[:600].replace(khoa, "***")
        raise DM.LoiModel(loai_loi(e.code, chu), f"HTTP {e.code} {chu}") from None
    except (OSError, http.client.HTTPException) as e:  # mất kết nối, quá giờ, đứt giữa chừng
        raise DM.LoiModel(DM.MANG, f"{type(e).__name__}: {e}".replace(khoa, "***")) from None
    except (ValueError, KeyError, TypeError) as e:
        raise DM.LoiModel(DM.MANG, f"trả lời không có tiếng ({type(e).__name__})") from None
    try:
        credit = float(dau.get("character-cost"))
    except (TypeError, ValueError):
        credit = None  # máy chủ không báo thì ghi là không biết, không tự đoán
    return am, {"alignment": d.get("alignment"), "credit": credit, "request_id": dau.get("request-id")}


# ---------------------------------------------------------------- bộ đệm bản đọc
def kho(loi: str, m: DM.Model, c: dict) -> Path:
    return vh_paths.cache_dir() / "eleven" / vh_cache.key("eleven-v1", loi, c["voice_id"], m.id, c["output_format"])


def ban_co(d: Path) -> list[int]:
    return sorted(int(p.stem.split("_")[1]) for p in d.glob("luot_*.json"))


def luot_moi(cau: list[dict], m: DM.Model) -> int:
    """số thứ tự của bản đọc kế tiếp, khi người dùng chủ động xin đọc mới (--fresh-tts)"""
    return max([-1, *ban_co(kho(" ".join(k["tts"] for k in cau), m, giong_doc("eleven")))]) + 1


def doc_luot(d: Path, k: int, loi: str, m: DM.Model, c: dict, so: DM.So) -> dict:
    """bản đọc thứ k: có trong bộ đệm thì dùng, chưa có thì gọi máy chủ và ghi credit vào sổ của tập"""
    mp3, js = d / f"luot_{k:02d}.mp3", d / f"luot_{k:02d}.json"
    with slot("eleven", 1):  # hai tiến trình cùng cần một bài thì không trả tiền hai lần
        if not js.exists():
            print(f"[GIỌNG] {m['ten']}: đọc cả bài, lượt {k + 1} ({len(loi)} ký tự)", flush=True)
            ghi = dict(viec="credit", buoc="giong", model=m.khoa, id=m.id, luot=k + 1, ky_tu=len(loi))
            try:
                am, tt = goi(loi, m, c)
            except DM.LoiModel as e:
                so.ghi(**ghi, ket=e.loai, credit=None)
                raise
            d.mkdir(parents=True, exist_ok=True)
            mp3.write_bytes(am)
            tam = js.with_suffix(f".{os.getpid()}.tmp")
            tam.write_text(json.dumps({**tt, "luc": datetime.now().isoformat(timespec="seconds"), "loi": loi}, ensure_ascii=False), encoding="utf-8")
            tam.replace(js)  # .json ghi sau cùng: có nó nghĩa là bản đọc đã đủ
            so.ghi(**ghi, ket="ok", credit=tt["credit"], request_id=tt["request_id"])
            print(f"[GIỌNG] tốn {'? (máy chủ không báo)' if tt['credit'] is None else format(tt['credit'], 'g')} credit", flush=True)
        else:
            print(f"[GIỌNG] {m['ten']}: dùng lại bản đọc lượt {k + 1} trong bộ đệm, không tốn credit", flush=True)
    return {"mp3": mp3, **json.loads(js.read_text(encoding="utf-8"))}


# ---------------------------------------------------------------- mốc chữ, mốc câu
def moc_tu_api(al: dict | None, loi: str, tts: list[str], tempo: float) -> list[list[tuple]] | None:
    """mốc từng ký tự -> mỗi câu một danh sách (chữ, đầu, cuối) theo giây của bản ĐÃ tăng tốc. None = mốc không dùng được"""
    try:
        ch, dau, cuoi = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
        if "".join(ch) != loi or not len(ch) == len(dau) == len(cuoi) or any(b < a for a, b in zip(dau, dau[1:])):
            return None
    except (KeyError, TypeError):
        return None
    o = [i for i, x in enumerate(ch) for _ in x]  # một phần tử có thể gồm nhiều mã ký tự
    ra, p = [], 0
    for t in tts:
        ra.append([])
        for w in re.finditer(r"\S+", t):
            vt = [p + w.start() + i for i, x in enumerate(w.group()) if x.isalnum()]  # bỏ dấu câu: cuối dấu chấm kéo dài hết chỗ nghỉ
            if vt:
                ra[-1].append((w.group(), dau[o[vt[0]]] / tempo, cuoi[o[vt[-1]]] / tempo))
        p += len(t) + 1
    return ra if all(ra) else None


def moc_whisper(cau: list[dict], nghe: dict, dai: float, pron: dict) -> tuple[list[list[tuple]], float]:
    w, khop = align_caption(" ".join(c["text"] for c in cau), [tuple(x) for x in nghe["words"]], dai, pron)
    ra, i = [], 0
    for c in cau:
        n = len(c["text"].split())
        ra.append([(x["w"], x["start"], x["end"]) for x in w[i:i + n]])
        i += n
    return ra, khop


def lech(cau: list[dict], api: list, whisper: list, dai: float, pron: dict) -> float:
    """câu lệch nhiều nhất giữa hai nguồn mốc: trung vị trong từng câu (một chữ Whisper nghe hụt không làm hỏng phép so), lấy câu tệ nhất"""
    return max(float(np.median([abs(a["start"] - b[1]) for a, b in zip(align_caption(c["text"], x, dai, pron)[0], y)])) for c, x, y in zip(cau, api, whisper))


DOC_MOI = "Chạy lại với --fresh-tts để đọc bản mới (tốn credit)"


def cau_hut(cau: list[dict], words: list, pron: dict) -> list[int]:
    """các câu gần như không có chữ nào ở đúng chỗ của nó trong bản chép cả bài. Đếm SỐ chữ nghe được, không so chữ: chép lệch thì số chữ vẫn đủ"""
    ref, doan = [], []
    for c in cau:
        ws = [w for _, x in norm_display(c["text"], pron) for w in x]
        doan.append((len(ref), len(ref) + len(ws)))
        ref += ws
    ng = [h[0] for h in timed_hyp([tuple(w) for w in words], ref, pron)]
    cap = [(a + i, b + i) for a, b, n in difflib.SequenceMatcher(None, ref, ng, autojunk=False).get_matching_blocks() for i in range(n)]
    ra = []
    for k, (a, b) in enumerate(doan):
        i0, j0 = max((x for x in cap if x[0] < a), default=(-1, -1))
        i1, j1 = min((x for x in cap if x[0] >= b), default=(len(ref), len(ng)))
        chu = (j1 - j0 - 1) - (a - i0 - 1) - (i1 - b)  # trừ phần của hai câu bên cạnh mà máy chép lệch
        if b > a and max(chu, sum(a <= x < b for x, _ in cap)) < (b - a) / 3:
            ra.append(k)
    return ra


def _lang_dai_nhat(im: np.ndarray, a: int, b: int) -> tuple[int, int] | None:
    """quãng khung im liền nhau dài nhất trong [a, b)"""
    tot, s = None, None
    for i in range(a, b + 1):
        v = i < b and im[i]
        if v and s is None:
            s = i
        if not v and s is not None:
            if tot is None or i - s > tot[1] - tot[0]:
                tot = (s, i)
            s = None
    return tot


def tach(ban: dict, cau: list[dict], loi: str, c: dict, ffmpeg: str, pron: dict, nghe, ra: Path) -> dict:
    """bản đọc cả bài -> từng câu {wav, dur, words (giây tính từ đầu wav), tieng_giay, nghi_goc, them}. Ghép các wav lại (chèn `them` giây lặng sau mỗi câu)
    là nguyên bản đọc"""
    import soundfile as sf
    ra.mkdir(parents=True, exist_ok=True)
    ca = ra / "ca_bai.wav"
    try:
        subprocess.run([ffmpeg, "-loglevel", "error", "-y", "-i", str(ban["mp3"]), "-af", f"atempo={c['atempo']}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(ca)],
                       stdin=subprocess.DEVNULL, check=True)
    except subprocess.CalledProcessError:
        raise GiongTruot(f"file tiếng của bản đọc hỏng, không mở được. {DOC_MOI}") from None
    x, sr = sf.read(str(ca), dtype="float32")
    if not len(x) or float(np.abs(x).max()) < 0.003:  # dưới -50 dBFS
        raise GiongTruot(f"bản đọc không có tiếng. {DOC_MOI}")
    dai, buoc = len(x) / sr, int(sr * KHUNG)
    api = moc_tu_api(ban.get("alignment"), loi, [k["tts"] for k in cau], float(c["atempo"]))
    chep = nghe(ca)
    wh, khop = moc_whisper(cau, chep, dai, pron)
    do_lech = round(lech(cau, api, wh, dai, pron), 3) if api else None
    dung_api = api is not None and (do_lech <= c["lech_moc_toi_da_giay"] or khop < 0.5)
    if not dung_api and khop < 0.5:
        raise GiongTruot(f"không căn được thời gian từng chữ: ElevenLabs không trả mốc dùng được, Whisper chỉ khớp {khop:.0%} lời. {DOC_MOI}")
    moc = api if dung_api else wh
    n = len(x) // buoc
    db = 20 * np.log10(np.sqrt((x[:n * buoc].mean(axis=1).reshape(n, buoc) ** 2).mean(axis=1)) + 1e-9)
    im = db < db.max() + NGUONG_LANG
    co = np.where(~im)[0]
    noi, cat, nghi = [int(co[0])], [max(0, int(co[0]) - 5)], []  # khung bắt đầu có tiếng của từng câu; chỗ cắt; khung (hết tiếng, có tiếng lại) giữa hai câu
    for k in range(len(cau) - 1):
        w0, w1 = moc[k][-1], moc[k + 1][0]
        a, b = int((w0[1] + w0[2]) / 2 / KHUNG), int((w1[1] + w1[2]) / 2 / KHUNG)
        a = min(max(a, cat[-1] + 1), n - 2)
        b = min(max(b, a + 1), n - 1)
        q = _lang_dai_nhat(im, a, b)
        if q is None:  # hai câu dính nhau: cắt ở khung nhỏ tiếng nhất
            q = (a + int(np.argmin(db[a:b])),) * 2
        nghi.append(q)
        cat.append((q[0] + q[1]) // 2)
        noi.append(q[1])
    het = [q[0] for q in nghi] + [int(co[-1]) + 1]
    cat.append(min(n, het[-1] + 8))
    ds, mo = [], int(0.005 * sr)
    for k, ca_k in enumerate(cau):
        y = x[cat[k] * buoc:cat[k + 1] * buoc].copy()
        goc = (nghi[k][1] - nghi[k][0]) * KHUNG if k < len(nghi) else None
        them = round(max(0.0, ca_k["nghi"] - goc), 3) if goc is not None else 0.0
        them = them if them >= 0.02 else 0.0  # chênh dưới 2 khung là sai số đo
        if (k == 0 or ds[-1]["them"]) and len(y) > 2 * mo:
            y[:mo] *= np.linspace(0, 1, mo)[:, None]
        if (them or k == len(cau) - 1) and len(y) > 2 * mo:
            y[-mo:] *= np.linspace(1, 0, mo)[:, None]
        f = ra / f"cau_{k + 1:02d}.wav"
        sf.write(str(f), y, sr, subtype="PCM_16")
        t0, d = cat[k] * KHUNG, len(y) / sr
        ds.append({"wav": f, "dur": d, "them": them, "nghi_goc": None if goc is None else round(goc, 2),
                   "words": [(w, min(d, max(0.0, s - t0)), min(d, max(0.0, e - t0))) for w, s, e in moc[k]],
                   "tieng_giay": round(so_tieng(ca_k["tts"]) / max(0.2, (het[k] - noi[k]) * KHUNG), 2)})
    # thiếu hẳn câu: cả bài không có chữ ở chỗ đó, mà nghe riêng đoạn của câu cũng không ra câu (Whisper có khi bỏ sót một đoạn khi nghe bài dài)
    mat = [k for k in cau_hut(cau, chep["words"], pron) if align_caption(cau[k]["text"], [tuple(w) for w in nghe(ds[k]["wav"])["words"]], ds[k]["dur"], pron)[1] < 1 / 3]
    if mat:
        raise GiongTruot("bản đọc thiếu hẳn " + ", ".join(f"câu {k + 1} «{cau[k]['text'][:60]}»" for k in mat) + f". {DOC_MOI}")
    return {"cau": ds, "dai": dai, "nguon_moc": "elevenlabs" if dung_api else "whisper", "lech_moc_giay": do_lech, "khop_loi": round(khop, 3)}


# ---------------------------------------------------------------- đọc
def qua_tran(cau: list[dict], kq: dict) -> list[str]:
    """các câu đọc quá trần tiếng/giây, chỉ tính khi giọng này đang bật chặn: bang_so.chan_toc_do, cùng công tắc với cổng S3"""
    if not chan_toc_do("eleven"):
        return []
    tran = tran_toc_do("eleven")
    return [f"«{x['text'][:60]}» đọc nhanh {y['tieng_giay']:g} tiếng/giây, trần {tran:g}" for x, y in zip(cau, kq["cau"]) if y["tieng_giay"] > tran + 0.02]


def doc_ca_bai(cau: list[dict], m: DM.Model, so: DM.So, ffmpeg: str, pron: dict, nghe, kiem, ra: Path, tu_luot: int = 0) -> dict:
    """cau: [{text, tts, nghi (giây khuôn cần sau câu), ...}] cả bài, đúng thứ tự. nghe(wav) -> {"words"}: Whisper nghe cả bài. kiem(wav, câu) -> bản chép
    một câu, chỉ để ghi báo cáo. tu_luot: chỉ xét bản đọc từ lượt này (đọc mới hoàn toàn).
    Đọc MỘT lượt là dùng (Sếp chốt 28/12/2026): đã có bản đọc thì dùng bản mới nhất, chưa có mới gọi máy chủ. Bản đọc hỏng thật (tach), hoặc có câu quá trần
    tốc độ mà cổng S3 đằng nào cũng chặn (qua_tran), thì ném GiongTruot, không tự trả tiền đọc lại. Không tạo được tiếng thì ném LoiModel."""
    c = giong_doc("eleven")
    loi = " ".join(k["tts"] for k in cau)
    d = kho(loi, m, c)
    k = max((x for x in ban_co(d) if x >= tu_luot), default=tu_luot)
    try:
        kq = tach(doc_luot(d, k, loi, m, c, so), cau, loi, c, ffmpeg, pron, nghe, ra / f"eleven_{d.name}_{k:02d}")
        if (nhanh := qua_tran(cau, kq)):
            raise GiongTruot(f"{len(nhanh)} câu đọc nhanh quá trần: {' · '.join(nhanh)}. Nối câu ngắn vào câu kế hoặc thêm dấu phẩy rồi duyệt lại lời. {DOC_MOI}")
    except GiongTruot as e:
        so.ghi(viec="dung", buoc="giong", vi_sao=str(e))
        raise
    for x, y in zip(cau, kq["cau"]):
        y.update({**kiem(y["wav"], x), "words": y["words"], "take": k})
    return {**kq, "luot": k + 1}


# ---------------------------------------------------------------- đọc sớm: ngay sau khi khoá lời, chưa có cảnh (27/12/2026)
def tu_dien(text: str) -> str | None:
    """cách viết đỡ sai nhất đã đo cho giọng này (config/tts_lexicon.json, when "eleven"); không trúng mục nào thì None"""
    from vi_text import load_lexicon, nfc
    ra = text = nfc(text)
    for e in load_lexicon():
        if e.get("when") == "eleven":
            ra = re.sub(e["match"], e["tts"], ra, flags=re.IGNORECASE)
    return ra if ra != text and len(ra.split()) == len(text.split()) else None


def doc_som(cau: list[dict], m: DM.Model, so: DM.So, ffmpeg: str, pron: dict, nghe, ra: Path, fresh: bool = False) -> dict:
    """đọc cả bài một lượt ngay sau khi khoá lời: bản đọc hỏng thì dừng lúc chưa tốn tiền cảnh, ảnh. -> {"cach": {câu: bản gửi giọng}, "luot"}.
    Lần dựng dùng lại đúng bản này trong bộ đệm, bản chép từng câu cho báo cáo cũng để tới lúc đó"""
    cach = {x["text"]: t for x in cau if (t := tu_dien(x["text"]))}
    for x, t in cach.items():
        print(f"[GIỌNG] từ điển: câu «{x[:60]}» gửi giọng là «{t[-40:]}»", flush=True)
    ds = [{**x, "tts": loi_gui({"text": x["text"], "ttsEleven": cach.get(x["text"])})} for x in cau]
    return {"cach": cach, "luot": doc_ca_bai(ds, m, so, ffmpeg, pron, nghe, lambda wav, x: {}, ra, luot_moi(ds, m) if fresh else 0)["luot"]}


def chia_cach(cum: list[str], cach: str) -> list[str] | None:
    """cách viết của cả câu -> từng cụm phụ đề, theo số chữ; lệch số chữ thì None"""
    ws, ra = cach.split(), []
    if len(ws) != sum(len(x.split()) for x in cum):
        return None
    for x in cum:
        n = len(x.split())
        ra.append(" ".join(ws[:n]))
        ws = ws[n:]
    return ra


# ---------------------------------------------------------------- báo cáo tập
def la_giong_chinh(bao: dict | None) -> bool:
    """voice_report.json của tập ghi bản đọc là Quoc Thinh: các bước sau không so chữ nữa (Sếp chốt 28/12/2026). Không có báo cáo thì vẫn kiểm"""
    return (((bao or {}).get("summary") or {}).get("giong") or {}).get("khoa") == "eleven"


def tom_tat(so: DM.So, ep: dict, kq: dict | None) -> dict:
    """mục "giong" của voice_report.json: giọng nào, có phải dự phòng không, vì sao, credit của cả tập"""
    ds = so.doc()
    vi = [x["vi_sao"] for x in ds if x["viec"] == "chuyen" and x["buoc"] == "giong"]
    du_phong = not kq and DM.chinh("giong").khoa == "eleven"
    return {"khoa": "eleven" if kq else "vieneu", "ten": giong_doc("eleven")["ten"] if kq else ten_vieneu(ep), "du_phong": du_phong,
            **({"vi_sao": "episode.json khai giọng này" if giong_cua(ep) == "vieneu" or not vi else vi[-1]} if du_phong else {}),
            **credit(ds), **({**{k: kq[k] for k in ("luot", "nguon_moc", "lech_moc_giay", "khop_loi")},
                               "chep_lech": [{"cau": i, "chu": x["chep_lech"]} for i, x in enumerate(kq["cau"], 1) if x["chep_lech"]]} if kq else {})}


def credit(ds: list[dict]) -> dict:
    g = [x for x in ds if x["viec"] == "credit"]
    ok = [x for x in g if x["ket"] == "ok"]
    return {"luot_goi": len(g), "luot_tra_tien": len(ok), "credit": sum(x["credit"] or 0 for x in ok), "khong_ro_credit": sum(x["credit"] is None for x in ok)}


def bao_cao_md(so: DM.So | None, tt: dict | None, cau_ai: list | None = None) -> list[str]:
    """dòng giọng trong BAO_CAO.md. tt = voice_report summary["giong"]; None khi giọng chưa xong (vd bản đọc hỏng) thì vẫn báo credit đã tốn"""
    c = credit(so.doc()) if so else credit([])
    L = []
    if tt:
        L.append(f"- **Giọng đọc: {tt['ten']}**" + (f" · **GIỌNG DỰ PHÒNG**, lý do: {tt['vi_sao']}" if tt["du_phong"] else " (giọng chính)")
                 + (f" · dùng bản đọc lượt {tt['luot']}, mốc chữ theo {tt['nguon_moc']}" if tt.get("luot") else ""))
    if c["luot_goi"]:
        L.append(f"- Credit ElevenLabs của tập: {c['credit']:g} cho {c['luot_tra_tien']} lượt đọc" + (f" ({c['luot_goi'] - c['luot_tra_tien']} lượt gọi hỏng)" if c["luot_goi"] > c["luot_tra_tien"] else "")
                 + (f"; {c['khong_ro_credit']} lượt máy chủ không báo số credit" if c["khong_ro_credit"] else ""))
    if tt and tt.get("chep_lech"):
        L.append("- Máy chép lệch lời, chỉ để biết, không cần làm gì: " + " · ".join(f"câu {x['cau']} ({', '.join(x['chu'])})" for x in tt["chep_lech"]))
    if cau_ai and not (tt and tt["khoa"] == "eleven"):
        L.append(f"- **Cần người nghe câu {', '.join(map(str, cau_ai))}**: có chữ «AI», phải đọc «ây-ai». Máy chép viết «AI» cả khi giọng đọc hụt thành «ai», nên cổng nghe lại KHÔNG xác nhận được chỗ này")
    return L


def loi_gui(ph: dict) -> str:
    """chữ gửi cho ElevenLabs: đúng lời đã duyệt, chỉ "AI" thành "ây-ai". Cách viết lại cho VieNeu (ttsText, từ điển phát âm) không áp ở đây; cần viết khác thì khai "ttsEleven" """
    return re.sub(r"\s+", " ", doc_ai(ph.get("ttsEleven") or ph["text"], ph.get("docAI"))).strip()
