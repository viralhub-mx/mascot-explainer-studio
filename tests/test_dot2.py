"""Đợt 2: màu có nghĩa, cú chạm đúng vật, máy xoay vòng, khung cuối, chống lặp chặn cứng với khuôn v5."""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VH_MODE", "edit")
import anti_repeat as ar  # noqa: E402
import khuon  # noqa: E402
import xoay_vong as xv  # noqa: E402
from bang_so import BS  # noqa: E402

ESB = ROOT / "remotion-app" / "node_modules" / ".bin" / "esbuild"


class Mau(unittest.TestCase):
    def test_doan(self):
        for chu, n in {"VÍ DỤ: ÁO IN": "vi_du", "PHÍ MỖI ĐƠN": "canh_bao", "KHÔNG ĐÚNG TÊN": "canh_bao", "ĐÚNG TÊN": "da_kiem", "CHỢ ONLINE": "thong_tin"}.items():
            self.assertEqual(khuon.doan_nghia(chu), n, chu)

    def test_vi_du_luon_vang(self):
        w, c = [], {"type": "header", "pill": "VÍ DỤ", "pillNghia": "da_kiem"}
        khuon.to_mau(c, "x", w.append)
        self.assertEqual((c["pillNghia"], len(w)), ("vi_du", 1))

    def test_canh_bao_to_xanh_la_thi_bao(self):
        w = []
        khuon.to_mau({"type": "header", "pill": "MẤT PHÍ", "pillNghia": "da_kiem"}, "x", w.append)
        self.assertEqual(len(w), 1)
        with self.assertRaises(khuon.KhuonError):
            khuon.to_mau({"type": "header", "pill": "A", "pillNghia": "tim"}, "x", w.append)


@unittest.skipUnless(ESB.exists() and shutil.which("node"), "cần node_modules của remotion-app")
class Cham(unittest.TestCase):
    def test_ngon_tay_trung_vat(self):
        """mọi kiểu × mọi việc × bố cục: đầu ngón tay / mặt búa lệch vật < 1 px; chân cú không xuống vùng đáy sạch"""
        with tempfile.TemporaryDirectory() as d:
            nm = ROOT / "remotion-app" / "node_modules"
            subprocess.run([str(ESB), str(ROOT / "tests" / "cham_kiem.ts"), "--bundle", "--platform=node", "--loader:.json=json", "--jsx=automatic", f"--outfile={d}/c.cjs",
                            "--log-level=error", f"--alias:remotion={nm}/remotion", f"--alias:react={nm}/react"], check=True, stdin=subprocess.DEVNULL)
            j = json.loads(subprocess.run(["node", f"{d}/c.cjs"], check=True, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True).stdout)
        self.assertGreaterEqual(j["cam"][0], 2 - khuon.BUA_LAY)  # cầm búa chỉ quanh nhát búa
        self.assertLess(j["cam"][1], 2.9)  # cất trước lời mời
        co = {r["ten"].split("/", 1)[1] for r in j["ra"]}
        for k, ds in khuon.VIEC_KIEU.items():
            for v in ds:
                self.assertIn(f"{k}/{v}", co)
        for r in j["ra"]:
            self.assertLess(r["lech"], 1.0, r)
            self.assertLessEqual(r["day"], j["dayMax"], r)


IMG = {"src": "a.jpg"}


def ep_auto(n=6):
    c = {"type": "hienThi", "kieu": "auto", "image": IMG, "chu": "A", "so": "5", "che": "?", "logo": "l.svg"}
    phs = [{"text": "x", "cards": [{**copy.deepcopy(c), "key": f"k{i}"}]} for i in range(n)]
    kc = {"key": "kc", "type": "khungCuoi", "kieu": "auto", "image": IMG, "items": [{"text": "a", "at": "x"}], "moi": "m", "moiAt": "x", "tieuDe": "t", "cauHoi": "q", "phu": "p",
          "nut": "n", "nutXong": "nx"}
    return {"id": "tap_moi", "segments": [{"id": "s0", "phrases": phs}, {"id": "s1", "phrases": [{"text": "x", "cards": [kc]}]}]}


