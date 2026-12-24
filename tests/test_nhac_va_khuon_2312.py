"""Mức nhạc đo trên đúng đoạn dùng, và các lỗi khuôn sửa ngày 23/12/2026: ảnh khai mà không vẽ, chữ tràn, dòng hoá đơn mất, kho chống lặp rỗng, máy nhìn lỗi."""
import copy
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
os.environ.setdefault("VH_MODE", "edit")
import anti_repeat as AR  # noqa: E402
import asset_tap  # noqa: E402
import build_audio  # noqa: E402
import build_episode as BE  # noqa: E402
import khuon6 as K  # noqa: E402
import kho_nhac_gia as G  # noqa: E402
import ngoai_le as NL  # noqa: E402
import pixabay_media as PM  # noqa: E402

TSX = "\n".join(p.read_text(encoding="utf-8") for p in sorted((ROOT / "remotion-app/src/khuon6").glob("*.tsx")))


def mau():
    return tuple(json.loads((ROOT / "examples/mau_v6_dong_goi" / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))


def im(f, *a, **k):
    with redirect_stdout(io.StringIO()) as o:
        r = f(*a, **k)
    return r, o.getvalue()


class MucNhac(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ff = build_audio.find_ffmpeg()
        cls.d = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.d.cleanup)
        d = Path(cls.d.name)
        cls.giong = d / "giong.wav"
        subprocess.run([cls.ff, "-v", "error", "-y", "-f", "lavfi", "-i", "sine=300:d=70,volume=0.8", "-ar", "48000", str(cls.giong)], check=True)
        # nhạc nhỏ 48 giây đầu rồi to thêm 14 dB; bài ngắn 20 giây phải lặp lại
        t = lambda giay, doi: G.bai_nhac(giay, muc=lambda x: np.where(x < doi, 0.2, 1.0))  # noqa: E731
        for p in (G.kho(d, ("to_dan", "tò mò", t(72, 48), [(0.0, 71.0)]), ("ngan", "tò mò", t(20, 10), [(0.0, 19.9)])),
                  mock.patch.dict(os.environ, {"VH_NHAC_DIR": str(d), "VH_CACHE_DIR": str(d / "cache")})):
            p.start()
            cls.addClassCleanup(p.stop)
        cls.to_dan, cls.ngan = ({"bgmFile": f"{x}.mp3", "bgmBatDau": 0.0} for x in ("to_dan", "ngan"))

    def that(self, ep, dur):
        """mức nhạc thật trong bản trộn so với giọng"""
        (nhac, vol), _ = im(BE.bgm_volume, self.ff, ep, self.giong, dur)
        af = f"{BE.BGM_CHAIN},{BE.bgm_level_curve(self.ff, nhac, dur)},volume={vol}"
        return BE.measure_mean_db(self.ff, nhac, dur, af) - BE.measure_mean_db(self.ff, self.giong)

    def test_to_dan_ve_cuoi_va_bai_phai_lap(self):
        for ep, dur in ((self.to_dan, 70.0), (self.to_dan, 40.0), (self.ngan, 70.0)):
            self.assertAlmostEqual(self.that(ep, dur), -14.0, delta=0.15, msg=f"{ep} {dur}")

    def test_khong_truyen_do_dai_thi_lay_theo_giong(self):
        a = im(BE.bgm_volume, self.ff, self.to_dan, self.giong)[0]
        self.assertEqual(a, im(BE.bgm_volume, self.ff, self.to_dan, self.giong, 70.0)[0])

    def test_moi_cho_tron_deu_truyen_do_dai_video(self):
        ma = "".join((ROOT / "scripts" / f).read_text(encoding="utf-8") for f in ("build_episode.py", "dung_v6.py", "qa_nhac.py"))
        goi = re.findall(r"(?<!def )(bgm_volume|loc_nhac)\((.*?)\)", ma)
        self.assertEqual(len(goi), 5)
        for ten, x in goi:
            self.assertGreaterEqual(x.count(","), 3, x)

    def test_do_khong_duoc_thi_bao_loi(self):
        with self.assertRaises(RuntimeError):
            BE.measure_mean_db(self.ff, Path(self.d.name) / "khong_co.wav")

    def test_tap_con_khai_do_nhac_van_chay(self):
        ep = {"khuon": "v6", **self.to_dan, "ngoaiLe": {"doNhac": "ca_doan"}}
        self.assertEqual(im(BE.bgm_volume, self.ff, ep, self.giong, 70.0)[0], im(BE.bgm_volume, self.ff, self.to_dan, self.giong, 70.0)[0])
        self.assertEqual(len(NL.nhac(ep)), 1)
        self.assertIn("không còn cần", NL.nhac(ep)[0])


class AnhTrenThe(unittest.TestCase):
    def test_the_bat_khai_anh_thi_phai_ve(self):
        """tên thành phần lấy từ bảng kiểu -> thành phần trong Khuon6.tsx và the_moi.tsx"""
        ten = dict(re.findall(r"(\w+): (\w+)(?: as React\.FC<KP>)?[,\s}]", "\n".join(x for x in TSX.splitlines() if "xe_giay: XeGiay" in x or "keo_rem: KeoRem" in x)))
        than = {m[0]: m[1] for m in re.findall(r"const (\w+): React\.FC<[^\n]*?=> ?(.*?)(?=\n(?:export )?const |\Z)", TSX, re.S)}

        def ve(t, da=()):
            b = than.get(t, "")
            return "c.anh" in b or any(ve(x, (*da, t)) for x in set(re.findall(r"<([A-Z]\w+)", b)) if x in than and x not in (*da, t))
        for k, v in K.KIEU.items():
            if "anh" in v["can"]:
                self.assertTrue(ve(ten[k]), f"{k} bắt khai anh mà {ten[k]} không vẽ")
        self.assertFalse(ve("ThiepMoi"))

    def test_thiep_moi_cu_con_khai_anh_thi_bo(self):
        c = {"kieu": "thiep_moi", "anh": "a.jpg", "ten": ["a", "b"]}
        self.assertNotIn("anh", K.bo_anh_thua(c))
        self.assertIn("anh", c)
        self.assertIn("anh", K.bo_anh_thua({"kieu": "binh_luan", "anh": "a.jpg"}))


class ChuVuaKhung(unittest.TestCase):
    PHIEU = dict(id="p", kieu="phieu", hinh="doc", tieuDe="Đơn rút", dong=["Ví", "8.000 đ"], muc2=["Phí", "2.000 đ"], xem="Xem kỹ", nut="Rút")

    def test_vua_thi_khong_doi_gi(self):
        self.assertEqual(K.khop_chu(self.PHIEU), ({}, None, []))
        ep, C = mau()
        for c in K.ghep(ep, C, K._caps_gia(ep))[0]["canh"]:
            self.assertNotIn("co", c)
            self.assertNotIn("co", c.get("muc") or {})

    def test_tran_thi_thu_vua(self):
        c = {**self.PHIEU, "dong": ["Chấm câu trả lời của AI", "làm ở Việt Nam"], "nut": "Nộp hồ sơ ngay (hình minh hoạ thôi)"}
        co, _, loi = K.khop_chu(c)
        self.assertEqual((set(co), loi), ({"dong", "nut"}, []))
        self.assertLessEqual(K.rong_chu(c["dong"][0], co["dong"][0]) + K.rong_chu(c["dong"][1], co["dong"][1]), 800)
        self.assertLessEqual(K.rong_chu(c["nut"], co["nut"]), 852)

    def test_anh_so_va_dan_mo(self):
        co, _, loi = K.khop_chu(dict(id="s", kieu="anh_so", so="Bán file", nhan="bán lại được cho\nrất nhiều người mua"))
        self.assertEqual((set(co), loi), ({"nhan"}, []))
        c = dict(id="m", kieu="dan_mo", tem="Ở VIỆT NAM", de="Chấm bài", so="TRẢ ĐÔ", donVi="có thật?", sau=["Có tin chào mời làm việc này", "15 USD"])
        co, _, loi = K.khop_chu(c)
        self.assertEqual((set(co), loi), ({"donVi", "sau0"}, []))
        self.assertLessEqual(K.rong_chu(c["sau"][0], co["sau0"]), 672)

    def test_qua_dai_thi_bao_loi_khi_soat(self):
        ep, C = mau()
        c = next(x for x in C["canh"] if (x.get("muc") or "nhu_truoc") != "nhu_truoc")
        c["muc"]["ten"] = "Tên đề mục dài tới mức không cỡ chữ nào còn vừa được nữa"
        loi = [x for x in K.soat(*K.ghep(ep, C, K._caps_gia(ep))) if "tràn khung" in x]
        self.assertEqual(len(loi), 1)
        self.assertIn("rút ngắn", loi[0])

    def test_nam_cham_khong_de_len_ten_de_muc(self):
        muc = dict(so="05", ten="Cách 1: Chấm bài AI", hinh="user", mau="A", cham=5)
        c = dict(id="a", kieu="lich", mucMoi=True, muc=muc)
        co = K.khop_chu(c, 5)[1]
        cham = 940 - (54 + 4 * 24 + 4 * 12)  # mép trái dãy 5 chấm, theo Khuon6.tsx
        self.assertLess(276 + 12 + K.rong_chu(muc["ten"], co), cham)
        self.assertGreater(276 + 12 + K.rong_chu(muc["ten"], K.vua_co(56, muc["ten"], 520, 40)), cham)  # cỡ cũ thì đè
        self.assertIn("gap: 12", TSX)
        ba = dict(c, muc=dict(muc, ten="Phí sàn", cham=3))
        self.assertIsNone(K.khop_chu(ba, 3)[1])

    def test_cong_thuc_do_giong_ben_ve(self):
        kit = (ROOT / "remotion-app/src/khuon/kit.tsx").read_text(encoding="utf-8")
        for so in ("0.28", "0.36", "0.92", "0.745", "0.62"):
            self.assertIn(so, kit[kit.index("export const ngang"):][:260])
        self.assertAlmostEqual(K.be_ngang("Mi a."), .92 + .36 + .28 + .62 + .36)

    def test_moi_khoa_co_deu_duoc_the_doc(self):
        for k in ("tieuDe", "dong", "muc2", "xem", "nut", "so", "nhan", "tag", "de", "donVi", "sau0", "sau1"):
            self.assertIn(f"coChu(c, '{k}'", TSX)
        self.assertIn("x.co ??", TSX)


class HoaDon(unittest.TestCase):
    def canh(self, n, m):
        return dict(id="h", kieu="hoa_don", dong=[dict(hinh="doc", chu=str(i), mau="B") for i in range(n)], m={"dong": list(range(m))})

    def test_so_dong(self):
        for n in (1, 3, 4, 5):
            K.soat_so_muc(self.canh(n, n))
        with self.assertRaisesRegex(K.LoiCanh, "chỉ đủ chỗ cho 5"):
            K.soat_so_muc(self.canh(6, 6))
        with self.assertRaisesRegex(K.LoiCanh, "4 mục.*3 mốc"):
            K.soat_so_muc(self.canh(4, 3))

    def test_dong_cuoi_nam_trong_to_giay(self):
        m = re.search(r"dh = tD\.length > 3 \? (\d+) / tD\.length : (\d+)", TSX)
        for n in (1, 2, 3, 4, 5):
            dh = int(m[1]) / n if n > 3 else int(m[2])
            self.assertLessEqual(100 + n * dh, 100 + 3 * 128)

    def test_ghep_chan_that(self):
        ep, C = mau()
        c = next(x for x in C["canh"] if x["kieu"] in K.SO_MUC)
        ds, moc = K.SO_MUC[c["kieu"]]
        c["m"][moc] = c["m"][moc][:-1]
        with self.assertRaisesRegex(K.LoiCanh, "phải bằng nhau"):
            K.ghep(ep, C, K._caps_gia(ep))


class KhoChongLap(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.run_, self.thu = Path(d.name) / "data" / AR.FP_REL, Path(d.name) / "data/_sandbox" / AR.FP_REL
        env = {k: v for k, v in os.environ.items() if k != "VH_FP_DIR"} | {"VH_HOME": d.name, "VH_MODE": "run"}
        for p in (mock.patch.dict(os.environ, env, clear=True), mock.patch.object(AR, "EPISODES", Path(d.name) / "episodes")):
            p.start()
            self.addCleanup(p.stop)

    def ghi(self, kho, i, **k):
        kho.mkdir(parents=True, exist_ok=True)
        (kho / f"{i}.json").write_text(json.dumps({"id": i, "made_at": "2026-12-01T00:00", **k}), encoding="utf-8")

    MOI = {"id": "moi", "khuon": "v6", "hook_type": "con_so", "mo_dau": "dan_mo", "ket": "binh_luan", "end_frame": "v6:binh_luan", "tro": ["khen", "chan_lai"]}

    def test_kho_that_rong_thi_truot(self):
        self.assertTrue(AR.check(self.MOI)["pass"])  # hai kho cùng rỗng: máy mới, cho qua
        self.ghi(self.thu, "zz_thu")
        self.ghi(self.thu, "moi")
        self.assertNotIn("R0_kho", AR.check(self.MOI)["rules"])  # tập thử máy và chính tập này không tính
        self.ghi(self.thu, "cu")
        r = AR.check(self.MOI)
        self.assertIn("R0_kho", r["fails"])
        self.assertIn("dong-bo", AR.mo_ta("R0_kho", r["rules"]["R0_kho"]))
        with mock.patch.dict(os.environ, {"VH_MODE": "edit"}):
            self.assertNotIn("R0_kho", AR.check(self.MOI)["rules"])

    def test_dong_bo_chi_chep_cai_thieu(self):
        self.ghi(self.run_, "a", bgm="that")
        self.ghi(self.thu, "a", bgm="thu")
        self.ghi(self.thu, "b")
        self.assertTrue(AR.check(self.MOI)["rules"]["R0_kho"]["pass"])  # thiếu vài tập: chỉ cảnh báo
        self.assertTrue(any("thiếu 1 tập" in x and "b" in x for x in AR.canh_bao("moi")))
        self.assertEqual([p.name for p in AR.dong_bo()], ["b.json"])
        self.assertFalse((self.run_ / "b.json").exists())
        AR.dong_bo(True)
        self.assertTrue((self.run_ / "b.json").exists())
        self.assertEqual(json.loads((self.run_ / "a.json").read_text())["bgm"], "that")
        self.assertEqual(AR.dong_bo(True), [])

    def test_van_tay_cu_bao_chua_so_roi_bo_sung_thi_chan(self):
        self.ghi(self.run_, "cu", end_frame="nhom+cta")
        r = AR.check(self.MOI)["rules"]
        for k in ("R8_end_frame", "R10_mo_dau", "R11_tro"):
            self.assertTrue(r[k]["pass"])
            self.assertEqual(r[k]["chua_so_duoc"], ["cu"])
        self.assertTrue(any("thiếu mo_dau, ket, tro" in x for x in AR.canh_bao("moi")))
        them = dict(mo_dau="dan_mo", ket="binh_luan", tro=["khen", "chan_lai"])
        self.assertEqual(AR.bo_sung("cu", them)[1], them)
        self.assertNotIn("mo_dau", json.loads((self.run_ / "cu.json").read_text()))  # chưa --ghi thì chưa đụng file
        AR.bo_sung("cu", them, True)
        self.assertLessEqual({"R8_end_frame", "R10_mo_dau", "R11_tro"}, set(AR.check(self.MOI)["fails"]))
        self.assertEqual(AR.canh_bao("moi"), [])
        self.assertEqual(AR.bo_sung("cu", dict(mo_dau="xe_giay"), True)[1], {})  # không đè mục đã có

    def test_ten_la_va_khuon_cu(self):
        self.ghi(self.run_, "cu")
        with self.assertRaises(SystemExit):
            AR.bo_sung("cu", dict(tro=["khong_co_tro_nay"]))
        AR.bo_sung("cu", {"khuon": "cu"}, True)
        self.assertEqual(AR.canh_bao("moi"), [])

    def test_ban_kho_khac_khong_lam_mat_muc_da_bo_sung(self):
        self.ghi(self.run_, "cu", mo_dau="dan_mo", bgm="a")
        self.ghi(self.thu, "cu", mo_dau=None, bgm="b")
        with mock.patch.dict(os.environ, {"VH_MODE": "edit"}):
            f = AR.all_fingerprints()[0]
        self.assertEqual((f["mo_dau"], f["bgm"]), ("dan_mo", "b"))


class MayNhinLoi(unittest.TestCase):
    LOI = (False, f"chưa nhìn được (HTTPError 429) — {PM.CHUA_CHAM}")

    def test_vision_loi_mang_dung_dau_hieu(self):
        from PIL import Image
        with mock.patch.object(PM.urllib.request, "urlopen", side_effect=OSError("429")), mock.patch.object(PM, "_nr_key", return_value="x"), mock.patch.object(PM.time, "sleep"):
            ok, vi = PM.vision_ok(Image.new("RGB", (8, 8)), dict(subject=f"vat {math.pi}", meaning="m"))
        self.assertFalse(ok)
        self.assertIn(PM.CHUA_CHAM, vi)

    def resolve(self, ly_do):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "episode.json"
            p.write_text(json.dumps(dict(id="zz_nhin", schema=2, segments=[dict(id="a", phrases=[dict(text="câu", cards=[dict(key="k", type="image", image=dict(
                src="episodes/zz_nhin/khong_co.jpg", aspect="4:3", subject="kéo", meaning="kéo", pixabay="scissors", fallbackSrc="logos/khong_co.png"))])])])), encoding="utf-8")
            with mock.patch.object(PM, "pick", return_value=([], ly_do)):
                return im(PM.resolve, p)

    def test_resolve_tach_hai_loai(self):
        r, chu = self.resolve(PM.LOI_NHIN)
        self.assertEqual((r["loi_nhin"], r["failed"]), (["episodes/zz_nhin/khong_co.jpg"], []))
        self.assertIn("KHÔNG chuyển sang ảnh AI", chu)
        r, _ = self.resolve("không ảnh nào qua")
        self.assertEqual((r["loi_nhin"], len(r["failed"])), ([], 1))

    def lam(self, d, nhin=None, resolve=None):
        """chạy asset_tap.lam với mạng, máy vẽ và máy nhìn giả -> (mã thoát, số lần gọi máy vẽ, chữ in ra)"""
        goc = Path(d)
        e = goc / "zz_nhin" / "episode.json"
        if not e.exists():
            e.parent.mkdir()
            ep, C = mau()
            ep["id"] = "zz_nhin"
            a = next(iter(C["anh"]))
            C = json.loads(json.dumps(C, ensure_ascii=False).replace(a, "episodes/zz_nhin/thu.jpg"))
            C["anh"] = {k: v for k, v in C["anh"].items() if k == "episodes/zz_nhin/thu.jpg"}
            for f, x in ((e, ep), (e.parent / "canh.json", C)):
                f.write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8")
            B = asset_tap.lap(ep, C)
            for k in {x for c in B["cau"] for x in c["anh"]} - {"episodes/zz_nhin/thu.jpg"}:
                (goc / "pub" / k).parent.mkdir(parents=True, exist_ok=True)
                (goc / "pub" / k).write_bytes(b"x")
        ve = []

        def chay(cmd, **k):
            if "gen_image.py" in str(cmd[1]):
                ve.append(1)
                (goc / "pub/episodes/zz_nhin").mkdir(parents=True, exist_ok=True)
                (goc / "pub/episodes/zz_nhin/thu.jpg").write_bytes(b"anh")
            return subprocess.CompletedProcess(cmd, 0)
        with mock.patch.object(asset_tap, "PUB", goc / "pub"), mock.patch.object(asset_tap.vh_paths, "out_root", return_value=goc / "out"), mock.patch.object(asset_tap, "_tim_kho", return_value=None), \
                mock.patch.object(BE, "ensure_nr_key"), mock.patch.object(PM, "resolve", side_effect=resolve or (lambda *a: {"loi_nhin": []})) as rs, \
                mock.patch.object(asset_tap, "_nhin_anh", return_value=nhin or (True, "")), mock.patch.object(asset_tap.subprocess, "run", side_effect=chay), \
                mock.patch.object(asset_tap, "_ghi_credit", side_effect=InterruptedError):  # tới bước ghi nguồn = ảnh đã được nhận, dừng ở đó
            try:
                rc, chu = im(asset_tap.lam, e)
            except InterruptedError:
                rc, chu = "nhan_anh", ""
        return rc, len(ve), chu, rs.call_count

    def test_lam_dung_khong_ve_anh_ai(self):
        with tempfile.TemporaryDirectory() as d:
            rc, ve, chu, lan = self.lam(d, resolve=lambda *a: {"loi_nhin": ["x.jpg"]})
        self.assertEqual((rc, ve, lan), (asset_tap.MAY_NHIN_LOI, 0, 2))  # thử lại đúng một lần
        self.assertIn("hết hạn mức", chu)

    def test_anh_ai_chua_cham_thi_cat_lai_khong_ve_lan_hai(self):
        with tempfile.TemporaryDirectory() as d:
            rc, ve, _, _ = self.lam(d, nhin=self.LOI)
            self.assertEqual((rc, ve), (asset_tap.MAY_NHIN_LOI, 1))
            self.assertFalse((Path(d) / "pub/episodes/zz_nhin/thu.jpg").exists())
            self.assertTrue((Path(d) / "out/zz_nhin/asset/cho_nhin/thu.jpg").exists())
            f = Path(d) / "zz_nhin/asset.json"
            self.assertEqual(json.loads(f.read_text())["chi_phi_usd"], asset_tap.GIA_ANH_AI)  # tiền đã chi vẫn tính vào trần
            rc, ve, _, lan = self.lam(d, nhin=(True, ""))
            self.assertEqual(lan, 0)
            self.assertEqual((rc, ve), ("nhan_anh", 0))
            self.assertTrue((Path(d) / "pub/episodes/zz_nhin/thu.jpg").exists())

    def test_khuon_cu_khong_goi_may_ve(self):
        s = (ROOT / "scripts/build_episode.py").read_text(encoding="utf-8")
        a, b = s.index('if side.get("loi_nhin"):  # máy nhìn hỏng'), s.index('"gen_image.py"), str(ep_path), "--missing"')
        self.assertLess(a, b)
        self.assertIn("return", s[a:b])


if __name__ == "__main__":
    unittest.main()
