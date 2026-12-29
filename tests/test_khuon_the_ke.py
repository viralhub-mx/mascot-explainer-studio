"""khuôn the_ke: ghép cảnh, luật của khuôn, dữ liệu cho cổng máy, phần nối vào luồng một lệnh. Dữ liệu mẫu tự bịa.
Chạy: .venv/bin/python -m unittest tests.test_khuon_the_ke"""
import contextlib
import copy
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
os.environ.setdefault("VH_MODE", "edit")
os.environ["VH_CAM_GOI_MODEL"] = "1"  # không test nào ở đây được gọi mô hình thật
import anti_repeat as AR  # noqa: E402
import asset_tap  # noqa: E402
import dung_v6 as DV  # noqa: E402
import hop_cau as HC  # noqa: E402
import kenh  # noqa: E402
import khuon6  # noqa: E402
import khuon_the_ke as K  # noqa: E402
import make_episode as ME  # noqa: E402
import qa_safe  # noqa: E402
import qa_v6  # noqa: E402
import viet_loi as VL  # noqa: E402
import tests.test_giong_eleven as TG  # noqa: E402  giọng giả
import tests.test_nhac as TN  # noqa: E402  kho nhạc giả
from bang_so import BS, HO_V6, KHUON_THE_KE, ho_v6, ke_chuyen, la_khuon_moi, the_ke  # noqa: E402

LOI = ["Bạn dán nhãn lên thùng hàng chưa?", "Có một cách làm cho nhanh.", "Đầu tiên bạn cân thùng lên.", "Rồi ghi số cân ra giấy.", "Đo ba cạnh, viết vào phiếu.",
       "Phiếu có mã thì dán ngay.", "Thùng nào nặng thì cân lại, ghi số cân ra giấy, rồi mới gọi người tới lấy hàng.", "Bạn kẹt chỗ nào thì vào nhóm hỏi nhé."]
P = "episodes/zz_mau/"
CANH = [
    dict(kieu="anh_tran", cau=1, anh=P + "thung.jpg", dong=["Dán nhãn", "chưa?"], tem=dict(chu="KHOAN!", luc="1:nhãn")),
    dict(kieu="so_do", cau=2, nen_anh=P + "kho.jpg", o=[dict(chu="Cân", hinh="scale", mau="B"), dict(chu="Đo", hinh="box", mau="G", luc="2:cách"), dict(chu="Dán", hinh="check", mau="A", luc="2:nhanh")]),
    dict(kieu="buoc", cau=[3, 4], o=[dict(chu="Cân thùng", anh=P + "can.jpg", luc=0), dict(chu="Ghi ra giấy", anh=P + "giay.jpg", luc="S4")]),
    dict(kieu="hai_cot", cau=5, tieu_de="Ghi gì?", trai=dict(ten="Nên", mau="G", o=[dict(hinh="doc", chu="Ba cạnh", luc="5:ba")]), phai=dict(ten="Đừng", mau="A", o=[dict(hinh="warn", chu="Đoán", luc="5:phiếu")])),
    dict(kieu="ten_lon", cau=6, logo="logos/shopee.svg", ten="Mã phiếu", luc="6:mã", anh=P + "phieu.jpg"),
    dict(kieu="anh_tran", cau=7, anh=P + "xe.jpg", dong=["Cân lại"], doi=dict(dong=["Rồi gọi"], luc="7:mới")),
    dict(kieu="moi_nhom", cau=8, tieu_de=["Vào nhóm", "hỏi thêm"], ghim=dict(luc="8:nhóm"), mui=dict(luc="8:hỏi")),
]
EP = dict(schema=2, id="zz_mau", khuon="the_ke", hookType="cau_hoi", validNumbers=[], segments=[dict(id="mo", phrases=[dict(text=t) for t in LOI[:2]]), dict(id="than", phrases=[dict(text=t) for t in LOI[2:7]]), dict(id="cta", phrases=[dict(text=LOI[7])])])


def cau(text, t0, hl=()):
    ws = [dict(w=w, start=round(t0 + i * 0.3, 2), end=round(t0 + i * 0.3 + 0.28, 2)) for i, w in enumerate(text.split())]
    return dict(text=text, hl=list(hl), start=t0, end=ws[-1]["end"], words=ws)


def moc(loi=LOI):
    t, o = 0.18, []
    for x in loi:
        o.append(cau(x, round(t, 2)))
        t = o[-1]["end"] + 0.25
    return o


CAPS = moc()


def ghep(canh=None, ep=None, caps=None, **them):
    return K.ghep(ep or EP, {"canh": copy.deepcopy(CANH if canh is None else canh), **them}, caps or CAPS)


def doi(i, **k):
    """bản sao bộ cảnh mẫu, đổi vài trường ở cảnh i (None = bỏ trường)"""
    c = copy.deepcopy(CANH)
    c[i].update(k)
    c[i] = {a: b for a, b in c[i].items() if b is not None}
    return c


def nang(canh=None, **k):
    # bài mẫu cố ý ngắn cho dễ đọc nên bỏ câu báo ngắn; luật độ dài thử riêng ở test_do_dai_theo_luat_chung
    return [x for x in K.soat(*ghep(canh, **k)) if not x.startswith("(nhắc)") and "ngắn quá" not in x]


