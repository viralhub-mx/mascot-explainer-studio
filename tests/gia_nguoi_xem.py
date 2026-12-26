"""Người xem thử giả cho các test đi qua bước lời: chấm qua hết, không gọi model. Cổng thật thử ở test_nguoi_xem.py"""


def phieu(a=2, b=7, loi=(), ke="Gói cây đúng ba chỗ thì cây không gãy.", **sua) -> dict:
    """câu trả lời đúng khuôn của người xem thử. loi: [(số câu, nhãn)]. Điểm dưới 7 thì vai đó lướt, bỏ ở câu 4"""
    def vai(d):
        het = isinstance(d, (int, float)) and d >= 7
        return {"sau_cau_2": "DỪNG" if het else "LƯỚT", "nghi_gi": "hộp gì đây", "xem_het": het, "bo_o_cau": None if het else 4, "vi_sao": "kể dài dòng",
                "cau_muon_luot": 4, "cau_giu_lai": 1, "nho_gi": "hộp vừa", "gui_cho_ai": "không", "diem": d}
    return {"phan_1": {"A": vai(a), "B": vai(b)}, "phan_2": [{"cau": i, "nhan": n, "cum": f"cụm {i}", "vi_sao": f"nghe gượng {i}", "tu_nhien_hon": f"gợi ý {i}"} for i, n in loi],
            "phan_3": {"ke_lai": ke, "mot_y_chinh": True, "vo_ly": [], "nen_sua": [{"cau": i, "van_de": f"lỗi {i}", "de_xuat": f"sửa {i}"} for i in (1, 4, 9)]}, **sua}


def ke_lai_dung(dung=True) -> dict:
    return {"ban": [{"ban": k, "dung": dung, "vi_sao": "" if dung else "nhầm nguyên do"} for k in (1, 2, 3)]}


def nguoi_xem_qua(r, lam):
    """thay cho make_episode.goi_nguoi_xem"""
    return lam(lambda ten, de: (ke_lai_dung() if ten == "nguoi_xem_ke_lai" else phieu(9, 9), "neon"))
