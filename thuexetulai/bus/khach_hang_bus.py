"""Hồ sơ và tài khoản khách hàng.

Nhân viên dùng hồ sơ trong chức năng xử lý đặt xe (UC02, mục 3.5.2); khách hàng dùng tài khoản
để đăng ký, đăng nhập và cập nhật thông tin trên trang khách hàng.
"""
import re

from ..dao import KhachHangDAO
from ..dto import VaiTro, KhachHangDTO
from .ho_tro import KetQuaXuLy, MatKhau, PhanQuyen, ThoiGianHeThong, ngay

DO_DAI_MAT_KHAU_TOI_THIEU = 6


class KhachHangBUS:
    def __init__(self):
        self.khachHangDAO = KhachHangDAO()

    def timTheoCCCD(self, cccd):
        return self.khachHangDAO.getByCCCD(cccd.strip()) if cccd and cccd.strip() else None

    def layKhachHang(self, maKhachHang):
        return self.khachHangDAO.getById(maKhachHang)

    @staticmethod
    def _kiemTraThongTin(kh):
        """Kiểm tra các trường của hồ sơ (không xét thời gian thuê). Trả về danh sách lỗi."""
        loi = []
        if not kh.hoTen or not kh.hoTen.strip():
            loi.append("Họ tên không được để trống.")
        if not kh.CCCD or not re.fullmatch(r"\d{12}", kh.CCCD.strip()):
            loi.append("Số CCCD phải gồm 12 chữ số.")
        if not kh.soDienThoai or not re.fullmatch(r"0\d{9}", kh.soDienThoai.strip()):
            loi.append("Số điện thoại phải gồm 10 chữ số, bắt đầu bằng 0.")
        if not kh.GPLX or not kh.GPLX.strip():
            loi.append("Chưa nhập số giấy phép lái xe.")
        if kh.hanGPLX is None:
            loi.append("Chưa nhập hạn giấy phép lái xe.")
        return loi

    def kiemTraHoSo(self, kh, thoiGianNhan, thoiGianTra):
        """Kiểm tra hồ sơ trước khi đặt xe (luồng A1 của UC02). Trả về danh sách lỗi; rỗng là hợp lệ.
        GPLX phải còn hiệu lực đến hết thời gian thuê dự kiến."""
        if kh is None:
            return ["Thiếu hồ sơ khách hàng."]
        loi = self._kiemTraThongTin(kh)
        if kh.hanGPLX is not None and ngay(kh.hanGPLX) < ngay(thoiGianTra):
            loi.append("Giấy phép lái xe hết hiệu lực trước khi kết thúc thời gian thuê.")
        return loi

    def _sdtThuocTaiKhoanKhac(self, soDienThoai, maKhachHang):
        return any(kh.maKhachHang != maKhachHang
                   for kh in self.khachHangDAO.getTaiKhoanBySoDienThoai(soDienThoai))

    def luuKhachHang(self, kh, nguoiThucHien):
        """Lưu hồ sơ: CCCD đã có thì cập nhật, chưa có thì thêm mới. duLieu là mã khách hàng."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue)
        if loi:
            return KetQuaXuLy.loi(loi)
        kh.CCCD = (kh.CCCD or "").strip()
        kh.soDienThoai = (kh.soDienThoai or "").strip()
        kh.hanGPLX = ngay(kh.hanGPLX)
        cu = self.khachHangDAO.getByCCCD(kh.CCCD)
        if self._sdtThuocTaiKhoanKhac(kh.soDienThoai, cu.maKhachHang if cu else None):
            return KetQuaXuLy.loi("Số điện thoại đã được một khách hàng khác dùng để đăng nhập trang khách hàng.")
        if cu is not None:
            kh.maKhachHang = cu.maKhachHang
            self.khachHangDAO.update(kh)
            return KetQuaXuLy.dat("Đã cập nhật hồ sơ khách hàng.", kh.maKhachHang)
        kh.maKhachHang = self.khachHangDAO.taoMaMoi()
        kh.matKhauHash = None
        self.khachHangDAO.insert(kh)
        return KetQuaXuLy.dat("Đã lưu hồ sơ khách hàng mới.", kh.maKhachHang)

    # ------------------------------------------------------------------ trang khách hàng
    def dangKy(self, kh, matKhau, nhapLaiMatKhau):
        """Khách tự đăng ký tài khoản (UC14). Nếu CCCD đã có hồ sơ do nhân viên lập tại quầy và
        chưa có tài khoản, số điện thoại phải khớp với hồ sơ thì mới gắn tài khoản vào hồ sơ đó.
        duLieu là khách hàng (không kèm chuỗi băm mật khẩu)."""
        kh.hoTen = (kh.hoTen or "").strip()
        kh.CCCD = (kh.CCCD or "").strip()
        kh.soDienThoai = (kh.soDienThoai or "").strip()
        kh.GPLX = (kh.GPLX or "").strip()
        kh.hanGPLX = ngay(kh.hanGPLX)
        loi = self._kiemTraThongTin(kh)
        if kh.hanGPLX is not None and kh.hanGPLX < ThoiGianHeThong.now().date():
            loi.append("Giấy phép lái xe đã hết hạn.")
        if not matKhau or len(matKhau) < DO_DAI_MAT_KHAU_TOI_THIEU:
            loi.append(f"Mật khẩu phải có ít nhất {DO_DAI_MAT_KHAU_TOI_THIEU} ký tự.")
        elif matKhau != nhapLaiMatKhau:
            loi.append("Mật khẩu nhập lại không khớp.")
        if loi:
            return KetQuaXuLy.loi(" ".join(loi))

        cu = self.khachHangDAO.getTaiKhoanByCCCD(kh.CCCD)
        if cu is not None and cu.matKhauHash:
            return KetQuaXuLy.loi("Số CCCD này đã có tài khoản. Vui lòng đăng nhập.")
        if cu is not None and cu.soDienThoai != kh.soDienThoai:
            return KetQuaXuLy.loi("Số CCCD đã có hồ sơ tại cửa hàng với số điện thoại khác. "
                                  "Vui lòng dùng số điện thoại đã đăng ký hoặc liên hệ nhân viên.")
        if self._sdtThuocTaiKhoanKhac(kh.soDienThoai, cu.maKhachHang if cu else None):
            return KetQuaXuLy.loi("Số điện thoại đã được dùng cho một tài khoản khác.")
        bam = MatKhau.bam(matKhau)
        if cu is not None:
            kh.maKhachHang = cu.maKhachHang
            self.khachHangDAO.update(kh)
            self.khachHangDAO.capNhatMatKhau(kh.maKhachHang, bam)
            thongBao = "Đã tạo tài khoản cho hồ sơ khách hàng sẵn có."
        else:
            kh.maKhachHang = self.khachHangDAO.taoMaMoi()
            kh.matKhauHash = bam
            self.khachHangDAO.insert(kh)
            thongBao = "Đăng ký tài khoản thành công."
        kh.matKhauHash = None
        return KetQuaXuLy.dat(thongBao, kh)

    def dangNhap(self, soDienThoai, matKhau):
        """Khách đăng nhập bằng số điện thoại và mật khẩu (UC14). duLieu là khách hàng."""
        if not soDienThoai or not soDienThoai.strip() or not matKhau:
            return KetQuaXuLy.loi("Vui lòng nhập số điện thoại và mật khẩu.")
        dsTaiKhoan = self.khachHangDAO.getTaiKhoanBySoDienThoai(soDienThoai.strip())
        kh = dsTaiKhoan[0] if len(dsTaiKhoan) == 1 else None
        if kh is None or not MatKhau.kiemTra(matKhau, kh.matKhauHash):
            return KetQuaXuLy.loi("Số điện thoại hoặc mật khẩu không đúng.")
        kh.matKhauHash = None
        return KetQuaXuLy.dat("Đăng nhập thành công.", kh)

    def capNhatThongTin(self, maKhachHang, soDienThoai, GPLX, hanGPLX):
        """Khách cập nhật số điện thoại và giấy phép lái xe; họ tên và CCCD chỉ nhân viên sửa được."""
        kh = self.khachHangDAO.getById(maKhachHang)
        if kh is None:
            return KetQuaXuLy.loi("Không tìm thấy hồ sơ khách hàng.")
        kh.soDienThoai, kh.GPLX, kh.hanGPLX = (soDienThoai or "").strip(), (GPLX or "").strip(), ngay(hanGPLX)
        loi = self._kiemTraThongTin(kh)
        if loi:
            return KetQuaXuLy.loi(" ".join(loi))
        if self._sdtThuocTaiKhoanKhac(kh.soDienThoai, maKhachHang):
            return KetQuaXuLy.loi("Số điện thoại đã được dùng cho một tài khoản khác.")
        self.khachHangDAO.update(kh)
        return KetQuaXuLy.dat("Đã cập nhật thông tin.", kh)

    def doiMatKhau(self, maKhachHang, matKhauCu, matKhauMoi, nhapLai):
        kh = self.khachHangDAO.getTaiKhoanById(maKhachHang)
        if kh is None or not MatKhau.kiemTra(matKhauCu, kh.matKhauHash):
            return KetQuaXuLy.loi("Mật khẩu hiện tại không đúng.")
        if not matKhauMoi or len(matKhauMoi) < DO_DAI_MAT_KHAU_TOI_THIEU:
            return KetQuaXuLy.loi(f"Mật khẩu mới phải có ít nhất {DO_DAI_MAT_KHAU_TOI_THIEU} ký tự.")
        if matKhauMoi != nhapLai:
            return KetQuaXuLy.loi("Mật khẩu nhập lại không khớp.")
        self.khachHangDAO.capNhatMatKhau(maKhachHang, MatKhau.bam(matKhauMoi))
        return KetQuaXuLy.dat("Đã đổi mật khẩu.")