class Ghep(unittest.TestCase):
    def loi(self, chu, canh, **k):
        with self.assertRaises(K.LoiCanh) as e:
            ghep(canh, **k)
        self.assertIn(chu, str(e.exception))

    def test_bai_mau_qua_het_luat(self):
        self.assertEqual(nang(), [])

    def test_khung_dau_co_hinh_va_chu(self):
        k6, _ = ghep()
        self.assertEqual((k6["canh"][0]["t"], k6["phu"][0]["tu"]), (0, 0))
        self.assertTrue(K.anh_canh(k6["canh"][0]))

    def test_canh_lien_mach_va_moc_theo_chu(self):
        k6, mix = ghep()
        for a, b in zip(k6["canh"], k6["canh"][1:]):
            self.assertEqual(a["het"], b["t"])
        self.assertEqual(k6["canh"][-1]["het"], k6["dur"])
        self.assertEqual(k6["dur"], mix["dur"])
        self.assertEqual(k6["canh"][0]["tem"]["luc"], CAPS[0]["words"][2]["start"])

    def test_tem_doi_chu(self):
        """tem đổi chữ theo lời: chữ thay vào có mốc riêng, có tiếng riêng, chữ dài quá thì vẫn bị chặn"""
        k6, _ = ghep(doi(0, tem=dict(chu="KHOAN!", luc="1:dán", doi=dict(chu="NHÃN", luc="1:nhãn"))))
        t = k6["canh"][0]["tem"]
        self.assertLess(t["luc"], t["doi"]["luc"])
        self.assertEqual([n for n, x in K._tieng_san(k6["canh"][0]) if x in (t["luc"], t["doi"]["luc"])].count("dap"), sum(x > 0.05 for x in (t["luc"], t["doi"]["luc"])))
        self.assertIn("NHÃN", K.chu_canh(k6["canh"][0]))

    def test_vao_khai_moc(self):
        k6, _ = ghep(doi(4, vao="6:có"))
        self.assertEqual(k6["canh"][4]["t"], CAPS[5]["words"][1]["start"])

    def test_moc_sai(self):
        self.loi("không có chữ", doi(0, tem=dict(chu="KHOAN!", luc="1:xe tải")))

    def test_hai_canh_cung_kieu(self):
        self.loi("cùng kiểu", doi(1, **{**dict.fromkeys(("o", "nen_anh")), "kieu": "anh_tran", "anh": P + "b.jpg", "dong": ["Cách"]}))

    def test_kieu_truong_mau_hinh_la(self):
        self.loi("không có kiểu", [dict(kieu="khong_co", cau=1)])
        self.loi("không hiểu trường", doi(0, chuThich="x"))
        self.loi("thiếu dong", doi(0, dong=None))
        self.loi("màu 'X'", doi(0, mau="X"))
        self.loi("hình 'cu'", doi(1, o=[dict(chu="A", hinh="cu", mau="B")] * 3))
        self.loi("cần 3–3 mục", doi(1, o=CANH[1]["o"][:2]))
        self.loi("cần 1–2 mục", doi(0, dong=["a", "b", "c"]))
        self.loi("số câu từ 1 tới", doi(4, cau=99))
        self.loi("không có tiếng", doi(0, tieng=[["quac", "1:nhãn"]]))

    def test_canh_khong_theo_thu_tu(self):
        c = copy.deepcopy(CANH)
        c[2], c[4] = c[4], c[2]
        self.loi("thứ tự thời gian", c)

    def test_khuon6_goi_sang_dung_bo_dung(self):
        C = {"canh": copy.deepcopy(CANH)}
        k6, mix = khuon6.ghep(EP, C, CAPS)
        self.assertEqual((k6, mix), ghep())
        self.assertEqual(khuon6.soat(k6, mix), K.soat(k6, mix))
        self.assertEqual(khuon6.ban_do(EP, k6, mix), K.ban_do(EP, k6, mix))
        self.assertEqual(khuon6.so_la(EP, k6), K.so_la(EP, k6))


class Soat(unittest.TestCase):
    def co(self, chu, canh=None, **k):
        ds = nang(canh, **k)
        self.assertTrue(any(chu in x for x in ds), ds)

    def test_chu_tran(self):
        self.co("viết ngắn lại", doi(4, ten="Một cái tên dài lê thê không thể nào nằm vừa một dòng được"))
        self.co("viết ngắn lại", doi(5, dong=["Cân lại rồi ghi hết mọi thứ ra giấy thật kỹ nhé"]))

    def test_cau_thieu_canh(self):
        self.co("câu chưa có cảnh: 4", doi(2, cau=3))

    def test_canh_cuoi_phai_la_moi_nhom(self):
        c = copy.deepcopy(CANH)
        c[-1] = dict(kieu="so_do", cau=8, o=CANH[1]["o"][:1] + [dict(chu="B", hinh="box", mau="G"), dict(chu="C", hinh="box", mau="A")])
        self.co("cảnh cuối", c)

    def test_so_phai_co_nguon(self):
        c = doi(4, ten="Mã 25")
        self.co("chưa khai", c)
        for k in (dict(nguon="N1"), dict(viDu=True)):
            c2 = copy.deepcopy(c)
            c2[4].update(k)
            self.assertEqual(nang(c2), [])
        k6, _ = ghep(c)
        self.assertEqual(len(K.so_la(EP, k6)), 1)
        self.assertEqual(K.so_la({**EP, "validNumbers": ["25"]}, k6), [])

    def test_canh_dau_phai_co_anh(self):
        c = copy.deepcopy(CANH)
        c[0] = dict(kieu="hai_cot", cau=1, tieu_de="Dán chưa?", trai=CANH[3]["trai"] | {"o": [dict(hinh="doc", chu="Rồi")]}, phai=CANH[3]["phai"] | {"o": [dict(hinh="warn", chu="Chưa")]})
        self.co("cảnh đầu phải có ảnh thật", c)

    def test_anh_that_duoi_nguong(self):
        c = copy.deepcopy(CANH)
        c[1].pop("nen_anh")
        for o in c[2]["o"]:
            o.pop("anh")
        c[4].pop("anh")
        c[5] = dict(kieu="so_do", cau=7, o=CANH[1]["o"][:1] * 3)
        self.co("ảnh thật chỉ có mặt", c)

    def test_vao_loi_muon(self):
        caps = [cau(x["text"], round(x["start"] + 0.8, 2)) for x in CAPS]
        self.co("vào lời ngay", caps=caps)

    def test_canh_dai_qua(self):
        c = copy.deepcopy(CANH)
        c[1:3] = [dict(kieu="buoc", cau=[2, 3, 4, 5], o=CANH[2]["o"])]
        c.pop(2)
        self.co("tách làm hai cảnh", c)

    def test_hinh_cu_va_tieng_bua_bi_chan(self):
        for f in ("mascot/pointing.png", "cu_ke/cu/x.png", "cu_ga/ga/y.png"):
            c = doi(1, nen_anh=f)
            self.co("không có nhân vật", c)
            self.assertFalse(K.cong_khong_nhan_vat(*ghep(c))["pass"], f)
        k6, mix = ghep()
        self.assertTrue(K.cong_khong_nhan_vat(k6, mix)["pass"])
        mix["cues"].append(dict(n="x", hinh=1, sfx="sfx/v6/bua.wav", off=0, vol=1, chuoi="", t=1))
        self.assertFalse(K.cong_khong_nhan_vat(k6, mix)["pass"])
        self.assertTrue(any("không có búa" in x for x in K.soat(k6, mix)))

    def test_do_dai_theo_luat_chung(self):
        k6, mix = ghep()
        self.assertTrue(any("ngắn quá" in x for x in K.soat(k6, mix)))
        k6["dur"] = 200.0
        self.assertTrue(any("200" in x for x in K.soat(k6, mix) if not x.startswith("(nhắc)")))


