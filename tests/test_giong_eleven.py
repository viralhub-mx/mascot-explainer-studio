"""Giọng chính Quoc Thinh (ElevenLabs), máy chủ GIẢ chạy ngay trong test: không gọi mạng, không tốn credit, không nạp VieNeu hay Whisper. Lời bịa."""
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from socketserver import TCPServer  # HTTPServer tra ngược tên miền lúc mở cổng, có máy chờ hơn 30 giây
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("VH_MODE", "edit")
import bang_so  # noqa: E402
import build_audio as BA  # noqa: E402
import doi_model as DM  # noqa: E402
import giong_eleven as GE  # noqa: E402

KHOA_GIA = "khoa-gia-khong-duoc-lo"
SR, TIENG, NGHI = 44100, 0.23, 0.25  # giọng giả: mỗi chữ 0,23 giây (dưới trần 5,2 tiếng/giây), giữa hai câu lặng 0,25 giây (trước khi tăng tốc)
LOI = [["Quầy bánh của mình đông khách nhất phố hôm qua.", "Vậy mà tối về, hộp tiền của mình trống trơn."],
       ["Cả quầy không có lấy một tấm bảng giá.", "Khách cứ tưởng cả khay là bánh cho không."],
       ["Vào nhóm ở bình luận, kể mình nghe với nhé."]]
CAU = [t for s in LOI for t in s]


def tap(**them):
    return {"schema": 2, "id": "zz_giong", "bgmFile": "x.mp3", "segments": [{"id": f"s{i}", "phrases": [{"text": t} for t in s]} for i, s in enumerate(LOI)], **them}


def doc_gia(loi):
    """(mp3, alignment) đọc đúng `loi`: mỗi chữ một tiếng bíp, sau dấu chấm có quãng lặng"""
    x, dau, cuoi, t = [np.zeros(int(.1 * SR))], [], [], .1
    for i, w in enumerate(loi.split(" ")):
        n = int(TIENG * SR)
        x.append(.3 * np.sin(2 * np.pi * (180 + 20 * (i % 5)) * np.arange(n) / SR))
        m = sum(c.isalnum() for c in w)
        for q, c in enumerate(w):  # dấu câu không chiếm giờ
            j = sum(z.isalnum() for z in w[:q])
            dau.append(t + TIENG * j / m)
            cuoi.append(t + TIENG * (j + c.isalnum()) / m)
        t += TIENG
        nghi = NGHI if w.endswith(".") else 0
        x.append(np.zeros(int(nghi * SR)))
        dau.append(t)
        t += nghi
        cuoi.append(t)  # dấu cách ôm trọn quãng nghỉ
    p = subprocess.run([BA.find_ffmpeg(), "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-b:a", "128k", "-f", "mp3", "-"],
                       input=np.concatenate(x).astype(np.float32).tobytes(), stdout=subprocess.PIPE, check=True)
    return p.stdout, {"characters": list(loi), "character_start_times_seconds": dau[:-1], "character_end_times_seconds": cuoi[:-1]}


class MayChu:
    """máy chủ giả; kich_ban = việc làm ở từng lượt gọi: "ok", mã lỗi HTTP (kèm thân), "dut" (đứt kết nối), "khong_moc" """

    def __init__(self):
        self.kich_ban, self.nhan = [], []
        ngoai = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                than = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                ngoai.nhan.append((self.path, self.headers.get("xi-api-key"), than))
                v = ngoai.kich_ban.pop(0) if ngoai.kich_ban else "ok"
                if v == "dut":
                    self.connection.close()
                    return
                if isinstance(v, tuple):
                    self.tra(v[0], {"detail": {"code": v[1], "message": f"khoá {self.headers.get('xi-api-key')}"}})
                    return
                mp3, al = doc_gia(than["text"])
                self.tra(200, {"audio_base64": base64.b64encode(mp3).decode(), "alignment": None if v == "khong_moc" else al}, {"character-cost": "123", "request-id": "rq1"})

            def tra(self, ma, d, dau=None):
                b = json.dumps(d).encode()
                self.send_response(ma)
                for k, x in {**(dau or {}), "Content-Length": str(len(b))}.items():
                    self.send_header(k, x)
                self.end_headers()
                self.wfile.write(b)

            def log_message(self, *a):
                pass
        self.s = TCPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.s.server_address[1]}"

    def dong(self):
        self.s.shutdown()
        self.s.server_close()


