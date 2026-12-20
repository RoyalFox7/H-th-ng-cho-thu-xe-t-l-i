"""Truy cập bảng KHACHHANG."""
from ..dto import KhachHangDTO
from .data_provider import DataProvider as D


class KhachHangDAO:
    _COT = "maKhachHang, hoTen, CCCD, soDienThoai, GPLX, hanGPLX"

    def getById(self, maKhachHang):
        return D.truyVanMot(f"SELECT {self._COT} FROM KHACHHANG WHERE maKhachHang = %(ma)s", KhachHangDTO, ma=maKhachHang)

    def getByCCCD(self, cccd):
        return D.truyVanMot(f"SELECT {self._COT} FROM KHACHHANG WHERE CCCD = %(cccd)s", KhachHangDTO, cccd=cccd)

    def getAll(self):
        return D.truyVan(f"SELECT {self._COT} FROM KHACHHANG ORDER BY maKhachHang", KhachHangDTO)

    def taoMaMoi(self):
        return D.sinhMa("KHACHHANG", "maKhachHang", "KH", 4)

    def insert(self, kh):
        return D.thucThi(f"INSERT INTO KHACHHANG ({self._COT}) VALUES "
                         "(%(maKhachHang)s, %(hoTen)s, %(CCCD)s, %(soDienThoai)s, %(GPLX)s, %(hanGPLX)s)",
                         **vars(kh)) == 1

    def update(self, kh):
        return D.thucThi("UPDATE KHACHHANG SET hoTen = %(hoTen)s, CCCD = %(CCCD)s, soDienThoai = %(soDienThoai)s, "
                         "GPLX = %(GPLX)s, hanGPLX = %(hanGPLX)s WHERE maKhachHang = %(maKhachHang)s",
                         **vars(kh)) == 1
