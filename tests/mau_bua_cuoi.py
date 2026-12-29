"""Đưa hai ví dụ khuôn v6 về dạng dữ liệu cũ, ghi búa ở cuối, để test tập cũ mở lại vẫn chạy đúng kiểu của nó."""
BUA = {"mau_v6_chup_anh": {"cau": 14, "dat": "14:cửa", "lay": "14:giấy", "nang": "14:xem", "gio": "14:mới"},
       "mau_v6_dong_goi": {"cau": 15, "dat": "15:lót", "lay": "15:bọc", "nang": "15:lắc", "gio": "15:dán"}}


def ve_bua_cuoi(ep: dict, C: dict) -> tuple[dict, dict]:
    C.pop("bo_cuc", None)  # tập gõ búa cuối là tập cũ: bố cục cũ
    C["bua"] = dict(BUA[ep["id"]])
    n = C["bua"]["cau"]
    [p for s in ep["segments"] for p in s["phrases"]][n - 1].update(goBua=True, pose="gavel")
    C["tro"] = [t for t in C["tro"] if not t["luc"].startswith(f"{n}:")]  # búa thay cho trò của câu tóm ý
    return ep, C
