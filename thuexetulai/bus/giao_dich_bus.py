"""Ghi nhận giao dịch thu cọc (UC05, mục 3.5.3)."""
from decimal import Decimal

from ..dao import GiaoDichDAO, HopDongDAO
from ..dto import VaiTro, TrangThaiHopDong, LoaiGiaoDich, PhuongThucThanhToan, TrangThaiGiaoDich, GiaoDichThanhToanDTO
from .ho_tro import KetQuaXuLy, PhanQuyen, ThoiGianHeThong, tien


def kiemTraPhuongThuc(pt):
    if pt in (PhuongThucThanhToan.TienMat, PhuongThucThanhToan.ChuyenKhoan):
        return None
    return 'Phương thức chỉ nhận "Tiền mặt" hoặc "Chuyển khoản".'


class GiaoDichBUS:
    def __init__(self):
        self.giaoDichDAO = GiaoDichDAO()
        self.hopDongDAO = HopDongDAO()

    def ghiNhanThuCoc(self, maHopDong, soTien, phuongThuc, nguoiThucHien):
        """Kế toán xác nhận đã nhận tiền cọc. Có thể thu nhiều lần (luồng A2: khách nộp bổ sung);
        chỉ ghi nhận khi tiền đã thực nhận (luồng A1: chuyển khoản thất bại thì không gọi hàm này)."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.KeToan) or kiemTraPhuongThuc(phuongThuc)
        if loi:
            return KetQuaXuLy.loi(loi)
        hd = self.hopDongDAO.getById(maHopDong)
        if hd is None:
            return KetQuaXuLy.loi(f"Không tìm thấy hợp đồng {maHopDong}.")
        if hd.trangThai != TrangThaiHopDong.Nhap:
            return KetQuaXuLy.loi('Chỉ thu cọc cho hợp đồng đang ở trạng thái "Nháp".')
        soTien = Decimal(soTien)
        if soTien <= 0:
            return KetQuaXuLy.loi("Số tiền thực nhận phải lớn hơn 0.")
        daThu = self.tongTienCocDaThu(maHopDong)
        if daThu + soTien > hd.tienCoc:
            return KetQuaXuLy.loi(f"Tổng tiền cọc sẽ vượt mức cọc của hợp đồng ({tien(hd.tienCoc)}đ, đã thu {tien(daThu)}đ).")
        gd = GiaoDichThanhToanDTO(maHopDong=maHopDong, maNhanVien=nguoiThucHien.maNhanVien,
                                  loaiGiaoDich=LoaiGiaoDich.ThuCoc, soTien=soTien, thoiDiem=ThoiGianHeThong.now(),
                                  phuongThuc=phuongThuc, trangThai=TrangThaiGiaoDich.DaXacNhan)
        self.giaoDichDAO.insert(gd)
        conThieu = hd.tienCoc - daThu - soTien
        return KetQuaXuLy.dat("Đã nhận đủ tiền cọc." if conThieu == 0 else
                              f"Đã ghi nhận. Còn thiếu {tien(conThieu)}đ tiền cọc.", gd.maGiaoDich)

    def tongTienCocDaThu(self, maHopDong):
        return self.giaoDichDAO.tongTheoLoai(maHopDong, LoaiGiaoDich.ThuCoc)

    def daThuDuCoc(self, hd):
        return self.tongTienCocDaThu(hd.maHopDong) >= hd.tienCoc

    def layGiaoDich(self, maHopDong):
        return self.giaoDichDAO.getByHopDong(maHopDong)
