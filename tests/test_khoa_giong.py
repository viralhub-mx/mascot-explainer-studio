"""Cả máy mỗi lúc chỉ 1 tiến trình ôm VieNeu (Sếp duyệt 24/12/2026, máy 16 GB): khoá lấy TRƯỚC khi nạp mô hình, nhả khi mô hình
đã ra khỏi RAM; lấy lồng không treo; tiến trình chết thì tiến trình sau vào được. Mô hình giả, thư mục khoá tạm, không gọi mạng / AI."""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SC = ROOT / "scripts"
sys.path.insert(0, str(SC))
import build_audio as BA  # noqa: E402
import proc_slot  # noqa: E402

# mô hình giả: ghi giờ nạp / giờ hết dùng ra file; file "song.<pid>" = tiến trình này đang ôm mô hình
VIENEU_GIA = '''
import os, time, wave
from pathlib import Path
SO = Path(os.environ["SO_GIA"])
def ghi(x):
    with open(SO, "a") as f: f.write(f"{x} {os.getpid()} {time.time()}\\n")
class Vieneu:
    def __init__(self): ghi("nap"); time.sleep(0.2)
    def infer(self, chu, voice=None): time.sleep(0.2); ghi("doc"); return b"\\0\\0" * 4800
    def save(self, wav, ra):
        with wave.open(str(ra), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(wav)
    def close(self): ghi("dong")
'''
WHISPER_GIA = '''
import vieneu
class _S: text = "một hai"
class WhisperModel:
    def __init__(self, *a, **k): vieneu.ghi("nap_whisper")
    def transcribe(self, *a, **k): return [_S()], None
'''
DAU = f"import sys, time; sys.path.insert(0, {str(SC)!r})\n"
VOICE = DAU + '''
from pathlib import Path
import build_audio as BA
vx = BA.Voice("x", 1.0, Path(sys.argv[1]), False, "medium")
'''
# bản code cũ (trước PR này): cả khâu giọng giữ "voice", từng lượt đọc giữ "tts", không biết giu_giong
CODE_CU = '''
import fcntl, sys, time, os
from vieneu import Vieneu, ghi
def khoa(ten):
    fh = open(os.path.join(os.environ["VH_HOME"], "locks", ten + ".0.lock"), "a+"); fcntl.flock(fh, fcntl.LOCK_EX); return fh
v = khoa("voice"); t = khoa("tts"); m = Vieneu(); m.infer("a"); t.close(); time.sleep(0.2); t = khoa("tts"); m.infer("b"); ghi("dong")
'''


