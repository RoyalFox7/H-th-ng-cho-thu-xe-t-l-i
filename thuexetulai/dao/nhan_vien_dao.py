"""Truy cập bảng NHANVIEN."""
from ..dto import NhanVienDTO
from .data_provider import DataProvider as D


class NhanVienDAO:
    _COT = "maNhanVien, hoTen, vaiTro, soDienThoai, tenDangNhap, matKhauHash"

    def getByTenDangNhap(self, tenDangNhap):
        return D.truyVanMot(f"SELECT {self._COT} FROM NHANVIEN WHERE tenDangNhap = %(ten)s", NhanVienDTO, ten=tenDangNhap)

    def getById(self, maNhanVien):
        return D.truyVanMot(f"SELECT {self._COT} FROM NHANVIEN WHERE maNhanVien = %(ma)s", NhanVienDTO, ma=maNhanVien)

    def getAll(self):
        return D.truyVan(f"SELECT {self._COT} FROM NHANVIEN ORDER BY maNhanVien", NhanVienDTO)

    def insert(self, nv):
        return D.thucThi(f"INSERT INTO NHANVIEN ({self._COT}) VALUES "
                         "(%(maNhanVien)s, %(hoTen)s, %(vaiTro)s, %(soDienThoai)s, %(tenDangNhap)s, %(matKhauHash)s)",
                         **vars(nv)) == 1

    def capNhatMatKhau(self, maNhanVien, matKhauHash):
        return D.thucThi("UPDATE NHANVIEN SET matKhauHash = %(mk)s WHERE maNhanVien = %(ma)s",
                         mk=matKhauHash, ma=maNhanVien) == 1
