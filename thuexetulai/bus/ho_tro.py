"""Các lớp hỗ trợ dùng chung cho tầng nghiệp vụ."""
import base64
import hashlib
import hmac
import os
from datetime import datetime
from decimal import Decimal


class KetQuaXuLy:
    """Kết quả trả về giao diện: thành công hay không, lý do (luồng phụ trong đặc tả)
    và dữ liệu kèm theo nếu có (mã phiếu vừa lập, danh sách xe đáp ứng...)."""

    def __init__(self, thanhCong, thongBao, duLieu=None):
        self.thanhCong = thanhCong
        self.thongBao = thongBao
        self.duLieu = duLieu

    @staticmethod
    def dat(thongBao="Thực hiện thành công.", duLieu=None):
        return KetQuaXuLy(True, thongBao, duLieu)

    @staticmethod
    def loi(lyDo):
        return KetQuaXuLy(False, lyDo)

    def __bool__(self):
        return self.thanhCong

    def __repr__(self):
        return ("[OK] " if self.thanhCong else "[LỖI] ") + self.thongBao


class ThoiGianHeThong:
    """Nguồn thời gian của hệ thống; chương trình kiểm thử có thể gán thời điểm cố định."""
    layHienTai = staticmethod(datetime.now)

    @classmethod
    def now(cls):
        return cls.layHienTai()


class PhanQuyen:
    """Kiểm tra vai trò người thực hiện (ràng buộc phân quyền, mục 3.2.2)."""

    @staticmethod
    def kiemTra(nv, vaiTroCanCo):
        if nv is None:
            return "Chưa đăng nhập."
        if nv.vaiTro != vaiTroCanCo:
            return f"Chức năng này chỉ dành cho {vaiTroCanCo}."
        return None


class MatKhau:
    """Băm mật khẩu bằng PBKDF2-SHA256 (10.000 vòng, muối ngẫu nhiên 16 byte).
    Chuỗi lưu trong CSDL có dạng: soVong.muoi_base64.bam_base64"""
    SO_VONG = 10000

    @classmethod
    def bam(cls, matKhau, muoi=None, soVong=None):
        muoi = muoi if muoi is not None else os.urandom(16)
        soVong = soVong or cls.SO_VONG
        kq = hashlib.pbkdf2_hmac("sha256", (matKhau or "").encode("utf-8"), muoi, soVong, 32)
        return f"{soVong}.{base64.b64encode(muoi).decode()}.{base64.b64encode(kq).decode()}"

    @classmethod
    def kiemTra(cls, matKhau, chuoiBam):
        if not chuoiBam:
            return False
        phan = chuoiBam.split(".")
        if len(phan) != 3 or not phan[0].isdigit():
            return False
        tinhLai = cls.bam(matKhau, base64.b64decode(phan[1]), int(phan[0]))
        # so sánh thời gian hằng để tránh dò mật khẩu theo thời gian phản hồi
        return hmac.compare_digest(tinhLai, chuoiBam)


def tien(soTien):
    """Định dạng số tiền kiểu Việt Nam: 5000000 -> '5.000.000'."""
    return f"{Decimal(soTien):,.0f}".replace(",", ".")


def ngay(giaTri):
    """Lấy phần ngày của date hoặc datetime."""
    return giaTri.date() if isinstance(giaTri, datetime) else giaTri
