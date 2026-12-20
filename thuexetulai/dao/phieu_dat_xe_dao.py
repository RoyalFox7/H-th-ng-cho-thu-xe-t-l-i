"""Truy cập bảng PHIEUDATXE."""
from ..dto import TrangThaiPhieuDat, TrangThaiHopDong, PhieuDatXeDTO
from .data_provider import DataProvider as D


class PhieuDatXeDAO:
    _COT = ("maPhieuDat, maKhachHang, maXe, maNhanVienTiepNhan, thoiGianNhanDuKien, thoiGianTraDuKien, "
            "ngayDat, trangThai")

    def getById(self, maPhieuDat):
        return D.truyVanMot(f"SELECT {self._COT} FROM PHIEUDATXE WHERE maPhieuDat = %(ma)s", PhieuDatXeDTO, ma=maPhieuDat)

    def getDaXacNhan(self):
        return D.truyVan(f"SELECT {self._COT} FROM PHIEUDATXE WHERE trangThai = %(tt)s ORDER BY thoiGianNhanDuKien",
                         PhieuDatXeDTO, tt=TrangThaiPhieuDat.DaXacNhan)

    def taoMaMoi(self):
        return D.sinhMa("PHIEUDATXE", "maPhieuDat", "PD", 4)

    def insert(self, pd):
        return D.thucThi(f"INSERT INTO PHIEUDATXE ({self._COT}) VALUES (%(maPhieuDat)s, %(maKhachHang)s, %(maXe)s, "
                         "%(maNhanVienTiepNhan)s, %(thoiGianNhanDuKien)s, %(thoiGianTraDuKien)s, %(ngayDat)s, %(trangThai)s)",
                         **vars(pd)) == 1

    def capNhatTrangThai(self, maPhieuDat, trangThai):
        return D.thucThi("UPDATE PHIEUDATXE SET trangThai = %(tt)s WHERE maPhieuDat = %(ma)s",
                         tt=trangThai, ma=maPhieuDat) == 1

    def capNhatLich(self, maPhieuDat, maXe, tgNhan, tgTra):
        return D.thucThi("UPDATE PHIEUDATXE SET maXe = %(xe)s, thoiGianNhanDuKien = %(nhan)s, "
                         "thoiGianTraDuKien = %(tra)s WHERE maPhieuDat = %(ma)s",
                         xe=maXe, nhan=tgNhan, tra=tgTra, ma=maPhieuDat) == 1

    def demPhieuConHieuLuc(self, maXe):
        """Số phiếu đặt còn giữ lịch (trạng thái "Đã xác nhận") của xe."""
        return int(D.layGiaTri("SELECT COUNT(*) FROM PHIEUDATXE WHERE maXe = %(xe)s AND trangThai = %(tt)s",
                               xe=maXe, tt=TrangThaiPhieuDat.DaXacNhan) or 0)

    def demLichTrung(self, maXe, tgNhan, tgTra, boQuaPhieuDat=None, boQuaHopDong=None):
        """Đếm số lịch giữ xe giao với khoảng [tgNhan, tgTra): phiếu đặt "Đã xác nhận" và
        hợp đồng "Chưa thanh lý" (ràng buộc không trùng lịch thuê, mục 3.2.2).
        Hai khoảng giao nhau khi bắt đầu của khoảng này nhỏ hơn kết thúc của khoảng kia và ngược lại."""
        return int(D.layGiaTri("""SELECT
                (SELECT COUNT(*) FROM PHIEUDATXE
                  WHERE maXe = %(xe)s AND trangThai = %(pdtt)s
                    AND thoiGianNhanDuKien < %(tra)s AND %(nhan)s < thoiGianTraDuKien
                    AND (%(boPd)s IS NULL OR maPhieuDat <> %(boPd)s))
              + (SELECT COUNT(*) FROM HOPDONG
                  WHERE maXe = %(xe)s AND trangThai = %(hdtt)s
                    AND ngayNhan < %(tra)s AND %(nhan)s < ngayTra
                    AND (%(boHd)s IS NULL OR maHopDong <> %(boHd)s))""",
                xe=maXe, pdtt=TrangThaiPhieuDat.DaXacNhan, hdtt=TrangThaiHopDong.ChuaThanhLy,
                nhan=tgNhan, tra=tgTra, boPd=boQuaPhieuDat, boHd=boQuaHopDong) or 0)
