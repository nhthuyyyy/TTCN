import re


def normalize_vietnamese_phone(value):
    """Chuẩn hóa số điện thoại Việt Nam về dạng 10 chữ số bắt đầu bằng 0."""
    raw = str(value).strip()
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("0084") and len(digits) == 13:
        digits = "0" + digits[4:]
    elif digits.startswith("84") and len(digits) == 11:
        digits = "0" + digits[2:]
    if len(digits) == 9:
        digits = "0" + digits
    if len(digits) != 10 or not digits.startswith("0"):
        return None
    return digits
