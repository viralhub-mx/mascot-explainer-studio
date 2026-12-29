"""Hai thẻ bài ví dụ đóng gói từng dùng trước khi có ảnh lớn (chong_anh ở câu 4, anh_so ở câu 9): test của hai thẻ này đặt chúng lại vào bài."""
E = "episodes/mau_v6_dong_goi/"
THE = {
    "lot": {"id": "lot", "kieu": "chong_anh", "cau": 4, "muc": "nhu_truoc", "nen": "G", "m": {"anh": ["S4-0.1", "4:tấm"]},
            "anhs": [{"anh": E + "giay_vun.jpg", "nhan": "Giấy vụn", "mau": "Y"}, {"anh": E + "tam_xop.jpg", "nhan": "Tấm xốp", "mau": "B"}]},
    "mua": {"id": "mua", "kieu": "anh_so", "cau": 9, "muc": "nhu_truoc", "anh": E + "bang_keo.jpg", "tag": "Đồ cần mua", "tagMau": "Y", "so": "3 món",
            "nhan": "thùng, keo\nvà giấy lót", "mau": "B", "m": {"so": "9:thùng", "tag": "S9+0.1"}},
}


def the_cu(C):
    import copy
    C["canh"] = [copy.deepcopy(THE.get(c["id"], c)) for c in C["canh"]]
    C.pop("nhip_dau", None)
    return C
