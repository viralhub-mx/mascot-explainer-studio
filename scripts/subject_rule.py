"""subject_rule.py — luật `subject` của ô ảnh: chỉ MỘT vật chính (Sếp duyệt 20/12/2026 sau tnt04b).

Vì sao: người chấm ảnh (pixabay_media._screen) đòi đủ từng chi tiết ghi trong "subject". tnt04b viết
"nến thơm trên bàn gỗ buộc dây gai" -> mọi ảnh thật bị loại (1/8 ô có ảnh thật); chỉ giữ vật chính -> 3/8 qua.

  main_subject("nến thơm trên bàn gỗ buộc dây gai") -> "nến thơm"
  main_subject("len đan + gốm + vòng hạt")          -> "len đan"
  subject_issues(ep) -> cảnh báo cho --validate (máy vẫn tự rút gọn khi tìm/chấm ảnh, không chặn luồng)
"""
import re

MAX_WORDS = 5  # "hộp carton" = 2 từ, "hũ nến thơm thủ công" = 5; dài hơn -> cảnh báo (máy không cắt giữa cụm từ)
QUANT = {"một", "vài", "mấy", "những", "các", "hai", "ba", "nhiều"}
# phần sau các mốc này là bối cảnh / chất liệu / đạo cụ / món thứ hai -> bỏ
_SPLIT = re.compile(
    r"\s*(?:[,;+/&()\[\]|]|\s-\s|\.\s)\s*"
    r"|\s+(?:và|với|cùng|kèm|trên|dưới|bên|cạnh|giữa|trong|ngoài|ở|tại|đặt|nằm|treo|buộc|dán|bọc|gói|đóng|gấp|xếp|bày|chụp|nhìn|có|được|làm\s+bằng"
    r"|bằng|màu|kiểu|phong\s+cách|with|and)\s+",
    re.IGNORECASE)


def main_subject(s: str) -> str:
    """first object of a subject phrase, without setting / material / props / second object (cut at the markers only)"""
    s = " ".join(str(s or "").split())
    if not s:
        return ""
    head = next((p for p in _SPLIT.split(s) if p and p.strip()), s).strip(" .,:;-")
    return head or s


def is_single(s: str) -> bool:
    s = " ".join(str(s or "").split())
    if not s:
        return True
    words = s.split()
    n = len(words) - (1 if words[0].lower() in QUANT else 0)  # "một hộp carton": số lượng không tính
    return main_subject(s) == s and n <= MAX_WORDS


def iter_subjects(node, path=""):
    """every (path, dict) holding a "subject" anywhere in episode.json (ô ảnh nằm trong thẻ, ô ghép, ...)"""
    if isinstance(node, dict):
        if isinstance(node.get("subject"), str):
            yield path or "/", node
        for k, v in node.items():
            yield from iter_subjects(v, f"{path}/{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from iter_subjects(v, f"{path}[{i}]")


def subject_issues(ep: dict) -> list[str]:
    out = []
    for _, d in iter_subjects(ep):
        s = d["subject"]
        if not is_single(s):
            name = d.get("key") or d.get("src") or d.get("pixabay") or "?"
            out.append(f"cảnh báo: subject ô {name} nhiều hơn 1 vật chính / có bối cảnh / quá {MAX_WORDS} từ: «{s}» -> máy dùng «{main_subject(s)}»"
                       " khi tìm + chấm ảnh thật (viết lại chỉ 1 vật, điều cấm để ở \"forbid\")")
    return out
