#!/usr/bin/env python3
"""qa_v6.py — cổng QA của khuôn v6 (dung_v6.py gọi sau khi trộn). Dùng lại máy đo có sẵn của run_qa / qa_safe / anti_repeat;
bỏ các cổng chỉ đo được thẻ khuôn cũ. Báo cáo: outputs/<id>/qc/qa_report.json (cùng dạng với run_qa).

Chặn: định dạng · độ to −14,5 ±1 LUFS (bang_so.json), búa mở màn = 120 % giọng (tập cũ búa cuối: to nhất) · nhạc và mức giọng (qa_nhac.py) · nhép mỏ · cặp mỏ của mọi dáng dùng · chỗ nghỉ giữa câu, và với Hải Đăng thì giọng đúng chữ (2 mô hình) · số trên thẻ có khai ·
      luật khuôn (6–8 trò, không sát nhau, phá thẻ ≤ 3 s, búa 1 phát mở màn, câu 1 trong 1 s; tập cũ: búa trước lời mời) · qa_safe S1–S8, S11, S14 · G20 chống lặp 3 tập.
Khuôn the_ke (không cú, không búa): không đo búa, nhép mỏ, cặp mỏ; thay bằng TK_khong_nhan_vat và TK_vao_loi. Các cổng khác giữ nguyên.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import active  # noqa: E402
import giong_eleven as GE  # noqa: E402
import nhac  # noqa: E402
import qa_nhac  # noqa: E402
import vh_paths  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "remotion-app" / "public"


def bua_to_nhat(mp4: Path, go: float) -> dict:
    """tập cũ ghi búa cuối: đỉnh 50 ms của nhát búa so với đỉnh 50 ms của phần còn lại"""
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], stdout=subprocess.PIPE,
                                     stdin=subprocess.DEVNULL, check=True).stdout, np.float32)
    n = len(a) // 800
    r = 20 * np.log10(np.sqrt((a[:n * 800].reshape(n, 800) ** 2).mean(1)) + 1e-9)
    t = (np.arange(n) + .5) * .05
    trong = (t > go - .06) & (t < go + .35)
    b, k = float(r[trong].max()), float(r[~trong].max())
    return dict(**{"pass": b >= k}, bua_db=round(b, 1), con_lai_db=round(k, 1), con_lai_luc=round(float(t[~trong][r[~trong].argmax()]), 2))


def _dinh_50(a: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(giây giữa cửa sổ, dB) của cửa sổ 50 ms trượt từng 5 ms (tiếng 16 kHz). Trượt để số đo không phụ thuộc nhát búa rơi vào đâu trong lưới 50 ms"""
    c = np.concatenate([[0.0], np.cumsum(np.square(a, dtype=np.float64))])
    i = np.arange(0, len(a) - 800, 80)
    return (i + 400) / 16000, 10 * np.log10((c[i + 800] - c[i]) / 800 + 1e-12)


def muc_bua(tieng: Path, go: float, voice: Path, loc_giong: str | None = None) -> dict:
    """búa mở màn so với RIÊNG giọng trong bản đã trộn (Sếp chốt 26/12/2026: búa = 120 % giọng). Mức giọng lấy bằng cách chiếu tiếng của bản trộn lên
    giọng sạch đã qua đúng bộ lọc lúc trộn, nên nhạc và tiếng động không lẫn vào. to_hon: các chỗ ngoài nhát búa mà lại to hơn búa [(giây, dB)]"""
    import build_episode as BE
    from bang_so import BS

    def nghe(p: Path, af: str) -> np.ndarray:
        return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vn", "-af", f"{af},aresample=16000", "-ac", "1", "-f", "f32le", "-"], stdout=subprocess.PIPE,
                                            stdin=subprocess.DEVNULL, check=True).stdout, np.float32)
    x, v = nghe(tieng, "anull"), nghe(voice, loc_giong or BE.muc_giong("ffmpeg", voice))
    v = qa_nhac._dich(v, qa_nhac._tre(x, v, 1600), len(x))
    giong = float(_dinh_50(v)[1].max() + 20 * np.log10(max(float(x @ v / (v @ v)), 1e-6)))
    t, r = _dinh_50(x)
    trong = (t > go - .06) & (t < go + .15)  # hết 0,15 s tiếng búa đã xuống hơn 10 dB; sau đó là tiếng khác (vật rơi ở khuôn kể chuyện)
    bua, con, B = float(r[trong].max()), np.where(trong, -120.0, r), BS["cu"]["bua_dau"]
    lech = bua - giong - 20 * np.log10(B["to_bang_giong"])
    return dict(**{"pass": bool(abs(lech) <= B["to_sai_so_db"] and con.max() <= bua)}, bua_db=round(bua, 2), giong_db=round(giong, 2), bang_giong=round(10 ** ((bua - giong) / 20), 2),
                can=B["to_bang_giong"], lech_db=round(float(lech), 2), con_lai_db=round(float(con.max()), 2), con_lai_luc=round(float(t[con.argmax()]), 2),
                to_hon=[(round(float(a), 2), round(float(b), 2)) for a, b in zip(t[con > bua], con[con > bua])])