class Tieng(unittest.TestCase):
    def test_mix_khong_bua(self):
        _, mix = ghep()
        self.assertIsNone(mix["hit"])
        self.assertIs(mix["khong_bua"], True)
        self.assertEqual(mix["music_cut"], [])
        self.assertFalse([c for c in mix["cues"] if c["n"] == "GÕ BÚA" or "bua" in c["sfx"]])

    def test_kho_tieng_co_that_va_khong_co_bua(self):
        for ten, z in K.kho()["tieng"].items():
            self.assertTrue((K.PUB / z["file"]).is_file(), ten)
            self.assertNotIn("bua", z["file"])

    def test_tieng_tu_dat_khong_don_dap(self):
        g = [c["hinh"] for c in ghep()[1]["cues"]]
        self.assertGreater(len(g), 5)
        self.assertEqual(g, sorted(g))
        self.assertGreaterEqual(min(b - a for a, b in zip(g, g[1:])), BS["the_ke"]["tieng_cach"] - 0.001)

    def test_nguoi_viet_khai_tieng(self):
        g = [c for c in ghep(doi(0, tieng=[["xu", "1:thùng", 0.3]]))[1]["cues"] if c["n"].startswith("c1:")]
        self.assertEqual([(c["sfx"], c["vol"], c["hinh"]) for c in g], [(K.kho()["tieng"]["xu"]["file"], 0.3, CAPS[0]["words"][4]["start"])])


class PhuDe(unittest.TestCase):
    def test_moi_khuc_toi_da_hai_dong(self):
        p = BS["the_ke"]["phu_de"]
        k6, _ = ghep()
        for k in k6["phu"]:
            self.assertLessEqual(K.xep_dong([w["w"] for w in k["words"]], p["co"], p["w"]), p["dong"])
        for a, b in zip(k6["phu"], k6["phu"][1:]):
            self.assertLessEqual(a["het"], b["start"])
        self.assertEqual(" ".join(w["w"] for k in k6["phu"] for w in k["words"]), " ".join(LOI))

    def test_chia_khuc_du_chu(self):
        c = cau(LOI[6], 2.0, ["ghi số cân"])
        kh = K.chia_khuc(c)
        self.assertGreater(len(kh), 1)
        self.assertEqual([w["w"] for k in kh for w in k["words"] if w["hl"]], ["ghi", "số", "cân"])
        self.assertEqual((kh[0]["start"], kh[-1]["end"]), (c["start"], c["end"]))

    def test_vung_an_toan(self):
        s, k = BS["the_ke"], BS["khung"]
        self.assertGreater(s["vung"]["y"], k["dau_khong_chu_den_y"])
        self.assertLessEqual(s["phu_de"]["y"] + s["phu_de"]["h"], k["day_sach_tu_y"])
        self.assertLessEqual(s["phu_de"]["x"] + s["phu_de"]["w"], s["cot_nut"]["x"])
        self.assertGreater(s["phu_de"]["y"], s["vung"]["day"])


class ManHinh(unittest.TestCase):
    """nút tìm bằng chữ y như trên trang"""
    def setUp(self):
        from PIL import Image
        import dong_chu
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.pub = Path(self.t.name)
        (self.pub / P).mkdir(parents=True)
        self.f = self.pub / P / "trang.png"
        Image.new("RGB", (390, 600), "white").save(self.f)
        dong_chu.ghi(self.f, dict(dong=[[0.1, 0.1, 0.5, 0.13, 16, "Tạo phiếu mới là gì"], [0.6, 0.3, 0.8, 0.33, 14, "Tạo phiếu"]]), 390)
        p = mock.patch.object(K, "PUB", self.pub)
        p.start()
        self.addCleanup(p.stop)

    def canh(self, **nut):
        return doi(3, **dict.fromkeys(("tieu_de", "trai", "phai")), kieu="man_hinh", anh=P + "trang.png", dia_chi="vidu.vn", buoc=[dict(so=1, chu="Tạo phiếu")], nut=dict(luc="5:phiếu", **nut))

    def test_tim_dung_dong(self):
        c = ghep(self.canh(chu="tạo phiếu"))[0]["canh"][3]
        n = c["nut"]
        self.assertEqual((c["anh"]["w"], c["anh"]["h"]), (390, 600))
        self.assertTrue(n["x"] < 0.6 and n["y"] < 0.3 and n["x"] + n["w"] > 0.8 and n["y"] + n["h"] > 0.33)
        self.assertGreater(n["y"], 0.2)  # đúng hàng trùng trọn chữ, không lấy hàng chỉ chứa chữ đó
        self.assertLessEqual(c["phong"]["y"], n["y"])
        self.assertGreaterEqual(c["phong"]["luc"], c["t"])

    def test_khong_co_chu_hoac_khong_co_ban_do(self):
        with self.assertRaisesRegex(K.LoiCanh, "không có chữ"):
            ghep(self.canh(chu="Xoá hết"))
        with self.assertRaisesRegex(K.LoiCanh, "cần \"chu\""):
            ghep(self.canh())
        self.f.write_bytes(self.f.read_bytes() + b"0")  # ảnh đã đổi: bản đồ chữ cũ không dùng được
        with self.assertRaisesRegex(K.LoiCanh, "bản đồ chữ"):
            ghep(self.canh(chu="Tạo phiếu"))
        self.assertEqual(ghep(self.canh(x=0.1, y=0.1, w=0.2, h=0.1))[0]["canh"][3]["nut"]["x"], 0.1)

    def test_chua_co_anh_van_soat_duoc_moc(self):
        self.f.rename(self.f.with_name("khac.png"))
        self.assertIn("x", ghep(self.canh(chu="Tạo phiếu"))[0]["canh"][3]["nut"])

    def test_anh_thap_qua(self):
        from PIL import Image
        Image.new("RGB", (800, 300), "white").save(self.f)
        with self.assertRaisesRegex(K.LoiCanh, "thấp quá"):
            ghep(self.canh(chu="Tạo phiếu"))