class XoayVong(unittest.TestCase):
    def test_khong_lap_lien_nhau(self):
        ds = list(xv.chon(ep_auto(), []).values())[:-1]
        self.assertTrue(all(a != b for a, b in zip(ds, ds[1:])), ds)
        self.assertGreaterEqual(len(set(ds)), 4)

    def test_tranh_tap_truoc(self):
        truoc = [{"id": "a", "displays": ["anh_tran"] * 5, "end_frame": "khungCuoi:go_bua"}, {"id": "b", "displays": [], "end_frame": "khungCuoi:the_nhom"}]
        kq = list(xv.chon(ep_auto(3), truoc).values())
        self.assertNotIn("anh_tran", kq[:-1])
        self.assertEqual(kq[-1], "binh_luan")

    def test_nho_lua_chon(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.json"
            a = xv.dien(ep_auto(), f)
            j = json.loads(f.read_text(encoding="utf-8"))
            cho = next(iter(j["chon"]))
            j["chon"][cho] = "lo_ra"
            f.write_text(json.dumps(j), encoding="utf-8")
            self.assertEqual(xv.dien(ep_auto(), f)[cho], "lo_ra")
            self.assertEqual(len(a), 7)

    def test_thieu_du_lieu_thi_noi_ro(self):
        e = ep_auto(1)
        e["segments"][0]["phrases"][0]["cards"][0] = {"type": "hienThi", "kieu": "auto"}
        with self.assertRaises(khuon.KhuonError):
            xv.chon(e, [])


class The(unittest.TestCase):
    AT = staticmethod(lambda a, d, w=None: d if a is None else {"một": 1.0, "hai": 1.1, "mời": 1.2}.get(a, d))

    def test_bua_mot_nhat_khong_hien_chu(self):
        c = {"type": "khungCuoi", "kieu": "go_bua", "t": 0.0, "image": IMG, "items": [{"text": "a", "at": "một"}], "moi": "m", "moiAt": "mời"}
        khuon.moc_the(c, self.AT, 0, "x", lambda s, w: s)
        self.assertEqual(c["buaT"], -khuon.BUA_TRUOC)
        self.assertNotIn("items", c)
        self.assertGreaterEqual(c["moiT"], c["buaT"] + 0.9)

    def test_bua_nam_trong_khoang_lang(self):
        """nghỉ ngắn nhất khi sang mục 0,45 s: búa vẫn sau chữ cuối câu trước và trước chữ đầu câu mời"""
        lead = json.loads((ROOT / "remotion-app/src/design_tokens.json").read_text(encoding="utf-8"))["timing"]["beatLeadSec"]
        truoc_chu = lead + khuon.BUA_TRUOC
        self.assertGreater(truoc_chu, 0.2)
        self.assertLess(truoc_chu, BS["giong"]["nghi_sang_muc_khoang"][0] - 0.1)

    def test_viec_sai_kieu(self):
        c = {"type": "hienThi", "kieu": "khung_may", "t": 0.0}
        with self.assertRaises(khuon.KhuonError):
            khuon.moc_cu({"cuLam": {"viec": "xe"}}, [c], self.AT, 0, 4, "x", print)
        with self.assertRaises(khuon.KhuonError):
            khuon.moc_cu({}, [c, {"type": "pills"}], self.AT, 0, 4, "x", print)

    def test_cu_kip_ve_cho(self):
        c = {"type": "hienThi", "kieu": "anh_tran", "t": 0.0}
        v, tieng = khuon.moc_cu({"cuLam": {"viec": "day", "vao": "một"}}, [c], self.AT, 0, 1.5, "x", print)
        self.assertLessEqual(v["t"] + khuon.GIU["day"] + khuon.ROI, 1.5 + 1e-6)
        self.assertEqual(tieng[0][1], "cu_day")


class CuVuaPhai(unittest.TestCase):
    """Sếp chốt 22/12/2026: cú lên thẻ khoảng 4 lần mỗi video, mỗi lần một động tác, còn lại đổi dáng"""

    @staticmethod
    def bs(viec, dang):
        return [{"id": f"b{i:02d}", "caption": {"pose": p}, **({"cuLam": v} if v else {})} for i, (v, p) in enumerate(zip(viec, dang))]

    def test_dem_bo_qua_the_tu_chay(self):
        b = self.bs([{"viec": "keo"}, {"viec": "go", "cu": False}, {"viec": "keo"}, None], ["book"] * 4)
        self.assertEqual(khuon.viec_lap(b), (2, ["keo"]))

    def test_doi_dang_trong_nhom_nghia(self):
        goc = ["pointing"] * 6 + ["warning"] * 2 + ["curious"] * 2
        b = self.bs([None] * 10, goc)
        khuon.doi_dang(b)
        ra = [x["caption"]["pose"] for x in b]
        nhom = BS["cu"]["nhom_dang"]
        for a, c in zip(goc, ra):
            self.assertTrue(any(a in v and c in v for v in nhom.values()), (a, c))
        self.assertFalse([i for i in range(7) if ra[i] == ra[i + 1]], ra)
        self.assertEqual(ra[8:], ["curious", "curious"])  # nhóm chỉ có 1 dáng thì giữ đúng nghĩa

    def test_moi_dang_trong_nhom_deu_co_anh(self):
        ten = {k.split("_", 1)[1] for k in json.loads((ROOT / "remotion-app/src/mascot_meta.json").read_text(encoding="utf-8"))["sprites"]}
        for v in BS["cu"]["nhom_dang"].values():
            self.assertLessEqual(set(v), ten)

    def test_viec_auto_khong_lap_khong_qua_4(self):
        ep = {"id": "x", "segments": [{"id": "s", "phrases": [{"cuLam": {"viec": "auto", "vao": "a"}, "cards": [{"type": "hienThi", "kieu": k}]}
                                                               for k in ("anh_tran", "anh_so", "khung_may", "dong_tien", "logo_vat", "chong_anh")]}]}
        xv.dien_viec(ep)
        ph = ep["segments"][0]["phrases"]
        v = [p["cuLam"]["viec"] for p in ph if "cuLam" in p]
        self.assertEqual(len(v), len(set(v)))
        self.assertLessEqual(len(v), BS["cu"]["tuong_tac_toi_da"])
        self.assertNotIn("auto", v)
        self.assertEqual(len([p for p in ph if "tuLam" in p]), 6 - len(v))

    def test_the_tu_chay_khong_goi_cu(self):
        c = {"type": "hienThi", "kieu": "khung_may", "t": 0.0}
        self.assertIs(khuon.moc_cu({}, [c], The.AT, 0, 4, "x", print)[0]["cu"], False)
        self.assertNotIn("cu", khuon.moc_cu({"cuLam": {"viec": "bam"}}, [c], The.AT, 0, 4, "x", print)[0])


class Bua(unittest.TestCase):
    """Sếp chốt 22/12/2026: búa đúng một phát, ngay trước câu mời nhóm"""

    @staticmethod
    def bs(*sua):
        b = [{"id": f"b{i}", "segment": f"s{min(i, 2)}", "caption": {"pose": "book"}, "cards": [{"type": "hienThi", "kieu": "anh_tran"}]} for i in range(4)]
        for x in b[2:]:
            x["cards"] = [{"type": "khungCuoi", "kieu": "go_bua", "buaT": 5.0, "moiT": 6.0}]
        b[2]["cuLam"] = {"viec": "bua", "t": 5.0}
        for f in sua:
            f(b)
        return b

    def test_dung_cho(self):
        self.assertEqual(khuon.loi_bua(self.bs()), [])

    def test_bat_loi(self):
        for ten, f in {"cầm búa": lambda b: b[1]["caption"].update(pose="gavel"),
                       "2 lần": lambda b: b[1].update(cuLam={"viec": "bua"}),
                       "phải là khung cuối": lambda b: b[3].update(cards=[]),
                       "câu đầu của phần mời": lambda b: b[1].update(segment="s2"),
                       "hiện chữ": lambda b: b[2]["cards"][0].update(buaT=[5.0, 5.6]),
                       "sát nhát búa": lambda b: b[2]["cards"][0].update(moiT=5.2)}.items():
            self.assertTrue(any(ten in x for x in khuon.loi_bua(self.bs(f))), ten)

    def test_khong_nhom_dang_nao_co_bua(self):
        self.assertNotIn("gavel", sum(BS["cu"]["nhom_dang"].values(), []))
        self.assertEqual([k for k, v in khuon.VIEC_KIEU.items() if "bua" in v], ["go_bua"])

    def test_may_chon_khong_dat_bua_giua_bai(self):
        e = ep_auto(2)
        kc = e["segments"][1]["phrases"][0]
        self.assertIn("go_bua", xv.hop(kc["cards"][0], kc, e))
        self.assertNotIn("go_bua", xv.hop(kc["cards"][0], e["segments"][0]["phrases"][0], e))


class ChongLap(unittest.TestCase):
    def test_bat_chan(self):
        self.assertTrue(BS["chong_lap"]["chan"])

    def test_dau_van_tay_ghi_kieu(self):
        sc = {"beats": [{"id": "b00_s0_0", "start": 0, "end": 1, "caption": {"pose": "book"}, "cards": [{"key": "a", "type": "hienThi", "kieu": "lo_ra"}]},
                        {"id": "b01_s1_0", "start": 1, "end": 2, "caption": {"pose": "book"}, "cards": [{"key": "k", "type": "khungCuoi", "kieu": "go_bua"}]}]}
        f = ar.fingerprint_from({"id": "x"}, sc)
        self.assertEqual((f["displays"], f["end_frame"]), (["lo_ra"], "khungCuoi:go_bua"))
        g = {**f, "id": "y", "made_at": "2000-01-01T00:00"}
        r = ar.luat_moi(f, [g])
        self.assertFalse(r["R8_end_frame"]["pass"])
        self.assertFalse(r["R9_displays_fx"]["pass"])


if __name__ == "__main__":
    unittest.main()
