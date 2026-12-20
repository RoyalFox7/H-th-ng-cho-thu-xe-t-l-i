"""Đăng nhập và đổi mật khẩu."""
from ..dao import NhanVienDAO
from .ho_tro import KetQuaXuLy, MatKhau


class NhanVienBUS:
    def __init__(self):
        self.nhanVienDAO = NhanVienDAO()

    def dangNhap(self, tenDangNhap, matKhau):
        """Đối chiếu tenDangNhap và matKhauHash; trả về nhân viên kèm vai trò trong duLieu."""
        if not tenDangNhap or not tenDangNhap.strip() or not matKhau:
            return KetQuaXuLy.loi("Vui lòng nhập tên đăng nhập và mật khẩu.")
        nv = self.nhanVienDAO.getByTenDangNhap(tenDangNhap.strip())
        if nv is None or not MatKhau.kiemTra(matKhau, nv.matKhauHash):
            return KetQuaXuLy.loi("Tên đăng nhập hoặc mật khẩu không đúng.")
        nv.matKhauHash = None  # không đưa chuỗi băm lên giao diện
        return KetQuaXuLy.dat("Đăng nhập thành công.", nv)

    def doiMatKhau(self, tenDangNhap, matKhauCu, matKhauMoi):
        nv = self.nhanVienDAO.getByTenDangNhap(tenDangNhap)
        if nv is None or not MatKhau.kiemTra(matKhauCu, nv.matKhauHash):
            return KetQuaXuLy.loi("Mật khẩu hiện tại không đúng.")
        if not matKhauMoi or len(matKhauMoi) < 6:
            return KetQuaXuLy.loi("Mật khẩu mới phải có ít nhất 6 ký tự.")
        self.nhanVienDAO.capNhatMatKhau(nv.maNhanVien, MatKhau.bam(matKhauMoi))
        return KetQuaXuLy.dat("Đã đổi mật khẩu.")