class DuLieuCong(unittest.TestCase):
    """scene.json và dấu vân tay mà các cổng chung đọc"""
    def setUp(self):
        self.k6, self.mix = ghep()
        self.scene = K.ban_do(EP, self.k6, self.mix)

    def van_tay(self, scene=None):
        with mock.patch.object(AR, "_credits", return_value={}):
            return AR.fingerprint_from(EP, scene or self.scene, hook_type="cau_hoi")

    def test_ban_do(self):
        s = self.scene
        self.assertEqual((s["khuon"], len(s["beats"]), s["durationSec"]), ("the_ke", len(LOI), self.k6["dur"]))
        self.assertEqual([b["segment"] for b in s["beats"]], ["mo"] * 2 + ["than"] * 5 + ["cta"])
        self.assertEqual(s["v6"]["vung"]["the"], [BS["the_ke"]["vung"]["y"], BS["the_ke"]["vung"]["day"]])
        self.assertEqual(" ".join(k["text"] for k in s["v6"]["khuc"]), " ".join(LOI))
        self.assertTrue(s["v6"]["khong_nhan_vat"])
        self.assertNotIn("nen", s["v6"])  # màu gốc: cổng đo như mọi khuôn
        self.assertNotIn("bua", s["v6"])
        json.dumps(s, ensure_ascii=False)

    def test_van_tay_du_thu_de_so(self):
        f = self.van_tay()
        self.assertEqual((f["khuon"], f["mo_dau"], len(f["body_scenes"])), ("the_ke", "anh_tran", len(CANH) - 2))
        self.assertTrue(f["end_frame"].startswith("the_ke:moi_nhom"))
        self.assertEqual({m["src"] for m in f["media"] if m["src"].startswith(P)}, {P + f"{x}.jpg" for x in ("thung", "kho", "can", "giay", "phieu", "xe")})
        self.assertIn("logo", {m["kind"] for m in f["media"]})
        r = AR.check(f, [])["rules"]
        for k in ("R5_transition_runs", "R6_transitions", "R7_poses", "R8_end_frame", "R11_tro"):
            self.assertTrue(r[k]["pass"], k)

    def test_lap_lai_thi_bat(self):
        cu = {**self.van_tay(), "id": "zz_truoc", "made_at": "2026-01-01T00:00"}
        r = AR.check({**self.van_tay(), "made_at": "2026-01-02T00:00"}, [cu])
        self.assertIn("R8_end_frame", r["fails"])
        self.assertIn("R3_body_overlap", r["fails"])

    def test_bon_khung_ket_khac_nhau(self):
        ket = {ghep(doi(-1, **d))[0] and K._ta(ghep(doi(-1, **d))[0]["canh"][-1]) for d in K.DANG_MOI}
        self.assertEqual(len(ket), 4)
        self.assertGreater(len(ket), int(BS["chong_lap"]["v6"]["so_tap_truoc"]))
        with self.assertRaises(K.LoiCanh):
            ghep(doi(-1, ben="giua"))

    def test_lap_asset(self):
        B = K.lap(EP, {"canh": copy.deepcopy(CANH)})
        self.assertEqual((B["tro"], B["dang"]), ([], []))
        self.assertEqual(B["cau"][0]["anh"], [P + "thung.jpg"])
        self.assertEqual(B["cau"][2]["anh"], [P + "can.jpg", P + "giay.jpg"])
        self.assertEqual(B["cau"][5]["logo"], ["logos/shopee.svg"])
        self.assertEqual(K.loi_nguon(B, {}), [])
        B["cau"][0]["logo"] = [P + "l.webp"]
        self.assertEqual(len(K.loi_nguon(B, {})), 1)
        self.assertEqual(K.loi_nguon(B, {P + "l.webp": {"license": "x"}}), [])

    def test_chu_canh(self):
        self.assertEqual(K.chu_canh(self.k6["canh"][0]), ["Dán nhãn", "chưa?", "KHOAN!"])
        self.assertIn("Vào nhóm", K.chu_canh(self.k6["canh"][-1]))
        c = ghep(doi(3, **dict.fromkeys(("trai", "phai")), kieu="thanh_muc", dang="Đang đầy", vach=dict(chu="Đủ", luc="5:ba"), ngung=dict(chu="Ngưng", luc="5:phiếu")))[0]["canh"][3]
        self.assertEqual(sorted(K.chu_canh(c)), sorted(["Ghi gì?", "Đang đầy", "Đủ", "Ngưng"]))


class MaHinh(unittest.TestCase):
    def test_kieu_khop_va_khong_co_cu(self):
        ma = (ROOT / "remotion-app/src/the_ke/canh.tsx").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"(\w+): [A-Z]\w+", ma[ma.index("export const KIEU"):].split("= {")[1])), set(K.KIEU))
        for f in (ROOT / "remotion-app/src/the_ke").glob("*.tsx"):
            self.assertIsNone(re.search(r"mascot|khuon6/cu|owl", f.read_text(encoding="utf-8").replace("'../MascotExplainer'", ""), re.I), f.name)

    def test_khong_mau_nhan_viet_cung(self):
        """màu nhấn lấy từ bộ nhận diện, không viết cứng: viết cứng là bộ màu khác vẫn lộ màu kênh cũ"""
        for f in (ROOT / "remotion-app/src/the_ke").glob("*.tsx"):
            self.assertIsNone(re.search(r"CC6B49|204, ?107, ?73", f.read_text(encoding="utf-8"), re.I), f.name)

    def test_ten_hien_thi_mot_cho(self):
        ten = K.ten_hien_thi()
        self.assertTrue(ten)
        for d, m in (("scripts", "khuon*.py"), ("remotion-app/src/the_ke", "*.tsx")):
            for f in (ROOT / d).glob(m):
                self.assertNotIn(ten, f.read_text(encoding="utf-8"), f.name)

    def test_bang_tra_du_kieu(self):
        b = K.bang_kieu()
        for k in K.KIEU:
            self.assertIn(f"`{k}`", b)


class HoKhuon(unittest.TestCase):
    def test_ho(self):
        self.assertEqual(KHUON_THE_KE, "the_ke")
        self.assertIn("the_ke", HO_V6)
        self.assertTrue(ho_v6(EP) and the_ke(EP))
        self.assertFalse(ke_chuyen(EP) or la_khuon_moi(EP))
        for k in ("v6", "cu_ga", "cu_ke"):
            self.assertTrue(ho_v6({"khuon": k}))
            self.assertFalse(the_ke({"khuon": k}))


KHUON_CU = (None, "v5", "v6", "cu_ga", "cu_ke")


