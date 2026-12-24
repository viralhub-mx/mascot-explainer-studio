"""gen_image.py vẽ song song (VH_IMG_AI_PAR) + thử lại khi 9router trả 429 / 5xx. Không gọi mạng."""
import io
import sys
import threading
import time
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import gen_image as gi  # noqa: E402


def _http(code, retry_after=None):
    hdrs = {"Retry-After": retry_after} if retry_after else {}
    return urllib.error.HTTPError("http://x", code, "err", hdrs, io.BytesIO(b""))


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Backoff(unittest.TestCase):
    def test_exponential_with_cap(self):
        with mock.patch.object(gi.random, "random", return_value=0.0):
            self.assertEqual([gi.backoff_sec(n) for n in (1, 2, 3, 4, 5)], [4, 8, 16, 32, 60])
            self.assertEqual(gi.backoff_sec(1, "7"), 7)
            self.assertEqual(gi.backoff_sec(1, "999"), 60)

    def test_retry_on_429_then_ok(self):
        calls = []

        def fake(req, timeout):
            calls.append(1)
            if len(calls) < 3:
                raise _http(429, "1")
            return Resp(b'{"data": []}')

        slept = []
        with mock.patch.object(gi.urllib.request, "urlopen", fake), mock.patch.object(gi, "RETRY", 2):
            self.assertEqual(gi._post(object(), 5, sleep=slept.append), {"data": []})
        self.assertEqual(len(calls), 3)
        self.assertEqual(len(slept), 2)

    def test_no_retry_on_400(self):
        def fake(req, timeout):
            raise _http(400)

        with mock.patch.object(gi.urllib.request, "urlopen", fake), self.assertRaises(urllib.error.HTTPError):
            gi._post(object(), 5, sleep=lambda s: None)

    def test_gives_up_after_retry_limit(self):
        n = []

        def fake(req, timeout):
            n.append(1)
            raise _http(503)

        with mock.patch.object(gi.urllib.request, "urlopen", fake), mock.patch.object(gi, "RETRY", 2), \
                self.assertRaises(urllib.error.HTTPError):
            gi._post(object(), 5, sleep=lambda s: None)
        self.assertEqual(len(n), 3)


class DrawMany(unittest.TestCase):
    def jobs(self, n):
        return [(f"câu {i}", {"src": f"episodes/zz/img{i}.jpg"}) for i in range(n)]

    def test_runs_in_parallel_up_to_par(self):
        live, peak, lock = [0], [0], threading.Lock()

        def draw(sentence, spec, feedback):
            with lock:
                live[0] += 1
                peak[0] = max(peak[0], live[0])
            time.sleep(0.05)
            with lock:
                live[0] -= 1

        t0 = time.time()
        with mock.patch("builtins.print"):
            self.assertEqual(gi.draw_many(self.jobs(8), par=4, draw=draw), [])
        self.assertEqual(peak[0], 4)
        self.assertLess(time.time() - t0, 0.05 * 8 * 0.6, "8 × 50 ms with 4 workers must take ~2 rounds, not 8")

    def test_one_failure_does_not_stop_others(self):
        done = []

        def draw(sentence, spec, feedback):
            if spec["src"].endswith("img2.jpg"):
                raise RuntimeError("router down")
            done.append(spec["src"])

        with mock.patch("builtins.print"):
            failed = gi.draw_many(self.jobs(5), par=3, draw=draw)
        self.assertEqual([f[0] for f in failed], ["episodes/zz/img2.jpg"])
        self.assertEqual(len(done), 4)

    def test_par_one_is_sequential(self):
        order = []
        with mock.patch("builtins.print"):
            gi.draw_many(self.jobs(4), par=1, draw=lambda s, spec, f: order.append(spec["src"]))
        self.assertEqual(order, [f"episodes/zz/img{i}.jpg" for i in range(4)])


if __name__ == "__main__":
    unittest.main()
