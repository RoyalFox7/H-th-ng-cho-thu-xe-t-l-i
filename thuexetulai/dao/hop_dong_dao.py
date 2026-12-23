"""Truy cập bảng HOPDONG."""
from ..dto import TrangThaiPhieuDat, TrangThaiHopDong, LoaiBienBan, HopDongDTO
from .data_provider import DataProvider as D


class HopDongDAO:
    _COT = ("maHopDong, maPhieuDat, maKhachHang, maXe, maNhanVienLap, ngayLap, ngayNhan, ngayTra, donGia, "
            "tienCoc, dieuKhoan, trangThai")

    def getById(self, maHopDong):
        return D.truyVanMot(f"SELECT {self._COT} FROM HOPDONG WHERE maHopDong = %(ma)s", HopDongDTO, ma=maHopDong)

    def getByPhieuDat(self, maPhieuDat):
        return D.truyVanMot(f"SELECT {self._COT} FROM HOPDONG WHERE maPhieuDat = %(pd)s", HopDongDTO, pd=maPhieuDat)

    def getTheoTrangThai(self, trangThai):
        return D.truyVan(f"SELECT {self._COT} FROM HOPDONG WHERE trangThai = %(tt)s ORDER BY ngayNhan",
                         HopDongDTO, tt=trangThai)

    def getByKhachHang(self, maKhachHang):
        return D.truyVan(f"SELECT {self._COT} FROM HOPDONG WHERE maKhachHang = %(kh)s ORDER BY ngayLap DESC",
                         HopDongDTO, kh=maKhachHang)

    def getChoQuyetToan(self):
        """Hợp đồng "Chưa thanh lý" đã có biên bản nhận trả: danh sách chờ quyết toán của Kế toán."""
        return D.truyVan(f"""SELECT {self._COT} FROM HOPDONG h WHERE h.trangThai = %(tt)s
                             AND EXISTS (SELECT 1 FROM BIENBANGIAONHAN b
                                         WHERE b.maHopDong = h.maHopDong AND b.loaiBienBan = %(loai)s)
                             ORDER BY h.ngayTra""", HopDongDTO,
                         tt=TrangThaiHopDong.ChuaThanhLy, loai=LoaiBienBan.NhanTra)

    def taoMaMoi(self):
        return D.sinhMa("HOPDONG", "maHopDong", "HD", 4)

    def insert(self, hd):
        return D.thucThi(f"INSERT INTO HOPDONG ({self._COT}) VALUES (%(maHopDong)s, %(maPhieuDat)s, %(maKhachHang)s, "
                         "%(maXe)s, %(maNhanVienLap)s, %(ngayLap)s, %(ngayNhan)s, %(ngayTra)s, %(donGia)s, %(tienCoc)s, "
                         "%(dieuKhoan)s, %(trangThai)s)", **vars(hd)) == 1

    def updateBanNhap(self, hd):
        """Cập nhật nội dung bản nháp (chỉ áp dụng khi hợp đồng còn ở trạng thái "Nháp")."""
        return D.thucThi("UPDATE HOPDONG SET ngayNhan = %(ngayNhan)s, ngayTra = %(ngayTra)s, donGia = %(donGia)s, "
                         "tienCoc = %(tienCoc)s, dieuKhoan = %(dieuKhoan)s "
                         "WHERE maHopDong = %(maHopDong)s AND trangThai = %(nhap)s",
                         nhap=TrangThaiHopDong.Nhap, **vars(hd)) == 1

    def kichHoat(self, maHopDong):
        """Kích hoạt hợp đồng: hợp đồng chuyển "Chưa thanh lý", phiếu đặt chuyển "Đã lập hợp đồng".
        Hai lệnh chạy trong cùng một giao dịch CSDL."""
        with D.batDauGiaoDich() as gd:
            n = D.thucThi("UPDATE HOPDONG SET trangThai = %(tt)s WHERE maHopDong = %(ma)s AND trangThai = %(nhap)s",
                          tt=TrangThaiHopDong.ChuaThanhLy, ma=maHopDong, nhap=TrangThaiHopDong.Nhap)
            if n != 1:
                return False
            D.thucThi("UPDATE PHIEUDATXE SET trangThai = %(tt)s "
                      "WHERE maPhieuDat = (SELECT maPhieuDat FROM HOPDONG WHERE maHopDong = %(ma)s)",
                      tt=TrangThaiPhieuDat.DaLapHopDong, ma=maHopDong)
            gd.hoanTat()
            return True

    def capNhatTrangThai(self, maHopDong, trangThai):
        return D.thucThi("UPDATE HOPDONG SET trangThai = %(tt)s WHERE maHopDong = %(ma)s",
                         tt=trangThai, ma=maHopDong) == 1

    def demHopDongDangThue(self, maXe):
        return int(D.layGiaTri("SELECT COUNT(*) FROM HOPDONG WHERE maXe = %(xe)s AND trangThai = %(tt)s",
                               xe=maXe, tt=TrangThaiHopDong.ChuaThanhLy) or 0)