class TapGia(unittest.TestCase):
    """thư mục tập bịa có episode.json, canh.json"""
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        self.f = self.d / "episode.json"

    def ghi(self, **k):
        self.f.write_text(json.dumps({x: y for x, y in {**EP, **k}.items() if y is not None}, ensure_ascii=False), encoding="utf-8")
        (self.d / "canh.json").write_text(json.dumps({"canh": CANH}, ensure_ascii=False), encoding="utf-8")
        return self.f

    def r(self, **s):
        return types.SimpleNamespace(id="zz_mau", ep_json=self.f, ep_dir=self.d, s=s)


class DeViet(TapGia):
    def test_de_loi(self):
        d = VL.de_viet(self.d, "dán nhãn", "the_ke")
        self.assertIn(VL.AI_NOI["the_ke"], d)
        self.assertNotIn("chú cú", d)
        for k in ("", "v6", "v5"):
            self.assertIn(VL.CU_NOI, VL.de_viet(self.d, "dán nhãn", k))
        for k in ("cu_ga", "cu_ke"):
            self.assertIn("chú cú luật sư", VL.de_viet(self.d, "dán nhãn", k))

    def test_de_canh(self):
        t = ME.writer_system_file(v6=True, the_ke=True).read_text(encoding="utf-8")
        for x in ("KHUÔN the_ke", "KHÔNG có cú", "examples/mau_the_ke_ten_anh", *K.KIEU):
            self.assertIn(x, t)
        self.assertNotIn('kênh video linh vật "Kiến thức Ecom"', t)
        for f in ("episode.json", "canh.json"):
            self.assertTrue((ROOT / "examples/mau_the_ke_ten_anh" / f).is_file())
        viec = ME.SCRIPT_TASK_THE_KE.format(**{k: "x" for k in re.findall(r"(?<!\{)\{(\w+)\}", ME.SCRIPT_TASK_THE_KE)})
        self.assertIn('"khuon": "the_ke"', viec)

    def test_de_canh_khuon_cu_khong_lan(self):
        for k in ({}, {"v5": True}, {"v6": True}, {"v6": True, "cu_ga": True}, {"v6": True, "cu_ke": True}):
            t = ME.writer_system_file(**k).read_text(encoding="utf-8")
            self.assertNotIn("KHUÔN the_ke", t, k)
            self.assertIn("linh vật", t, k)

    def test_de_cham(self):
        self.ghi(kenh="luat_de_hieu")
        t = ME.de_cham(self.r(), "GHI CHÚ")
        self.assertIn("Luật Dễ Hiểu", t)
        self.assertNotIn("Kiến thức Ecom", t)
        self.assertNotIn("linh vật", t)
        self.assertIn("KHÔNG có búa", ME.ghi_chu_bua(self.r()))
        self.assertIn("Nhãn «Luật Dễ Hiểu»", ME.ghi_chu_bua(self.r()))
        self.ghi()
        self.assertNotIn("Nhãn «", ME.ghi_chu_bua(self.r()))  # kênh không khai nhãn
        for k in KHUON_CU:
            self.ghi(khuon=k)
            self.assertEqual(ME.de_cham(self.r(), "x"), ME.K5_PROMPT.format(id="zz_mau", extra="x"))
            self.assertNotIn("the_ke", ME.ghi_chu_bua(self.r()))

    def test_ghi_kenh(self):
        self.ghi()
        self.assertTrue(ME.ghi_kenh(self.r(kenh="luat_de_hieu")))
        e = json.loads(self.f.read_text(encoding="utf-8"))
        self.assertEqual((e["kenh"], e["channelName"], e["segments"]), ("luat_de_hieu", "Luật Dễ Hiểu", EP["segments"]))
        self.assertFalse(ME.ghi_kenh(self.r(kenh="luat_de_hieu")))
        self.assertEqual(ME.bo_kenh(self.r())["ma"], "luat_de_hieu")  # chạy lại không khai --kenh vẫn theo file
        for k in KHUON_CU:
            goc = self.ghi(khuon=k).read_bytes()
            self.assertFalse(ME.ghi_kenh(self.r(kenh="luat_de_hieu")))
            self.assertEqual(self.f.read_bytes(), goc)

    def test_so_tren_canh_phai_co_trong_nghien_cuu(self):
        self.ghi()
        (self.d / "research.json").write_text(json.dumps({"facts": [{"su_that": "Phiếu có mã 25.", "link": "https://vidu.vn"}]}, ensure_ascii=False), encoding="utf-8")
        ep = json.loads(self.f.read_text(encoding="utf-8"))

        def loi(c):
            (self.d / "canh.json").write_text(json.dumps({"canh": c}, ensure_ascii=False), encoding="utf-8")
            return [x for x in ME.lint_numbers(ep, self.d) if "số trên màn" in x]
        self.assertEqual(loi(doi(4, ten="Mã 25")), [])
        self.assertEqual(len(loi(doi(4, ten="Mã 37"))), 1)
        self.assertEqual(loi(doi(4, ten="Mã 37", viDu=True)), [])