def cap_mo(k6: dict) -> dict:
    from PIL import Image
    from mascot_pair_qc import check_pair
    from bang_so import ke_chuyen
    dung = {n for n in k6["cu"] if not n.startswith("bua_")} if ke_chuyen(k6) else {d["p"] for d in k6["dang"]} | {e["dang"] for e in k6["tro"]}
    loi, khong = [], []
    for n in sorted(dung):
        d = k6["cu"][n]
        duoi = d.get("ext", ".png")
        o = PUB / f"{d['src']}_open{duoi}"
        if not o.exists():
            khong.append(n)
            continue
        a, b = (np.array(Image.open(PUB / f"{d['src']}_{s}{duoi}").convert("RGBA")) for s in ("closed", "open"))
        ch = int((np.abs(a.astype(int) - b).sum(2) > 25).sum()) if a.shape == b.shape else 0
        r, _ = check_pair(a, b)
        if ch < 350 or r.get("outside_px"):
            loi.append(f"{n}: đổi {ch} px, ngoài mỏ {r.get('outside_px')} px")
    return {"pass": not loi, "loi": loi, "dang": len(dung), "khong_co_mo_mo": khong}


def tu_dau_toi_loi(voice: Path) -> float:
    """giây bắt đầu có tiếng nói, đo thẳng trên giọng khô (khung 10 ms đầu tiên to hơn đỉnh − 38 dB)"""
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(voice), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], stdout=subprocess.PIPE,
                                     stdin=subprocess.DEVNULL, check=True).stdout, np.float32)
    n = len(a) // 160
    r = 20 * np.log10(np.sqrt((a[:n * 160].reshape(n, 160) ** 2).mean(1)) + 1e-9)
    return round(float(np.argmax(r > r.max() - 38)) / 100, 2)


