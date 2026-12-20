"""Hồ sơ khách hàng dùng trong chức năng xử lý đặt xe (UC02, mục 3.5.2)."""
import re

from ..dao import KhachHangDAO
from ..dto import VaiTro
from .ho_tro import KetQuaXuLy, PhanQuyen, ngay


class KhachHangBUS:
    def __init__(self):
        self.khachHangDAO = KhachHangDAO()

    def timTheoCCCD(self, cccd):
        return self.khachHangDAO.getByCCCD(cccd.strip()) if cccd and cccd.strip() else None

    def layKhachHang(self, maKhachHang):
        return self.khachHangDAO.getById(maKhachHang)

    def kiemTraHoSo(self, kh, thoiGianNhan, thoiGianTra):
        """Kiểm tra hồ sơ trước khi đặt xe (luồng A1 của UC02). Trả về danh sách lỗi; rỗng là hợp lệ.
        GPLX phải còn hiệu lực đến hết thời gian thuê dự kiến."""
        loi = []
        if kh is None:
            return ["Thiếu hồ sơ khách hàng."]
        if not kh.hoTen or not kh.hoTen.strip():
            loi.append("Họ tên không được để trống.")
        if not kh.CCCD or not re.fullmatch(r"\d{12}", kh.CCCD.strip()):
            loi.append("Số CCCD phải gồm 12 chữ số.")
        if not kh.soDienThoai or not re.fullmatch(r"0\d{9}", kh.soDienThoai.strip()):
            loi.append("Số điện thoại phải gồm 10 chữ số, bắt đầu bằng 0.")
        if not kh.GPLX or not kh.GPLX.strip():
            loi.append("Chưa nhập số giấy phép lái xe.")
        if kh.hanGPLX is None or ngay(kh.hanGPLX) < ngay(thoiGianTra):
            loi.append("Giấy phép lái xe hết hiệu lực trước khi kết thúc thời gian thuê.")
        return loi

    def luuKhachHang(self, kh, nguoiThucHien):
        """Lưu hồ sơ: CCCD đã có thì cập nhật, chưa có thì thêm mới. duLieu là mã khách hàng."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue)
        if loi:
            return KetQuaXuLy.loi(loi)
        kh.CCCD = (kh.CCCD or "").strip()
        kh.hanGPLX = ngay(kh.hanGPLX)
        cu = self.khachHangDAO.getByCCCD(kh.CCCD)
        if cu is not None:
            kh.maKhachHang = cu.maKhachHang
            self.khachHangDAO.update(kh)
            return KetQuaXuLy.dat("Đã cập nhật hồ sơ khách hàng.", kh.maKhachHang)
        kh.maKhachHang = self.khachHangDAO.taoMaMoi()
        self.khachHangDAO.insert(kh)
        return KetQuaXuLy.dat("Đã lưu hồ sơ khách hàng mới.", kh.maKhachHang)