class LenhMotTap(unittest.TestCase):
    def test_tuy_chon(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts/make_episode.py"), "--help"], capture_output=True, text=True, env={**os.environ, "COLUMNS": "400"})
        self.assertIn("the_ke", r.stdout)
        self.assertIn("--kenh {" + ",".join(kenh.cac_bo()) + "}", r.stdout)


class HopCau(unittest.TestCase):
    def test_de_soat_khong_nhac_cu(self):
        self.assertIn("the_ke", HC.KHUON)
        self.assertNotRegex(HC.HOI_THE_KE, r"\bcú\b")
        self.assertIn("không có nhân vật", HC.HOI_THE_KE)
        self.assertIn("{ds}", HC.HOI_THE_KE)
        self.assertNotIn("cú", HC.ten_cong("the_ke"))

    def test_khuon_cu_hoi_nhu_cu(self):
        for t in (HC.HOI, HC.HOI_V6):
            self.assertRegex(t, r"\bcú\b")
        for k in ("v6", "cu_ke", None):
            self.assertEqual(HC.ten_cong(k), "hình và nét mặt cú đúng ý từng câu")


class NoiDung(TapGia):
    """asset, giọng, dựng"""
    def test_loi_vao(self):
        for k6, ra in ((ghep()[0], ("src/the_ke/index.tsx", "TheKe")), ({"bua": {}}, ("src/khuon6/index.tsx", "Khuon6"))):
            p = self.d / "p.json"
            p.write_text(json.dumps({"k6": k6}), encoding="utf-8")
            self.assertEqual(DV.loi_vao(p), ra)
        self.assertTrue((ROOT / "remotion-app/src/the_ke/index.tsx").is_file())

    def test_lap_qua_asset_tap(self):
        C = {"canh": copy.deepcopy(CANH)}
        self.assertEqual(asset_tap.lap(EP, C), K.lap(EP, C))

    def test_xoay_khung_ket(self):
        truoc = []
        with mock.patch.object(AR, "_credits", return_value={}), mock.patch.object(AR, "all_fingerprints", side_effect=lambda *a, **k: list(truoc)):
            for i in range(int(BS["chong_lap"]["v6"]["so_tap_truoc"]) + 1):  # mỗi tập một khung kết, không tập nào trùng 3 tập liền trước
                ep, C = {**EP, "id": f"zz_{i}"}, {"canh": copy.deepcopy(CANH)}
                asset_tap.xoay_canh_moi(ep, C)
                f = {**AR.fingerprint_from(ep, K.ban_do(ep, *K.ghep(ep, C, CAPS))), "made_at": f"2026-01-0{i + 1}T00:00"}
                self.assertNotIn(f["end_frame"], [x["end_frame"] for x in truoc])
                truoc.append(f)
        self.assertEqual(len({x["end_frame"] for x in truoc}), len(truoc))


class Giong(TG.Nen):
    def test_vao_loi_ngay_khuon_khac_nhu_cu(self):
        for khuon, dau in (("the_ke", TG.BA.load_profile()["lead_sec"]), ("v6", BS["cu"]["bua_dau"]["cau_1"])):
            t = self.chay(TG.tap(khuon=khuon))
            dau1 = t["segments"][0]["captions"][0]["words"][0]["start"]
            self.assertAlmostEqual(dau1, dau + .05, delta=.04)
            self.assertEqual(dau1 <= BS["the_ke"]["cau_1_toi_da"], khuon == "the_ke")


class Tron(TN.CoAmThanh):
    TIENG = dict(n="thẻ", sfx="sfx/v6/pop-small-out.wav", vol=.3, t=8.0)

    def tron(self, ten, **k):
        return TN.im(DV.tron, TN.FF, self.raw, self.d / f"{ten}.mp4", self.ep, self.giong, dict(dur=TN.DAI, music_cut=[], hit=None, cues=[self.TIENG], **k), **({"chi_tieng": True}))[0]

    def test_khong_bua_van_dung_muc(self):
        w = self.tron("khong_bua", khong_bua=True)
        self.assertEqual(TN.Q.xet(TN.Q.do(w, self.giong, *TN.im(TN.BE.loc_nhac, TN.FF, self.ep, self.giong, TN.DAI, [])[0], [])), [])
        self.assertAlmostEqual(TN.BE.measure_mean_db(TN.FF, w), TN.BE.measure_mean_db(TN.FF, self.raw), delta=12)

    def test_khuon_khac_thieu_bua_la_loi(self):
        with self.assertRaisesRegex(ValueError, "thiếu nhát búa"):
            self.tron("thieu")


class CongQaV6(TapGia):
    """qa_v6.chay với các phép đo giả: khuôn the_ke bỏ đúng cổng của cú và búa, thêm cổng riêng; khuôn khác vẫn đủ cổng"""
    def chay(self, k6, mix, vao=0.2):
        self.ghi(khuon=k6.get("khuon"))
        for n, x in (("k6_props", {"k6": k6}), ("k6_mix", mix), ("scene", {"beats": []}), ("timings", {}), ("lipsync", {"mouthCues": []})):
            (self.d / f"{n}.json").write_text(json.dumps(x), encoding="utf-8")
        hinh = dict(codec_type="video", width=1080, height=1920, pix_fmt="yuv420p", color_range="tv", color_space="bt709", color_primaries="bt709", color_transfer="bt709")
        import dem_hinh
        import qa_extra
        import qa_v38
        import run_qa
        tot, self.g = {"pass": True}, {}
        ds = [(qa_v6.active, "src_dir", self.d), (qa_v6.active, "pub_dir", self.d), (run_qa, "loudness", BS["video"]["do_to_lufs"]), (run_qa, "wer_gate", []), (run_qa, "pause_gate", {"pass": True, "too_short": []}),
              (run_qa, "luu_doan_nghe", []), (run_qa, "probe", {"streams": [hinh, dict(codec_type="audio", sample_rate="48000", channels=2)], "format": {"duration": "50"}}), (qa_v6, "muc_bua", tot), (qa_v6, "bua_to_nhat", tot),
              (qa_v6, "cap_mo", tot), (qa_v38, "g5b_lipsync", tot), (qa_v6.qa_nhac, "cong", tot), (qa_v6, "tu_dau_toi_loi", vao), (qa_safe, "kiem", {"cong": {}}), (dem_hinh, "cong", {"pass": True, "chi_tiet": "x"}),
              (qa_extra, "contact_1s", None), (AR, "fingerprint_from", {}), (AR, "check", {"pass": True, "fails": [], "rules": {}, "compared_with": []}), (AR, "write", None), (AR, "all_fingerprints", [])]
        with contextlib.ExitStack() as st, contextlib.redirect_stdout(io.StringIO()):
            for o, n, v in ds:
                self.g[n] = st.enter_context(mock.patch.object(o, n, return_value=v))
            st.enter_context(mock.patch.object(khuon6, "soat", return_value=[]))
            st.enter_context(mock.patch.object(khuon6, "so_la", return_value=[]))
            return qa_v6.chay(self.d / "x.mp4", self.f, self.d)

    def test_the_ke(self):
        r = self.chay(*ghep())
        self.assertTrue(r["passed"])
        for n in ("muc_bua", "bua_to_nhat", "cap_mo", "g5b_lipsync"):
            self.g[n].assert_not_called()
        self.assertEqual({k for k, g in r["gates"].items() if g.get("khong_do")}, {"G5b_lipsync", "V6_bua_to_nhat", "G5_beak_pairs"})
        for k in ("TK_khong_nhan_vat", "TK_vao_loi", "G6_format", "V6_luat_khuon", "G9_numbers", "G20_anti_repeat", "G7_loudness", "G23_nhac_va_giong", "G4_voice"):
            self.assertTrue(r["gates"][k]["blocking"], k)

    def test_cong_rieng_chan_that(self):
        self.assertFalse(self.chay(*ghep(), vao=0.9)["passed"])
        r = self.chay(*ghep(doi(1, nen_anh="mascot/pointing.png")))
        self.assertEqual((r["passed"], r["gates"]["TK_khong_nhan_vat"]["pass"]), (False, False))

    def test_khuon_khac_du_cong_cu(self):
        r = self.chay({"bua": {"dau": True}, "canh": []}, {"hit": 0.4, "dur": 50, "music_cut": []}, vao=0.92)
        for n in ("muc_bua", "cap_mo", "g5b_lipsync"):
            self.g[n].assert_called_once()
        self.assertTrue(r["passed"])
        self.assertIn("V6_bua_mo_man", r["gates"])
        self.assertFalse([k for k, g in r["gates"].items() if g.get("khong_do") or k.startswith("TK_")])


class CongQaSafe(unittest.TestCase):
    def test_quy_nen(self):
        import numpy as np
        px = np.zeros((2, 4, 4, 3), np.uint8)
        px[:, :2], px[:, 2:] = (255, 193, 69), (122, 24, 46)
        ra = qa_safe.quy_nen(px, "#FFC145")
        self.assertTrue((ra[:, :2] == np.array(qa_safe.GIAY)).all())
        self.assertTrue((ra[:, 2:] == px[:, 2:]).all())
        self.assertEqual(tuple(px[0, 0, 0]), (255, 193, 69))  # bản gốc còn nguyên cho S6

    @unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "cần Apple Vision")
    def test_nen_vang_va_phu_de_theo_khuc(self):
        """video giả nền vàng, câu dài hiện làm hai khúc: khai nen và khuc thì đo đúng, đáy có vật vẫn bị bắt"""
        from PIL import Image, ImageDraw, ImageFont
        chu = ["Thùng carton nặng quá phải đóng thêm", "xong xuôi mới điện khách kiểm phiếu"]
        phong = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 48)

        def dung(d, ten, day):
            for i, c in enumerate(chu):
                im = Image.new("RGB", (1080, 1920), (255, 193, 69))
                g = ImageDraw.Draw(im)
                for j in range(6):
                    g.rectangle((48 + j * 164, 285, 198 + j * 164, 1300), fill=((79, 123, 166), (95, 127, 72), (122, 24, 46))[j % 3])
                g.text((60, 1400), c, font=phong, fill=(31, 31, 31))
                if day:
                    g.rectangle((400, 1650, 700, 1850), fill=(60, 60, 60))
                im.save(d / f"{ten}{i}.png")
            out = d / f"{ten}.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", *[y for i in (0, 1) for y in ("-loop", "1", "-t", "3", "-r", "6", "-i", str(d / f"{ten}{i}.png"))], "-filter_complex", "concat=n=2", "-pix_fmt", "yuv420p", str(out)],
                           check=True, stdin=subprocess.DEVNULL)
            return out
        khuc = [dict(text=c, start=3.0 * i, end=3.0 * i + 3) for i, c in enumerate(chu)]
        v6 = dict(nen="#FFC145", khuc=khuc, khong_nhan_vat=True, tro=[], vung=dict(the=[285, 1310], phu_de=[1336, 1560]))
        beat = dict(id="b1", segment="than", start=0, end=6, caption=dict(text=" ".join(chu), start=0.0, end=6.0), cards=[])

        def kiem(f, d, **k):
            return qa_safe.kiem(f, dict(khuon="the_ke", durationSec=6, beats=[beat], sfx=[], v6={**v6, **k}), out=d / ("o" + "".join(k)) / f.stem)["cong"]
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            f = dung(d, "sach", False)
            r = kiem(f, d)
            self.assertTrue(r["S1"]["dat"], r["S1"])
            self.assertTrue(r["S7"]["dat"], r["S7"])
            self.assertEqual((r["S13"]["dat"], r["S14"]["dat"]), (None, None))
            self.assertFalse(kiem(f, d, khuc=None)["S7"]["dat"])  # không khai khúc thì so cả câu: báo thiếu chữ
            self.assertFalse(kiem(dung(d, "day", True), d)["S1"]["dat"])


