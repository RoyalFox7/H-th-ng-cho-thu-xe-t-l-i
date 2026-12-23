"""Truy cập bảng PHIEUDATXE."""
from ..dto import TrangThaiPhieuDat, TrangThaiHopDong, PhieuDatXeDTO
from .data_provider import DataProvider as D

_CHO, _DA = TrangThaiPhieuDat.ChoXacNhan, TrangThaiPhieuDat.DaXacNhan


class PhieuDatXeDAO:
    _COT = ("maPhieuDat, maKhachHang, maXe, maNhanVienTiepNhan, thoiGianNhanDuKien, thoiGianTraDuKien, "
            "ngayDat, trangThai, ghiChu")

    def getById(self, maPhieuDat):
        return D.truyVanMot(f"SELECT {self._COT} FROM PHIEUDATXE WHERE maPhieuDat = %(ma)s", PhieuDatXeDTO, ma=maPhieuDat)

    def getDaXacNhan(self):
        return D.truyVan(f"SELECT {self._COT} FROM PHIEUDATXE WHERE trangThai = %(tt)s ORDER BY thoiGianNhanDuKien",
                         PhieuDatXeDTO, tt=_DA)

    def getChoXacNhan(self):
        """Yêu cầu đặt xe khách gửi qua trang khách hàng, gửi trước xếp trước."""
        return D.truyVan(f"SELECT {self._COT} FROM PHIEUDATXE WHERE trangThai = %(tt)s ORDER BY ngayDat, maPhieuDat",
                         PhieuDatXeDTO, tt=_CHO)

    def getByKhachHang(self, maKhachHang):
        return D.truyVan(f"SELECT {self._COT} FROM PHIEUDATXE WHERE maKhachHang = %(kh)s "
                         "ORDER BY ngayDat DESC, maPhieuDat DESC", PhieuDatXeDTO, kh=maKhachHang)

    def demChoXacNhanCuaKhach(self, maKhachHang):
        return int(D.layGiaTri("SELECT COUNT(*) FROM PHIEUDATXE WHERE maKhachHang = %(kh)s AND trangThai = %(tt)s",
                               kh=maKhachHang, tt=_CHO) or 0)

    def taoMaMoi(self):
        return D.sinhMa("PHIEUDATXE", "maPhieuDat", "PD", 4)

    def insert(self, pd):
        return D.thucThi(f"INSERT INTO PHIEUDATXE ({self._COT}) VALUES (%(maPhieuDat)s, %(maKhachHang)s, %(maXe)s, "
                         "%(maNhanVienTiepNhan)s, %(thoiGianNhanDuKien)s, %(thoiGianTraDuKien)s, %(ngayDat)s, "
                         "%(trangThai)s, %(ghiChu)s)", **vars(pd)) == 1

    def capNhatTrangThai(self, maPhieuDat, trangThai, ghiChu=None):
        return D.thucThi("UPDATE PHIEUDATXE SET trangThai = %(tt)s, ghiChu = COALESCE(%(gc)s, ghiChu) "
                         "WHERE maPhieuDat = %(ma)s", tt=trangThai, gc=ghiChu, ma=maPhieuDat) == 1

    def xacNhanYeuCau(self, maPhieuDat, maNhanVien):
        """Nhân viên duyệt yêu cầu của khách: ghi nhân viên tiếp nhận, chuyển "Đã xác nhận"."""
        return D.thucThi("UPDATE PHIEUDATXE SET trangThai = %(da)s, maNhanVienTiepNhan = %(nv)s "
                         "WHERE maPhieuDat = %(ma)s AND trangThai = %(cho)s",
                         da=_DA, nv=maNhanVien, ma=maPhieuDat, cho=_CHO) == 1

    def capNhatLich(self, maPhieuDat, maXe, tgNhan, tgTra):
        return D.thucThi("UPDATE PHIEUDATXE SET maXe = %(xe)s, thoiGianNhanDuKien = %(nhan)s, "
                         "thoiGianTraDuKien = %(tra)s WHERE maPhieuDat = %(ma)s",
                         xe=maXe, nhan=tgNhan, tra=tgTra, ma=maPhieuDat) == 1

    def demPhieuConHieuLuc(self, maXe):
        """Số phiếu đặt còn giữ lịch ("Chờ xác nhận" hoặc "Đã xác nhận") của xe."""
        return int(D.layGiaTri("SELECT COUNT(*) FROM PHIEUDATXE WHERE maXe = %(xe)s AND trangThai IN (%(cho)s, %(da)s)",
                               xe=maXe, cho=_CHO, da=_DA) or 0)

    def demLichTrung(self, maXe, tgNhan, tgTra, boQuaPhieuDat=None, boQuaHopDong=None):
        """Đếm số lịch giữ xe giao với khoảng [tgNhan, tgTra): phiếu đặt "Chờ xác nhận" hoặc "Đã xác nhận"
        và hợp đồng "Chưa thanh lý" (ràng buộc không trùng lịch thuê, mục 3.2.2).
        Yêu cầu khách đang chờ duyệt cũng giữ lịch để hai khách không đặt trùng một xe.
        Hai khoảng giao nhau khi bắt đầu của khoảng này nhỏ hơn kết thúc của khoảng kia và ngược lại."""
        return int(D.layGiaTri("""SELECT
                (SELECT COUNT(*) FROM PHIEUDATXE
                  WHERE maXe = %(xe)s AND trangThai IN (%(cho)s, %(da)s)
                    AND thoiGianNhanDuKien < %(tra)s AND %(nhan)s < thoiGianTraDuKien
                    AND (%(boPd)s IS NULL OR maPhieuDat <> %(boPd)s))
              + (SELECT COUNT(*) FROM HOPDONG
                  WHERE maXe = %(xe)s AND trangThai = %(hdtt)s
                    AND ngayNhan < %(tra)s AND %(nhan)s < ngayTra
                    AND (%(boHd)s IS NULL OR maHopDong <> %(boHd)s))""",
                xe=maXe, cho=_CHO, da=_DA, hdtt=TrangThaiHopDong.ChuaThanhLy,
                nhan=tgNhan, tra=tgTra, boPd=boQuaPhieuDat, boHd=boQuaHopDong) or 0)
