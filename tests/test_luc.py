"""Chuyển động có lực (khuôn v6): đường chuyển động từng khung, khung va trùng từ khoá và tiếng, giới hạn ý chốt, chữ không co giãn, canh.json cũ vẫn dựng được.
Phần hình được vẽ thật bằng chính mã khuon6 (react-dom/server, gói remotion thay bằng scripts/do_chu/remotion_gia.ts)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
os.environ.setdefault("VH_MODE", "edit")
import khuon6 as K  # noqa: E402
from bang_so import BS  # noqa: E402
from the_v6_cu import the_cu  # noqa: E402

L, NM = BS["luc"], ROOT / "remotion-app" / "node_modules"
CO_NODE = (NM / ".bin" / "esbuild").exists() and bool(shutil.which("node"))


def mau(ten="mau_v6_dong_goi"):
    ep, C = (json.loads((ROOT / "examples" / ten / f).read_text(encoding="utf-8")) for f in ("episode.json", "canh.json"))
    return ep, the_cu(C) if ten == "mau_v6_dong_goi" else C


def ghep(ep, C):
    return K.ghep(ep, C, K._caps_gia(ep, C))


def canh(C, i):
    return next(c for c in C["canh"] if c["id"] == i)


def co_dau(luc="9:keo", chu="ĐỦ BA MÓN"):
    """mẫu đóng gói, thêm con dấu ở thẻ anh_so (câu 9)"""
    ep, C = mau()
    canh(C, "mua")["chot"] = dict(luc=luc, chu=chu)
    return ep, C


def nang(k6, mix):
    return [x for x in K.soat(k6, mix) if not x.startswith(("(nhắc)", "video "))]


class May:
    """bó mã một lần, chạy nhiều lần"""
    d = None

    @classmethod
    def chay(cls, k6, viec):
        if cls.d is None:
            cls.d = tempfile.TemporaryDirectory()
            import active
            active.tao_mau()  # bản clone mới chưa có dữ liệu rỗng để biên dịch
            subprocess.run([str(NM / ".bin" / "esbuild"), str(ROOT / "tests" / "luc_kiem.tsx"), "--bundle", "--platform=node", "--loader:.json=json", "--jsx=automatic", f"--outfile={cls.d.name}/c.cjs", "--log-level=error",
                            "--banner:js=const [,,P_,V_]=process.argv;globalThis.PROPS=JSON.parse(require('fs').readFileSync(P_));globalThis.VIEC=JSON.parse(require('fs').readFileSync(V_));",
                            f"--alias:remotion={ROOT}/scripts/do_chu/remotion_gia.ts", f"--alias:react={NM}/react", f"--alias:react-dom={NM}/react-dom"], check=True, stdin=subprocess.DEVNULL)
        a, b = Path(cls.d.name) / "p.json", Path(cls.d.name) / "v.json"
        a.write_text(json.dumps(dict(k6=k6)), encoding="utf-8")
        b.write_text(json.dumps(viec), encoding="utf-8")
        return json.loads(subprocess.run(["node", f"{cls.d.name}/c.cjs", str(a), str(b)], check=True, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True).stdout)


class _Chu(HTMLParser):
    """tìm một đoạn chữ, gom mọi scale / blur / translate của các thẻ bọc nó"""

    def __init__(self, tim):
        super().__init__()
        self.tim, self.ngan, self.thay = tim, [], []

    def handle_starttag(self, tag, attrs):
        if tag != "img":
            self.ngan.append(dict(attrs).get("style") or "")

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag != "img":
            self.ngan.pop()

    def handle_data(self, data):
        if data.strip() == self.tim:
            st = " ".join(self.ngan)
            sx = sy = 1.0
            for m in re.findall(r"scale\(([^)]*)\)", st):
                v = [float(x) for x in m.split(",")]
                sx, sy = sx * v[0], sy * v[-1]
            self.thay.append(dict(sx=round(sx, 4), sy=round(sy, 4), blur=[b for b in re.findall(r"blur\(([\d.]+)px\)", st) if float(b)], co=re.findall(r"font-size:([\d.]+)", st)[-1:], xoay=re.findall(r"rotate[XY]\(", st),
                                  y=sum(float(m) for m in re.findall(r"translate\([-\d.]+px, ?([-\d.]+)px\)", st))))


def tim_chu(html, chu):
    p = _Chu(chu)
    p.feed(html)
    return p.thay


@unittest.skipUnless(CO_NODE, "cần node_modules của remotion-app")
class Duong(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = May.chay(ghep(*mau())[0], {"ham": True})
        cls.o = {k: dict(zip(r["f"], v)) for k, v in r.items() if k != "f"}

    def test_lay_da_roi_cham_dung_khung_va(self):
        d, dau = self.o["lao"], -(L["da_khung"] + L["lao_khung"])
        self.assertTrue(3 <= L["da_khung"] <= 5)
        self.assertTrue(all(abs(d[f]) < 1e-9 for f in d if f <= dau))
        self.assertAlmostEqual(min(d.values()), -0.1)
        self.assertAlmostEqual(d[-L["lao_khung"]], -0.1)
        self.assertLess(d[-1], 1)
        self.assertTrue(all(d[f] == 1 for f in d if f >= 0))
        buoc = [d[f + 1] - d[f] for f in range(-L["lao_khung"], 0)]
        self.assertEqual(buoc, sorted(buoc))  # nhanh dần tới lúc chạm

    def test_lun_nhe_khong_doi(self):
        d = self.o["nhe"]
        self.assertTrue(all(d[f] == 0 for f in d if f < 0))
        self.assertGreater(d[0], 0)  # phản ứng ngay khung va
        self.assertAlmostEqual(d[L["lun_khung"]], L["lun_nhe_px"])
        self.assertTrue(8 <= L["lun_nhe_px"] <= 12)
        self.assertGreaterEqual(min(d.values()), -1e-9)
        self.assertTrue(all(abs(d[f]) < 1e-9 for f in d if f >= L["lun_khung"] + L["ve_nhe_khung"]))
        self.assertTrue(6 <= L["ve_nhe_khung"] <= 8 and 6 <= L["ve_chot_khung"] <= 8)

    def test_lun_manh_doi_dung_mot_lan_roi_yen(self):
        d = self.o["manh"]
        self.assertAlmostEqual(d[-1], -L["nhac_px"])
        self.assertAlmostEqual(d[L["lun_khung"]] - d[-1], 24)  # từ chỗ nhích lên tới đáy
        het = L["lun_khung"] + L["ve_chot_khung"]
        sau = [d[f] for f in range(L["lun_khung"], het + 1)]
        self.assertAlmostEqual(min(sau), -L["lun_chot_px"] * L["doi_ti_le"])
        doi_dau = sum(1 for a, b in zip(sau, sau[1:]) if a > 1e-9 > b)
        self.assertEqual(doi_dau, 1)
        self.assertTrue(all(abs(d[f]) < 1e-9 for f in d if f >= het))
        self.assertTrue(4 <= L["yen_khung"] - het <= 6)

    def test_nhun_va_roi(self):
        d = self.o["nhun"]
        day = d[L["nhun_khung"]]
        self.assertAlmostEqual(day["sy"], .92)
        self.assertAlmostEqual(day["sx"], 1.05)
        self.assertTrue(all(d[f] == {"sx": 1, "sy": 1} for f in d if f < 0 or f >= L["nhun_khung"] + L["nhun_ve_khung"]))
        self.assertTrue(all(.92 - 1e-9 <= v["sy"] <= 1 and 1 <= v["sx"] <= 1.05 + 1e-9 for v in d.values()))
        self.assertTrue(all(.95 < v["sy"] <= 1 for v in self.o["khuyu"].values()))
        r = [self.o["roi"][f] for f in range(0, 9)]
        self.assertEqual((r[0], r[-1]), (0, 1))
        self.assertLess(r[2] - r[1], r[6] - r[5])  # chậm rồi nhanh dần
        self.assertLess(L["ra_giay"], L["vao_giay"])


@unittest.skipUnless(CO_NODE, "cần node_modules của remotion-app")
class HinhThat(unittest.TestCase):
    def tay(self, k6, e, st):
        """điểm chạm của cú trên màn hình, tính ngược từ trạng thái cú"""
        import math
        t, r, f = k6["cu"][e["dang"]]["tip"], math.radians(st["rot"]), -1 if st.get("flip") else 1
        vx, vy = f * t[0] * st["H"] * st.get("sx", 1), -t[1] * st["H"] * st["sy"]
        return st["cx"] + vx * math.cos(r) - vy * math.sin(r), st["foot"] + vx * math.sin(r) + vy * math.cos(r)

    def test_moi_tro_cham_dung_khung_va_va_khong_giat(self):
        for ten in ("mau_v6_dong_goi", "mau_v6_chup_anh"):
            k6, _ = ghep(*mau(ten))
            for e in k6["tro"]:
                va = round(e["luc"] * 30)
                self.assertAlmostEqual(va / 30, e["luc"], places=4)
                a, b = round((e["luc"] + e["truoc"]) * 30) - 5, round((e["luc"] + e["giu"] + e["ve"]) * 30) + 10
                r = {x["f"]: x["cu"] for x in May.chay(k6, {"khung": list(range(a, b))})["khung"]}
                for f, o in r.items():
                    st = o["st"]
                    self.assertTrue(.9 < st["sy"] < 1.03 and .999 < st.get("sx", 1) < 1.051, (e["ten"], f, st))
                    if f >= (e["luc"] + e["giu"] + e["ve"]) * 30:  # đã về đứng dưới thẻ: chân luôn trên 18 % đáy sạch
                        self.assertLessEqual(st["foot"], 1574, (e["ten"], f))
                if e["ten"] in ("dan_nhan", "choc_nut", "go_bang", "chan_lai", "khen"):  # tới gần nhất đúng khung va, trước đó có lùi ra
                    x0 = self.tay(k6, e, r[va]["st"])
                    xa = {f: ((self.tay(k6, e, r[f]["st"])[0] - x0[0]) ** 2 + (self.tay(k6, e, r[f]["st"])[1] - x0[1]) ** 2) ** .5 for f in range(va - 7, va)}
                    self.assertGreater(xa[va - 3], xa[va - 7] + 4, e["ten"])  # lấy đà
                    self.assertGreater(xa[va - 1], 10, e["ten"])  # chưa chạm sớm
                    self.assertEqual([xa[f] for f in range(va - 3, va)], sorted((xa[f] for f in range(va - 3, va)), reverse=True), e["ten"])

    def test_dap_dat_thi_nhun_chan_khong_roi_cho(self):
        ep, C = mau("mau_v6_chup_anh")
        next(x for x in C["tro"] if x["ten"] == "hat_the")["x"] = 330  # tập khai chỗ đứng riêng: giữ lối bay vòng rồi đáp đất
        k6, _ = ghep(ep, C)
        e = next(x for x in k6["tro"] if x["ten"] == "hat_the")
        dap = -(-round((e["luc"] + e["giu"] + e["ve"]) * 30, 3) // 1)
        r = [x["cu"]["st"] for x in May.chay(k6, {"khung": list(range(int(dap), int(dap) + 12))})["khung"]]
        self.assertLess(min(s["sy"] for s in r), .94)
        self.assertGreater(max(s["sx"] for s in r), 1.04)
        self.assertEqual({s["foot"] for s in r}, {1556})
        self.assertEqual(r[-1].get("sx", 1), 1)

    def test_chu_va_so_khong_co_gian_quanh_cu_va(self):
        k6, _ = ghep(*co_dau())
        c = {x["id"]: x for x in k6["canh"]}
        va = {v["canh"]: round(v["t"] * 30) for v in k6["va"]}
        for i, chu, tu in (("mua", "ĐỦ BA MÓN", 0), ("mua", "3 món", -7), ("trong", "Còn chỗ trống", -3)):
            f = va[i]
            r = May.chay(k6, {"khung": list(range(f + tu, f + 16)), "html": True})["khung"]
            goc = None
            for x in r:
                t = tim_chu(x["html"], chu)
                self.assertEqual(len(t), 1, (chu, x["f"] - f))
                self.assertFalse(t[0]["blur"] or t[0]["xoay"], (chu, x["f"] - f))
                k = (t[0]["sx"], t[0]["sy"], t[0]["co"])
                goc = goc or k
                self.assertEqual(k, goc, (chu, x["f"] - f))
        self.assertEqual(tim_chu(May.chay(k6, {"khung": [va["mua"] - 1], "html": True})["khung"][0]["html"], "ĐỦ BA MÓN"), [])  # mực chỉ hiện từ khung va
        self.assertEqual(c["mua"]["chot"]["luc"], k6["va"][[v["canh"] for v in k6["va"]].index("mua")]["t"])

    def test_the_lun_ngay_khung_va(self):
        k6, _ = ghep(*co_dau())
        f = round(next(v["t"] for v in k6["va"] if v.get("dau")) * 30)
        y = {x["f"] - f: tim_chu(x["html"], "3 món")[0]["y"] for x in May.chay(k6, {"khung": list(range(f - 12, f + 16)), "html": True})["khung"]}
        self.assertEqual((y[-12], y[-1], y[2], y[10], y[15]), (0, -L["nhac_px"], L["lun_chot_px"], 0, 0))
        self.assertGreater(y[0], y[-1])

    def test_nghiem_thi_khong_nay_khong_bep(self):
        ep, C = mau()
        canh(C, "trong")["nghiem"] = True
        k6, _ = ghep(ep, C)
        self.assertFalse([v for v in k6["va"] if v["canh"] == "trong"])
        e = next(x for x in k6["tro"] if x["ten"] == "dan_nhan")
        f = round(e["luc"] * 30)
        r = May.chay(k6, {"khung": list(range(f - 6, f + 12)), "html": True})["khung"]
        self.assertEqual({(x["cu"]["st"]["sy"], x["cu"]["st"].get("sx", 1)) for x in r}, {(1, 1)})
        self.assertEqual({(t["sx"], t["y"]) for x in r[4:] for t in tim_chu(x["html"], "Còn chỗ trống")}, {(BS["bo_cuc_lon"]["thu"], 0)})


class Khai(unittest.TestCase):
    def test_canh_cu_khong_khai_gi_van_dat_va_khong_co_cu_va_manh(self):
        for ten in ("mau_v6_dong_goi", "mau_v6_chup_anh"):
            k6, mix = ghep(*mau(ten))
            self.assertEqual(nang(k6, mix), [])
            self.assertFalse([v for v in k6["va"] if v["manh"]])
            self.assertFalse([c for c in mix["cues"] if "đóng dấu" in c["n"]])

    def test_lam_tron_khung_va_khong_lam_tro_vat_qua_luc_doi_the(self):
        """khung va làm tròn về khung hình; neo lệch vài mili giây thì trò bị rút ngắn vẫn phải xong trước lúc đổi thẻ"""
        for k in range(12):
            ep, C = mau("mau_v6_chup_anh")
            e = next(x for x in C["tro"] if x["ten"] == "nhin_xa")
            e.update(luc=f"3:cửa+{k * .007:.3f}", giu=3.0)
            k6, mix = ghep(ep, C)
            self.assertFalse([x for x in K.soat(k6, mix) if "thẻ đổi trong lúc" in x], k)

    def test_dau_trung_tu_khoa_va_tieng_trung_khung_va(self):
        ep, C = co_dau()
        k6, mix = ghep(ep, C)
        self.assertEqual(nang(k6, mix), [])
        t = K.Moc(k6["caps"])("9:keo")
        v = next(v for v in k6["va"] if v["manh"])
        self.assertLessEqual(abs(v["t"] - t), 1 / 60 + 1e-3)
        c = next(c for c in mix["cues"] if "đóng dấu" in c["n"])
        self.assertLess(abs(c["hinh"] - v["t"]), .002)
        self.assertTrue((K.PUB / c["sfx"]).exists())

    def test_tieng_cua_tro_trung_khung_va(self):
        """trò chạm vào thẻ có tiếng của nó thì phải có một tiếng rơi đúng khung va; xe_giay, bung_xu, keo_rem, hat_the: tiếng dài chạy suốt động tác"""
        for ten, t in K.doc_kho("tro")["tro"].items():
            if t.get("va") and t.get("tieng") and ten not in ("keo_rem", "hat_the"):
                self.assertTrue(any(abs(x[1]) <= 1 / 30 for x in t["tieng"]), ten)

    def test_lay_da_som_hon_khong_doi_khung_va_va_tu_bot_khi_vuong(self):
        kho = K.doc_kho("tro")["tro"]
        k6, _ = ghep(*mau())
        e = next(x for x in k6["tro"] if x["ten"] == "gat_can")
        self.assertAlmostEqual(e["toi"], kho["gat_can"]["toi"] - kho["gat_can"]["da"])
        the = {"t": 9.0}
        a = dict(luc=10.0, truoc=-.5, toi=0, giu=.4, ve=.4, da=.24, the=the)
        for bua_ra, the_t, mong in ((0, 9.0, .24), (9.3, 9.0, .1), (0, 9.95, .1), (0, 10.5, 0)):
            x = dict(a, the={"t": the_t})
            K.lay_da([x], dict(dau=True, ra=bua_ra))
            self.assertAlmostEqual(-x["toi"], mong, msg=str((bua_ra, the_t)))
            self.assertAlmostEqual(x["toi"] - x["truoc"], .5)
            self.assertEqual(x["luc"], 10.0)

    def test_toi_da_hai_y_chot_khong_tinh_bua(self):
        ep, C = co_dau()
        canh(C, "mo")["chot"] = True
        k6, mix = ghep(ep, C)
        self.assertEqual(nang(k6, mix), [])  # 2 ý chốt + búa mở màn
        canh(C, "trong")["chot"] = True
        self.assertTrue(any("3 ý chốt" in x for x in nang(*ghep(ep, C))))

    def test_chot_true_nang_dung_cu_va_cua_tro(self):
        ep, C = mau()
        canh(C, "trong")["chot"] = True
        v = [v for v in ghep(ep, C)[0]["va"] if v["canh"] == "trong"]
        self.assertEqual([(x["tro"], x["manh"]) for x in v], [("dan_nhan", True)])

    def test_khai_sai_thi_noi_ro(self):
        def loi(i, chot, **them):
            ep, C = mau()
            canh(C, i).update(chot=chot, **them)
            with self.assertRaises(K.LoiCanh) as e:
                ghep(ep, C)
            return str(e.exception)
        self.assertIn("không có chỗ trống", loi("muc", dict(luc="8:riêng", chu="A")))
        self.assertIn("có sẵn cú va", loi("muc", True))
        self.assertIn("không vừa", loi("mua", dict(luc="9:keo", chu="MỘT CÂU RẤT DÀI KHÔNG THỂ NÀO VỪA")))
        self.assertIn("quá sớm", loi("mua", dict(luc="S9", chu="ĐỦ")))
        self.assertIn("quá sát", loi("mua", dict(luc="E9", chu="ĐỦ")))
        self.assertIn("thiếu \"luc\"", loi("mua", dict(chu="ĐỦ")))
        self.assertIn("nghiem", loi("mua", dict(luc="9:keo", chu="ĐỦ"), nghiem=True))

    def test_mot_luc_mot_thu_dong_manh(self):
        ep, C = co_dau()
        C["tro"].append(dict(ten="bam_may", luc="9:băng"))
        self.assertTrue(any("cùng lúc với cú va mạnh" in x for x in nang(*ghep(ep, C))))

    def test_so_tren_dau_phai_khai(self):
        k6, _ = ghep(*co_dau(chu="CHỪA 77%"))
        self.assertTrue(any("77" in x for x in K.so_la(mau()[0], k6)))

    def test_nguoi_viet_canh_thay_cach_khai(self):
        b, t = K.bang_kieu(), (ROOT / "docs" / "KHUON_V6.md").read_text(encoding="utf-8")
        for x in ('"chot"', '"nghiem"'):
            self.assertIn(x, b)
            self.assertIn(x, t)

    def test_cot_moc_xong_truoc_khi_cu_dap(self):
        k6, mix = ghep(*mau())
        e = next(x for x in k6["tro"] if x["ten"] == "ngoi_len")
        moc, m = e["the"]["bo"]["moc"], e["the"]["m"]["cot"]
        self.assertAlmostEqual(moc[2], e["luc"] - K.COT_MOC, places=2)
        self.assertEqual(moc[:2], m[:2])
        self.assertTrue(any(abs(c["hinh"] - moc[2]) < .002 for c in mix["cues"] if "cột tiền mọc 3" in c["n"]))


class ChoDau(unittest.TestCase):
    def test_dau_nam_tron_trong_vung_the(self):
        """con dấu nghiêng 5 độ vẫn nằm trong thẻ, trên 18 % đáy sạch và không chạm phụ đề"""
        import math
        for k, (x, y, w, dong, _) in K.CHO_DAU.items():
            h = K.cao_dau(dong, K.DAU_CO[0])
            r = math.radians(5)
            nua_x, nua_y = (w * math.cos(r) + h * math.sin(r)) / 2, (h * math.cos(r) + w * math.sin(r)) / 2
            self.assertGreaterEqual(x - nua_x, 48 - 8, k)
            self.assertLessEqual(x + nua_x, 1032, k)
            self.assertLessEqual(y + nua_y + L["lun_chot_px"], 1045, k)


if __name__ == "__main__":
    unittest.main()