class NenTam(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = Path(t.name)
        (self.t / "locks").mkdir()
        (self.t / "gia").mkdir()
        (self.t / "gia" / "vieneu.py").write_text(VIENEU_GIA, encoding="utf-8")
        (self.t / "gia" / "faster_whisper.py").write_text(WHISPER_GIA, encoding="utf-8")
        self.so = self.t / "so.txt"
        self.env = {**os.environ, "VH_HOME": str(self.t), "SO_GIA": str(self.so), "PYTHONPATH": str(self.t / "gia"), "PYTHONUNBUFFERED": "1"}

    def chay(self, code: str, ten: str = "a"):
        p = subprocess.Popen([sys.executable, "-c", code, str(self.t / ten)], env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.addCleanup(p.stdout.close)
        self.addCleanup(lambda: p.poll() is None and p.kill())
        return p

    def su_kien(self) -> list:
        if not self.so.exists():
            return []
        return [(a, int(b), float(c)) for a, b, c in (x.split() for x in self.so.read_text().splitlines())]

    def doi(self, dk, giay=40):
        het = time.time() + giay
        while not dk():
            self.assertLess(time.time(), het, "chờ quá lâu")
            time.sleep(0.05)

    def cao_nhat(self) -> int:
        """số tiến trình cùng ôm mô hình, từ lúc nạp tới lần cuối nó còn dùng mô hình"""
        k = {}
        for _, pid, t in self.su_kien():
            a, b = k.get(pid, (t, t))
            k[pid] = (min(a, t), max(b, t))
        return max(sum(a <= x <= b for a, b in k.values()) for x, _ in k.values())


class NhieuTienTrinh(NenTam):
    def xong(self, ps, so_nap):
        ra = [p.communicate(timeout=90)[0] for p in ps]
        self.assertEqual([p.returncode for p in ps], [0] * len(ps), ra)
        self.assertEqual(sum(x[0] == "nap" for x in self.su_kien()), so_nap)
        self.assertEqual(self.cao_nhat(), 1, self.su_kien())
        return ra

    def test_3_script_dung_voice_truc_tiep(self):
        code = VOICE + "vx.synth('a', 0, 0); time.sleep(0.3); vx.synth('b', 0, 0)\n"
        ra = self.xong([self.chay(code, f"c{i}") for i in range(3)], 3)
        self.assertGreaterEqual(sum("[SLOT] voice: đủ 1 chỗ đang chạy — chờ" in x for x in ra), 2)

    def test_voice_whole_pron_test_va_code_cu(self):
        whole = VOICE + "vx.whole('a', 0); time.sleep(0.3); vx.whole('b', 0)\n"
        pron = DAU + "import pron_test; sys.argv = ['pron_test.py', 'một hai', '--takes', '1']; pron_test.main()\n"
        self.xong([self.chay(whole, "w"), self.chay(pron), self.chay(CODE_CU)], 3)

    def test_giet_tien_trinh_dang_giu_thi_tien_trinh_sau_vao(self):
        a = self.chay(VOICE + "vx.synth('a', 0, 0); time.sleep(120)\n", "a")
        self.doi(lambda: any(x[0] == "doc" for x in self.su_kien()))
        b = self.chay(VOICE + "print('san', flush=True); vx.synth('a', 0, 0)\n", "b")
        self.assertEqual(b.stdout.readline().strip(), "san")
        self.assertIn("chờ", b.stdout.readline())
        time.sleep(0.5)
        self.assertEqual({x[1] for x in self.su_kien()}, {a.pid})  # b chưa nạp gì
        a.send_signal(signal.SIGKILL)
        a.wait(timeout=10)
        b.communicate(timeout=60)
        self.assertEqual(b.returncode, 0)
        self.assertIn(("nap", b.pid), [x[:2] for x in self.su_kien()])


class ThieuVhHome(NenTam):
    """phiên Orca không đặt VH_HOME: vẫn phải dùng thư mục khoá chung của máy, không rơi vào outputs/ riêng từng workspace"""

    def repo(self, ten: str, chung: Path) -> Path:
        """bản sao repo ở thư mục khác, máy đã nhớ thư mục chung (không chạm khoá thật)"""
        d = self.t / ten / "scripts"
        d.mkdir(parents=True)
        shutil.copy2(SC / "proc_slot.py", d)
        shutil.copy2(SC / "vh_paths.py", d)
        nho = self.t / "nha" / ".config" / "mascot-explainer" / "vh_home"
        nho.parent.mkdir(parents=True, exist_ok=True)
        nho.write_text(f"{chung}\n", encoding="utf-8")
        return d

    def chay_repo(self, d: Path, code: str, **them):
        env = {k: v for k, v in self.env.items() if k not in ("VH_HOME", "VH_JOB_DIR", "VH_CACHE_DIR")} | {"HOME": str(self.t / "nha")} | them
        return subprocess.Popen([sys.executable, "-c", f"import sys, time; sys.path.insert(0, {str(d)!r})\n" + code], env=env, stdout=subprocess.PIPE, text=True)

    def test_hai_repo_mot_ben_thieu_vh_home_van_chan_nhau(self):
        a, b = self.repo("ra", self.t), self.repo("rb", self.t)
        for ten, env2 in (("voice", {}), ("voice", {"VH_HOME": ""}), ("render", {}), ("neon", {})):
            code = (f"from proc_slot import slot\nwith slot({ten!r}, 1, poll=0.05):\n"
                    "    x = time.time(); time.sleep(0.6); y = time.time()\nprint(x, y)\n")
            ps = [self.chay_repo(a, code, VH_HOME=str(self.t)), self.chay_repo(b, code, **env2)]
            ra = [p.communicate(timeout=30)[0] for p in ps]
            (_, y1), (x2, _) = sorted(tuple(map(float, r.splitlines()[-1].split())) for r in ra)
            self.assertGreaterEqual(x2, y1, ten)
            self.assertTrue(any("chờ" in r for r in ra), ra)
        self.assertFalse((self.t / "rb" / "outputs").exists())

    def test_may_khong_co_thu_muc_chung_thi_nhu_cu(self):
        d = self.repo("rc", self.t / "khong_co")
        (self.t / "nha" / ".config" / "mascot-explainer" / "vh_home").unlink()  # máy chưa nhớ chỗ nào, cũng chưa có thư mục mặc định
        ra = self.chay_repo(d, "from proc_slot import lock_dir; print(lock_dir())\n").communicate(timeout=30)[0].strip()
        self.assertEqual(Path(ra).resolve(), (self.t / "rc" / "outputs" / "_cache" / "locks").resolve())


class TrongMotTienTrinh(NenTam):
    def setUp(self):
        super().setUp()
        for p in (mock.patch.dict(os.environ, self.env), mock.patch("kiem_tieng.soat", return_value=[]), mock.patch("kiem_tieng.tai_whisper", return_value=[])):
            p.start()
            self.addCleanup(p.stop)

    def ranh(self, ten: str) -> bool:
        """tiến trình KHÁC có lấy được khoá này ngay không"""
        code = ("import fcntl,sys\ntry: fcntl.flock(open(sys.argv[1],'a+'), fcntl.LOCK_EX|fcntl.LOCK_NB)\nexcept BlockingIOError: sys.exit(3)\n")
        return subprocess.run([sys.executable, "-c", code, str(self.t / "locks" / f"{ten}.0.lock")]).returncode == 0

    def trong_luong(self, *viec):
        loi = []

        def lam(f):
            try:
                f()
            except BaseException as e:  # noqa: BLE001
                loi.append(e)
        ts = [threading.Thread(target=lam, args=(f,), daemon=True) for f in viec]
        for t in ts:
            t.start()
        for t in ts:
            t.join(20)
        self.assertFalse(any(t.is_alive() for t in ts), "treo")
        self.assertEqual(loi, [])

    def test_long_khoa_nhieu_luong_khong_treo(self):
        def long():
            for _ in range(20):
                with proc_slot.slot("voice", 1):
                    proc_slot.giu_giong()
                    with proc_slot.slot("tts"), proc_slot.slot("voice"):
                        assert not proc_slot._GIONG["voice"].dem < 3
                    proc_slot.nha_giong()
        self.trong_luong(*[long] * 4)
        self.assertEqual([g.dem for g in proc_slot._GIONG.values()], [0, 0])
        self.assertTrue(self.ranh("voice") and self.ranh("tts"))

    def test_nha_o_luot_cuoi(self):
        with proc_slot.slot("voice", 1):
            proc_slot.giu_giong()
            proc_slot.nha_giong()
            self.assertFalse(self.ranh("voice"))
            self.assertTrue(self.ranh("tts"))
        self.assertTrue(self.ranh("voice"))

    def test_khoa_khac_van_dem_tung_luot_goi(self):
        """"neon" / "render" không đổi: 2 luồng cùng tiến trình vẫn chiếm 2 chỗ"""
        cho = []
        with proc_slot.slot("neon", 2) as a, proc_slot.slot("neon", 2) as b:
            cho += [a, b]
        self.assertEqual(sorted(cho), [0, 1])

    def gia(self):
        """Vieneu giả ngay trong tiến trình test"""
        ghi = []

        class V:
            def __init__(s):
                ghi.append(("nap", self.ranh("voice"), self.ranh("tts")))

            def infer(s, chu, voice=None):
                return chu

            def save(s, wav, ra):
                Path(ra).write_bytes(b"x")

            def close(s):
                ghi.append(("dong", self.ranh("voice"), self.ranh("tts")))
        return ghi, mock.patch.dict(sys.modules, {"vieneu": mock.Mock(Vieneu=V)})

    def tap(self) -> Path:
        p = self.t / "episode.json"
        p.write_text(json.dumps({"id": "mau", "segments": [{"id": "s1", "phrases": [{"text": "Một câu thử."}]}]}), encoding="utf-8")
        return p

    def eleven(self, kq):
        """giọng chính trả `kq` (None = không gọi được, sang giọng dự phòng); lúc gọi thì khoá máy phải đang rảnh"""
        def doc(*a):
            self.assertTrue(self.ranh("voice") and self.ranh("tts"))
            return kq
        return mock.patch.object(BA, "doc_eleven", doc)

    def test_giong_chinh_khong_can_khoa(self):
        """tập khác đang ôm VieNeu: tập đọc bằng Quoc Thinh vẫn chạy, không đứng chờ"""
        a = self.chay(VOICE + "vx.synth('a', 0, 0); time.sleep(120)\n")
        self.doi(lambda: any(x[0] == "doc" for x in self.su_kien()))
        with mock.patch.object(BA, "doc_eleven", lambda *k: {"cau": []}), mock.patch.object(BA, "_build_audio_pack", lambda *k, ca_bai, **h: ca_bai):
            self.trong_luong(lambda: self.assertEqual(BA.build_audio_pack(self.tap(), Path("s"), Path("p"), Path("w")), {"cau": []}))
        self.assertIsNone(a.poll())
        self.assertFalse(self.ranh("voice"))

    def test_build_audio_pack_khoa_truoc_khi_nap_va_dong_ca_khi_loi(self):
        for loi in (False, True):
            ghi, m = self.gia()

            def trong(*a, mo, **k):
                vx = BA.Voice("x", 1.0, self.t / f"p{loi}", False, "medium")
                mo.append(vx)
                from concurrent.futures import ThreadPoolExecutor
                vx.pool = ThreadPoolExecutor(max_workers=1)
                f = [vx.pool.submit(vx.synth, f"câu {i}", 0, 0) for i in range(3)]
                f[0].result()
                if loi:
                    raise RuntimeError("hỏng")
                return {"ok": 1}
            with m, self.eleven(None), mock.patch.object(BA, "_build_audio_pack", trong), mock.patch.object(BA.Voice, "process"):
                goi = lambda: BA.build_audio_pack(self.tap(), Path("s"), Path("p"), Path("w"))  # noqa: E731
                if loi:
                    self.assertRaises(RuntimeError, goi)
                else:
                    self.trong_luong(goi)
            self.assertEqual(ghi, [("nap", False, False), ("dong", False, False)])
            self.assertTrue(self.ranh("voice") and self.ranh("tts"))

    def test_nap_hong_thi_nha_khoa_va_dong_goi_lai_duoc(self):
        vx = BA.Voice("x", 1.0, self.t / "h", False, "medium")
        with mock.patch.dict(sys.modules, {"vieneu": mock.Mock(Vieneu=mock.Mock(side_effect=RuntimeError("hỏng")))}):
            self.assertRaises(RuntimeError, lambda: vx.tts)
        self.assertTrue(self.ranh("voice") and self.ranh("tts"))
        ghi, m = self.gia()
        with m:
            self.assertIsNotNone(vx.tts)
            vx.dong()
            vx.dong()
            self.assertIsNotNone(vx.tts)  # đọc tiếp sau khi đóng: tự khoá và nạp lại
            self.assertFalse(self.ranh("voice"))
            vx.dong()
        self.assertEqual([x[0] for x in ghi], ["nap", "dong", "nap", "dong"])
        self.assertTrue(self.ranh("voice") and self.ranh("tts"))


class MoiChoNapDeuKhoa(unittest.TestCase):
    def test_khong_co_cho_nao_nap_vieneu_ma_quen_khoa(self):
        co = {f.name for f in SC.rglob("*.py") if "import Vieneu" in f.read_text(encoding="utf-8")}
        self.assertEqual(co, {"build_audio.py", "pron_test.py"}, "script mới nạp VieNeu: gọi proc_slot.giu_giong() trước rồi thêm vào đây")
        for f in co:
            ma = (SC / f).read_text(encoding="utf-8")
            self.assertLess(ma.index("giu_giong()  #"), ma.index("import Vieneu"), f)


if __name__ == "__main__":
    unittest.main()