def chay(mp4: Path, ep_path: Path, od: Path, chep_loi: bool = True) -> dict:
    import anti_repeat as AR
    import khuon6
    import run_qa as RQ
    from bang_so import BS, ke_chuyen, the_ke
    from qa_safe import kiem as safe
    from qa_v38 import g5b_lipsync
    from vi_text import load_pron
    qc = od / "qc"
    qc.mkdir(parents=True, exist_ok=True)
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    src, pub = active.src_dir(ep["id"]), active.pub_dir(ep["id"])
    doc = lambda n: json.loads((src / n).read_text(encoding="utf-8"))  # noqa: E731
    k6, mix, scene, timings = doc("k6_props.json")["k6"], doc("k6_mix.json"), doc("scene.json"), doc("timings.json")
    vr = od / "_work" / "voice_report.json"
    voice = json.loads(vr.read_text(encoding="utf-8")) if vr.exists() else None
    khong_so_chu = GE.la_giong_chinh(voice)  # Quoc Thinh: chỉ đo chỗ nghỉ, không nghe lại bản trộn
    G: dict[str, dict] = {}
    khong_cu = the_ke(k6)
    bo = lambda vi: {"pass": True, "blocking": False, "khong_do": True, "chi_tiet": f"không áp dụng: khuôn {k6['khuon']} {vi}"}  # noqa: E731
    with ThreadPoolExecutor(5) as ex:
        f_loi = ex.submit(lambda: [] if khong_so_chu else RQ.wer_gate(mp4, timings, pron=load_pron(ep))) if chep_loi else None
        f_safe = ex.submit(safe, mp4, scene, ep, None, voice, PUB, qc / "qa_safe")
        f_lufs, f_bua = ex.submit(RQ.loudness, mp4), None if khong_cu else ex.submit(muc_bua, mp4, mix["hit"], pub / "voice.mp3") if k6["bua"].get("dau") else ex.submit(bua_to_nhat, mp4, mix["hit"])
        f_mo = None if khong_cu else ex.submit(cap_mo, k6)
        f_nhac = ex.submit(qa_nhac.cong, mp4, ep, pub / "voice.mp3", mix["dur"], mix["music_cut"], json.loads(khuon6.tim_canh(ep_path).read_text(encoding="utf-8")).get("khong_khi"))
        info = RQ.probe(mp4)
        v = next(s for s in info["streams"] if s["codec_type"] == "video")
        a = next((s for s in info["streams"] if s["codec_type"] == "audio"), {})
        G["G6_format"] = {"pass": (v.get("width"), v.get("height"), v.get("pix_fmt"), v.get("color_range"), v.get("color_space"), v.get("color_primaries"), v.get("color_transfer"),
                                   a.get("sample_rate"), a.get("channels")) == (1080, 1920, "yuv420p", "tv", "bt709", "bt709", "bt709", "48000", 2)}
        G["G5b_lipsync"] = bo("không có nhân vật nói") if khong_cu else g5b_lipsync(doc("lipsync.json")["mouthCues"])
        loi = [x for x in khuon6.soat(k6, mix)]
        G["V6_luat_khuon"] = {"pass": not [x for x in loi if not x.startswith("(nhắc)")], "loi": loi}
        la = khuon6.so_la(ep, k6)
        G["G9_numbers"] = {"pass": not la, "so_chua_khai": la}
        fp = AR.fingerprint_from(ep, scene, made_at=next((f.get("made_at") for f in AR.all_fingerprints() if f.get("id") == ep["id"]), None), hook_type=ep.get("hookType"))
        r = AR.check(fp)
        G["G20_anti_repeat"] = {"pass": r["pass"], "fails": [AR.mo_ta(k, r["rules"][k]) for k in r["fails"]], "so_voi": r["compared_with"][:3], "blocking": bool(BS["chong_lap"]["chan"])}
        lufs = f_lufs.result()
        G["G7_loudness"] = {"pass": abs(lufs - BS["video"]["do_to_lufs"]) <= BS["video"]["do_to_sai_so"], "lufs": lufs, "dich": BS["video"]["do_to_lufs"]}
        G["V6_bua_to_nhat"] = bo("không có búa") if khong_cu else f_bua.result()
        if khong_cu:
            import khuon_the_ke
            t1, tran = tu_dau_toi_loi(pub / "voice.mp3"), BS["the_ke"]["cau_1_toi_da"]
            G["TK_khong_nhan_vat"] = khuon_the_ke.cong_khong_nhan_vat(k6, mix)
            G["TK_vao_loi"] = {"pass": t1 <= tran, "cau_1_luc": t1, "toi_da": tran}
        if k6["bua"].get("dau"):  # Sếp chốt 26/12/2026: màn gõ búa gói trong 1 giây đầu
            t1 = tu_dau_toi_loi(pub / "voice.mp3")
            G["V6_bua_mo_man"] = {"pass": mix["hit"] < t1 <= BS["cu"]["bua_dau"]["cau_1_toi_da"], "go_luc": round(mix["hit"], 2), "cau_1_luc": t1, "toi_da": BS["cu"]["bua_dau"]["cau_1_toi_da"]}
        G["G23_nhac_va_giong"] = f_nhac.result()
        G["G5_beak_pairs"] = bo("không có nhân vật nói") if khong_cu else f_mo.result()
        if ke_chuyen(k6):  # vai phụ, đồ vật vẽ riêng cho tập cũng phải rõ nguồn
            import asset_tap
            import khuon_cu_ga
            G["CG_nguon_hinh"] = khuon_cu_ga.cong_nguon_hinh(k6, asset_tap._credits(ep_path))
            G["G20_anti_repeat"]["khong_ap_dung"] = r["rules"]["R8_end_frame"].get("khong_ap_dung")
        for k, g in f_safe.result()["cong"].items():
            if k != "S9":  # chống lặp đã có G20
                G[f"{k}_safe"] = {"pass": g["dat"] is not False, "ten": g["ten"], "chi_tiet": g["chi_tiet"], "blocking": g["chan"], **({"khong_do": True} if g["dat"] is None else {})}
        import dem_hinh
        G["HINH_THAT"] = dem_hinh.cong(ep_path, scene, k6, qc / "qa_safe" / "khung")
        if f_loi:
            rows = f_loi.result()
            sai = [{"text": x["text"], "both_wrong": x["both_wrong"], "mlx": x["heard"], "fw": x["heard_fw"]} for x in rows if x["both_wrong"]]
            nghi = RQ.pause_gate(timings, 0.15, voice=pub / "voice.mp3")
            G["G4_voice"] = {"pass": not sai and nghi["pass"], "ca_hai_nghe_sai": sai, "nghi_ngan": nghi["too_short"], "cung_am_chi_canh_bao": RQ.luu_doan_nghe(mp4, rows, qc),
                             "cau_sai": [x["n"] for x in rows if x["both_wrong"]], "nhac_vao": nhac.lang(mix["music_cut"])[0], "khong_so_chu": khong_so_chu or None}
        else:
            G["G4_voice"] = {"pass": True, "blocking": False, "bo_qua": True}
    from qa_extra import contact_1s
    contact_1s(mp4, float(info["format"]["duration"]), qc / "qc_contact_1s.jpg")
    for g in G.values():
        g.setdefault("blocking", True)
    dat = all(g["pass"] for g in G.values() if g["blocking"])
    canh = [k for k, g in G.items() if not g["blocking"] and not g["pass"]]
    if dat:
        AR.write(fp)
    rep = {"mp4": str(mp4), "khuon": k6.get("khuon", "v6"), "passed": dat, "warnings": canh + (["G4_cung_am"] if G["G4_voice"].get("cung_am_chi_canh_bao") else []), "gates": G}
    (qc / "qa_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    for k, g in G.items():
        ct = {a: b for a, b in g.items() if a not in ("pass", "blocking", "ten", "khong_do", "hinh") and b not in ([], None)}
        print(f"  [{'—   ' if g.get('khong_do') else 'ĐẠT ' if g['pass'] else 'CHẶN' if g['blocking'] else 'BÁO '}] {k}: {json.dumps(ct, ensure_ascii=False, default=str)[:260]}")
    do = [g for g in G.values() if not g.get("khong_do")]
    print(f"[HÌNH] {G['HINH_THAT']['chi_tiet']}")
    print(f"[QA {k6.get('khuon', 'v6')}] {'ĐẠT' if dat else 'TRƯỢT'} · {sum(g['pass'] for g in do)}/{len(do)} cổng" + (f" · {len(G) - len(do)} cổng không có gì để đo" if len(do) < len(G) else "") + (f" · cảnh báo {', '.join(canh)}" if canh else "") + f" -> {qc / 'qa_report.json'}")
    return rep


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mp4")
    ap.add_argument("--episode", required=True)
    ap.add_argument("--khong-chep-loi", action="store_true", help="bỏ cổng giọng (chỉ để soát nhanh)")
    a = ap.parse_args()
    p = Path(a.episode).resolve()
    i = json.loads(p.read_text(encoding="utf-8-sig"))["id"]
    active.use(i)
    sys.exit(0 if chay(Path(a.mp4).resolve(), p, vh_paths.out_root() / i, not a.khong_chep_loi)["passed"] else 1)


if __name__ == "__main__":
    main()
