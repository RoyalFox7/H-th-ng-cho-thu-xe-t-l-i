"""Truy cập bảng PHATSINH."""
from ..dto import PhatSinhDTO
from .data_provider import DataProvider as D


class PhatSinhDAO:
    _COT = "maPhatSinh, maBienBan, maNhanVien, moTa, canCuTinhPhi, soTien, hinhAnh, trangThaiXacNhan"

    def getById(self, maPhatSinh):
        return D.truyVanMot(f"SELECT {self._COT} FROM PHATSINH WHERE maPhatSinh = %(ma)s", PhatSinhDTO, ma=maPhatSinh)

    def getByBienBan(self, maBienBan):
        return D.truyVan(f"SELECT {self._COT} FROM PHATSINH WHERE maBienBan = %(bb)s ORDER BY maPhatSinh",
                         PhatSinhDTO, bb=maBienBan)

    def getTheoHopDong(self, maHopDong):
        """Toàn bộ khoản phát sinh của hợp đồng (qua biên bản nhận trả)."""
        return D.truyVan("""SELECT p.maPhatSinh, p.maBienBan, p.maNhanVien, p.moTa, p.canCuTinhPhi, p.soTien,
                                   p.hinhAnh, p.trangThaiXacNhan
                            FROM PHATSINH p JOIN BIENBANGIAONHAN b ON b.maBienBan = p.maBienBan
                            WHERE b.maHopDong = %(hd)s ORDER BY p.maPhatSinh""", PhatSinhDTO, hd=maHopDong)

    def taoMaMoi(self):
        return D.sinhMa("PHATSINH", "maPhatSinh", "PS", 4)

    def insert(self, ps):
        if not ps.maPhatSinh:
            ps.maPhatSinh = self.taoMaMoi()
        return D.thucThi(f"INSERT INTO PHATSINH ({self._COT}) VALUES (%(maPhatSinh)s, %(maBienBan)s, %(maNhanVien)s, "
                         "%(moTa)s, %(canCuTinhPhi)s, %(soTien)s, %(hinhAnh)s, %(trangThaiXacNhan)s)", **vars(ps)) == 1

    def capNhatXacNhan(self, maPhatSinh, soTien, trangThai):
        return D.thucThi("UPDATE PHATSINH SET soTien = %(tien)s, trangThaiXacNhan = %(tt)s WHERE maPhatSinh = %(ma)s",
                         tien=soTien, tt=trangThai, ma=maPhatSinh) == 1
