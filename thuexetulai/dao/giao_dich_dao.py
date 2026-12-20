"""Truy cập bảng GIAODICHTHANHTOAN."""
from decimal import Decimal

from ..dto import TrangThaiGiaoDich, GiaoDichThanhToanDTO
from .data_provider import DataProvider as D


class GiaoDichDAO:
    _COT = "maGiaoDich, maHopDong, maNhanVien, loaiGiaoDich, soTien, thoiDiem, phuongThuc, trangThai"

    def getByHopDong(self, maHopDong):
        return D.truyVan(f"SELECT {self._COT} FROM GIAODICHTHANHTOAN WHERE maHopDong = %(hd)s ORDER BY thoiDiem, maGiaoDich",
                         GiaoDichThanhToanDTO, hd=maHopDong)

    def getById(self, maGiaoDich):
        return D.truyVanMot(f"SELECT {self._COT} FROM GIAODICHTHANHTOAN WHERE maGiaoDich = %(ma)s",
                            GiaoDichThanhToanDTO, ma=maGiaoDich)

    def tongTheoLoai(self, maHopDong, loaiGiaoDich, trangThai=TrangThaiGiaoDich.DaXacNhan):
        """Tổng tiền các giao dịch theo loại và trạng thái (mặc định "Đã xác nhận")."""
        v = D.layGiaTri("SELECT SUM(soTien) FROM GIAODICHTHANHTOAN "
                        "WHERE maHopDong = %(hd)s AND loaiGiaoDich = %(loai)s AND trangThai = %(tt)s",
                        hd=maHopDong, loai=loaiGiaoDich, tt=trangThai)
        return Decimal(v) if v is not None else Decimal(0)

    def taoMaMoi(self):
        return D.sinhMa("GIAODICHTHANHTOAN", "maGiaoDich", "GD", 4)

    def insert(self, gd):
        if not gd.maGiaoDich:
            gd.maGiaoDich = self.taoMaMoi()
        return D.thucThi(f"INSERT INTO GIAODICHTHANHTOAN ({self._COT}) VALUES (%(maGiaoDich)s, %(maHopDong)s, "
                         "%(maNhanVien)s, %(loaiGiaoDich)s, %(soTien)s, %(thoiDiem)s, %(phuongThuc)s, %(trangThai)s)",
                         **vars(gd)) == 1

    def capNhatTrangThai(self, maGiaoDich, trangThai):
        return D.thucThi("UPDATE GIAODICHTHANHTOAN SET trangThai = %(tt)s WHERE maGiaoDich = %(ma)s",
                         tt=trangThai, ma=maGiaoDich) == 1