class Nen(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        self.may = MayChu()
        self.addCleanup(self.may.dong)
        self.sai = {}  # lượt đọc -> chữ máy nghe sai ở câu đầu
        env = {"VH_OUT_ROOT": str(self.d / "out"), "VH_CACHE_DIR": str(self.d / "cache"), "VH_HOME": str(self.d), "VH_THU_LAI_CHO": "0", "VH_ELEVEN_URL": self.may.url, GE.KHOA: KHOA_GIA}
        for p in (mock.patch.dict(os.environ, env), mock.patch.object(BA, "flow_check", self.nghe_cau), mock.patch.object(BA, "music_flow", return_value=([], 1)),
                  mock.patch("kiem_tieng.soat", return_value=[]), mock.patch("kiem_tieng.tai_whisper", return_value=[]),  # máy chạy test có thể thiếu mô hình thật
                  mock.patch.object(BA, "set_music_bed"), mock.patch.object(BA.nhac, "chuan_bi"), mock.patch.object(BA.nhac, "cat", side_effect=self.nhac_gia), mock.patch("asr.transcribe", self.nghe_ca),
                  mock.patch.object(BA.Voice, "tts", mock.PropertyMock(side_effect=AssertionError("không được nạp VieNeu")))):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("VH_JOB_DIR", None)
        os.environ.pop("VH_ACTIVE_EP", None)

    def nhac_gia(self, *a):
        f = self.d / "nhac.wav"
        if not f.exists():
            BA.make_silence(BA.find_ffmpeg(), f, 5)
        return f

    def nghe_ca(self, pcm, *a):  # Whisper giả nghe cả bài: đúng mốc thật của giọng giả sau khi tăng tốc
        _, al = doc_gia(" ".join(CAU))
        ra = GE.moc_tu_api(al, " ".join(CAU), CAU, 1.1)
        return {"text": " ".join(CAU), "words": [list(w) for c in ra for w in c]}

    def nghe_cau(self, ffmpeg, wav, text, keys, pron):
        luot = int(Path(wav).parent.name.rsplit("_", 1)[-1]) if "eleven_" in str(wav) else -1
        both = self.sai.get(luot, []) if text == CAU[0] else []
        ws = text.split()
        dai = BA.get_duration(ffmpeg, Path(wav))
        return {"hyp": text, "words": [[w, dai * i / len(ws), dai * (i + 1) / len(ws)] for i, w in enumerate(ws)], "hyp2": "", "wer": 0.0, "wer2": 0.0, "cer": 0.0, "miss": [], "miss2": [],
                "wrong": both, "wrong2": both, "both": both, "asr_calls": 1}

    def chay(self, ep=None, **kw):
        f = self.d / "episode.json"
        f.write_text(json.dumps(ep or tap()), encoding="utf-8")
        t = BA.build_audio_pack(f, self.d / "s", self.d / "p", self.d / "w", **kw)
        self.bao = json.loads((self.d / "w" / "voice_report.json").read_text(encoding="utf-8"))
        return t

    @property
    def so(self):
        return DM.so_tap("zz_giong")


class DocCaBai(Nen):
    def test_moi_khuon_mot_luot_du_moc(self):
        for khuon in (None, "v5", "v6", "cu_ke", "cu_ga"):
            with self.subTest(khuon=khuon):
                t = self.chay(tap(**({"khuon": khuon} if khuon else {})))
                caps = [c for s in t["segments"] for c in s["captions"]]
                self.assertEqual([c["text"] for c in caps], CAU)
                dau = bang_so.BS["cu"]["bua_dau"]["cau_1"] if khuon in bang_so.HO_V6 else BA.load_profile()["lead_sec"]
                self.assertAlmostEqual(caps[0]["words"][0]["start"], dau + .05, delta=.04)  # búa mở màn: câu 1 vào đúng chỗ
                # mốc phải khớp với chính file tiếng cuối: có tiếng trong câu, lặng giữa hai câu
                pcm = BA.pcm16k(BA.find_ffmpeg(), self.d / "p" / "voice.mp3")
                to = lambda a, b: float(np.sqrt(np.mean(pcm[int(a * 16000):int(b * 16000)] ** 2)))  # noqa: E731
                for c in caps:
                    self.assertAlmostEqual(c["words"][-1]["end"] - c["words"][0]["start"], len(c["text"].split()) * TIENG / 1.1, delta=.03)
                    self.assertGreater(to(c["words"][0]["start"] + .03, c["words"][-1]["end"] - .03), .02)
                for a, b in zip(caps, caps[1:]):
                    self.assertLess(to(a["words"][-1]["end"] + .05, b["words"][0]["start"] - .05), .005)
                g = bang_so.BS["giong"]
                nghi = [b["words"][0]["start"] - a["words"][-1]["end"] for a, b in zip(caps, caps[1:])]
                self.assertAlmostEqual(nghi[0], NGHI / 1.1, delta=.04)  # trong mục: giữ nguyên chỗ nghỉ của người đọc
                self.assertAlmostEqual(nghi[1], g["nghi_sang_muc"], delta=.04)  # sang mục: chèn lặng cho đủ khuôn cần
                self.assertLess(abs(BA.get_duration(BA.find_ffmpeg(), self.d / "p" / "voice.mp3") - t["totalDuration"]), .05)
        self.assertEqual(len(self.may.nhan), 1)  # cùng lời: năm khuôn chỉ trả tiền một lượt
        duong, khoa, than = self.may.nhan[0]
        self.assertEqual(duong, "/v1/text-to-speech/BGS4eoyHvZl8Q64iv09T/with-timestamps?output_format=mp3_44100_128")
        self.assertEqual((khoa, than), (KHOA_GIA, {"text": " ".join(CAU), "model_id": "eleven_v4"}))  # không gửi voice_settings
        g = self.bao["summary"]["giong"]
        self.assertEqual((g["ten"], g["du_phong"], g["credit"], g["nguon_moc"]), ("Quoc Thinh", False, 123, "elevenlabs"))
        self.assertTrue(json.loads((self.d / "s" / "lipsync.json").read_text())["mouthCues"])

    def test_nghi_cho_nhat_bua_cua_tap_cu(self):
        ep = tap(khuon="v6")
        ep["segments"][0]["phrases"][1]["goBua"] = True
        caps = [c for s in self.chay(ep)["segments"] for c in s["captions"]]
        self.assertAlmostEqual(caps[2]["words"][0]["start"] - caps[1]["words"][-1]["end"], bang_so.BS["giong"]["nghi_go_bua"], delta=.04)

    def test_khong_co_moc_thi_dung_whisper(self):
        self.may.kich_ban = ["khong_moc"]
        self.chay()
        self.assertEqual(self.bao["summary"]["giong"]["nguon_moc"], "whisper")

    def test_moc_lech_nhieu_thi_dung_whisper(self):
        goc = GE.moc_tu_api
        with mock.patch.object(GE, "moc_tu_api", lambda *a: [[(w, s + 1, e + 1) for w, s, e in c] for c in goc(*a)]), \
                mock.patch.object(self, "nghe_ca", self.nghe_ca), mock.patch("asr.transcribe", lambda pcm, *a: {"text": "", "words": [list(w) for c in goc(doc_gia(" ".join(CAU))[1], " ".join(CAU), CAU, 1.1) for w in c]}):
            self.chay()
        g = self.bao["summary"]["giong"]
        self.assertEqual(g["nguon_moc"], "whisper")
        self.assertAlmostEqual(g["lech_moc_giay"], 1, delta=.05)

    def test_chu_rieng_cho_eleven(self):
        ep = tap()
        ep["segments"][0]["phrases"][0].update(ttsText="chữ cho VieNeu", ttsEleven="Quầy bánh của mình đông khách nhất phố bữa qua.")
        self.chay(ep)
        self.assertTrue(self.may.nhan[0][2]["text"].startswith("Quầy bánh của mình đông khách nhất phố bữa qua. Vậy mà"))


class DocMotLuot(Nen):
    """Sếp chốt 28/12/2026: Quoc Thinh đọc một lượt là dùng. Máy chép lệch chữ chỉ ghi lại; bản đọc hỏng thật thì vẫn dừng"""

    def dung(self, chu, so_lan_goi=1):
        for _ in range(2):  # chạy lại cũng không tự trả tiền thêm
            with self.assertRaises(GE.GiongTruot) as e:
                self.chay()
            self.assertIn(chu, str(e.exception))
            self.assertEqual(len(self.may.nhan), so_lan_goi)
        self.assertFalse([x for x in self.so.doc() if x["viec"] == "chuyen"])  # không đổi giọng
        self.assertIn("123 cho 1 lượt", "\n".join(GE.bao_cao_md(self.so, None)))  # dừng giữa chừng vẫn báo credit

    def thieu(self, *mat, chep=None):
        """giọng bỏ hẳn các câu `mat`: cả tiếng lẫn bản chép đều không có. chep: chữ máy chép ra khi nghe riêng một đoạn"""
        con = " ".join(t for i, t in enumerate(CAU) if i not in mat)
        mp3, al = doc_gia(con)
        moc = [list(w) for c in GE.moc_tu_api(al, con, [con], 1.1) for w in c]
        dai = len(BA.pcm16k(BA.find_ffmpeg(), self._ghi(mp3))) / 1.1

        def nghe(pcm, *a):
            if len(pcm) > .9 * dai:
                return {"text": con, "words": moc}
            return {"text": "", "words": [[w, .1 * i, .1 * i + .1] for i, w in enumerate((chep or "").split())]}
        for p in (mock.patch(f"{__name__}.doc_gia", lambda loi: (mp3, None)), mock.patch("asr.transcribe", nghe)):
            p.start()
            self.addCleanup(p.stop)

    def _ghi(self, mp3):
        f = self.d / "goc.mp3"
        f.write_bytes(mp3)
        return f

    def test_chep_lech_chu_thi_qua(self):
        self.sai = {0: ["quầy"]}
        with mock.patch.object(BA, "music_flow", side_effect=AssertionError("không nghe thử trên nền nhạc")):
            self.chay()
        self.assertEqual(len(self.may.nhan), 1)
        g = self.bao["summary"]["giong"]
        self.assertEqual((g["ten"], g["luot"], g["credit"], g["chep_lech"]), ("Quoc Thinh", 1, 123, [{"cau": 1, "chu": ["quầy"]}]))
        self.assertEqual((self.bao["phrases"][0]["both_wrong"], self.bao["summary"]["phrases_all_takes_deviate"], self.bao["summary"]["need_script_change"]), ([], [], []))
        dong = [x for x in GE.bao_cao_md(self.so, g, [1]) if "chép lệch" in x or "người nghe" in x]
        self.assertEqual(len(dong), 1)  # đúng một dòng thông tin, không nhờ ai nghe
        self.assertIn("câu 1 (quầy)", dong[0])
        self.chay()  # dựng lại: dùng đúng bản đó
        self.assertEqual(len(self.may.nhan), 1)

    def test_ca_cau_chep_lech_van_qua(self):
        """máy chép sai sạch một câu nhưng đủ số chữ: giọng có đọc, không phải thiếu câu"""
        goc = self.nghe_ca(None)["words"]
        n = len(CAU[0].split())
        k = len(CAU[1].split())
        la = [["xờ", *w[1:]] if n <= i < n + k else w for i, w in enumerate(goc)]
        with mock.patch("asr.transcribe", lambda *a: {"text": "", "words": la}):
            self.chay()
        self.assertEqual(len(self.may.nhan), 1)

    def test_cau_qua_tran_toc_do_thi_dung_sau_mot_luot(self):
        """trần 5,2 vẫn chặn, nhưng máy không tự đọc lại; tắt công tắc thì dùng luôn bản đã đọc"""
        with mock.patch.object(GE, "tran_toc_do", return_value=1.0):
            self.dung("đọc nhanh quá trần")
            with mock.patch.object(GE, "chan_toc_do", return_value=False):
                self.chay()
        self.assertEqual(len(self.may.nhan), 1)

    def test_cong_tac_tran_toc_do_dung_chung_voi_cong_s3(self):
        self.assertTrue(bang_so.chan_toc_do("eleven"))  # đang chờ Sếp chốt; đổi thì sửa voice_profile.json và dòng này
        self.assertTrue(bang_so.chan_toc_do("vieneu"))
        g = {**bang_so.giong_doc("eleven"), "chan_tran_toc_do": False}
        with mock.patch.object(bang_so, "giong_doc", return_value=g):
            self.assertFalse(bang_so.chan_toc_do("eleven"))
            self.assertEqual(GE.qua_tran([{"text": "x"}], {"cau": [{"tieng_giay": 9.0}]}), [])
        self.assertEqual(len(GE.qua_tran([{"text": "x"}] * 2, {"cau": [{"tieng_giay": 5.22}, {"tieng_giay": 5.23}]})), 1)

    def test_doc_moi_theo_y_nguoi_dung(self):
        self.chay()
        self.chay(fresh=True)
        self.assertEqual((len(self.may.nhan), self.bao["summary"]["giong"]["luot"]), (2, 2))

    def test_thieu_ca_cau_thi_dung(self):
        self.thieu(2)
        self.dung(f"thiếu hẳn câu 3 «{CAU[2]}»")

    def test_thieu_cau_cuoi_thi_dung(self):
        self.thieu(4, chep="cảm ơn các bạn đã theo dõi")  # Whisper hay bịa câu này ở chỗ lặng
        self.dung("thiếu hẳn câu 5")

    def test_may_nghe_sot_mot_doan_nhung_giong_co_doc_thi_qua(self):
        a = len((CAU[0] + " " + CAU[1]).split())
        b = a + len(CAU[2].split())
        ca = self.nghe_ca(None)["words"]
        rieng = [[w, .1 * i, .1 * i + .1] for i, w in enumerate(CAU[2].split())]
        with mock.patch("asr.transcribe", lambda pcm, *x: {"text": "", "words": ca[:a] + ca[b:] if len(pcm) > 80000 else rieng}):
            self.chay()
        self.assertEqual(len(self.may.nhan), 1)

    def test_tieng_rong_thi_dung(self):
        im = subprocess.run([BA.find_ffmpeg(), "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "5", "-f", "mp3", "-"], stdout=subprocess.PIPE, check=True).stdout
        with mock.patch(f"{__name__}.doc_gia", lambda loi: (im, None)):
            self.dung("không có tiếng")

    def test_file_tieng_hong_thi_dung(self):
        with mock.patch(f"{__name__}.doc_gia", lambda loi: (b"khong phai mp3", None)):
            self.dung("không mở được")

    def test_khong_can_duoc_thoi_gian_thi_dung(self):
        self.may.kich_ban = ["khong_moc"]
        with mock.patch("asr.transcribe", lambda *a: {"text": "", "words": [["xờ", .1, .3]]}):
            self.dung("không căn được thời gian")


class CongSauKhiTron(unittest.TestCase):
    """bản đã trộn nhạc: Quoc Thinh không chép lại lời, Hải Đăng vẫn chép và chặn. Chỗ nghỉ giữa câu đo như nhau"""

    def test_chi_quoc_thinh_duoc_bo_qua(self):
        for bao, bo in (({"summary": {"giong": {"khoa": "eleven"}}}, True), ({"summary": {"giong": {"khoa": "vieneu"}}}, False), ({"summary": {}}, False), (None, False)):
            self.assertEqual(GE.la_giong_chinh(bao), bo)

    def test_khuon_cu_va_v5(self):
        import run_qa as RQ
        sai = [{"text": "x", "wer": .1, "both_wrong": ["x"], "heard": "y", "heard_fw": "y", "wrong_mlx": ["x"], "wrong_fw": ["x"]}]
        self.assertTrue(RQ.cong_giong([], {"pass": True}, True)["pass"])
        self.assertFalse(RQ.cong_giong([], {"pass": False}, True)["pass"])  # Quoc Thinh vẫn phải đủ chỗ nghỉ
        self.assertFalse(RQ.cong_giong(sai, {"pass": True}, False)["pass"])
        self.assertFalse(RQ.cong_giong([], {"pass": True}, False)["pass"])  # Hải Đăng mà không chép được câu nào thì không coi là đạt

    def v6(self, khoa):
        import contextlib
        import qa_v6 as Q
        import run_qa as RQ
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "_work").mkdir()
        (d / "_work" / "voice_report.json").write_text(json.dumps({"summary": {"giong": {"khoa": khoa}}}), encoding="utf-8")
        (d / "episode.json").write_text(json.dumps(tap(khuon="v6")), encoding="utf-8")
        (d / "canh.json").write_text("{}", encoding="utf-8")
        for n, x in {"k6_props": {"k6": {"bua": {}, "khuon": "v6"}}, "k6_mix": {"hit": 1, "dur": 5, "music_cut": []}, "scene": {}, "timings": {"segments": []}, "lipsync": {"mouthCues": []}}.items():
            (d / f"{n}.json").write_text(json.dumps(x), encoding="utf-8")
        dat, sai = {"pass": True}, [{"n": 0, "text": "x", "heard": "y", "heard_fw": "y", "both_wrong": ["x"], "cung_am": []}]
        import anti_repeat as AR
        import dem_hinh
        import khuon6
        import qa_extra
        import qa_safe
        import qa_v38
        with contextlib.ExitStack() as st:
            for o, n, v in ((Q.active, "src_dir", d), (Q.active, "pub_dir", d), (Q, "bua_to_nhat", dat), (Q, "cap_mo", dat), (Q.qa_nhac, "cong", dat), (Q.nhac, "lang", [0]),
                            (RQ, "loudness", -14.5), (RQ, "probe", {"streams": [{"codec_type": "video"}], "format": {"duration": 5}}), (RQ, "pause_gate", {"pass": True, "too_short": []}),
                            (RQ, "luu_doan_nghe", []), (qa_safe, "kiem", {"cong": {}}), (dem_hinh, "cong", {**dat, "chi_tiet": ""}), (qa_v38, "g5b_lipsync", dict(dat)), (khuon6, "soat", []), (khuon6, "so_la", []), (khuon6, "tim_canh", d / "canh.json"),
                            (AR, "all_fingerprints", []), (AR, "fingerprint_from", {}), (AR, "check", {"pass": True, "fails": [], "rules": {}, "compared_with": []}), (AR, "write", None), (qa_extra, "contact_1s", None)):
                st.enter_context(mock.patch.object(o, n, return_value=v))
            nghe = st.enter_context(mock.patch.object(RQ, "wer_gate", return_value=sai))
            return Q.chay(d / "x.mp4", d / "episode.json", d)["gates"]["G4_voice"], nghe.call_count

    def test_khuon_v6(self):
        g, n = self.v6("eleven")
        self.assertEqual((g["pass"], g["cau_sai"], n), (True, [], 0))
        g, n = self.v6("vieneu")
        self.assertEqual((g["pass"], g["cau_sai"], n), (False, [0], 1))


class DocSom(Nen):
    """đọc cả bài một lượt ngay sau khi khoá lời, chưa có cảnh, chưa có nhạc; lần dựng dùng lại đúng bản đó"""

    def som(self, ep=None, **k):
        f = self.d / "episode.json"
        f.write_text(json.dumps(ep or tap()), encoding="utf-8")
        with mock.patch.object(BA, "nen_nhac", side_effect=AssertionError("đọc sớm không được cần nhạc")):
            return BA.doc_som(f, self.d / "w", **k)

    def test_doc_mot_luot_la_du_lan_dung_dung_lai(self):
        self.sai = {0: ["quầy"]}  # máy chép lệch cũng không đọc lại
        self.assertEqual(self.som(), {"cach": {}, "luot": 1})
        self.chay()
        self.assertEqual(len(self.may.nhan), 1)

    def test_ban_hong_thi_dung_khong_tra_them_xin_moi_thi_doc_moi(self):
        with mock.patch.object(GE, "tran_toc_do", return_value=1.0):
            for _ in range(2):
                with self.assertRaises(GE.GiongTruot):
                    self.som()
        self.assertEqual(len(self.may.nhan), 1)
        self.assertEqual(self.som(fresh=True)["luot"], 2)
        self.chay()  # lần dựng dùng bản mới nhất
        self.assertEqual((len(self.may.nhan), self.bao["summary"]["giong"]["luot"]), (2, 2))

    def test_tu_dien_doi_cach_viet_ngay_luot_dau(self):
        with mock.patch.object(GE, "tu_dien", lambda t: t[:-1] + "..." if t == CAU[2] else None):
            kq = self.som()
            self.assertEqual(self.som(fresh=True)["luot"], 2)  # đếm lượt theo đúng bản gửi giọng
        self.assertEqual(kq["cach"], {CAU[2]: CAU[2][:-1] + "..."})
        ep = tap()
        ep["segments"][1]["phrases"][0]["ttsEleven"] = kq["cach"][CAU[2]]
        t = self.chay(ep)
        self.assertEqual(len(self.may.nhan), 2)
        self.assertEqual([c["text"] for s in t["segments"] for c in s["captions"]], CAU)  # phụ đề đúng lời đã khoá

    def test_cach_viet_rieng(self):
        self.assertEqual(GE.tu_dien("Rồi mang hết lên sàn."), "Rồi mang hết lên sàn...")
        self.assertIsNone(GE.tu_dien("Lau sàn nhà cho sạch."))
        self.assertEqual(GE.chia_cach(["Còn chuyện", "cái ấm."], "Còn chuyện, cái ấm..."), ["Còn chuyện,", "cái ấm..."])
        self.assertIsNone(GE.chia_cach(["Còn chuyện"], "Còn"))

    def test_buoc_1c_trong_luong(self):
        import types
        import make_episode as ME
        import narration as nr
        d = self.d / "ep"
        (d / "mk").mkdir(parents=True)
        nr.save(d, {"id": "zz", "parts": [{"part": "than", "cau": CAU[:2]}, {"part": "cta", "cau": CAU[2:]}]})
        nar = nr.load(d)
        r = types.SimpleNamespace(id="zz", ep_dir=d, ep_json=d / "episode.json", mk=d / "mk", s={}, step=mock.Mock(), save=lambda: None)
        cach = {CAU[1]: CAU[1][:-1] + "..."}

        def sh(cmd, log):
            Path(cmd[-1]).write_text(json.dumps({"cach": cach}), encoding="utf-8")
            return 0
        with mock.patch.object(nr, "lock_valid", return_value={"sha": "s1", "cau": nr.sentences(nar)}), mock.patch.object(ME, "sh", side_effect=sh) as goi:
            ME.giong_som(r)
            ME.giong_som(r)
            self.assertEqual(goi.call_count, 1)  # --resume không đọc lại
            dau, cuoi = CAU[1].split(", ")
            r.ep_json.write_text(json.dumps({"segments": [{"phrases": [{"text": CAU[0], "ttsEleven": "khác hẳn"}, {"text": dau + ","}, {"text": cuoi, "noi": True}]}]}), encoding="utf-8")
            ME.dat_cach_doc(r)
            ph = json.loads(r.ep_json.read_text())["segments"][0]["phrases"]
            self.assertEqual([p.get("ttsEleven") for p in ph], [None, None, cuoi[:-1] + "..."])
            r.s.clear()  # tập cũ đã có file cảnh khớp lời, chưa từng qua bước này: đi đường cũ
            with mock.patch.object(nr, "mismatch", return_value=""):
                ME.giong_som(r)
            self.assertEqual(goi.call_count, 1)

            goi.side_effect = lambda cmd, log: Path(log).write_text("...\n[STOP] câu 2 đọc sai", encoding="utf-8") and 1
            r.ep_json.unlink()
            with mock.patch.object(ME, "stop", side_effect=SystemExit) as st, self.assertRaises(SystemExit):
                ME.giong_som(r)
            self.assertEqual(st.call_args[0][1], 7)
            self.assertIn("câu 2 đọc sai", st.call_args[0][3])
            self.assertIn("--fresh-tts", st.call_args[0][3])  # chỉ cách đọc bản mới, không thì --resume gặp lại đúng bản hỏng


class ChuyenGiong(Nen):
    """chỉ chuyển khi KHÔNG TẠO ĐƯỢC giọng; đã chuyển thì cả bài là Hải Đăng"""

    def setUp(self):
        super().setUp()
        self.vieneu = []

        def synth(v, chu, k, db):
            self.vieneu.append((v.voice, chu))
            f = self.d / f"vn_{len(self.vieneu)}.wav"
            subprocess.run([BA.find_ffmpeg(), "-v", "error", "-y", "-f", "lavfi", "-i", "sine=220:duration=2.2", "-ar", "48000", "-ac", "2", str(f)], check=True)
            return f
        p = mock.patch.object(BA.Voice, "synth", synth)
        p.start()
        self.addCleanup(p.stop)

    def du_phong(self, so_lan_goi, chu):
        self.chay(tap(khuon="v6"))
        g = self.bao["summary"]["giong"]
        self.assertEqual(len(self.may.nhan), so_lan_goi)
        self.assertEqual((g["ten"], g["du_phong"], sorted(self.vieneu)), ("Hải Đăng", True, sorted(("Hải Đăng", t) for t in CAU)))
        self.assertIn(chu, g["vi_sao"])
        bc = "\n".join(GE.bao_cao_md(self.so, g) + DM.bang_md(self.so))
        self.assertIn("GIỌNG DỰ PHÒNG", bc)
        self.assertNotIn(KHOA_GIA, bc + self.so.p.read_text(encoding="utf-8"))
        return g

    def test_thieu_khoa(self):
        os.environ.pop(GE.KHOA)
        self.du_phong(0, "chưa có khoá")

    def test_khoa_khong_dung(self):
        self.may.kich_ban = [(401, "invalid_api_key")]
        self.du_phong(1, "invalid_api_key")

    def test_het_credit(self):
        for ma, code in ((402, "insufficient_credits"), (401, "quota_exceeded")):
            self.assertEqual(GE.loai_loi(ma, code), DM.HET)
        self.may.kich_ban = [(402, "insufficient_credits")]
        self.du_phong(1, "hết hạn mức")

    def test_dich_vu_loi_thu_lai_mot_lan(self):
        self.may.kich_ban = [(503, "system_busy"), (500, "x")]
        self.du_phong(2, "HTTP 500")

    def test_mat_ket_noi(self):
        self.may.kich_ban = ["dut", "dut"]
        self.du_phong(2, "lỗi mạng")

    def test_loi_mang_mot_lan_roi_chay_duoc(self):
        self.may.kich_ban = ["dut"]
        self.chay()
        self.assertEqual((self.bao["summary"]["giong"]["ten"], self.vieneu, len(self.may.nhan)), ("Quoc Thinh", [], 2))

    def test_hai_dang_chep_lech_thi_van_bi_bat(self):
        self.sai = {-1: ["quầy"]}
        self.chay(tap(khuon="v6", voice="Hải Đăng"))
        self.assertGreater(len([c for _, c in self.vieneu if c == CAU[0]]), 1)  # câu sai được đọc lại
        self.assertEqual((self.bao["phrases"][0]["both_wrong"], self.bao["summary"]["phrases_all_takes_deviate"]), (["quầy"], ["s0#0"]))
        self.assertTrue(self.bao["summary"]["need_script_change"])
        self.assertNotIn("chep_lech", self.bao["summary"]["giong"])

    def test_da_chuyen_thi_ca_tap_dung_hai_dang_toi_khi_doc_moi(self):
        khoa = os.environ.pop(GE.KHOA)
        v6 = tap(khuon="v6")
        self.chay(v6)
        os.environ[GE.KHOA] = khoa
        self.chay(v6)
        self.assertEqual((self.bao["summary"]["giong"]["ten"], len(self.may.nhan)), ("Hải Đăng", 0))
        for fresh in (True, False):
            self.chay(v6, fresh=fresh)
            self.assertEqual((self.bao["summary"]["giong"]["ten"], len(self.may.nhan)), ("Quoc Thinh", 1))

    def test_loi_cau_hinh_thi_dung_khong_che(self):
        self.may.kich_ban = [(404, "voice_not_found")]
        with self.assertRaises(DM.DungModel) as e:
            self.chay()
        self.assertIn("voice_not_found", str(e.exception))
        self.assertNotIn(KHOA_GIA, str(e.exception))
        self.assertEqual(self.vieneu, [])

    def test_tap_khai_hai_dang_thi_khong_goi_eleven(self):
        self.chay(tap(khuon="v6", voice="Hải Đăng"))
        g = self.bao["summary"]["giong"]
        self.assertEqual((g["ten"], g["vi_sao"], len(self.may.nhan)), ("Hải Đăng", "episode.json khai giọng này", 0))
        self.assertEqual({v for v, _ in self.vieneu}, {"Hải Đăng"})


class DocAI(Nen):
    """Sếp dặn 26/12/2026: "AI" đọc là "ây-ai", mọi giọng, mọi khuôn; phụ đề giữ "AI" """
    CAU_AI = "Mình nhờ AI vẽ tấm bảng giá mới, ai dè đẹp quá."

    def ep(self, cau=CAU_AI, **them):
        e = tap(khuon="v6", **them)
        e["segments"][1]["phrases"][0]["text"] = cau
        return e

    def test_hai_giong_deu_nhan_ay_ai(self):
        import vi_text as V
        ph = {"text": self.CAU_AI}
        for chu in (V.loi_vieneu(ph), GE.loi_gui(ph), V.loi_vieneu({"text": "x", "ttsText": self.CAU_AI}), GE.loi_gui({"text": "x", "ttsEleven": self.CAU_AI})):
            self.assertEqual(chu, "Mình nhờ ây-ai vẽ tấm bảng giá mới, ai dè đẹp quá.")

    def test_khong_dung_toi_ai_tieng_viet_va_ten_dinh_lien(self):
        import vi_text as V
        for t in ("ai dè nó hỏng", "Ai dè nó hỏng", "Việc này ai cũng biết.", "OpenAI ra bản mới", "Dùng MAI hay AI2 đều được"):
            self.assertEqual(V.doc_ai(t), t)
        for t, r in (("AI làm giúp bạn được", "ây-ai làm giúp bạn được"), ("Bạn dùng AI.", "Bạn dùng ây-ai."), ("Thử công cụ (AI) này", "Thử công cụ (ây-ai) này"), ("AI GPT rất nhanh", "ây-ai GPT rất nhanh")):
            self.assertEqual(V.doc_ai(t), r)

    def test_cau_viet_hoa_thi_bao_loi_khong_doan(self):
        import make_episode as ME
        import vi_text as V
        for t in ("AI CŨNG BIẾT", "CÁI NÀY AI CŨNG BIẾT mà bạn"):
            e = self.ep(t)
            self.assertEqual(len(V.loi_doc_ai(e)), 1, t)
            self.assertTrue([x for x in ME.lint_words(e, [t], {}) if "docAI" in x and not x.startswith("cảnh báo")])
            with self.assertRaises(DM.DungModel) as c:
                self.chay(e)
            self.assertIn("docAI", str(c.exception))
        self.assertEqual(self.may.nhan, [])
        for cach, r in (("ây-ai", "ây-ai CŨNG BIẾT"), ("ai", "ai CŨNG BIẾT")):
            ph = {"text": "AI CŨNG BIẾT", "docAI": cach}
            self.assertEqual((V.loi_doc_ai({"segments": [{"phrases": [ph]}]}), GE.loi_gui(ph), V.loi_vieneu(ph)), ([], r, r))
        self.assertTrue(V.loi_doc_ai({"segments": [{"phrases": [{"text": "x", "docAI": "ei ai"}]}]}))

    def test_phu_de_mot_tu_moc_hai_tieng(self):
        loi = [CAU[0], CAU[1], self.CAU_AI, CAU[3], CAU[4]]
        gui = " ".join(GE.loi_gui({"text": t}) for t in loi)
        with mock.patch("asr.transcribe", lambda *a: {"text": "", "words": [list(w) for c in GE.moc_tu_api(doc_gia(gui)[1], gui, [GE.loi_gui({"text": t}) for t in loi], 1.1) for w in c]}):
            t = self.chay(self.ep())
        self.assertEqual(self.may.nhan[0][2]["text"], gui)
        ws = [c for s in t["segments"] for c in s["captions"]][2]["words"]
        self.assertEqual([w["w"] for w in ws], self.CAU_AI.split())
        ai = next(w for w in ws if w["w"] == "AI")
        self.assertEqual(ai["n"], ["ây", "ai"])
        self.assertAlmostEqual(ai["end"] - ai["start"], TIENG / 1.1, delta=.03)
        for a, b in zip(ws, ws[1:]):
            self.assertAlmostEqual(a["end"], b["start"], delta=.03)
        self.assertEqual(self.bao["summary"]["cau_co_AI"], [3])
        g = self.bao["summary"]["giong"]
        self.assertNotIn("người nghe", "\n".join(GE.bao_cao_md(self.so, g, [3])))  # Quoc Thinh: không nhờ người nghe xác nhận (28/12/2026)
        self.assertIn("Cần người nghe câu 3", "\n".join(GE.bao_cao_md(self.so, {"khoa": "vieneu", "ten": "Hải Đăng", "du_phong": False}, [3])))

    def test_dem_tieng(self):
        from script_lint import lint_script
        self.assertEqual(bang_so.so_tieng("Bạn dùng AI, ai dè hay."), 7)
        self.assertEqual(bang_so.so_tieng("Bạn dùng ây-ai, ai dè hay."), 7)
        a, b = (lint_script(t)["estimated_duration_sec"] for t in ("Bạn nhờ AI viết, rồi AI vẽ.", "Bạn nhờ xe viết, rồi xe vẽ."))
        self.assertAlmostEqual(a - b, 2 / 4.4, delta=.11)

    def test_cong_nghe_lai(self):
        import vi_text as V
        t = "Bạn nhờ AI vẽ bảng giá."
        for nghe in ("Bạn nhờ AI vẽ bảng giá.", "bạn nhờ ây ai vẽ bảng giá", "Bạn nhờ ây-ai vẽ bảng giá"):
            self.assertEqual(V.both_wrong(t, nghe, nghe), [], nghe)
        sai = "Bạn nhờ ai vẽ bảng giá."  # cả hai máy chép "ai" thường: bắt được
        self.assertEqual(V.both_wrong(t, sai, sai), ["ây"])
        self.assertEqual(V.both_wrong("Ai cũng biết.", "Ai cũng biết.", "ai cũng biết"), [])


class CauHinh(unittest.TestCase):
    def test_thong_so_sep_chot(self):
        e = bang_so.giong_doc("eleven")
        self.assertEqual((e["voice_id"], e["atempo"], DM.model("eleven")["id"]), ("BGS4eoyHvZl8Q64iv09T", 1.1, "eleven_v4"))
        self.assertEqual(DM.thu_tu("giong"), ["eleven", "vieneu"])

    def test_chon_giong_theo_tap(self):
        for v, k in ((None, "eleven"), ("Quoc Thinh", "eleven"), ("Quốc Thịnh", "eleven"), ("Hải Đăng", "vieneu"), ("Trúc Ly", "vieneu")):
            self.assertEqual(bang_so.giong_cua({"voice": v}), k)
        self.assertEqual((bang_so.ten_vieneu({"voice": "Quoc Thinh"}), bang_so.ten_vieneu({"voice": "Trúc Ly"})), ("Hải Đăng", "Trúc Ly"))

    def test_uoc_do_dai_theo_giong(self):
        from script_lint import lint_script
        self.assertEqual([lint_script("\n".join(CAU), ep=e)["words_per_sec_used"] for e in (None, {"voice": "Hải Đăng"})], [4.4, 4.46])

    def test_tran_toc_do_rieng_tung_giong(self):
        import qa_safe as Q
        caps = [{"text": t, "start": i * 3, "end": i * 3 + 2.5} for i, t in enumerate(CAU[:2])]
        that = bang_so.giong_doc
        self.assertEqual((bang_so.tran_toc_do("eleven"), bang_so.tran_toc_do("vieneu")), (5.2, 4.5))
        bao = lambda k, ten, v=4.71: {"summary": {"giong": {"khoa": k, "ten": ten}}, "phrases": [{"tieng_giay": 4.3}, {"tieng_giay": v}]}  # noqa: E731
        self.assertEqual(Q.toc_do(caps, bao("eleven", "Quoc Thinh", 5.2))[0], [])  # đúng trần thì qua
        for k, ten, tran, v in (("eleven", "Quoc Thinh", 5.2, 5.31), ("vieneu", "Hải Đăng", 4.5, 4.71)):
            nhanh, chu, _ = Q.toc_do(caps, bao(k, ten, v))
            self.assertEqual([x[3] for x in nhanh], [2])
            self.assertIn(f"quá trần {tran} của giọng {ten}: câu 2 ({v} tiếng/giây)", chu)
        with mock.patch.object(bang_so, "giong_doc", lambda k: {**that(k), "tran_tieng_giay": 4.9}):  # đổi trần của Quoc Thinh không đụng tới Hải Đăng
            self.assertEqual([len(Q.toc_do(caps, bao(k, ""))[0]) for k in ("eleven", "vieneu")], [0, 1])
        self.assertEqual(len(Q.toc_do(caps, {"phrases": bao("", "")["phrases"]})[0]), 1)  # báo cáo cũ không ghi giọng: theo Hải Đăng

    def test_khoa_chi_gui_cho_eleven_hoac_may_minh(self):
        for u in ("https://vi-du.com", "http://10.0.0.5:80", "http://127.0.0.1:80.vi-du.com"):
            with mock.patch.dict(os.environ, {"VH_ELEVEN_URL": u}), self.assertRaises(ValueError):
                GE.may_chu()

    def test_khoa_trong_secrets_env(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / "config").mkdir()
        f = d / "config" / "secrets.env"
        with mock.patch.object(DM, "VH_HOME", d), mock.patch.dict(os.environ, {GE.KHOA: ""}):
            self.assertEqual(GE.khoa_api(GE.MAY_CHU), "")  # không có file
            for dong in (f"{GE.KHOA}=tu_file", f'export {GE.KHOA}="tu_file"  # ghi chú', f" {GE.KHOA} = 'tu_file'"):
                f.write_text(f"KHAC=1\nX_{GE.KHOA}=sai\n{dong}\nCUOI=2\n", encoding="utf-8")
                self.assertEqual(GE.khoa_api(GE.MAY_CHU), "tu_file", dong)
            self.assertEqual(GE.khoa_api("http://127.0.0.1:9"), "")  # khoá thật không gửi cho máy chủ giả
            f.write_text(f"{GE.KHOA}=\nKHAC=1\n", encoding="utf-8")
            self.assertEqual(GE.khoa_api(GE.MAY_CHU), "")
            os.environ[GE.KHOA] = "tu_bien"
            self.assertEqual(GE.khoa_api(GE.MAY_CHU), "tu_bien")

    def test_bo_test_khong_goi_that(self):
        with mock.patch.dict(os.environ, {"VH_ELEVEN_URL": "", "VH_CAM_GOI_MODEL": "1", GE.KHOA: KHOA_GIA}), self.assertRaises(DM.LoiModel):
            GE.goi("x", DM.model("eleven"), bang_so.giong_doc("eleven"))


if __name__ == "__main__":
    unittest.main()
