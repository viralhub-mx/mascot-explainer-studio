#!/usr/bin/env python3
"""asset_tap.py — bước TẠO ASSET THEO TẬP của khuôn v6 (Sếp duyệt 22/12/2026). Đứng sau khi lời đã khoá và máy đã viết
episodes/<id>/canh.json, TRƯỚC khi dựng. Máy tự kiểm ĐẠT thì tự khoá asset, cất ảnh vào kho chung và luồng chạy tiếp sang dựng;
không có chỗ chờ người duyệt (Sếp bỏ cổng duyệt tờ asset 23/12/2026). Tờ asset vẫn được xuất để xem lại. Máy tự kiểm TRƯỢT thì chặn (mã 3).

  VH_MODE=edit python scripts/asset_tap.py lam   episodes/<id>/episode.json [--tran-usd N]   # bảng asset -> kho / tạo mới -> tự kiểm -> tờ asset
  python scripts/asset_tap.py kiem  episodes/<id>/episode.json                                # chỉ tự kiểm lại
  python scripts/asset_tap.py duyet episodes/<id>/episode.json --by '<tên>'                   # lệnh cũ, không còn bắt buộc: tự kiểm rồi khoá kèm tên
Mã thoát của lam: 0 đạt, đã khoá · 1 vẽ dáng chưa xong · 2 thiếu khai ảnh · 3 máy tự kiểm trượt · 5 vượt trần tiền (chỉ khi đặt --tran-usd hoặc VH_CAP_USD; mặc định không trần, Sếp bỏ 24/12/2026).

canh.json khai thêm cho bước này:
  "khong_khi": bắt buộc, một trong 5 không khí của assets/kho/nhac.json
  "nhac":      không bắt buộc: "<file trong kho>" hoặc {"bai": "<file>", "doan": 2} để chỉ định bài, đoạn (bỏ trống: máy tự chọn)
  "chu_de":    vài chữ, ghi vào kho để lần sau tìm
  "anh":  {"episodes/<id>/<ten>.jpg": {"cau": 3, "vat": "1 vật chính, tiếng Anh", "tu_khoa": ["…","…"], "ti_le": "4:3", "cam": ["…"], "y": "ảnh nói ý gì", "loai": "photo|man_hinh|anh_chup|ai",
           "web": {"url": "<link thẳng tới file ảnh>", "page": "<trang chính thức>", "author": "…", "license": "<cơ sở dùng, bắt buộc>"}}}
           # man_hinh = ảnh màn hình thật: "web": {"page", "license"} thì máy tự mở trang công khai đó và chụp ("den": chữ cần cuộn tới), có "url" thì tải thẳng ảnh. anh_chup = ảnh tự chụp: chỉ lấy từ "web" hoặc file đã đặt sẵn, không bao giờ thay bằng ảnh kho hay ảnh AI
  "dang_moi": {"<dáng>": {"ve": "mô tả tiếng Anh", "mo_ta": "tiếng Việt", "tip": [ngang, cao]}}        # vẽ bằng ve_dang.py
Câu nhắc tên sàn, ứng dụng, công cụ, cơ quan (config/noi_chinh_thuc.json): "web" lên trước mọi nguồn khác (27/12/2026).
Nguồn ảnh theo thứ tự: kho chung (không trùng 3 tập gần nhất) -> Pixabay / Pexels / Wikimedia có giấy phép -> 9router codex (ghi rõ là ảnh AI).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import active  # noqa: E402
import anti_repeat as AR  # noqa: E402
import doan_phim  # noqa: E402
import dong_chu  # noqa: E402
import khuon6  # noqa: E402
import mau  # noqa: E402
import khuon_cu_ga  # noqa: E402
import khuon_the_ke  # noqa: E402
import kenh  # noqa: E402
from bang_so import BS, ke_chuyen, the_ke  # noqa: E402
import nhac  # noqa: E402
import noi_chinh_thuc as NCT  # noqa: E402
import vh_paths  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "remotion-app" / "public"
MAY_NHIN_LOI = 6  # mã thoát: máy nhìn lỗi / hết hạn mức, khác hẳn "không có ảnh thật hợp"
MAY_KHOA = "máy tự kiểm"  # tên ghi trong asset.lock.json khi máy tự khoá
GIA_ANH_AI = 0.17  # USD / ảnh (ước tính) — chỉ để chặn trần chi


def _doc(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8-sig"))


def _canh(ep_path: Path) -> dict:
    return _doc(khuon6.tim_canh(ep_path))


# ---------------------------------------------------------------- kho ảnh chung (ngoài git, mọi workspace cùng thấy)
def _kho_goc() -> Path:
    return AR.kho_ghi().parent / "_kho-asset"


def kho_doc() -> list[dict]:
    out = []
    for d in AR.kho_doc():
        f = d.parent / "_kho-asset" / "muc.json"
        if f.exists():
            out += [{**m, "_goc": str(f.parent)} for m in _doc(f)["muc"]]
    return out


def _gan_day(ep_id: str, n: int = 3) -> list[dict]:
    fp = next((f for f in AR.all_fingerprints() if f.get("id") == ep_id), None)
    return AR.previous(fp or {"id": ep_id})[:n]


CAM_LUON = ["bản đồ", "quả địa cầu", "lá cờ", "đường biên giới", "lịch hoặc giấy tờ in năm cũ", "logo cũ, giao diện app đời cũ", "biển hiệu hoặc tên ngân hàng, cơ quan nước ngoài đọc được trên toà nhà"]


def _cam_anh(*chu) -> str | None:
    """loại ảnh cấm ở mọi tập (bản đồ, địa cầu, cờ, biên giới) hoặc lộ thời cũ: đọc từ chữ mô tả và tags"""
    import pixabay_media as PM
    phang = [x for c in chu for x in (c if isinstance(c, list) else [c])]
    w = PM.cam_ban_do(*phang)
    if w:
        return f"bản đồ / địa cầu / cờ / biên giới («{w}»)"
    w = PM.thoi_cu(*phang)
    return f"lộ thời cũ («{w}»)" if w else None


def loi_khai_anh(C: dict) -> list[str]:
    """canh.json xin loại ảnh bị cấm (make_episode.py --validate và máy tự kiểm cùng gọi)"""
    o = [f"ảnh {k}: xin loại ảnh bị cấm, {e}; đổi vật chính và từ khoá" for k, v in C.get("anh", {}).items()
         for e in [_cam_anh(v.get("vat"), v.get("tu_khoa"), v.get("y"))] if e]
    for k, v in C.get("anh", {}).items():
        w = v.get("web")
        if "man_hinh" in v:
            o.append(f"ảnh {k}: bỏ trường \"man_hinh\", khai \"loai\": \"man_hinh\" và \"web\": {{\"page\": \"<link trang>\", \"license\": \"<cơ sở dùng>\"}}")
        if w is None:
            continue
        if not isinstance(w, dict) or not (w.get("url") or w.get("page") and v.get("loai") == "man_hinh"):
            o.append(f"ảnh {k}: \"web\" cần \"url\" (link thẳng tới file ảnh); ảnh \"loai\": \"man_hinh\" thì chỉ cần \"page\", máy tự chụp trang đó")
        elif not w.get("url") and not str(w.get("license") or "").strip():
            o.append(f"ảnh {k}: \"web\" thiếu \"license\" (vì sao được dùng, vd trang công khai, trích để minh hoạ, có ghi nguồn)")
        elif not w.get("url") and (e := doan_phim.loi_url(w["page"], mang=False)):
            o.append(f"ảnh {k}: {e}")
    return o


def loi_cat_chu(C: dict) -> list[str]:
    """ảnh màn hình chụp khổ hẹp đã đủ to: phóng nữa là câu chữ bị cắt hai mép. Ảnh chụp khổ cũ (tập cũ) thì thôi"""
    from PIL import Image
    loi = []
    for c in C.get("canh") or []:
        a = c.get("anh")
        if not isinstance(a, str) or (C.get("anh", {}).get(a) or {}).get("loai") != "man_hinh" or (C["anh"][a].get("web") or {}).get("url"):
            continue
        f = PUB / a
        if f.exists() and Image.open(f).width not in [r * 3 for r in (doan_phim.RONG_CHUP, *doan_phim.RONG_CHUP_CU)]:
            continue
        soi = c["soi"].get("to", 1) if isinstance(c.get("soi"), dict) else 1
        if soi > 1.15:
            loi.append(f"cảnh {c.get('id')}: \"soi\" phóng ảnh màn hình {soi:g} lần, câu chữ bị cắt hai mép. Để từ 1.15 trở xuống; muốn đưa đúng đoạn vào giữa khung thì đổi \"den\" của ảnh")
        hep = [p for p in c.get("phong") or [] if isinstance(p, list) and len(p) == 5 and isinstance(p[3], (int, float)) and p[3] < 0.85]
        if hep:
            loi.append(f"cảnh {c.get('id')}: \"phong\" vào vùng rộng {hep[0][3]:g} của ảnh màn hình, câu chữ bị cắt hai mép. Khoanh cả dòng (rộng từ 0.85), chỉ chọn cao thấp")
    return loi


def nhac_hinh_that(ep: dict, C: dict) -> list[str]:
    """câu nhắc tên sàn, ứng dụng, công cụ, cơ quan mà chưa khai hình thật nào -> dòng nhắc cho người viết cảnh (không chặn)"""
    loi, co = [p["text"] for s in ep["segments"] for p in s["phrases"]], {v.get("cau") for v in C.get("anh", {}).values() if v.get("web") or v.get("loai") in NCT.THAT}
    that = {t for t, v in C.get("vai", {}).items() if v.get("loai") in NCT.THAT}
    for c in C.get("canh", []):
        if c.get("hinh_that") or c.get("doan") or c.get("man_hinh") or any(l.get("doan") or that & {x if isinstance(x, str) else x[0] if isinstance(x, list) else x.get("dang") for k in ("vai", "do") for x in (l.get(k) if isinstance(l.get(k), list) else [l.get(k)]) if x}
                                                                         for l in c.get("lop") or []):
            co |= set(c["cau"] if isinstance(c.get("cau"), list) else [c.get("cau")])
    return NCT.nhac_nho(loi, co)



def _that(C: dict, c: dict) -> bool:
    """cảnh có hình thật: đoạn phim, ảnh màn hình, ảnh chụp thật"""
    ds = {k for k, v in (C.get("anh") or {}).items() if v.get("loai") in NCT.THAT}
    return bool(c.get("doan") or c.get("hinh_that")) or any(json.dumps(k, ensure_ascii=False) in json.dumps(c, ensure_ascii=False) for k in ds)


def loi_hinh_buoc(ep: dict, C: dict) -> list[str]:
    """tập Cú Diễn mới, bài chỉ cách làm: câu nào chỉ một bước thì cảnh đó phải là màn hình thật của bước đó, có đủ rồi mới tới ảnh kho; và không quãng nào quá dài mà không có hình thật"""
    if not C.get("ne_chu") or ep.get("khuon") != "v6":
        return []
    loi = [p["text"] for s in ep["segments"] for p in s["phrases"]]
    buoc, canh = NCT.cau_buoc(loi), [(c, c["cau"] if isinstance(c.get("cau"), list) else [c.get("cau")]) for c in C.get("canh", [])]
    if not buoc:
        return []
    o = []
    for i in buoc:
        c = next((c for c, cau in canh if i in cau), None)
        man = c and (c.get("doan") or any((C["anh"].get(a) or {}).get("loai") == "man_hinh" for a in (C.get("anh") or {}) if json.dumps(a, ensure_ascii=False) in json.dumps(c, ensure_ascii=False)))
        if c and not man and not str(c.get("khong_co_man_hinh") or "").strip():
            o.append(f"câu {i} «{loi[i - 1]}» chỉ một bước phải làm mà cảnh {c.get('id')} ({c.get('kieu')}) không có màn hình thật: dùng thẻ \"anh_lon\" với ảnh \"loai\": \"man_hinh\" (một trang ghi nhiều bước thì gộp các câu vào một cảnh, "
                     "máy tự đi tới và khoanh từng dòng) hoặc đoạn phim. Trang công khai không có bước đó thì ghi \"khong_co_man_hinh\": \"lý do\" ở cảnh")
    caps = khuon6._caps_gia(ep, C)
    that = [(caps[min(q) - 1]["start"], caps[max(q) - 1]["end"]) for c, q in canh if _that(C, c) and all(isinstance(x, int) and 0 < x <= len(caps) for x in q)]
    import dem_hinh
    g, a, b = dem_hinh.trong_dai(that, caps[-1]["end"])
    if g > BS["anh"]["trong_hinh_that_chan_giay"]:
        cau = [i for i, x in enumerate(caps, 1) if x["end"] > a + 0.3 and x["start"] < b - 0.3]
        o.append(f"bài chỉ cách làm mà câu {cau[0]}–{cau[-1]} (khoảng {g:.0f} giây) không có hình thật nào, nhiều nhất {BS['anh']['trong_hinh_that_chan_giay']} giây: thêm ảnh màn hình hoặc đoạn phim vào quãng đó thay ảnh kho")
    return o


def _tim_kho(spec: dict, ep_id: str, da: set) -> dict | None:
    """ảnh trong kho khớp vật chính, chưa dùng trong các tập mà luật R4 so (cùng cửa sổ, không thì máy đưa ảnh ra rồi chính máy chặn) và chưa dùng ở ô khác của tập này"""
    truoc = _gan_day(ep_id, AR.LIMITS["media_window"])
    gan, da_dung = {f["id"] for f in truoc} | {ep_id}, {x["id"] for f in truoc for x in f.get("media", [])}
    can = set(re.findall(r"[a-z]{3,}", " ".join([spec.get("vat", ""), *spec.get("tu_khoa", [])]).lower()))
    tot = None
    for m in kho_doc():
        if m["loai"] != "anh" or _cam_anh(m.get("vat"), m.get("tu_khoa"), (m.get("credit") or {}).get("tags")) or m["ma"] in da or gan & set(m.get("tap", [])) or AR.media_id(m["file"], m.get("credit") or {}) in da_dung or not (Path(m["_goc"]) / m["file"]).exists():
            continue
        co = set(re.findall(r"[a-z]{3,}", " ".join([m.get("vat", ""), *m.get("tu_khoa", [])]).lower()))
        diem = len(can & co) / max(1, len(can))
        if diem >= 0.75 and (tot is None or diem > tot[0]):
            tot = (diem, m)
    return tot[1] if tot else None


# ---------------------------------------------------------------- 1. bảng asset theo câu
def lap(ep: dict, C: dict) -> dict:
    if the_ke(ep):
        return khuon_the_ke.lap(ep, C)
    if ke_chuyen(ep):
        return khuon_cu_ga.lap(ep, C)
    kho_tro, kho_dang = khuon6.doc_kho("tro")["tro"], khuon6.doc_kho("dang")["dang"]
    loi = [p["text"] for s in ep["segments"] for p in s["phrases"]]
    cau = [dict(cau=i + 1, loi=t, the=[], anh=[], logo=[]) for i, t in enumerate(loi)]
    for c in map(khuon6.bo_anh_thua, C["canh"]):
        cs = c["cau"] if isinstance(c["cau"], list) else [c["cau"]]
        anh: list = []
        khuon6._nhat(c, 0, anh, [])
        for i in cs:
            cau[i - 1]["the"].append(c["kieu"])
        for a, _ in anh:
            cau[cs[0] - 1]["logo" if a.startswith("logos/") else "anh"].append(a)
        if c.get("doan"):
            cau[cs[0] - 1].setdefault("doan", []).append(doan_phim.duong(ep["id"], c["doan"]))
    tro = []
    for t in C["tro"]:
        k = kho_tro.get(t["ten"], {})
        tro.append(dict(ten=t["ten"], mo_ta=k.get("mo_ta", "?"), dang=[d for d in (t.get("dang") or k.get("dang"), k.get("dang2")) if d], tieng=[x[0] for x in k.get("tieng", [])]))
    dung = {d["p"] for d in C["dang"]} | {d for t in tro for d in t["dang"]}
    return dict(id=ep["id"], chu_de=C.get("chu_de", ""), cau=cau, tro=tro, dang=[dict(ten=d, trang_thai="có trong kho" if d in kho_dang else "cần vẽ") for d in sorted(dung)],
                bua=f"gõ búa SIGNATURE (giữ y mọi tập), {'ở câu tóm ý' if khuon6.bua_cuoi(ep, C) else 'mở màn ở đầu video'}", nhac=None, chi_phi_usd=0.0)


def chon_nhac(ep: dict, C: dict) -> dict:
    return nhac.chon_bai(C.get("khong_khi"), nhac.da_dung(ep["id"]), dai_video(ep, C, du=False))


def _caps(ep: dict, C: dict) -> tuple[list, bool]:
    """(mốc chữ, có phải giọng thật của đúng lời này không). Giọng cũ chừa chỗ không đúng nhịp búa mở màn (thiếu, hoặc quá trần) thì coi như chưa có giọng"""
    tim = active.src_dir(ep["id"]) / "timings.json"
    if tim.exists():
        caps = [c for s in _doc(tim)["segments"] for c in s["captions"]]
        if [c["text"] for c in caps] == [p["text"] for s in ep["segments"] for p in s["phrases"]] and (khuon6.bua_cuoi(ep, C) or (caps[0]["start"] <= BS["the_ke"]["cau_1_toi_da"] if the_ke(ep) else khuon6.BD["ra"] <= caps[0]["start"] <= khuon6.BD["cau_1_toi_da"])):
            return caps, True
    return khuon6._caps_gia(ep, C), False


def dai_video(ep: dict, C: dict, du: bool = True) -> float:
    """độ dài video để chọn bài và đoạn nhạc: theo giọng thật nếu đã có, chưa có thì ước lượng (du: có dư)"""
    caps, that = _caps(ep, C)
    try:
        return khuon6.ghep(ep, C, caps)[1]["dur"] if that else nhac.uoc_dai(ep, du)
    except (khuon6.LoiCanh, khuon6.LoiCongCu):
        return nhac.uoc_dai(ep, du)


def loi_chi_dinh_nhac(ep: dict, C: dict) -> list[str]:
    """canh.json thiếu không khí, hoặc chỉ định bài / đoạn không có trong kho, sai không khí, vừa dùng, ngắn hơn video"""
    try:
        cd = nhac.chi_dinh(C, dai_video(ep, C))
        chon_nhac(ep, C)
    except nhac.LoiNhac as e:
        return [f"nhạc: {e}"]
    return [f"nhạc: {x}" for x in nhac.loi_bai({**ep, "bgmFile": cd[0]["file"]}, C.get("khong_khi"))] if cd else []


def loi_nhac(ep: dict, C: dict) -> list[str]:
    """bài, đoạn, file và sha256; tập phải đang dùng đúng bài, đoạn người viết cảnh chỉ định"""
    e = [f"nhạc: {x}" for x in nhac.loi(ep) or nhac.loi_bai(ep, C.get("khong_khi"))] or loi_chi_dinh_nhac(ep, C)
    if not e and C.get("nhac"):
        b, d = nhac.chi_dinh(C, dai_video(ep, C))
        if nhac.khai(b, d) != nhac.dang_khai(ep):
            e = [f"nhạc: tập đang dùng {ep['bgmFile']} từ giây {ep['bgmBatDau']}, khác chỉ định ở canh.json ({b['file']} từ giây {d['tu']})"]
    return e


def gan_nhac(ep_path: Path) -> dict:
    """chọn bài (hoặc theo canh.json "nhac") và đoạn đủ dài, ghi vào episode.json"""
    ep, C = _doc(ep_path), _canh(ep_path)
    dai = dai_video(ep, C)
    b, d = nhac.chi_dinh(C, dai) or (lambda x: (x, nhac.chon_doan(x, dai)))(chon_nhac(ep, C))
    nhac.gan(ep_path, ep, b, d)
    return b


# ---------------------------------------------------------------- 2. lấy / tạo asset
def _ep_anh(ep_path: Path, ep: dict, anh: dict) -> Path:
    """bọc danh sách ảnh thành 1 episode nhỏ để dùng lại nguyên máy tìm ảnh (pixabay_media) và máy vẽ (gen_image)"""
    loi = [p["text"] for s in ep["segments"] for p in s["phrases"]]
    ph = [dict(text=loi[v["cau"] - 1], cards=[dict(key=f"a{i}", type="image", image=dict(src=k, aspect=v.get("ti_le", "4:3"), subject=v["vat"], meaning=v.get("y", v["vat"]), forbid=[*v.get("cam", []), *CAM_LUON], cham="mat_thuong",
               **({} if v.get("loai") == "ai" else {"loai": v["loai"], "wikimedia": False} if v.get("loai") in NCT.THAT else {"pixabay": (v.get("tu_khoa") or [v["vat"]])[0], "pixabayAlt": (v.get("tu_khoa") or [])[1:]}),
               **({"webSrc": v["web"]} if v.get("web") else {})))]) for i, (k, v) in enumerate(anh.items())]
    p = ep_path.parent / "_anh_ep.json"
    tranh = [m["id"].split(":", 1)[1] for f in _gan_day(ep["id"], 10) for m in f.get("media", []) if ":" in m["id"] and m["kind"] != "logo"]
    tranh = [int(x) if x.isdigit() else x for x in tranh]
    p.write_text(json.dumps(dict(id=ep["id"], schema=2, tranhAnh=tranh, segments=[dict(id="anh", phrases=ph)]), ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def _nhin_anh(p: Path, v: dict, ep: dict, ai: bool = False) -> tuple[bool, str]:
    """ảnh AI và ảnh trong kho cũng qua đúng máy nhìn của ảnh thật (bản đồ, cờ, năm cũ, rõ mặt người, chữ). ai: ảnh AI thì tay cũng cấm"""
    import pixabay_media as PM
    loi = [q["text"] for s in ep["segments"] for q in s["phrases"]]
    return PM.vision_ok(PM.open_rgb(p), dict(cham="mat_thuong", ai=ai, subject=v["vat"], meaning=v.get("y", v["vat"]), forbid=[*v.get("cam", []), *CAM_LUON]), sentence=loi[v["cau"] - 1])


def _credits(ep_path: Path) -> dict:
    p = ep_path.parent / "credits.json"
    return {c.get("src"): c for c in (_doc(p).get("images", []) if p.exists() else [])}


def _ghi_credit(ep_path: Path, c: dict) -> None:
    p = ep_path.parent / "credits.json"
    d = _doc(p) if p.exists() else {}
    d["images"] = [x for x in d.get("images", []) if x.get("src") != c["src"]] + [c]
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def _doi_anh(a: Path, b: Path) -> None:
    """dời ảnh AI kèm file prompt: prompt nằm lại một mình thì ảnh thật thay vào sau bị tính nhầm là ảnh AI"""
    b.parent.mkdir(parents=True, exist_ok=True)
    for x, y in ((a, b), (a.with_suffix(".prompt.txt"), b.with_suffix(".prompt.txt")), (dong_chu.file_kem(a), dong_chu.file_kem(b))):
        if x.exists():
            shutil.move(x, y)


def da_chi(ep_path: Path) -> float:
    """USD ước đã chi cho ảnh AI của tập (cộng dồn các lần chạy)"""
    f = Path(ep_path).parent / "asset.json"
    return float((_doc(f) if f.exists() else {}).get("chi_phi_usd") or 0.0)


def lam(ep_path: Path, tran_usd: float = math.inf) -> int:
    khuon6.dat_bo_cuc(ep_path)
    khuon6.dat_ne_chu(ep_path)
    ep, C = _doc(ep_path), _canh(ep_path)
    od = vh_paths.out_root() / ep["id"] / "asset"
    od.mkdir(parents=True, exist_ok=True)
    B = lap(ep, C)
    # trần tiền tính DỒN cả tập: trước đây giữa hai lần chạy có Sếp xem tờ asset, giờ luồng tự chạy lại sau mỗi lượt sửa cảnh
    f_as = ep_path.parent / "asset.json"
    chi = float((_doc(f_as) if f_as.exists() else {}).get("chi_phi_usd") or 0.0)
    anh = C.get("anh", {})
    vai = khuon_cu_ga.loi_vai(C, _credits(ep_path)) if ke_chuyen(ep) else []
    if vai:  # vai phụ vẽ riêng cho tập (ngoài git): máy không tự vẽ, báo rõ còn thiếu gì
        for x in vai:
            print("[ASSET] LỖI", x)
        return 2
    dung_anh = sorted({a for c in B["cau"] for a in c["anh"]})
    la = [a for a in dung_anh if a not in anh and not (PUB / a).exists()]
    if la:
        print(f"[ASSET] ảnh dùng trong thẻ mà chưa khai ở canh.json \"anh\": {la}")
        return 2
    cam = loi_khai_anh(C)
    if cam:
        for x in cam:
            print("[ASSET] LỖI", x)
        return 3
    thua = sorted(k for k in anh if k not in dung_anh)
    if thua:
        print(f"[ASSET] không tìm ảnh khai thừa, không thẻ nào vẽ: {thua}")
        anh = {k: v for k, v in anh.items() if k in dung_anh}
    # ảnh màn hình hay đoạn phim hỏng: vẫn làm nốt phần còn lại, để một lượt chạy báo đủ mọi lỗi cho người viết sửa
    hong = _chup_man_hinh(ep_path, ep, anh, od)
    if hong == MAY_NHIN_LOI:
        return hong
    if doan_phim.ten_dung(C):
        ma = doan_phim.lam(ep_path)[0]
        if ma not in (0, 3):
            return ma
        hong = hong or ma
    # kho chung trước
    import pixabay_media as PM
    loi_cau = [p["text"] for s in ep["segments"] for p in s["phrases"]]
    da: set = set()
    kho_chua: list = []
    for k, v in anh.items():
        if (PUB / k).exists() or v.get("loai") in NCT.THAT or v.get("web") and NCT.web_truoc(loi_cau[v["cau"] - 1]):  # hình thật, hoặc câu nhắc tên nơi có trang chính thức: không lấy kho trước
            continue
        m = _tim_kho(v, ep["id"], da)
        if m:
            ok, vi = _nhin_anh(Path(m["_goc"]) / m["file"], v, ep, ai=(m.get("credit") or {}).get("kind") == "ai")  # ảnh trong kho cũng chấm lại theo câu của tập này và luật ảnh hiện hành
            if not ok and PM.CHUA_CHAM in vi:
                kho_chua.append(m["ma"])
                continue
            if not ok:
                print(f"[ASSET] kho {m['ma']} không hợp {k}: {vi}")
                m = None
        if m:
            (PUB / k).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(m["_goc"]) / m["file"], PUB / k)
            da.add(m["ma"])
            _ghi_credit(ep_path, {**m.get("credit", {}), "src": k, "tu_kho": m["ma"]})
            print(f"[ASSET] {k} <- kho ({m['ma']})")
    if kho_chua:
        print(f"[ASSET] DỪNG: máy nhìn ảnh lỗi hoặc hết hạn mức, chưa chấm được ảnh trong kho {kho_chua}. Không tìm hay vẽ ảnh khác thay. Đợi máy nhìn chạy lại rồi chạy lại lệnh này.")
        return MAY_NHIN_LOI
    # ảnh AI đã trả tiền mà lần trước máy nhìn chưa chấm được nằm ở cho_nhin: chấm tiếp, không tìm hay vẽ lại
    cho, chua = od / "cho_nhin", []
    cu = {k: v for k, v in anh.items() if not (PUB / k).exists() and (cho / Path(k).name).exists()}
    # nguồn thật có giấy phép
    thieu = {k: v for k, v in anh.items() if k not in cu and not (PUB / k).exists() and (v.get("loai") not in NCT.THAT or v.get("web"))}
    if thieu:
        for lan in (1, 2):  # lỗi mạng thoáng qua: thử lại một lần (ảnh đã chấm được nhớ, không hỏi lại)
            loi_nhin = PM.resolve(_ep_anh(ep_path, ep, {k: v for k, v in thieu.items() if not (PUB / k).exists()}))["loi_nhin"]
            if not loi_nhin:
                break
        if loi_nhin:
            print(f"[ASSET] DỪNG: máy nhìn ảnh lỗi hoặc hết hạn mức, chưa chấm được ảnh thật cho {loi_nhin}. Không vẽ ảnh AI thay. Đợi máy nhìn chạy lại rồi chạy lại lệnh này.")
            return MAY_NHIN_LOI
    # câu nhắc tên nơi có trang chính thức mà trang đó không lấy được: tới lượt kho chung
    for k, v in anh.items():
        if (PUB / k).exists() or v.get("loai") in NCT.THAT or not v.get("web") or not NCT.web_truoc(loi_cau[v["cau"] - 1]):
            continue
        m = _tim_kho(v, ep["id"], da)
        if m and _nhin_anh(Path(m["_goc"]) / m["file"], v, ep, ai=(m.get("credit") or {}).get("kind") == "ai")[0]:
            (PUB / k).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(m["_goc"]) / m["file"], PUB / k)
            da.add(m["ma"])
            _ghi_credit(ep_path, {**m.get("credit", {}), "src": k, "tu_kho": m["ma"]})
    # còn thiếu -> ảnh AI (ghi rõ). Ảnh màn hình, ảnh chụp thật thì không vẽ thay: máy tự kiểm báo thiếu để người viết đổi
    thieu = {k: v for k, v in anh.items() if k not in cu and not (PUB / k).exists() and v.get("loai") not in NCT.THAT}
    if thieu or cu:
        if thieu and chi + len(thieu) * GIA_ANH_AI > tran_usd:
            print(f"[ASSET] cần {len(thieu)} ảnh AI, ước {len(thieu) * GIA_ANH_AI:.2f} USD (tập đã chi {chi:.2f}), vượt trần {tran_usd}: DỪNG, hỏi Sếp")
            return 5
        for k in cu:
            _doi_anh(cho / Path(k).name, PUB / k)
        if thieu:
            subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_image.py"), str(_ep_anh(ep_path, ep, thieu)), "--missing"], check=False)
        for k, v in {**thieu, **cu}.items():
            if (PUB / k).exists():
                chi += 0 if k in cu else GIA_ANH_AI
                ok, vi = _nhin_anh(PUB / k, v, ep, ai=True)
                if not ok and PM.CHUA_CHAM in vi:  # để lại PUB thì lần sau bị coi là ảnh đã đạt
                    _doi_anh(PUB / k, cho / Path(k).name)
                    chua.append(k)
                    continue
                if not ok:  # không xoá: dời sang thư mục nháp của tập, chạy lại lệnh sẽ vẽ ảnh khác
                    (od / "anh_loai").mkdir(exist_ok=True)
                    dau_ = time.strftime("%H%M%S")
                    for f in (PUB / k, (PUB / k).with_suffix(".prompt.txt")):  # file prompt đi kèm: để lại thì ảnh thật thay vào sau bị tính nhầm là ảnh AI
                        if f.exists():
                            shutil.move(f, od / "anh_loai" / f"{dau_}_{f.name}")
                    print(f"[ASSET] {k}: ảnh AI bị loại, {vi}")
                    continue
                may = re.search(r"model=(\S+)", (PUB / k).with_suffix(".prompt.txt").read_text(encoding="utf-8")) if (PUB / k).with_suffix(".prompt.txt").exists() else None
                _ghi_credit(ep_path, dict(src=k, provider="9router" if not may or may[1].startswith("cx/") else may[1].split(":")[0], id=k, kind="ai", license="ảnh AI tự tạo", **({"model": may[1]} if may else {})))
        if chua:
            f_as.write_text(json.dumps({**(_doc(f_as) if f_as.exists() else {}), "chi_phi_usd": round(chi, 2)}, ensure_ascii=False, indent=1), encoding="utf-8")  # tiền đã chi vẫn phải tính vào trần
            print(f"[ASSET] DỪNG: máy nhìn lỗi hoặc hết hạn mức, chưa chấm được ảnh AI vừa vẽ {chua}; đã cất ở {cho}, chạy lại lệnh này là chấm tiếp, không vẽ lại.")
            return MAY_NHIN_LOI
    # dáng cú mới
    kho_dang = khuon6.doc_kho("dang")["dang"]
    ve = {n: v for n, v in C.get("dang_moi", {}).items() if n not in kho_dang}
    if ve:
        import ve_dang
        rc = ve_dang.ve(ve, od / "dang_tho", tran_usd - chi)
        if rc == ve_dang.HET_MAY_VE:
            print(f"[ASSET] không máy nào vẽ được dáng cú đạt kiểm trong {sorted(ve)}: dùng lại dáng có sẵn (bỏ các dáng này khỏi \"dang_moi\", chọn dáng khác trong `python scripts/khuon6.py bang`)")
            return 3
        if rc == ve_dang.MAY_NHIN_LOI:
            print("[ASSET] DỪNG: máy nhìn lỗi hoặc hết hạn mức, chưa kiểm được dáng cú vừa vẽ. Đợi máy nhìn chạy lại rồi chạy lại lệnh này, không vẽ lại.")
            return MAY_NHIN_LOI
        rc = rc or ve_dang.nap(ve, od / "dang_tho", "vẽ AI theo dáng gốc")
        if rc:
            print("[ASSET] vẽ dáng cú chưa xong, chạy lại lệnh này để làm tiếp (dáng đã vẽ không tốn thêm)")
            return 1
        chi += sum(ve_dang.so_anh_tra_tien(n, v, od / "dang_tho") for n, v in ve.items()) * GIA_ANH_AI
    # nhạc
    try:
        b = gan_nhac(ep_path)
    except nhac.LoiNhac as e:
        print("[ASSET] LỖI nhạc:", e)
        return 3
    try:
        nhac.tep(b)
    except nhac.LoiNhac as e:  # thiếu file trên máy: sửa canh.json không chữa được, đừng trả 3 (người viết sẽ bị gọi sửa cảnh)
        print("[ASSET] DỪNG:", e)
        return 1
    B, loi = ghi_to(ep_path, chi)
    for x in loi:
        print("[ASSET] LỖI", x)
    print(f"[ASSET] {len(dung_anh)} ảnh · {len(B['tro'])} trò + búa · {len(B['dang'])} dáng ({len(B['dang_moi'])} mới) · nhạc «{b['ten']}» ({b['khong_khi']}) · chi ước {chi:.2f} USD")
    print(f"[ASSET] tờ asset: {od / 'to-asset.jpg'}")
    if loi or hong:
        return 3
    if not da_khoa(ep_path)[0]:
        khoa(ep_path)
    return 0


def _chup_man_hinh(ep_path: Path, ep: dict, anh: dict, od: Path) -> int:
    """ảnh "loai": "man_hinh" chỉ khai trang ("web": {"page", "license"}, không có "url"): máy tự mở trang công khai đó và chụp. Không chụp được thì dừng, không lấy ảnh kho hay ảnh AI thế vào"""
    import pixabay_media as PM
    loi, cho = [], []
    cau = [p["text"] for s in ep["segments"] for p in s["phrases"]]
    C = _canh(ep_path)
    doc = BS["the_ke"]["ti_le_chup"] if the_ke(ep) else "3:2"  # khuôn the_ke: khung nhìn đứng
    ne, lon = C.get("ne_chu"), {c.get("anh") for c in C.get("canh", []) if c.get("kieu") == "anh_lon"}  # ảnh trang ở thẻ anh_lon: chụp cao để máy quay đi dọc trang
    for k, v in anh.items():
        w = v.get("web") or {}
        if v.get("loai") != "man_hinh" or (PUB / k).exists() or w.get("url"):
            continue
        if not w.get("page"):
            loi.append(f"thiếu ảnh màn hình thật {k}: khai \"web\": {{\"page\": \"<link trang>\", \"license\": \"<cơ sở dùng>\"}} để máy tự chụp, hoặc đặt sẵn file và ghi nguồn vào credits.json")
            continue
        tam = od / "chup" / Path(k).name
        try:
            kq = doan_phim.den_co(lambda den: doan_phim.chup(w["page"], tam, BS["diem_nhin"]["ti_le_chup"] if ne and k in lon else v.get("ti_le", doc), den, w.get("an")), w.get("den"))
        except doan_phim.LoiQuay as e:
            loi.append(f"không chụp được {k} từ {w['page']}: {e}. Đổi trang, đổi \"den\", hoặc dùng ảnh khác")
            continue
        ok, vi = PM.vision_ok(PM.open_rgb(tam), dict(cham="mat_thuong", subject=v["vat"], meaning=v.get("y", v["vat"]), forbid=doan_phim._cam({"cam": v.get("cam", [])}, CAM_LUON)), sentence=cau[v["cau"] - 1])
        if not ok:
            (cho if PM.CHUA_CHAM in vi else loi).append(k if PM.CHUA_CHAM in vi else f"ảnh màn hình {k} bị máy nhìn loại: {vi}")
            continue
        _doi_anh(tam, PUB / k)
        _ghi_credit(ep_path, dict(src=k, provider="chup_man_hinh", id=hashlib.sha1((PUB / k).read_bytes()).hexdigest()[:16], kind="ui", page_url=w["page"], license=w["license"], tags=v["vat"], note=f"chụp {kq['chup_luc']}: {kq['tieu_de']}"[:160]))
        print(f"[ASSET] {k} <- chụp trang {w['page']}")
    for x in loi:
        print("[ASSET] LỖI", x)
    if cho:
        print(f"[ASSET] DỪNG: máy nhìn lỗi hoặc hết hạn mức, chưa chấm được ảnh màn hình {cho}. Chạy lại lệnh này là chụp và chấm lại.")
    return 3 if loi else MAY_NHIN_LOI if cho else 0


def ghi_to(ep_path: Path, chi: float) -> tuple[dict, list[str]]:
    """ghi asset.json theo file cảnh hiện tại, máy tự kiểm, xuất tờ asset để xem lại -> (bảng asset, lỗi)"""
    ep, C = _doc(ep_path), _canh(ep_path)
    B, cr = lap(ep, C), _credits(ep_path)
    b = next((x for x in khuon6.doc_kho("nhac")["bai"] if x["file"] == ep.get("bgmFile")), None) or dict(ten="CHƯA CÓ", khong_khi="?", giay_phep="?")
    B.update(nhac={**{k: b[k] for k in ("ten", "khong_khi", "giay_phep")}, "file": ep.get("bgmFile"), "tu": ep.get("bgmBatDau")}, chi_phi_usd=round(chi, 2), nguon_anh={a: _nguon(cr.get(a)) for a in sorted({a for c in B["cau"] for a in c["anh"]})},
             dang_moi=sorted(C.get("dang_moi", {})), lam_luc=time.strftime("%Y-%m-%d %H:%M"))
    (ep_path.parent / "asset.json").write_text(json.dumps(B, ensure_ascii=False, indent=1), encoding="utf-8")
    loi = kiem(ep_path)
    to = vh_paths.out_root() / ep["id"] / "asset" / "to-asset.jpg"
    to.parent.mkdir(parents=True, exist_ok=True)
    to_asset(ep_path, to, loi)
    return B, loi


def _nguon(c: dict | None) -> str:
    if not c:
        return "chưa rõ nguồn"
    if c.get("kind") == "ai" or c.get("provider") in ("9router", "ai-fallback"):
        return "ảnh AI"
    return f"{c.get('provider', '?')} #{c.get('id', '?')}, {c.get('license') or '?'}"


# ---------------------------------------------------------------- 3. máy tự kiểm
def _cu_nguyen_con(d: dict) -> str | None:
    import cv2
    import numpy as np
    from PIL import Image
    p = khuon_cu_ga.file_cu(d)
    if not p.exists():
        return "thiếu file"
    a = np.array(Image.open(p).convert("RGBA"))[..., 3] > 40
    _, _, st, _ = cv2.connectedComponentsWithStats(a.astype(np.uint8))
    s = np.sort(st[1:, 4])[::-1]
    if len(s) > 1 and s[1] > (0.15 if d.get("kem_ky_hieu") else 0.03) * s[0]:  # vd dấu "!" bay cạnh cú của dáng cảnh báo
        return "cú bị tách làm nhiều mảnh"
    return None


def xoay_canh_moi(ep: dict, C: dict) -> bool:
    """tập mới: cảnh mời (ghim_nhom của v6, moi_nhom của cu_ke) trùng khung kết của 3 tập gần nhất thì đổi sang biến thể dáng, bên đầu tiên chưa dùng.
    Không nới luật chống lặp; hết biến thể thì để nguyên cho cổng báo. -> có đổi không"""
    import canh_man_hinh as MH
    c = next((x for x in reversed(C.get("canh") or []) if x.get("kieu") in ("ghim_nhom", "moi_nhom")), None)
    if not c or c["kieu"] == "moi_nhom" and not the_ke(ep) and (C.get("doi") != 2 or ep.get("khuon") != khuon_cu_ga.KHUON_CU_KE):
        return False
    dang, ds = ("dang", khuon6.DANG_GHIM) if c["kieu"] == "ghim_nhom" else ("dang", ("duoi", "tren")) if the_ke(ep) else ("cu", tuple(MH.TRO_TAY))
    goc = {k: c[k] for k in (dang, "ben") if k in c}
    for thu in ({}, *({dang: d, "ben": b} for b in ("phai", "trai") for d in ds)):
        c.update(thu)
        try:
            k6, mix = khuon6.ghep(ep, C, khuon6._caps_gia(ep, C), dang_ao=C.get("dang_moi"))
            dat = AR.check(van_tay(ep, k6, mix))["rules"]["R8_end_frame"]["pass"]
        except Exception:  # noqa: BLE001  file cảnh còn lỗi khác: --validate báo, ở đây không đoán
            break
        if dat:
            return bool(thu)
    for k in (dang, "ben"):
        c.pop(k, None)
    c.update(goc)
    return False


def van_tay(ep: dict, k6: dict, mix: dict) -> dict:
    old = next((f for f in AR.all_fingerprints() if f.get("id") == ep["id"]), {})
    return AR.fingerprint_from(ep, khuon6.ban_do(ep, k6, mix), made_at=old.get("made_at"), hook_type=ep.get("hookType"))


def anh_lap(B: dict) -> list[str]:
    """mỗi ảnh chỉ ở một cảnh; soát được ngay lúc viết cảnh, trước khi tìm ảnh"""
    thay, loi = {}, []
    for c in B["cau"]:
        for a in dict.fromkeys(c["anh"]):
            if thay.get(a, c["cau"]) != c["cau"]:
                loi.append(f"ảnh {a} dùng 2 lần (câu {thay[a]} và {c['cau']}): mỗi ảnh chỉ ở một cảnh. Câu sau vẫn nói về đúng vật đó thì kéo dài cảnh đầu qua các câu ấy (\"cau\": [1, 2, 3]) cho ảnh ở lại, hoặc dùng ảnh khác chụp CÙNG vật; đừng thay bằng vật không liên quan")
            thay.setdefault(a, c["cau"])
    return loi


def kiem(ep_path: Path) -> list[str]:
    from PIL import Image
    import pixabay_media as PM
    ep, C = _doc(ep_path), _canh(ep_path)
    loi: list[str] = []
    tim = active.src_dir(ep["id"]) / "timings.json"
    try:
        k6, mix = khuon6.ghep(ep, C, _caps(ep, C)[0])
    except khuon6.LoiCanh as e:
        return [str(e)]
    except khuon6.LoiCongCu as e:
        raise SystemExit(f"[CÔNG CỤ] DỪNG: {e}. Không phải lỗi file cảnh, chạy lại lệnh này") from None
    if ke_chuyen(ep):
        loi += khuon_cu_ga.loi_vai(C, _credits(ep_path))
    if the_ke(ep):
        loi += khuon_the_ke.loi_nguon(lap(ep, C), _credits(ep_path))
    loi += [x for x in khuon6.soat(k6, mix) if not x.startswith("(nhắc)") and not (x.startswith("video ") and not tim.exists())]
    cr = _credits(ep_path)
    B = lap(ep, C)
    loi += loi_khai_anh(C) + doan_phim.kiem(ep_path)
    loi += [f"ảnh {a} ({_nguon(cr[a])}): {e}" for a in {a for c in B["cau"] for a in c["anh"]} if a in cr for e in [_cam_anh(cr[a].get("tags")) or (PM.banned(cr[a], []) and "ảnh đã bị loại đích danh")] if e]
    loi += anh_lap(B)
    thay = {}
    for c in B["cau"]:
        for a in c["anh"]:
            if not (PUB / a).exists():
                that = C.get("anh", {}).get(a, {}).get("loai") in NCT.THAT
                loi.append(f"thiếu ảnh {a}" + (" (khai là hình thật nên máy không thay bằng ảnh kho hay ảnh AI): sửa \"web\" cho đúng link ảnh và có license, đặt sẵn file kèm credits.json, hoặc đổi sang vật khác" if that else ""))
                continue
            thay[a] = c["cau"]
            if min(Image.open(PUB / a).size) < 500:
                loi.append(f"ảnh {a} nhỏ quá {Image.open(PUB / a).size}")
            if a not in cr or not (cr[a].get("license") or cr[a].get("kind") == "ai"):
                loi.append(f"ảnh {a} chưa rõ nguồn / giấy phép (credits.json)")
        for a in c["logo"]:
            if not (PUB / a).exists():
                loi.append(f"thiếu logo {a} (scripts/fetch_logo.py)")
    ai = [a for a in thay if cr.get(a, {}).get("kind") == "ai"]
    hinh = len(thay) + len(doan_phim.ten_dung(C))
    if thay and len(ai) > 0.5 * hinh:
        loi.append(f"ảnh AI {len(ai)}/{hinh}, phải quá nửa là ảnh thật")
    for n, d in k6["cu"].items():
        e = _cu_nguyen_con(d)
        if e:
            loi.append(f"dáng {n}: {e}")
    loi += loi_nhac(ep, C)
    r = AR.check(van_tay(ep, k6, mix))
    loi += [f"lặp tập trước: {AR.mo_ta(k, r['rules'][k])}" for k in r["fails"]]
    return list(dict.fromkeys(loi))


# ---------------------------------------------------------------- tờ asset
def to_asset(ep_path: Path, out: Path, loi: list[str]) -> Path:
    from PIL import Image, ImageDraw, ImageFont
    ep, C, B = _doc(ep_path), _canh(ep_path), _doc(ep_path.parent / "asset.json")
    ft = lambda s, k="Bold": ImageFont.truetype(str(PUB / "fonts" / f"BeVietnamPro-{k}.ttf"), s)  # noqa: E731
    W, LE = 1800, 50
    kho_dang = khuon_cu_ga.kho_cu(ep["khuon"]) if ke_chuyen(ep) else khuon6.doc_kho("dang")["dang"]
    cau_anh = [(c, a) for c in B["cau"] for a in [*c["anh"], *(x[:-4] + ".k2.jpg" for x in c.get("doan", []))]]
    moi = set(B.get("dang_moi") or [])
    cu_ds = sorted({d["ten"] for d in B["dang"]}, key=lambda d: (d not in moi, d))
    c1, c2 = 5, 8
    h1 = -(-len(cau_anh) // c1) * 330
    h2 = -(-len(cu_ds) // c2) * 250
    H = 190 + 70 + h1 + 70 + h2 + 70 + 44 * ((len(B["tro"]) + 2) // 1) + 190 + 30 * len(loi)
    im = Image.new("RGB", (W, H), "#F5F1E8")
    d = ImageDraw.Draw(im)
    ink, dat, mo = "#1F1F1F", "#CC6B49", "#6B6255"
    d.text((LE, 36), f"TỜ ASSET: {B.get('chu_de') or ep['id']}", font=ft(50, "Black"), fill=ink)
    d.text((LE, 108), f"{ep['id']} · {len(cau_anh)} ảnh · {'không cú, không búa' if the_ke(ep) else str(len(B['tro'])) + ' trò + gõ búa'} · nhạc: {B['nhac']['ten']} từ giây {B['nhac'].get('tu')} ({B['nhac']['khong_khi']}, {B['nhac']['giay_phep']}) · chi ước {B['chi_phi_usd']:.2f} USD", font=ft(26), fill=mo)
    y = 180

    def muc(t):
        nonlocal y
        d.rectangle((LE, y + 8, LE + 12, y + 44), fill=dat)
        d.text((LE + 28, y), t, font=ft(34, "ExtraBold"), fill=ink)
        y += 66

    def gon(t, f, w):
        while d.textlength(t, font=f) > w:
            t = t[:-2].rstrip() + "…"
        return t
    muc("Ảnh từng câu")
    cw = (W - 2 * LE) // c1
    for i, (c, a) in enumerate(cau_anh):
        x, yy = LE + i % c1 * cw, y + i // c1 * 330
        p = PUB / a
        if p.exists():
            q = Image.open(p).convert("RGB")
            k = max((cw - 16) / q.width, 216 / q.height)
            q = q.resize((round(q.width * k), round(q.height * k)), Image.LANCZOS)
            l, t = (q.width - cw + 16) // 2, (q.height - 216) // 2
            im.paste(q.crop((l, t, l + cw - 16, t + 216)), (x, yy))
        d.text((x, yy + 222), gon(f"Câu {c['cau']}: {c['loi']}", ft(20), cw - 16), font=ft(20), fill=ink)
        ng = B["nguon_anh"].get(a) or ("đoạn phim, " + str((_credits(ep_path).get(a.replace(".k2.jpg", ".mp4")) or {}).get("license", "chưa rõ quyền")))
        d.text((x, yy + 250), gon(ng, ft(18, "SemiBold"), cw - 16), font=ft(18, "SemiBold"), fill=dat if "AI" in ng or "chưa" in ng else mo)
    y += h1
    if cu_ds:
        muc("Dáng cú (viền cam = dáng mới vẽ cho tập này)")
    cw = (W - 2 * LE) // c2
    for i, n in enumerate(cu_ds):
        x, yy = LE + i % c2 * cw, y + i // c2 * 250
        z = kho_dang.get(n)
        d.rounded_rectangle((x, yy, x + cw - 14, yy + 236), 18, fill="#FFFDF9", outline=dat if n in moi else "#D8CDBB", width=6 if n in moi else 2)
        if z:
            q = Image.open(khuon_cu_ga.file_cu(z)).convert("RGBA")
            q = q.crop(q.getbbox())
            q.thumbnail((cw - 34, 186), Image.LANCZOS)
            im.paste(q, (x + (cw - 14 - q.width) // 2, yy + 8 + 186 - q.height), q)
        d.text((x + 10, yy + 202), gon(z["mo_ta"] if z else f"{n}: CHƯA CÓ", ft(19), cw - 34), font=ft(19), fill=ink)
    y += h2
    if not the_ke(ep):
        muc("Trò của cú trong tập")
    for i, t in enumerate([] if the_ke(ep) else [*B["tro"], dict(mo_ta=B["bua"], tieng=["bua"])], 1):
        d.text((LE + 28, y), f"{i}. {t['mo_ta']}", font=ft(25), fill=ink)
        d.text((W - 480, y + 3), "tiếng: " + (", ".join(t["tieng"]) or "không"), font=ft(20, "SemiBold"), fill=mo)
        y += 44
    y += 16
    d.text((LE, y), "MÁY TỰ KIỂM: " + ("ĐẠT (ảnh đủ nguồn, " + ("" if the_ke(ep) else "cú nguyên con, ") + "không lặp 3 tập gần nhất)" if not loi else f"{len(loi)} LỖI"), font=ft(28, "ExtraBold"), fill="#3F5A2C" if not loi else dat)
    y += 46
    for x in loi:
        d.text((LE + 20, y), gon("• " + x, ft(22), W - 2 * LE), font=ft(22), fill=dat)
        y += 30
    im.crop((0, 0, W, min(H, y + 40))).save(out, quality=90)
    return out


# ---------------------------------------------------------------- 4. khoá (máy tự khoá khi tự kiểm đạt) + cất kho
def dau(ep_path: Path) -> str:
    """vân tay của mọi thứ trên tờ asset: ảnh, dáng, trò, nhạc"""
    ep, C = _doc(ep_path), _canh(ep_path)
    B = lap(ep, C)
    h = hashlib.sha1()
    h.update(json.dumps([[c["anh"], c["logo"], c["the"], *([c["doan"]] if c.get("doan") else [])] for c in B["cau"]] + [[t["ten"], t["dang"]] for t in B["tro"]] + [d["ten"] for d in B["dang"]] + [ep.get("bgmFile"), ep.get("bgmBatDau")] + ([ep["bgmDen"]] if ep.get("bgmDen") else []) + ([kenh.bo(ep)] if the_ke(ep) else []), ensure_ascii=False).encode())
    kho_dang = khuon_cu_ga.kho_cu(ep["khuon"]) if ke_chuyen(ep) else khuon6.doc_kho("dang")["dang"]
    for f in [PUB / a for c in B["cau"] for a in [*c["anh"], *c.get("doan", [])]] + [khuon_cu_ga.file_cu(kho_dang[d["ten"]]) for d in B["dang"] if d["ten"] in kho_dang] + [PUB / C["vai"][v].get("src", "") for v in B.get("vai", [])]:
        h.update(f.read_bytes() if f.exists() else b"-")
    return h.hexdigest()


def da_khoa(ep_path: Path) -> tuple[bool, str]:
    """asset hiện tại đúng là bộ đã qua máy tự kiểm (hoặc bộ được duyệt tay trước 23/12/2026) và chưa đổi gì từ đó"""
    k = ep_path.parent / "asset.lock.json"
    if not (ep_path.parent / "asset.json").exists():
        return False, "chưa làm bước tạo asset (scripts/asset_tap.py lam …)"
    if not k.exists():
        return False, "asset chưa qua máy tự kiểm"
    if _doc(k)["dau"] != dau(ep_path):
        return False, "ảnh, trò, dáng hoặc nhạc đã đổi sau khi khoá: máy phải tự kiểm lại"
    if nhac.loi(_doc(ep_path), file=False):
        return False, f"nhạc: {nhac.loi(_doc(ep_path), file=False)[0]}"
    return True, f"asset đã khoá ({_doc(k)['by']})"


def _ten_thu(ten) -> bool:
    return bool(re.match(r"\s*th[uử]\s*nghi[eệ]m", str(ten), re.I))


def thu_nghiem(ep_path: Path) -> bool:
    """asset hoặc lời được khoá bằng tên "THU NGHIEM…": chạy trọn luồng để thử, KHÔNG bao giờ ra file FINAL"""
    for f, k in (("asset.lock.json", "by"), ("narration.lock.json", "approved_by")):
        p = ep_path.parent / f
        if p.exists() and _ten_thu(_doc(p).get(k, "")):
            return True
    return False


def khong_final(ep_path: Path) -> str | None:
    """vì sao tập này chỉ được ra bản xem, không ra FINAL. None = được. Từ khi bỏ cổng duyệt tờ asset, khoá lời là chỗ DUY NHẤT Sếp duyệt trước khi
    dựng, nên lời chưa khoá hoặc lệch bản khoá thì không ra FINAL (trước đây lần duyệt tờ asset đỡ cho trường hợp này)"""
    import narration as nr
    if thu_nghiem(ep_path):
        return "duyệt thử nghiệm"
    lk = nr.lock_valid(ep_path.parent)
    if not lk:
        return "lời chưa được Sếp duyệt (khoá lời)"
    if nr.mismatch(lk["cau"], [p["text"] for s in _doc(ep_path)["segments"] for p in s["phrases"]]):
        return "lời trong episode.json lệch lời Sếp đã khoá"
    return None


def khoa(ep_path: Path, by: str | None = None) -> None:
    """chỉ gọi khi máy tự kiểm đã đạt. Không có tên người: ghi tên máy, trừ khi khoá cũ là khoá THỬ NGHIỆM thì giữ tên đó"""
    k = ep_path.parent / "asset.lock.json"
    cu = str(_doc(k).get("by", "")) if k.exists() else ""
    by = by or (cu if _ten_thu(cu) else MAY_KHOA)
    k.write_text(json.dumps(dict(by=by, luc=time.strftime("%Y-%m-%d %H:%M"), dau=dau(ep_path)), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[ASSET] đã khoá ({by}); cất {cat_kho(ep_path)} ảnh vào kho chung {_kho_goc()}")


def tu_khoa(ep_path: Path) -> tuple[bool, list[str]]:
    """trước khi dựng: tập đã làm bước asset mà chưa khoá (tập cũ dừng ở mã 12) hoặc vừa đổi sau khi khoá thì tự kiểm lại, đạt là khoá rồi đi
    tiếp, không chờ ai. Không lấy ảnh mới, không tốn tiền. -> (được dựng, lý do không được)"""
    ok, vi = da_khoa(ep_path)
    if ok:
        return True, []
    f = ep_path.parent / "asset.json"
    if not f.exists():
        return False, [vi]
    loi = ghi_to(ep_path, float(_doc(f).get("chi_phi_usd") or 0.0))[1]
    if loi:
        return False, loi
    khoa(ep_path)
    return True, []


def duyet(ep_path: Path, by: str) -> int:
    """lệnh cũ (--approve-asset): không còn bắt buộc, vẫn chạy được. Máy tự kiểm trượt thì tên ai cũng không khoá"""
    print("[ASSET] không còn cổng duyệt tờ asset: máy tự kiểm đạt là luồng tự chạy tiếp")
    if not (ep_path.parent / "asset.json").exists():
        print("[ASSET] chưa làm bước tạo asset, chưa có gì để khoá: chạy make_episode.py --id <id> --resume")
        return 2
    loi = kiem(ep_path)
    if loi:
        print("[ASSET] máy tự kiểm chưa đạt, không khoá:\n  " + "\n  ".join(loi))
        return 3
    khoa(ep_path, by)
    return 0


def _ghi_muc(sua) -> None:
    from proc_slot import slot
    g = _kho_goc()
    g.mkdir(parents=True, exist_ok=True)
    f = g / "muc.json"
    with slot("kho_asset", 1):
        d = _doc(f) if f.exists() else {"muc": []}
        sua(d["muc"])
        tam = f.with_suffix(".tmp")
        tam.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tam, f)


def cat_kho(ep_path: Path) -> int:
    ep, C = _doc(ep_path), _canh(ep_path)
    cr, g, them = _credits(ep_path), _kho_goc(), []
    (g / "anh").mkdir(parents=True, exist_ok=True)
    for a, v in C.get("anh", {}).items():
        p = PUB / a
        if not p.exists():
            continue
        ma = hashlib.sha1(p.read_bytes()).hexdigest()[:16]
        q = g / "anh" / f"{ma}{p.suffix}"
        if not q.exists():
            shutil.copy2(p, q)
        them.append(dict(loai="anh", ma=ma, file=f"anh/{q.name}", vat=v["vat"], tu_khoa=v.get("tu_khoa", []), chu_de=C.get("chu_de", ""), credit=cr.get(a, {}), tap=[ep["id"]]))

    def sua(ds):
        co = {m["ma"]: m for m in ds}
        for t in them:
            if t["ma"] in co:
                co[t["ma"]]["tap"] = sorted(set(co[t["ma"]]["tap"]) | {ep["id"]})
            else:
                ds.append(t)
    _ghi_muc(sua)
    return len(them)


def ghi_da_dung(ep_path: Path) -> None:
    """sau khi ra FINAL: ghi tập này đã dùng trò, dáng, nhạc nào (ảnh ghi lúc khoá asset)"""
    ep, C = _doc(ep_path), _canh(ep_path)
    B = lap(ep, C)

    def sua(ds):
        co = {(m["loai"], m["ma"]): m for m in ds}
        for loai, ma in [("tro", t["ten"]) for t in B["tro"]] + [("dang", d["ten"]) for d in B["dang"]] + [("nhac", ep.get("bgmFile"))]:
            m = co.get((loai, ma))
            if not m:
                m = dict(loai=loai, ma=ma, tap=[], chu_de=[])
                ds.append(m)
            m["tap"] = [x for x in m["tap"] if x != ep["id"]] + [ep["id"]]
            if C.get("chu_de") and isinstance(m.get("chu_de"), list) and C["chu_de"] not in m["chu_de"]:
                m["chu_de"].append(C["chu_de"])
    _ghi_muc(sua)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("viec", choices=["lam", "kiem", "duyet"])
    ap.add_argument("episode_json")
    ap.add_argument("--by")
    ap.add_argument("--tran-usd", type=float, default=float(os.environ.get("VH_CAP_USD") or "inf"), help="trần tiền ảnh cả tập (tính dồn); không đặt = không trần")
    a = ap.parse_args()
    if not os.environ.get("VH_MODE"):
        sys.exit("[ASSET] thiếu VH_MODE (run | edit)")
    p = mau.ban_lam(a.episode_json)
    active.use(_doc(p)["id"])
    if a.viec == "duyet":
        if not a.by:
            sys.exit("[ASSET] thiếu --by '<tên>'")
        sys.exit(duyet(p, a.by))
    if a.viec == "kiem":
        loi = kiem(p)
        print("\n".join(["[ASSET] LỖI " + x for x in loi]) or "[ASSET] ĐẠT")
        for x in AR.canh_bao(_doc(p)["id"]):
            print("[ASSET] cảnh báo:", x)
        sys.exit(3 if loi else 0)
    sys.exit(lam(p, a.tran_usd))


if __name__ == "__main__":
    main()