class ChuKhuonTuIn(unittest.TestCase):
    """chữ khuôn tự in mà bài không khai: chỗ nào cũng đổi được, tắt được"""

    def cuoi(self, **k):
        k6, mix = ghep(doi(6, **k))
        return k6["canh"][-1], [x for x in K.soat(k6, mix) if "c7" in x]

    def test_canh_moi_tat_tung_chu(self):
        c, _ = self.cuoi()
        self.assertTrue(c["nhom"] and c["ghim"]["chu"])
        c, loi = self.cuoi(nhom="", nhan="", chu_may="", khung="Link nhóm ở bình luận", ghim=dict(luc="8:nhóm", chu=""))
        self.assertEqual((c["nhom"], c["ghim"]["chu"], loi), ("", "", []))
        self.assertEqual({"Link nhóm ở bình luận", "Vào nhóm", "hỏi thêm"}, {x for x in K.chu_canh(c) if x and not isinstance(x, float) and not x.replace(".", "").isdigit()})
        c, loi = self.cuoi(nhan="", khung="", ghim=dict(luc="8:nhóm", chu="Link nhóm ở bình luận"))
        self.assertEqual((c["ghim"]["chu"], loi), ("Link nhóm ở bình luận", []))

    def test_canh_moi_tat_het_thi_bao(self):
        with self.assertRaisesRegex(khuon6.LoiCanh, "thẻ trống"):
            self.cuoi(nhan="", khung="", ghim=dict(luc="8:nhóm", chu=""))

    def test_canh_moi_chu_dai_bi_bao(self):
        self.assertTrue(self.cuoi(nhan="", ghim=dict(luc="8:nhóm", chu="Đường dẫn vào nhóm của chúng mình nằm ngay dòng đầu phần bình luận dưới video"))[1])

    def test_nua(self):
        self.assertEqual(K._nua("Link nhóm ở bình luận"), "ở bình luận")
        self.assertEqual(K._nua("Link"), "Link")

    def test_ten_lon_doi_nhan(self):
        dai = {n: max((b for a, b in [(x, K.rong_chu(x, 58)) for x, _ in K._o_chu(ghep(doi(4, dia_chi="vi-du.example", **k))[0]["canh"][4])] if "vi-du" in a)) for n, k in (("goc", {}), ("doi", dict(nhan="Ứng dụng")), ("tat", dict(nhan="")))}
        self.assertLess(dai["tat"], dai["doi"])
        self.assertLess(dai["tat"], dai["goc"])

    def test_ten_kenh_dai_bi_bao(self):
        k6, mix = ghep()
        self.assertFalse([x for x in K.soat(k6, mix) if "tên kênh" in x])
        k6["kenh"]["ten"] = "Một cái tên kênh rất dài không thể nào đặt vừa một dòng nhỏ"
        self.assertTrue([x for x in K.soat(k6, mix) if "tên kênh" in x])

    def test_phu_de_khong_truot_xuong_day(self):
        """phụ đề hiện ra ở mọi khung, kể cả khung đầu và lúc nảy quá đà, không thấp hơn chỗ đứng: dưới đó là đáy sạch. Dấu của dòng trên cũng không chui vào dòng tên kênh"""
        src = (ROOT / "remotion-app/src/the_ke/TheKe.tsx").read_text(encoding="utf-8")
        nen = (ROOT / "remotion-app/src/khuon6/nen.tsx").read_text(encoding="utf-8")
        ham = lambda s, ten: re.search(rf"const {ten} = (.*?);(?: *//.*)?\n", s)[1].replace(": number", "")  # noqa: E731
        self.assertIn("translateY(${truotPhuDe(k).toFixed(1)}px)", src)
        nay = float(re.search(r"bo\(P\(s, c\.start - 0\.06, 0\.2\), ([\d.]+)\)", src)[1])
        js = f"const PD={json.dumps(BS['the_ke']['phu_de'])}, cl=(x)=>Math.max(0,Math.min(1,x)), bo={ham(nen, 'bo')}, f={ham(src, 'truotPhuDe')}; console.log(JSON.stringify([...Array(201).keys()].map(i=>f(bo(i/200,{nay})))))"
        y = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
        self.assertLessEqual(max(y), 0)
        self.assertEqual(y[-1], 0)
        p, ten = BS["the_ke"]["phu_de"], BS["the_ke"]["ten_kenh"]
        self.assertGreaterEqual(min(y), -p["truot"])
        dau = p["y"] + (p["h"] - 2 * 1.24 * p["co"]) / 2 - 15  # đo trên khung thật: dấu của Ấ, Ổ cao hơn mép dòng 15 px
        self.assertGreaterEqual(dau - 0.8 * p["truot"], ten["y"] + ten["h"] - 1)  # khung đầu tiên nhìn thấy được đã đi hơn 1/5 quãng

    def test_ten_kenh_nam_giua_the_va_phu_de(self):
        S = BS["the_ke"]
        self.assertGreaterEqual(S["ten_kenh"]["y"], S["vung"]["day"])
        self.assertLessEqual(S["ten_kenh"]["y"] + S["ten_kenh"]["h"], S["phu_de"]["y"] + 21)  # hai dòng phụ đề cao 174 px nằm giữa ô 216 px
        self.assertLess(S["ten_kenh"]["x"] + S["ten_kenh"]["w"], S["cot_nut"]["x"])
        self.assertIn("D.kenh.ten", (ROOT / "remotion-app/src/the_ke/TheKe.tsx").read_text(encoding="utf-8"))

    def test_chuyen_canh_chi_day_ngang(self):
        t = (ROOT / "remotion-app/src/the_ke/TheKe.tsx").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"\[(-?\d), (-?\d)\]", t.split("const HUONG")[1].split(";")[0]), [("-1", "0"), ("1", "0")])


