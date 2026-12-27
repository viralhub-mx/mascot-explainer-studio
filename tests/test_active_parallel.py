"""Chạy 2–3 tập cùng lúc (Sếp duyệt 20/12/2026): thư mục làm việc riêng mỗi tập (scripts/active.py), khoá render 1 tập
một lúc (proc_slot "render"), --validate 2 tập song song không đè file nhau. Không gọi mạng / AI / Remotion."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import active  # noqa: E402

EXAMPLE = ROOT / "examples" / "mau_khuon_cu"


def snapshot(*dirs: Path) -> dict:
    out = {}
    for d in dirs:
        for f in sorted(d.rglob("*")) if d.exists() else []:
            if f.is_file():
                out[str(f)] = hashlib.sha1(f.read_bytes()).hexdigest()
    return out


class ActiveDirs(unittest.TestCase):
    def test_each_episode_has_its_own_dirs(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(active.ENV, None)
            a, b = active.src_dir("ep_a"), active.src_dir("ep_b")
            self.assertNotEqual(a, b)
            self.assertNotEqual(active.pub_dir("ep_a"), active.pub_dir("ep_b"))
            self.assertEqual(active.voice_static("ep_a"), "active/ep_a/voice.mp3")
            self.assertTrue(str(active.pub_dir("ep_a")).startswith(str(ROOT / "remotion-app" / "public")))

    def test_env_selects_episode_and_legacy_without(self):
        with mock.patch.dict(os.environ, {active.ENV: "ep_env"}):
            self.assertEqual(active.src_dir().parent.name, "ep_env")
            self.assertEqual(active.voice_static(), "active/ep_env/voice.mp3")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(active.ENV, None)
            self.assertEqual(active.src_dir(), ROOT / "remotion-app" / "src" / "active_episode")

    def test_props_file_carries_this_episode_data(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {"VH_ACTIVE_BASE": t}):
            for ep in ("ep_a", "ep_b"):
                s = active.src_dir(ep)
                s.mkdir(parents=True)
                (s / "scene.json").write_text(json.dumps({"id": ep, "fps": 30}), encoding="utf-8")
                (s / "lipsync.json").write_text(json.dumps({"mouthCues": [{"start": 0, "end": 1, "value": ep}]}), encoding="utf-8")
            pa = json.loads(Path(active.props_args("ep_a")[0].split("=", 1)[1]).read_text(encoding="utf-8"))
            pb = json.loads(active.props_file("ep_b", {"cardTheme": "b"}).read_text(encoding="utf-8"))
        self.assertEqual(pa["scene"]["id"], "ep_a")
        self.assertEqual(pa["voiceSrc"], "active/ep_a/voice.mp3")
        self.assertNotIn("beats", pa, "a missing file is left out (TSX falls back)")
        self.assertEqual(pb["scene"]["id"], "ep_b")
        self.assertEqual(pb["lipsync"]["mouthCues"][0]["value"], "ep_b")
        self.assertEqual(pb["cardTheme"], "b")

    def test_tsx_reads_props_not_shared_files(self):
        tsx = (ROOT / "remotion-app" / "src" / "MascotExplainer.tsx").read_text(encoding="utf-8")
        self.assertIn("INPUT.scene ?? sceneRaw", tsx)
        self.assertIn("staticFile(VOICE_SRC)", tsx)
        self.assertNotIn("staticFile('active_episode/voice.mp3')", tsx)

    def test_every_remotion_call_passes_props(self):
        thay = set()
        for f in sorted((ROOT / "scripts").glob("*.py")):
            txt = f.read_text(encoding="utf-8")
            for i, line in enumerate(txt.splitlines()):
                if 'active.remotion("render"' in line:
                    call = "\n".join(txt.splitlines()[i:i + 4])
                    self.assertRegex(call, r"props_args|--props=", f"{f.name}:{i + 1} renders without this episode's --props")
                    thay.add(f.name)
        self.assertLessEqual({"build_episode.py", "dung_v6.py", "slots.py", "image_check.py", "dry_check.py", "xem_khung.py"}, thay)


class RenderSlot(unittest.TestCase):
    def test_render_slot_one_at_a_time_across_processes(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "locks").mkdir()
            log = Path(t) / "spans.txt"
            code = ("import sys,time; sys.path.insert(0, %r); from proc_slot import slot\n"
                    "with slot('render', poll=0.05):\n"
                    "    a=time.time(); time.sleep(0.4); b=time.time()\n"
                    "open(%r,'a').write(f'{a} {b}\\n')\n") % (str(ROOT / "scripts"), str(log))
            env = {**os.environ, "VH_HOME": t, "VH_RENDER_SLOTS": "1"}
            ps = [subprocess.Popen([sys.executable, "-c", code], env=env) for _ in range(3)]
            for p in ps:
                self.assertEqual(p.wait(timeout=30), 0)
            spans = sorted(tuple(map(float, ln.split())) for ln in log.read_text().splitlines())
        self.assertEqual(len(spans), 3)
        for (a1, b1), (a2, b2) in zip(spans, spans[1:]):
            self.assertGreaterEqual(a2, b1 - 0.01, "two renders overlapped")

    def test_default_render_slots_is_one(self):
        import proc_slot
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("VH_RENDER_SLOTS", None)
            import importlib
            importlib.reload(proc_slot)
            self.assertEqual(proc_slot.DEFAULT_MAX["render"], 1)


@unittest.skipUnless((EXAMPLE / "episode.json").exists(), "examples/mau_khuon_cu missing")
class ValidateTwoInParallel(unittest.TestCase):
    def test_two_validates_at_once_do_not_touch_shared_or_each_other(self):
        shared = [ROOT / "remotion-app" / "src" / "active_episode", ROOT / "remotion-app" / "public" / "active_episode"]
        before = snapshot(*shared)
        with tempfile.TemporaryDirectory() as t:
            dirs = []
            for ep in ("zz_par_a", "zz_par_b"):
                d = Path(t) / ep
                shutil.copytree(EXAMPLE, d)
                e = json.loads((d / "episode.json").read_text(encoding="utf-8"))
                e["id"] = ep
                (d / "episode.json").write_text(json.dumps(e, ensure_ascii=False), encoding="utf-8")
                dirs.append(d)
            snap0 = {d.name: snapshot(d) for d in dirs}
            env = {**os.environ, "VH_MODE": "edit", "VH_ACTIVE_BASE": str(Path(t) / "_out")}
            env.pop(active.ENV, None)
            t0 = time.time()
            ps = [subprocess.Popen([sys.executable, str(ROOT / "scripts" / "make_episode.py"), "--validate", str(d / "episode.json")],
                                   cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for d in dirs]
            outs = [p.communicate(timeout=300) for p in ps]
            rcs = [p.returncode for p in ps]
            snap1 = {d.name: snapshot(d) for d in dirs}
        import re
        hard = [[re.sub(r"zz_par_[ab]", "zz_par_X", ln) for ln in o[0].splitlines() if ln.startswith("- ") and not ln.startswith("- cảnh báo")]
                for o in outs]
        # (the copies may get machine-dependent anti-repeat errors vs the episodes on this disk: only compare A with B)
        self.assertTrue(all("Traceback" not in o[0] for o in outs), outs)
        self.assertEqual(hard[0], hard[1], "same input, same verdict, whatever runs next to it")
        self.assertEqual(snap0, snap1, "validate must not write into the episode folders")
        self.assertEqual(before, snapshot(*shared), "validate must not touch the shared active_episode folders")
        self.assertLess(time.time() - t0, 300)
        self.assertEqual(len(rcs), 2)


if __name__ == "__main__":
    unittest.main()
