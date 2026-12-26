"""Khuôn cu_ga (docs/KHUON_CU_GA.md, Sếp duyệt 25/12/2026): bộ dựng đọc dữ liệu, câu chữ ký, kho, cổng, nối luồng.
Chạy: .venv/bin/python -m unittest tests.test_khuon_cu_ga      (không mạng, không render, không gọi máy viết)"""
import copy
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import anti_repeat as AR  # noqa: E402
import bang_so  # noqa: E402
import khuon6  # noqa: E402
import khuon_cu_ga as CG  # noqa: E402
import make_episode as ME  # noqa: E402
import narration as nr  # noqa: E402
import qa_safe  # noqa: E402

MAU = ROOT / "examples" / "mau_cu_ga_gio_qua"
KY = CG.chu_ky_mac_dinh()


def mau():
    return tuple(json.loads((MAU / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))


def ghep(ep, C):
    return khuon6.ghep(ep, C, khuon6._caps_gia(ep, C))


def nang(ep, C):
    return [x for x in khuon6.soat(*ghep(ep, C)) if not x.startswith("(nhắc)")]


def canh(C, i):
    return next(c for c in C["canh"] if c["id"] == i)


class ViDu(unittest.TestCase):
    def test_vi_du_sach(self):
        ep, C = mau()
        k6, _ = ghep(ep, C)
        self.assertEqual(nang(ep, C), [])
        self.assertEqual(khuon6.so_la(ep, k6), [])
        self.assertEqual(k6["khuon"], "cu_ga")
        loi = [e for e in ME.thu_tu_cuoi(ep, C)]
        self.assertEqual(loi, [])

    def test_bua_mot_lan_cau_1_trong_nguong(self):
        k6, mix = ghep(*mau())
        self.assertEqual(sum(c["n"] == "GÕ BÚA" for c in mix["cues"]), 1)
        self.assertLessEqual(k6["caps"][0]["start"], khuon6.BD["cau_1_toi_da"])
        self.assertGreaterEqual(mix["music_cut"][-1][1], mix["hit"])  # nhạc chỉ vào sau nhát búa
        b, dau = k6["bua"], k6["caps"][0]["start"]
        self.assertTrue(0 < b["nang"] < b["gio"] < b["go"] < b["roi"] < b["ra"] < mix["music_cut"][-1][1] < dau <= 1.0)  # gói trong giây đầu (26/12/2026)
        self.assertLess(b["roi"] + 0.2, k6["canh"][1]["t"])  # vật rơi xong còn đứng yên cho kịp nhìn
        self.assertTrue(mix["bua_dau"])

    def test_coc_dau_dung_chu_cuoi(self):
        k6, mix = ghep(*mau())
        coc = next(c for c in mix["cues"] if c["n"] == "chữ ký: coc")
        self.assertAlmostEqual(coc["hinh"], k6["caps"][-1]["words"][-1]["start"], places=2)
        self.assertEqual((k6["canh"][-1]["kieu"], k6["canh"][-1]["trui"], k6["canh"][-1]["bang"]), ("chu_ky", True, "Đúng là gà!"))

    def test_chu_ky_rieng_cua_tap(self):
        ep, C = mau()
        ep["segments"][-1]["phrases"][-1] = {"text": "Gà thật, chuyện vậy mà cũng quên!"}
        self.assertEqual(ghep(ep, C)[0]["canh"][-1]["bang"], "Gà thật!")
        ep["segments"][-1]["phrases"][-1] = {"text": "Chuyện dễ như vậy mà bạn cũng chẳng bao giờ chịu nhớ cho!"}
        with self.assertRaises(khuon6.LoiCanh):
            ghep(ep, C)


class LuatKhuon(unittest.TestCase):
    def bat(self, sua, chu):
        ep, C = mau()
        sua(C)
        self.assertTrue(any(chu in x for x in nang(ep, C)), nang(ep, C))

    def test_long_khong_moc_lai(self):
        self.bat(lambda C: canh(C, "kho")["lop"].__setitem__(0, {"ga": "vui", "x": 540}), "mọc lại lông")

    def test_vat_long_khac_cach(self):
        ep, C = mau()
        canh(C, "giat")["cach"] = "duoi"
        try:
            self.assertTrue(any("lặp một cách" in x for x in nang(ep, C)))
        except khuon6.LoiCanh as e:
            self.assertIn("mức", str(e))

    def test_so_phai_co_nguon_hay_vi_du(self):
        self.bat(lambda C: canh(C, "con").pop("viDu"), "chưa khai")

    def test_cu_khong_che_chu(self):
        self.bat(lambda C: canh(C, "gia")["lop"][0].update(cao=1000, x=540), "đè lên chữ")

    def test_mot_con_cu(self):
        self.bat(lambda C: canh(C, "nho")["lop"].append({"cu": "warning", "x": 250, "cao": 500}), "hai con cú")

    def test_phai_mo_bang_bua_va_khong_khai_chu_ky(self):
        ep, C = mau()
        for ds in (C["canh"][1:], C["canh"] + [{"id": "z", "kieu": "chu_ky"}]):
            with self.assertRaises(khuon6.LoiCanh):
                ghep(ep, {**C, "canh": copy.deepcopy(ds)})

    def test_canh_rieng_phai_khai_chu_va_dang(self):
        ep, C = mau()
        i = C["canh"].index(canh(C, "nho"))
        C["canh"][i] = {"id": "nho", "kieu": "rieng", "cau": 15, "ve": "x"}
        with self.assertRaises(khuon6.LoiCanh):
            ghep(ep, C)
        C["canh"][i].update(chu=["Giá 77 đô"], dang=["ga:lo_3"])
        k6, _ = ghep(ep, C)
        self.assertTrue(any("77" in x for x in khuon6.so_la(ep, k6)))  # chữ trong cảnh viết riêng cũng bị soát số


def khong_ga(chinh=None):
    """ví dụ, bỏ hết gà: dàn chỉ có cú, hoặc một vai khác làm nhân vật chính; câu cuối là cảnh thường"""
    ep, C = mau()
    C["dan"] = {"chinh": chinh}
    ds = [{"id": "mo", "kieu": "bua_mo", "roi": {"bang": "100 đô"}, "viDu": True}]
    for i in range(1, 19):
        cu = ("nhin", "book", "warning", "thumbsup", "may_tinh_vui")[i % 5]
        ds.append({"id": "moi", "kieu": "moi_nhom", "cau": 17} if i == 17 else {"id": f"c{i}", "cau": i, "lop": [{"cu": cu, "x": 540}, {"bang": f"Ý {'abcdefghijklmnopqr'[i - 1]}"}]})
    C.update(canh=ds, tieng_bo=[], dinh=[])
    return ep, C


class DanNhanVat(unittest.TestCase):
    """dàn nhân vật khai theo tập: gà không bắt buộc, nhân vật chính và cảnh kết thay được"""

    def test_khong_co_ga(self):
        ep, C = khong_ga()
        k6, mix = ghep(ep, C)
        self.assertFalse([n for n in k6["hinh"] if n.startswith("ga:") or "coc_dau" in n])
        self.assertFalse([c["n"] for c in mix["cues"] if any(x in c["n"] for x in ("quac", "cuc", "coc"))])
        self.assertEqual((k6["canh"][-1]["kieu"], k6["canh"][-1]["cau"]), ("dien", [18]))
        self.assertEqual(nang(ep, C), [])

    def test_vai_khac_lam_nhan_vat_chinh(self):
        src = "cu_ga/do/ghe.webp"  # ảnh có sẵn trong kho, thay cho ảnh vai
        ep, C = khong_ga("ban")
        C["vai"] = {"ban": {"src": src, "mo_ta": "vai thử"}}
        k6, _ = ghep(ep, C)
        moi = next(c for c in k6["canh"] if c["kieu"] == "moi_nhom")
        self.assertEqual((k6["canh"][0]["ban"], k6["canh"][0]["giat"]), ("vai:ban", "vai:ban"))
        self.assertIn("vai:ban", [b["n"] for l in moi["lop"] if l["k"] == "con" for b in l["buoc"]])

    def test_khai_sai_thi_bao(self):
        for d in ({"chinh": "la"}, {"chinh": None, "ket": "coc_dau"}, {"ket": "la"}):
            ep, C = mau()
            with self.assertRaises(khuon6.LoiCanh):
                ghep(ep, {**C, "dan": d})

    def test_mac_dinh_la_ga(self):
        ep, C = mau()
        self.assertEqual(ghep(ep, C), ghep(ep, {**C, "dan": {"chinh": "ga", "ket": "coc_dau"}}))

    def test_canh_ket_thuong_thi_van_so_khung_ket(self):
        """chỉ cảnh chữ ký cố định được miễn luật khung kết"""
        ep, C = khong_ga()
        fp = AR.fingerprint_from(ep, khuon6.ban_do(ep, *ghep(ep, C)), hook_type="ke_chuyen")
        with mock.patch.object(AR, "all_fingerprints", return_value=[{**copy.deepcopy(fp), "id": "khac", "made_at": "2026-01-01T00:00"}]):
            self.assertIn("R8_end_frame", AR.check(fp)["fails"])


class Kho(unittest.TestCase):
    def test_du_file_va_nhe(self):
        K, d = CG.kho(), ROOT / "remotion-app" / "public" / "cu_ga"
        self.assertLess(sum(f.stat().st_size for f in d.rglob("*") if f.is_file()), 15_000_000)
        for loai in ("ga", "do"):
            for n in K[loai]:
                self.assertTrue((d / loai / f"{n}.webp").is_file(), f"{loai}/{n}")
        for n, z in CG.kho_cu().items():
            self.assertTrue(CG.file_cu(z).is_file(), n)
        for b in ("trui", "du"):
            self.assertTrue(list((d / "coc_dau").glob(f"{b}_*.webp")))

    def test_tieng_co_nguon_va_giay_phep(self):
        for n, v in CG.kho()["tieng"].items():
            self.assertTrue(v.get("giay_phep"), n)
            if "git" in v:
                self.assertTrue((ROOT / "remotion-app" / "public" / v["git"]).is_file(), n)
            else:
                self.assertTrue(v["nguon"].startswith("http") and v["tac_gia"] and len(v["sha256"]) == 64, n)

    def test_thieu_tieng_thi_bao(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, VH_TIENG_DIR=d):
            thieu = CG.thieu_tieng()
            self.assertTrue(thieu and all("http" in x for x in thieu))
            (Path(d) / next(v["file"] for v in CG.kho()["tieng"].values() if "file" in v)).write_bytes(b"x")
            self.assertTrue(any("sha256" in x for x in CG.thieu_tieng()))

    def test_ten_hien_thi_mot_cho(self):
        fs = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
        co = [f for f in fs if f.endswith((".py", ".ts", ".tsx", ".md", ".json")) and (ROOT / f).is_file() and CG.ten_hien_thi() in (ROOT / f).read_text(encoding="utf-8", errors="ignore")]
        self.assertEqual(co, ["assets/kho/cu_ga.json"])

    def test_vai_phu(self):
        self.assertTrue(CG.loi_vai({"vai": {"x": {"src": "episodes/zz/x.png", "ve": "một cái hộp"}}}, {})[0].endswith("Cần vẽ: một cái hộp"))
        k6 = {"hinh": {"vai:x": {"src": "episodes/zz/x.png"}}, "cu": {}}
        self.assertFalse(CG.cong_nguon_hinh(k6, {})["pass"])


class Cong(unittest.TestCase):
    def scene(self):
        ep, C = mau()
        k6, mix = ghep(ep, C)
        return ep, khuon6.ban_do(ep, k6, mix), k6

    def test_scene_co_du_cho_cong(self):
        ep, sc, k6 = self.scene()
        self.assertEqual(len(sc["beats"]), len(k6["caps"]))
        self.assertEqual(sc["v6"]["vung"]["phu_de"][1], 1574)
        self.assertTrue(sc["v6"]["than"] and sc["v6"]["tro"] and sc["v6"]["bua_dau"])

    def test_chong_lap(self):
        ep, sc, _ = self.scene()
        a = AR.fingerprint_from(ep, sc, hook_type="ke_chuyen")
        b = {**copy.deepcopy(a), "id": "khac", "made_at": "2026-01-01T00:00"}
        with mock.patch.object(AR, "all_fingerprints", return_value=[b]):
            r = AR.check(a)
        self.assertTrue(r["rules"]["R8_end_frame"]["pass"])
        self.assertIn("khong_ap_dung", r["rules"]["R8_end_frame"])
        self.assertIn("R3_body_overlap", r["fails"])  # thân bài y hệt tập trước vẫn bị chặn

    def test_moi_luat_chong_lap_co_ten(self):
        """trùng bộ trò (R11) từng làm qa_safe sập vì bảng tên thiếu luật này, cả với khuôn v6"""
        import inspect
        ep, sc, _ = self.scene()
        with mock.patch.object(AR, "all_fingerprints", return_value=[]):
            luat = AR.check(AR.fingerprint_from(ep, sc, hook_type="ke_chuyen"))["rules"]
        ma = inspect.getsource(qa_safe.kiem)
        self.assertEqual([k for k in luat if f'"{k}":' not in ma and k != "R0_kho"], [])

    def test_vung_phu_de_v6_khong_doi(self):
        self.assertEqual([qa_safe.cho_phu_de(x) for x in (False, True, {"tro": []})], [(985, 1300), (940, 1300), (940, 1300)])
        self.assertEqual(qa_safe.cho_phu_de({"vung": {"phu_de": [1400, 1574]}}), (1400, 1574))


class NoiLuong(unittest.TestCase):
    def test_ho_v6(self):
        self.assertEqual([bang_so.ho_v6({"khuon": k}) for k in ("v5", "v6", "cu_ga", None)], [False, True, True, False])

    def chay(self, **s):
        t = tempfile.mkdtemp()
        d = Path(t) / "episodes" / "zz"
        d.mkdir(parents=True)
        return types.SimpleNamespace(id="zz", ep_dir=d, ep_json=d / "episode.json", s=s, v6=True, cu_ga=True, save=lambda: None)

    NAR = {"parts": [{"part": "hook", "cau": ["Bạn mở hàng.", "Có đơn ngay."]}, {"part": "than", "cau": ["Rồi tiền bay mất."]}, {"part": "cta", "cau": ["Vào nhóm nhé."]}]}

    def test_dat_chu_ky(self):
        r = self.chay()
        a = ME.dat_chu_ky(r, self.NAR)
        self.assertEqual(nr.sentences(a)[-1], KY)
        self.assertEqual(ME.dat_chu_ky(r, a), a)
        self.assertEqual(nr.sentences(nr.bo_chu_ky(a)), nr.sentences(self.NAR))
        b = ME.dat_chu_ky(self.chay(chu_ky="Gà ơi là gà!"), a)  # --chu-ky đổi câu, câu cũ không còn
        self.assertEqual(nr.sentences(b)[-2:], ["Vào nhóm nhé.", "Gà ơi là gà!"])

    def test_sep_sua_tay_cau_chu_ky(self):
        r = self.chay()
        a = ME.dat_chu_ky(r, self.NAR)
        moi = "Gà thật, chuyện vậy cũng quên!"
        sua = {**a, "parts": [*a["parts"][:2], {"part": "cta", "cau": ["Vào nhóm nhé.", moi]}], "sep_viet": [moi]}
        b = ME.dat_chu_ky(r, sua)
        self.assertEqual(nr.sentences(b), nr.sentences(sua))
        self.assertEqual((b["chuKy"], r.s["chu_ky"]), (moi, moi))

    def test_khuon_khac_khong_co_chu_ky(self):
        r = self.chay()
        r.cu_ga = False
        self.assertIs(ME.dat_chu_ky(r, self.NAR), self.NAR)
        self.assertNotIn(KY, ME.narration_system_file().read_text(encoding="utf-8"))

    def test_loi_nhac_nguoi_viet(self):
        self.assertIn(KY, ME.narration_system_file(chu_ky=KY).read_text(encoding="utf-8"))
        t = ME.writer_system_file(True, cu_ga=True).read_text(encoding="utf-8")
        for x in ("bua_mo", "vat_long", "BẢNG TRA KHUÔN cu_ga", "mau_cu_ga_gio_qua"):
            self.assertIn(x, t)
        self.assertIn('"khuon": "cu_ga"', ME.SCRIPT_TASK_CU_GA)

    def test_loi_moi_khong_tinh_chu_ky(self):
        r = self.chay()
        two = {"parts": [*self.NAR["parts"][:2], {"part": "cta", "cau": ["Vào nhóm nhé.", "Có người chỉ thêm."]}]}
        with mock.patch.object(ME, "_loi_moi_cu", return_value={"cu": [KY]}):
            e = ME._lint_mot_loi(r, ME.dat_chu_ky(r, two))
        self.assertFalse([x for x in e if "lời mời cuối" in x], e)

    def test_validate_ca_tap(self):
        """bước --validate trên đúng ví dụ: chỉ còn lỗi không thuộc file cảnh"""
        ep, C = mau()
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, VH_FP_DIR=t, VH_MODE="edit"), \
                mock.patch.object(AR, "all_fingerprints", return_value=[]):
            d = Path(t) / ep["id"]
            d.mkdir()
            (d / "episode.json").write_text(json.dumps(ep, ensure_ascii=False), encoding="utf-8")
            (d / "canh.json").write_text(json.dumps(C, ensure_ascii=False), encoding="utf-8")
            (d / "research.json").write_text('{"facts": []}', encoding="utf-8")
            self.assertEqual([x for x in ME.validate(d / "episode.json") if not x.startswith("cảnh báo")], [])
            canh(C, "con").pop("viDu")
            (d / "canh.json").write_text(json.dumps(C, ensure_ascii=False), encoding="utf-8")
            self.assertTrue(any("research.json" in x or "chưa khai" in x for x in ME.validate(d / "episode.json")))

    def test_lenh_nhan_khuon(self):
        for f in ("make_episode.py", "make_batch.py"):
            o = subprocess.run([sys.executable, str(ROOT / "scripts" / f), "--help"], capture_output=True, text=True).stdout
            self.assertIn("{v6,cu_ga,cu_ke}", o)


if __name__ == "__main__":
    unittest.main()
