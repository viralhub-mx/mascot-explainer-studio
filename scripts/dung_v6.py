#!/usr/bin/env python3
"""dung_v6.py — đường dựng của khuôn v6 (build_episode.py gọi khi episode.json khai "khuon": "v6").

asset đã qua máy tự kiểm? -> giọng (đã có thì giữ) -> khuon6 (mốc, trò, tiếng) -> soát luật khuôn -> render -> trộn -> cổng QA (qa_v6) -> FINAL.
Không chờ ai duyệt tờ asset: chưa khoá thì máy tự kiểm lại, đạt là dựng. Máy tự kiểm trượt, hoặc chưa làm bước asset: DỪNG mã 3.
Lời chưa được Sếp khoá thì chỉ ra bản xem. --thu: vẫn dựng để xem, nhưng không bao giờ ra FINAL.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import active  # noqa: E402
import khuon6  # noqa: E402
import nhac  # noqa: E402
from bang_so import BS, ke_chuyen, the_ke  # noqa: E402
import vh_paths  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "remotion-app"
LUFS = BS["video"]["do_to_lufs"]
ASSET_TRUOT = 3
CONG_CU_HONG = 11  # máy đo, trình duyệt hỏng: không phải lỗi file cảnh


def tron(ffmpeg: str, raw: Path, out: Path, ep: dict, voice: Path, mix: dict, chi_tieng: bool = False) -> Path:
    """nhạc đều 20 % (−14 dB dưới giọng), lặng quanh cao trào và nhát búa; tiếng động theo hành động; riêng giọng đạt độ to ở bang_so.json (−14,5 LUFS).
    Nhát búa trộn SAU chuẩn âm lượng (giọng và nhạc đang lặng). Búa mở màn: đúng 120 % giọng (bang_so.json, cu.bua_dau); tiếng động nào to hơn búa thì hạ
    tiếng đó. Tập cũ ghi búa cuối: búa to hơn chỗ to nhất còn lại ít nhất 0,8 dB, như lúc dựng.
    Lúc nhạc vào nằm sẵn trong mix["music_cut"]. chi_tieng: chỉ ra file wav để nghe thử, không nén hình. -> file đã ghi"""
    import build_audio as BA
    import build_episode as BE
    bgm, chain = BE.loc_nhac(ffmpeg, ep, voice, mix["dur"], mix["music_cut"])
    pub = APP / "public"
    cues = [c for c in mix["cues"] if c["n"] != "GÕ BÚA"]
    bua = next((c for c in mix["cues"] if c["n"] == "GÕ BÚA"), None)
    if bua is None and not mix.get("khong_bua"):  # chỉ khuôn không có búa (the_ke) mới được thiếu
        raise ValueError("bản trộn thiếu nhát búa")
    inp = ["-i", str(raw), "-i", str(bgm)]
    dau = [f"[1:a]{chain}[bgm]"]
    for i, c in enumerate(cues):
        inp += ["-i", str(pub / c["sfx"])]
    vol, dai = [c["vol"] for c in cues], [BA.get_duration(ffmpeg, pub / c["sfx"]) for c in cues]

    def truoc() -> str:
        fc = dau + [f"[{i + 2}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol[i]:.4g},adelay={int(c['t'] * 1000)}|{int(c['t'] * 1000)}[s{i}]" for i, c in enumerate(cues)]
        return ";".join([*fc, "[0:a]aresample=48000,aformat=channel_layouts=stereo[v]"]) + f";[v][bgm]{''.join(f'[s{i}]' for i in range(len(cues)))}amix=inputs={len(cues) + 2}:duration=first:normalize=0"
    ln = BE.muc_giong(ffmpeg, voice, LUFS)
    if bua is None:
        wav = out.with_name(out.stem + "_tieng.wav")
        subprocess.run([ffmpeg, "-loglevel", "error", "-y", *inp, "-filter_complex", f"{truoc()},{ln},aresample=48000,{BE.LIMIT}[aout]", "-map", "[aout]", "-c:a", "pcm_s16le", str(wav)], check=True, stdin=subprocess.DEVNULL)
        print(f"[TRỘN] không búa, {len(cues)} tiếng động")
        return wav if chi_tieng else _gan_tieng(ffmpeg, raw, wav, out)
    nb, ms = 2 + len(cues), int(bua["t"] * 1000)
    inp += ["-i", str(pub / bua["sfx"])]
    import qa_v6
    wav, k = out.with_name(out.stem + "_tieng.wav"), 0.875 * bua["vol"]
    mo_man, ha = bool(mix.get("bua_dau")), {}
    for lan in range(8 if mo_man else 4):
        subprocess.run([ffmpeg, "-loglevel", "error", "-y", *inp, "-filter_complex",
                        f"{truoc()},{ln},aresample=48000[ma];[{nb}:a]aresample=48000,aformat=channel_layouts=stereo,volume={k:.4f},alimiter=limit=0.94:level=0,adelay={ms}|{ms}[bu];"
                        f"[ma][bu]amix=inputs=2:duration=first:normalize=0,{BE.LIMIT}[aout]", "-map", "[aout]", "-c:a", "pcm_s16le", str(wav)], check=True, stdin=subprocess.DEVNULL)
        if mo_man:
            d = qa_v6.muc_bua(wav, mix["hit"], voice, ln)
            if abs(d["lech_db"]) > 0.1:
                k *= 10 ** (-d["lech_db"] / 20)
                continue
            to = {i: max(v) - d["bua_db"] + 0.5 for i, c in enumerate(cues) if (v := [x for t, x in d["to_hon"] if c["t"] - 0.03 <= t <= c["t"] + dai[i] + 0.03])}
            if not to:
                break
            for i, x in to.items():
                vol[i] *= 10 ** (-x / 20)
                ha[cues[i]["n"]] = ha.get(cues[i]["n"], 0) + x
            continue
        d = qa_v6.bua_to_nhat(wav, mix["hit"])
        thieu = d["con_lai_db"] + 0.9 - d["bua_db"]
        if thieu <= 0.1:
            break
        k *= 10 ** ((thieu + 0.3) / 20)
    if ha:
        print("[TRỘN] hạ tiếng to hơn búa:", ", ".join(f"{n} −{x:.1f} dB" for n, x in ha.items()))
    print(f"[TRỘN] búa {d['bua_db']} dB" + (f" = {d['bang_giong']:.0%} giọng ({d['giong_db']} dB)" if mo_man else "") + f", chỗ to nhất còn lại {d['con_lai_db']} dB (sau {lan + 1} lượt)")
    return wav if chi_tieng else _gan_tieng(ffmpeg, raw, wav, out)


def _gan_tieng(ffmpeg: str, raw: Path, wav: Path, out: Path) -> Path:
    """hình của bản thô + tiếng đã trộn -> bản ứng viên"""
    subprocess.run([ffmpeg, "-loglevel", "error", "-y", "-i", str(raw), "-i", str(wav), "-map", "0:v:0", "-map", "1:a:0",
                    "-vf", "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                    "-crf", "18", "-preset", "fast", "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(out)], check=True, stdin=subprocess.DEVNULL)
    return out


def lui_nhac_vao(mix: dict, lui: float) -> dict:
    """bản trộn mới có nhạc vào muộn hơn `lui` giây: chỉ kéo dài chỗ lặng ở đầu bài trong music_cut, nơi duy nhất ghi lúc nhạc vào. Nhờ vậy bản trộn, mức 20 %
    và cổng qa_nhac luôn tính theo cùng một mốc. Chỉ lùi, không kéo sớm, nên nhạc không bao giờ vào trước khi búa mở màn gõ xong. Chỗ lặng khác giữ nguyên"""
    if lui <= 0:
        return mix
    vao = round(nhac.lang(mix["music_cut"])[0] + lui, 3)
    return {**mix, "music_cut": [[0.0, vao]] + [c for c in mix["music_cut"] if c[1] > vao]}


def _dau_nhac(ep: dict, voice: Path, mix: dict) -> str:
    """đổi giọng, đổi bài, đổi đoạn hay đổi chỗ lặng thì mức đã nhớ hết hiệu lực"""
    return hashlib.sha1(voice.read_bytes() + json.dumps([ep.get("bgmFile"), ep.get("bgmBatDau"), *([ep["bgmDen"]] if ep.get("bgmDen") else []), mix["music_cut"]]).encode()).hexdigest()[:16]


def thu_nhac_vao(ffmpeg: str, raw: Path, ep: dict, voice: Path, mix: dict, timings: dict, sai: list[int], work: Path, khong_khi: str | None = None, dang: float = 0) -> float | None:
    """trộn xong máy mới nghe sai mà giọng khô vẫn đúng chữ: tự lùi lúc nhạc vào, chưa tính là lượt sửa.
    Giọng khô cũng sai ở câu đó thì không thử (lỗi của giọng, sửa như cũ). Mỗi mức chỉ trộn tiếng, phải qua cổng nhạc (qa_nhac), rồi nghe câu sai, đạt mới nghe cả bài.
    mix: bản trộn GỐC, chưa lùi; dang: số giây đang lùi, vừa nghe sai. -> số giây lùi đã đạt, hoặc None. Nhớ lại cho lần dựng sau."""
    import qa_nhac
    import run_qa as RQ
    from vi_text import load_pron
    pron = load_pron(ep)
    kho = [x["text"] for x in RQ.wer_gate(voice, timings, chi=set(sai), pron=pron) if x["both_wrong"]]
    if kho:
        print(f"[NHẠC VÀO] giọng khô cũng bị nghe sai ở {len(kho)} câu: lỗi của giọng, không thử đổi nhạc")
        return None
    for lui in BS["video"]["nhac_lui_thu"]:
        if lui == dang:
            continue
        m = lui_nhac_vao(mix, lui)
        wav, vao = tron(ffmpeg, raw, work / f"thu_nhac_{lui}.mp4", ep, voice, m, chi_tieng=True), nhac.lang(m["music_cut"])[0]
        loi = qa_nhac.cong(wav, ep, voice, m["dur"], m["music_cut"], khong_khi)["loi"]
        if loi:
            print(f"[NHẠC VÀO] thử {vao:.2f} s: trượt cổng nhạc ({'; '.join(loi)})")
            continue
        dat = not any(x["both_wrong"] for x in RQ.wer_gate(wav, timings, chi=set(sai), pron=pron)) and not any(x["both_wrong"] for x in RQ.wer_gate(wav, timings, pron=pron))
        print(f"[NHẠC VÀO] thử {vao:.2f} s: {'đủ câu nghe đúng chữ' if dat else 'vẫn có câu nghe sai'}")
        if dat:
            (work / "nhac_vao.json").write_text(json.dumps({"dau": _dau_nhac(ep, voice, mix), "lui": lui, "vao": vao}), encoding="utf-8")
            return lui
    return None


def nhac_lui_da_chon(ep: dict, voice: Path, mix: dict, work: Path) -> float:
    """số giây lùi đã nhớ cho đúng giọng, bài, đoạn và chỗ lặng này; chưa có thì 0"""
    f = work / "nhac_vao.json"
    if not (f.exists() and voice.exists()):
        return 0
    x = json.loads(f.read_text(encoding="utf-8"))
    return x.get("lui", 0) if x["dau"] == _dau_nhac(ep, voice, mix) else 0


def loi_vao(props: Path) -> tuple[str, str]:
    """(file Remotion, tên phim) theo khuôn ghi trong props: v6, hoặc kể chuyện (cu_ga, cu_ke). Tập kể chuyện có cảnh viết riêng thì có lối vào riêng"""
    d = json.loads(Path(props).read_text(encoding="utf-8"))
    if the_ke(d["k6"]):
        return "src/the_ke/index.tsx", "TheKe"
    if not ke_chuyen(d["k6"]):
        return "src/khuon6/index.tsx", "Khuon6"
    import khuon_cu_ga
    return khuon_cu_ga.loi_vao(ROOT / "episodes" / d["activeEp"] / "episode.json"), "CuGa"


def ve_hinh(props: Path, out: Path, concurrency: int = 6, them: list | None = None) -> None:
    env = {k: v for k, v in os.environ.items() if k != "NR_KEY"}
    subprocess.run([*active.remotion("render", *loi_vao(props), out), "--codec=h264", f"--concurrency={concurrency}", "--log=error",
                    f"--props={props}", *(them or [])], cwd=str(APP), env=env, check=True, stdin=subprocess.DEVNULL)


def anh_tinh(props: Path, k6: dict, out: Path) -> list[Path]:
    """1 ảnh giữa mỗi câu + khung gõ búa (để xem nhanh trước khi render cả bài)"""
    out.mkdir(parents=True, exist_ok=True)
    ts = [round((c["start"] * .35 + c["end"] * .65) * 30) for c in k6["caps"]] + ([round(k6["bua"]["go"] * 30) + 1] if k6["bua"].get("go") else [])
    env = {k: v for k, v in os.environ.items() if k != "NR_KEY"}
    goi, (vao, phim) = out / "_goi", loi_vao(props)
    subprocess.run([*active.remotion("bundle", vao), f"--out-dir={goi}", "--log=error"], cwd=str(APP), env=env, check=True, stdin=subprocess.DEVNULL)
    from concurrent.futures import ThreadPoolExecutor

    def mot(it):
        i, f = it
        p = out / f"{i + 1:02d}.jpg"
        subprocess.run([*active.remotion("still", goi, phim, p), f"--frame={f}", f"--props={props}", "--image-format=jpeg", "--log=error"],
                       cwd=str(APP), env=env, check=True, stdin=subprocess.DEVNULL)
        return p
    with ThreadPoolExecutor(5) as ex:
        return list(ex.map(mot, enumerate(ts)))


def to_ghep(files: list[Path], out: Path, cot: int = 6, rong: int = 270) -> Path:
    from PIL import Image
    cao = rong * 16 // 9
    W = Image.new("RGB", (cot * rong, -(-len(files) // cot) * cao), "white")
    for i, f in enumerate(files):
        W.paste(Image.open(f).convert("RGB").resize((rong, cao), Image.LANCZOS), (i % cot * rong, i // cot * cao))
    W.save(out, quality=88)
    return out


def dung(ep_path: Path, a) -> int:
    import asset_tap
    import build_episode as BE
    from proc_slot import slot
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    ep_id = ep["id"]
    active.use(ep_id)
    src, pub = active.src_dir(ep_id), active.pub_dir(ep_id)
    if ke_chuyen(ep) and not (a.qa_only or a.stills or a.audio_only):  # tiếng có giấy phép cấm phát lại nguyên file nằm ngoài git
        import khuon_cu_ga
        thieu = khuon_cu_ga.thieu_tieng()
        if thieu:
            print("[TIẾNG] DỪNG:", *thieu, "Nạp: python scripts/khuon_cu_ga.py tieng --tu <thư mục có các file trên>", sep="\n  ")
            return ASSET_TRUOT
    od = vh_paths.out_root() / ep_id
    work = od / "_work"
    for d in (src, pub, work):
        d.mkdir(parents=True, exist_ok=True)
    T = BE.Timer(work / "timing.json")
    ok, vi = asset_tap.tu_khoa(ep_path)
    if not ok:
        for x in vi:
            print("[ASSET] LỖI", x)
        if not getattr(a, "thu", False):
            print(f"[ASSET] DỪNG: asset chưa đạt máy tự kiểm. Sửa rồi chạy: python scripts/asset_tap.py lam {ep_path}")
            return ASSET_TRUOT
        print("[ASSET] --thu: dựng để xem, KHÔNG ra FINAL")
    ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
    if not a.qa_only and nhac.loi(ep):  # không có nhạc đúng thì không trộn được, kể cả --thu
        print(f"[NHẠC] DỪNG: {nhac.loi(ep)[0]}")
        return ASSET_TRUOT
    ok_c0, msg = BE.script_review_check(ep_path)
    print(("[SCRIPT-REVIEW] " if ok_c0 else "[STOP] script review: ") + msg)
    if not ok_c0 and not getattr(a, "thu", False):
        return 6
    cand, raw, final = work / f"{ep_id}-candidate.mp4", work / f"{ep_id}_raw.mp4", od / f"{ep_id}-FINAL.mp4"
    BE.ensure_nr_key()
    if not (a.qa_only or a.audio_only):
        if not a.skip_tts:
            with T("giọng"):
                BE.build_audio_pack(ep_path, src, pub, work, fresh=a.fresh_tts or a.no_cache)
    try:
        k6, mix = khuon6.ghi(ep_path)
    except khuon6.LoiCanh as e:
        print(f"[KHUON6] LỖI: {e}")
        return 2
    except khuon6.LoiCongCu as e:
        print(f"[CÔNG CỤ] DỪNG: {e}")
        return CONG_CU_HONG
    loi = [x for x in khuon6.soat(k6, mix) if not x.startswith("(nhắc)")]
    for x in khuon6.soat(k6, mix):
        print("[KHUON6]", x)
    if loi:
        return 4
    if not a.qa_only and nhac.can_doi(ep, mix["dur"]):  # giọng thật dài hơn ước lượng: đổi sang đoạn đủ dài, khỏi phải lặp
        try:
            asset_tap.gan_nhac(ep_path)
        except nhac.LoiNhac as e:
            print(f"[NHẠC] DỪNG: {e}")
            return ASSET_TRUOT
        ep = json.loads(ep_path.read_text(encoding="utf-8-sig"))
        if ok:  # đổi đoạn thì khoá cũ hết hiệu lực: máy tự kiểm và khoá lại
            ok, vi = asset_tap.tu_khoa(ep_path)
            if not ok:
                print("[ASSET] LỖI", *vi, sep="\n  ")
                return ASSET_TRUOT
    props = src / "k6_props.json"
    if a.stills:
        with T("ảnh tĩnh"):
            rev = od / "_review"
            print("[STILLS]", to_ghep(anh_tinh(props, k6, rev), rev / "stills_grid.jpg"))
            import soat_khung
            soat_khung.in_ra(soat_khung.soat(ep_path))
        T.table()
        return 0
    if (getattr(a, "soat_khung", False) or getattr(a, "hop_cau", False)) and not (a.qa_only or a.audio_only or a.preview):  # luồng một lệnh còn lượt sửa: lỗi hình báo ngay, khỏi dựng cả bài
        import soat_khung
        with T("soát khung tĩnh"):
            r = soat_khung.soat(ep_path)
        soat_khung.in_ra(r)
        import hop_cau
        lac, truot = [], not r["dat"] and getattr(a, "soat_khung", False)
        if getattr(a, "hop_cau", False) and ep.get("khuon") in hop_cau.KHUON and hop_cau.con_luot(od):  # không chạy thì không ghi giờ: bảng giờ không được báo một bước chưa làm
            with T("soát hình đúng câu"):
                lac = hop_cau.soat(ep, ep_path, k6["caps"], od, soat_khung.FPS)
        if lac or truot:  # hai loại lỗi đi chung một đề sửa
            (od / "qc" / "qa_report.json").write_text(json.dumps({"khuon": k6.get("khuon", "v6"), "passed": False, "truoc_khi_dung": True, "gates": {**(r["gates"] if truot else {}), **({hop_cau.CONG: {"pass": False, "blocking": True, "ten": hop_cau.ten_cong(ep["khuon"]), "cau": lac}} if lac else {})}}, ensure_ascii=False, indent=1), encoding="utf-8")
            T.table()
            return soat_khung.TRUOT
    with slot("render"):
        if not (a.qa_only or a.audio_only):
            t = time.time()
            ve_hinh(props, raw, a.concurrency)
            T.add("render", time.time() - t)
        ff, giong = shutil.which("ffmpeg") or "ffmpeg", pub / "voice.mp3"
        goc, lui = mix, nhac_lui_da_chon(ep, giong, mix, work)

        def lui_nhac(d: float) -> dict:  # cổng QA đọc lại k6_mix.json nên phải ghi ra
            m = lui_nhac_vao(goc, d)
            (src / "k6_mix.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
            return m
        mix = lui_nhac(lui)
        if not a.qa_only:
            t = time.time()
            tron(ff, raw, cand, ep, giong, mix)
            T.add("trộn tiếng", time.time() - t)
        if a.preview:
            T.table()
            print("[PREVIEW]", cand)
            return 0
        import qa_v6
        with T("cổng QA"):
            r = qa_v6.chay(cand, ep_path, od)
            sai = r["gates"]["G4_voice"].get("cau_sai")
            if sai and not a.qa_only:
                d = thu_nhac_vao(ff, raw, ep, giong, goc, json.loads((src / "timings.json").read_text(encoding="utf-8")), sai, work,
                                 json.loads(khuon6.tim_canh(ep_path).read_text(encoding="utf-8")).get("khong_khi"), lui)
                if d is not None:
                    mix = lui_nhac(d)
                    tron(ff, raw, cand, ep, giong, mix)
                    r = qa_v6.chay(cand, ep_path, od)
    T.table()
    if not r["passed"]:
        vh_paths.ghi_chu_truot(od, ep_id, cand, [k for k, v in r["gates"].items() if v.get("pass") is False and v.get("blocking", True)])
        print(f"[BLOCKED] cổng QA trượt — không ra FINAL. Bản xem: {cand}")
        return 1
    vi_sao = asset_tap.khong_final(ep_path) or (None if ok and ok_c0 else "asset chưa đạt máy tự kiểm hoặc lời chưa qua C0")
    if vi_sao:
        print(f"[THỬ] cổng máy đạt, không ra FINAL: {vi_sao}. Bản xem: {cand}")
        return 0
    if final.exists():
        final.rename(od / f"{ep_id}-FINAL.prev.mp4")
    shutil.copy2(cand, final)
    vh_paths.bo_ghi_chu(od, ep_id)
    asset_tap.ghi_da_dung(ep_path)
    print(f"[DONE] {final}")
    return 0
