"""Script gọi một tên chưa nhập (NameError) chỉ lộ ra lúc chạy thật, vd thiếu `import mau` làm mọi lượt dựng sập. Test này soi tĩnh mọi script."""
import builtins
import symtable
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAN = set(dir(builtins)) | {"__file__", "__name__", "__doc__", "__spec__", "__package__"}


def ten_la(ma: str, ten: str = "x.py") -> set[str]:
    """tên dùng như biến toàn cục mà module không hề gán hay nhập"""
    goc = symtable.symtable(ma, ten, "exec")
    co, dung = {s.get_name() for s in goc.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}, set()

    def di(b):
        for s in b.get_symbols():
            if (b is goc or s.is_global()) and s.is_referenced():
                dung.add(s.get_name())
            if b is not goc and s.is_declared_global() and s.is_assigned():
                co.add(s.get_name())
        for c in b.get_children():
            di(c)
    di(goc)
    return {x for x in dung - co - SAN if not x.startswith("__")}


class TenChuaNhap(unittest.TestCase):
    def test_bat_duoc(self):
        self.assertEqual(ten_la("import os\ndef f(a):\n    return mau.x(a, os.sep, len(a))\n"), {"mau"})

    def test_moi_script(self):
        for f in sorted((ROOT / "scripts").glob("*.py")):
            with self.subTest(f.name):
                self.assertEqual(ten_la(f.read_text(encoding="utf-8-sig"), f.name), set())


if __name__ == "__main__":
    unittest.main()
