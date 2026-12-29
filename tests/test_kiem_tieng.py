"""Máy mới tinh: thiếu nhạc, thiếu khoá API, thiếu gói hay mô hình thì báo rõ việc phải làm, trước khi tốn tiền; không chết giữa chừng.
Không gọi mạng, không tải gì, không nạp mô hình."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
os.environ.setdefault("VH_MODE", "edit")
import asr  # noqa: E402
import asset_tap  # noqa: E402
import build_audio as BA  # noqa: E402
import doi_model as DM  # noqa: E402
import khuon6 as K  # noqa: E402
import kho_nhac_gia as G  # noqa: E402
import kiem_tieng as KT  # noqa: E402
import make_episode as ME  # noqa: E402
import nhac  # noqa: E402

EP = {"schema": 2, "id": "zz_may_moi", "segments": [{"id": "s", "phrases": [{"text": "Một câu thử."}]}]}


class MayMoi(unittest.TestCase):
    """mặc định: máy trống hoàn toàn; từng test cho thêm món"""
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = Path(t.name)
        self.goi, self.mo_hinh, self.khoa = set(), set(), False
        env = {"VH_HOME": str(self.t), "VH_NHAC_DIR": str(self.t / "nhac"), "VH_CACHE_DIR": str(self.t / "cache"), "VH_OUT_ROOT": str(self.t / "out"), "VH_THU_LAI_CHO": "0"}
        for p in (mock.patch.dict(os.environ, env), mock.patch.object(KT, "co_goi", lambda x: x in self.goi), mock.patch.object(KT, "co_mo_hinh", lambda r, f: r in self.mo_hinh),
                  mock.patch.object(KT, "co_khoa_eleven", lambda: self.khoa)):
            p.start()
            self.addCleanup(p.stop)

    def du(self, *tru):
        self.goi = {"numpy", "scipy", "librosa", "soundfile", "mlx_whisper", "faster_whisper", "vieneu"} - set(tru)
        self.mo_hinh, self.khoa = {m for _, m, _ in KT.whisper()} | {KT.VIENEU[0]}, True

    def nhac_du(self):
        (self.t / "nhac").mkdir()
        p = G.kho(self.t / "nhac", *[(f"b{i}", kk, G.bai_nhac(3), [(0.0, 2.5)]) for i, kk in enumerate(K.doc_kho("nhac")["khong_khi"])])
        p.start()
        self.addCleanup(p.stop)

    def tinh(self, ten, ep=None):
        return next((tt, viec) for t, tt, viec in KT.soat(ep) if ten in t)

    def test_may_trong_bao_du_tung_mon_kem_lenh(self):
        with mock.patch("shutil.which", return_value=None):
            loi = "\n".join(KT.chan())
        for x in ("brew install ffmpeg", "pip install -r requirements.txt", "mlx_whisper", "faster_whisper", "vieneu", "scripts/nhac.py tai"):
            self.assertIn(x, loi)

    def test_may_du_thi_khong_chan(self):
        self.du()
        self.nhac_du()
        with redirect_stdout(io.StringIO()) as o, mock.patch("shutil.which", return_value="/x"):
            self.assertEqual((KT.chan(), KT.bang()), ([], 0))
        self.assertNotIn("THIẾU", o.getvalue())

    def test_thieu_khoa_chi_chan_khi_khong_con_giong_du_phong(self):
        self.du()
        self.khoa = False
        tt, viec = self.tinh("Quoc Thinh")
        self.assertEqual(tt, KT.NHAC_NHO)
        self.assertIn("secrets.env", viec)
        self.assertEqual(self.tinh("Hải Đăng")[0], KT.DU)
        self.goi.discard("vieneu")
        self.assertEqual(self.tinh("Hải Đăng")[0], KT.THIEU)
        self.khoa = True
        self.assertEqual(self.tinh("Hải Đăng")[0], KT.NHAC_NHO)  # còn giọng chính thì chỉ nhắc
        self.assertEqual(self.tinh("Hải Đăng", {**EP, "voice": "Hải Đăng"})[0], KT.THIEU)  # tập khai thẳng giọng này

    def test_thieu_mo_hinh_thi_may_tu_tai_khong_chan(self):
        self.du()
        self.mo_hinh = set()
        self.assertEqual({self.tinh(x)[0] for x in ("turbo", "medium", "Hải Đăng")}, {KT.TU_TAI})
        self.assertEqual(KT.chan(EP, nhac_nen=False), [])

    def test_nhac_chi_doi_bai_tap_dang_dung(self):
        self.du()
        self.nhac_du()
        (self.t / "nhac" / "b1.mp3").rename(self.t / "cat")
        dung = lambda f: self.tinh("nhạc", {**EP, "bgmFile": f, "bgmBatDau": 0.0})[0]  # noqa: E731
        self.assertEqual([dung("b0.mp3"), dung("b1.mp3"), self.tinh("nhạc", EP)[0]], [KT.NHAC_NHO, KT.THIEU, KT.THIEU])
        (self.t / "nhac" / "b1.mp3").write_bytes(b"hong")
        self.assertIn("sai sha256", self.tinh("nhạc")[1])

    def test_dung_truoc_khi_doc_va_truoc_khi_tai_hong(self):
        """thiếu gói nghe lại, hoặc tải mô hình không được: chưa gọi máy chủ giọng lần nào, lỗi thuộc loại build_episode biết báo"""
        f = self.t / "episode.json"
        f.write_text(json.dumps(EP), encoding="utf-8")
        self.du("mlx_whisper")
        hub = SimpleNamespace(snapshot_download=mock.Mock(side_effect=OSError("mất mạng")))
        with mock.patch.object(BA, "doc_eleven", side_effect=AssertionError("đã gọi giọng")), mock.patch.dict(sys.modules, {"huggingface_hub": hub}):
            for chu in ("thiếu gói mlx_whisper", "không tải được mô hình"):
                with self.assertRaises(DM.DungModel) as e, redirect_stdout(io.StringIO()):
                    BA.build_audio_pack(f, self.t, self.t, self.t)
                self.assertIn(chu, str(e.exception))
                self.du()
                self.mo_hinh = set()
        self.assertEqual(hub.snapshot_download.call_count, 2)

    def test_nap_giong_du_phong_hong_thi_noi_phai_lam_gi(self):
        for goi, chu in ((set(), "pip install"), ({"vieneu"}, "--tai")):
            self.goi = goi
            v = BA.Voice("Hải Đăng", 1.0, self.t / "v", False, "medium")
            with mock.patch.dict(sys.modules, {"vieneu": None}), self.assertRaises(DM.DungModel) as e, redirect_stdout(io.StringIO()):
                v.doc("a", self.t / "a.wav")
            self.assertIn(chu, str(e.exception))

    def test_nghe_lai_hong_thi_noi_phai_lam_gi(self):
        import numpy as np
        with mock.patch.dict(sys.modules, {"mlx_whisper": None, "faster_whisper": None}), mock.patch("vh_cache.get", return_value=None), redirect_stdout(io.StringIO()):
            with self.assertRaises(DM.DungModel) as e:
                asr.transcribe(np.zeros(1600, np.float32))
        self.assertIn("--tai", str(e.exception))

    def test_luong_dung_truoc_buoc_asset(self):
        f = self.t / "episode.json"
        f.write_text(json.dumps(EP), encoding="utf-8")
        r = SimpleNamespace(ep_json=f, v6=True, no_fix=False, s={})
        with mock.patch.object(ME, "stop", side_effect=SystemExit) as st, mock.patch.object(ME, "asset_step") as buoc, mock.patch.object(ME, "canh_ghep_duoc"):
            self.assertRaises(SystemExit, ME.stills_and_dry, r, [1, 1])
            buoc.assert_not_called()
            self.assertIn("scripts/nhac.py tai", st.call_args[0][2])
            self.du()
            self.nhac_du()
            ME.stills_and_dry(r, [1, 1])
            buoc.assert_called_once()

    def test_lam_giong_truoc_thieu_nhac_thi_thoat_gon(self):
        """lệnh build_audio.py chạy riêng (make_batch): thiếu nhạc thì một dòng [STOP], không phải cả trang lỗi"""
        f = self.t / "episode.json"
        f.write_text(json.dumps(EP), encoding="utf-8")
        with mock.patch.object(BA, "build_audio_pack", side_effect=nhac.LoiNhac("thiếu file nhạc x")), mock.patch.object(sys, "argv", ["x", str(f), "--out-dir", str(self.t)]):
            with self.assertRaises(SystemExit) as e:
                BA.main()
        self.assertEqual(str(e.exception), "[STOP] thiếu file nhạc x")

    def test_tai_can_vh_mode_run(self):
        with mock.patch.object(sys, "argv", ["x", "--tai"]), mock.patch.dict(os.environ, {"VH_MODE": "edit"}), self.assertRaises(SystemExit) as e:
            KT.main()
        self.assertIn("VH_MODE=run", str(e.exception))


class AssetThieuNhac(unittest.TestCase):
    def test_thieu_file_khong_goi_nguoi_viet_sua_canh(self):
        """mã 3 = gọi Opus sửa canh.json; thiếu mp3 trên máy thì phải là mã khác"""
        ma = (ROOT / "scripts/asset_tap.py").read_text(encoding="utf-8")
        doan = ma[ma.index("nhac.tep(b)"):]
        self.assertIn("return 1", doan[:doan.index("ghi_to(")])


if __name__ == "__main__":
    unittest.main()
