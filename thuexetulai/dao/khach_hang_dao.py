"""Truy cập bảng KHACHHANG."""
from ..dto import KhachHangDTO
from .data_provider import DataProvider as D


class KhachHangDAO:
    _COT = "maKhachHang, hoTen, CCCD, soDienThoai, GPLX, hanGPLX"

    def getById(self, maKhachHang):
        return D.truyVanMot(f"SELECT {self._COT} FROM KHACHHANG WHERE maKhachHang = %(ma)s", KhachHangDTO, ma=maKhachHang)

    def getByCCCD(self, cccd):
        return D.truyVanMot(f"SELECT {self._COT} FROM KHACHHANG WHERE CCCD = %(cccd)s", KhachHangDTO, cccd=cccd)

    def getAll(self):
        return D.truyVan(f"SELECT {self._COT} FROM KHACHHANG ORDER BY maKhachHang", KhachHangDTO)

    def taoMaMoi(self):
        return D.sinhMa("KHACHHANG", "maKhachHang", "KH", 4)

    def insert(self, kh):
        return D.thucThi(f"INSERT INTO KHACHHANG ({self._COT}, matKhauHash) VALUES "
                         "(%(maKhachHang)s, %(hoTen)s, %(CCCD)s, %(soDienThoai)s, %(GPLX)s, %(hanGPLX)s, %(matKhauHash)s)",
                         **vars(kh)) == 1

    def update(self, kh):
        """Cập nhật hồ sơ; không đụng tới mật khẩu tài khoản."""
        return D.thucThi("UPDATE KHACHHANG SET hoTen = %(hoTen)s, CCCD = %(CCCD)s, soDienThoai = %(soDienThoai)s, "
                         "GPLX = %(GPLX)s, hanGPLX = %(hanGPLX)s WHERE maKhachHang = %(maKhachHang)s",
                         **vars(kh)) == 1

    # ------------------------------------------------ tài khoản trên trang khách hàng
    def getTaiKhoanByCCCD(self, cccd):
        return D.truyVanMot(f"SELECT {self._COT}, matKhauHash FROM KHACHHANG WHERE CCCD = %(cccd)s",
                            KhachHangDTO, cccd=cccd)

    def getTaiKhoanBySoDienThoai(self, soDienThoai):
        """Các khách hàng đã có tài khoản dùng số điện thoại này (tối đa một nếu dữ liệu đúng ràng buộc)."""
        return D.truyVan(f"SELECT {self._COT}, matKhauHash FROM KHACHHANG "
                         "WHERE soDienThoai = %(sdt)s AND matKhauHash IS NOT NULL", KhachHangDTO, sdt=soDienThoai)

    def getTaiKhoanById(self, maKhachHang):
        return D.truyVanMot(f"SELECT {self._COT}, matKhauHash FROM KHACHHANG WHERE maKhachHang = %(ma)s",
                            KhachHangDTO, ma=maKhachHang)

    def capNhatMatKhau(self, maKhachHang, matKhauHash):
        return D.thucThi("UPDATE KHACHHANG SET matKhauHash = %(mk)s WHERE maKhachHang = %(ma)s",
                         mk=matKhauHash, ma=maKhachHang) == 1
