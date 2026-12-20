"""Ghi nhận hư hỏng và chi phí phát sinh (UC11, mục 3.5.5)."""
from decimal import Decimal

from ..dao import PhatSinhDAO
from ..dto import VaiTro, TrangThaiPhatSinh
from .ho_tro import KetQuaXuLy, PhanQuyen


class PhatSinhBUS:
    def __init__(self):
        self.phatSinhDAO = PhatSinhDAO()

    def kiemTraPhatSinh(self, ps, daThongNhat, nguoiThucHien):
        """Kiểm tra một khoản phát sinh do frmPhatSinh nhập và gán trạng thái: "Đã xác nhận" khi hai bên
        đã thống nhất mức phí, ngược lại "Chờ xác nhận" (luồng A1). Khoản hợp lệ được giao diện giữ lại
        để lưu cùng biên bản nhận trả."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue)
        if loi:
            return KetQuaXuLy.loi(loi)
        if ps is None or not (ps.moTa or "").strip() or not (ps.canCuTinhPhi or "").strip():
            return KetQuaXuLy.loi("Vui lòng nhập mô tả và căn cứ tính phí.")
        ps.soTien = Decimal(ps.soTien)
        if ps.soTien < 0:
            return KetQuaXuLy.loi("Số tiền không được âm.")
        if daThongNhat and ps.soTien == 0:
            return KetQuaXuLy.loi("Khoản đã thống nhất phải có số tiền lớn hơn 0.")
        ps.maNhanVien = nguoiThucHien.maNhanVien
        ps.trangThaiXacNhan = TrangThaiPhatSinh.DaXacNhan if daThongNhat else TrangThaiPhatSinh.ChoXacNhan
        return KetQuaXuLy.dat(f"Khoản phát sinh hợp lệ ({ps.trangThaiXacNhan}).", ps)

    def xacNhanChiPhi(self, maPhatSinh, soTienThongNhat, nguoiThucHien):
        """Xác nhận một khoản đang chờ khi hai bên đã thống nhất mức phí (nút Xác nhận chi phí)."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue)
        if loi:
            return KetQuaXuLy.loi(loi)
        ps = self.phatSinhDAO.getById(maPhatSinh)
        if ps is None:
            return KetQuaXuLy.loi(f"Không tìm thấy khoản phát sinh {maPhatSinh}.")
        if ps.trangThaiXacNhan != TrangThaiPhatSinh.ChoXacNhan:
            return KetQuaXuLy.loi("Khoản phát sinh đã được xác nhận trước đó.")
        if Decimal(soTienThongNhat) <= 0:
            return KetQuaXuLy.loi("Số tiền thống nhất phải lớn hơn 0.")
        self.phatSinhDAO.capNhatXacNhan(maPhatSinh, Decimal(soTienThongNhat), TrangThaiPhatSinh.DaXacNhan)
        return KetQuaXuLy.dat(f"Đã xác nhận khoản phát sinh {maPhatSinh}.")

    def layTheoHopDong(self, maHopDong):
        return self.phatSinhDAO.getTheoHopDong(maHopDong)
