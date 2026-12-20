"""Truy cập bảng CONGNO."""
from ..dto import TrangThaiCongNo, CongNoDTO
from .data_provider import DataProvider as D


class CongNoDAO:
    _COT = "maCongNo, maHopDong, maNhanVien, soTienConNo, ngayGhiNhan, ghiChu, trangThai"

    def getByHopDong(self, maHopDong):
        return D.truyVanMot(f"SELECT {self._COT} FROM CONGNO WHERE maHopDong = %(hd)s", CongNoDTO, hd=maHopDong)

    def getConNo(self):
        return D.truyVan(f"SELECT {self._COT} FROM CONGNO WHERE trangThai = %(tt)s ORDER BY ngayGhiNhan",
                         CongNoDTO, tt=TrangThaiCongNo.ConNo)

    def taoMaMoi(self):
        return D.sinhMa("CONGNO", "maCongNo", "CN", 4)

    def insert(self, cn):
        if not cn.maCongNo:
            cn.maCongNo = self.taoMaMoi()
        return D.thucThi(f"INSERT INTO CONGNO ({self._COT}) VALUES (%(maCongNo)s, %(maHopDong)s, %(maNhanVien)s, "
                         "%(soTienConNo)s, %(ngayGhiNhan)s, %(ghiChu)s, %(trangThai)s)", **vars(cn)) == 1

    def capNhat(self, maCongNo, soTienConNo, trangThai):
        return D.thucThi("UPDATE CONGNO SET soTienConNo = %(tien)s, trangThai = %(tt)s WHERE maCongNo = %(ma)s",
                         tien=soTienConNo, tt=trangThai, ma=maCongNo) == 1
