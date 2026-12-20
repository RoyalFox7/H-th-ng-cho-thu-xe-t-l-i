"""Truy cập bảng HOADON."""
from ..dto import HoaDonDTO
from .data_provider import DataProvider as D


class HoaDonDAO:
    _COT = "maHoaDon, maHopDong, maNhanVien, ngayLap, tongTien, noiDung"

    def getByHopDong(self, maHopDong):
        return D.truyVanMot(f"SELECT {self._COT} FROM HOADON WHERE maHopDong = %(hd)s", HoaDonDTO, hd=maHopDong)

    def taoMaMoi(self):
        return D.sinhMa("HOADON", "maHoaDon", "HDN", 4)

    def insert(self, hdn):
        if not hdn.maHoaDon:
            hdn.maHoaDon = self.taoMaMoi()
        D.thucThi(f"INSERT INTO HOADON ({self._COT}) VALUES (%(maHoaDon)s, %(maHopDong)s, %(maNhanVien)s, "
                  "%(ngayLap)s, %(tongTien)s, %(noiDung)s)", **vars(hdn))
        return hdn.maHoaDon