class ConTro(ManHinh):
    """ảnh điện thoại không bao giờ có con trỏ chuột"""
    def lam(self, dia_chi="vidu.vn", **k):
        c = self.canh(x=0.1, y=0.1, w=0.2, h=0.1)
        c[3].update(dia_chi=dia_chi, **k)
        return ghep(c)[0]["canh"][3]

    def test_mac_dinh_la_cham(self):
        self.assertEqual(self.lam()["con_tro"], "cham")
        self.assertEqual(self.lam(con_tro="tat")["con_tro"], "tat")

    def test_chuot_tren_anh_doc_bi_chan(self):
        for x in ("chuot", "la"):
            with self.assertRaises(K.LoiCanh):
                self.lam(con_tro=x)

    def test_o_khoa_chi_cho_trang_web(self):
        self.assertTrue(self.lam()["o_khoa"])
        self.assertTrue(self.lam("vidu.vn/tro-giup")["o_khoa"])
        self.assertFalse(self.lam("Ứng dụng Ví Dụ")["o_khoa"])


class BaiDai(unittest.TestCase):
    def test_chin_muoi_giay_hai_ba_canh(self):
        kieu = [dict(kieu="anh_tran", anh=P + "a.jpg", dong=["Dán nhãn"]), dict(kieu="ten_lon", logo="logos/shopee.svg", ten="Mã phiếu", luc=0, anh=P + "b.jpg"),
                dict(kieu="buoc", o=[dict(chu="Cân"), dict(chu="Đo")], nen_anh=P + "c.jpg"), dict(kieu="hai_cot", nen_anh=P + "d.jpg", tieu_de="Ghi gì?", trai=dict(ten="Nên", mau="G", o=[dict(hinh="doc", chu="Cạnh")]), phai=dict(ten="Đừng", mau="A", o=[dict(hinh="warn", chu="Đoán")]))]
        loi = ["Bạn cân thùng rồi ghi số ra giấy cho người lấy hàng nhé."] * 22 + ["Bạn kẹt chỗ nào thì vào nhóm hỏi nhé."]
        canh = []
        for i in range(22):
            c = {**copy.deepcopy(kieu[i % 4]), "cau": i + 1}
            if c["kieu"] == "ten_lon":
                c["luc"] = f"S{i + 1}"
            canh.append(c)
        canh.append(dict(kieu="moi_nhom", cau=23, tieu_de=["Vào nhóm", "hỏi thêm"], ghim=dict(luc="23:nhóm"), mui=dict(luc="23:hỏi")))
        ep = {**EP, "segments": [dict(id="than", phrases=[dict(text=t) for t in loi])]}
        k6, mix = K.ghep(ep, {"canh": canh}, moc(loi))
        self.assertGreater(k6["dur"], 85)
        self.assertEqual(len(k6["canh"]), 23)
        self.assertEqual([x for x in K.soat(k6, mix) if not x.startswith("(nhắc)")], [])
        self.assertEqual(k6["canh"][-1]["het"], k6["dur"])
        self.assertAlmostEqual(k6["phu"][-1]["het"], k6["dur"], places=2)
        self.assertTrue(all(a["kieu"] != b["kieu"] and a["het"] == b["t"] and a["het"] - a["t"] > 1.5 for a, b in zip(k6["canh"], k6["canh"][1:])))


if __name__ == "__main__":
    unittest.main()
