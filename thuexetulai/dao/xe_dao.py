"""Truy cập bảng XE."""
from ..dto import TinhTrangXe, XeDTO
from .data_provider import DataProvider as D


class XeDAO:
    _COT = "maXe, bienSo, loaiXe, hangXe, dongXe, soCho, donGiaThue, tinhTrang"

    def getAll(self):
        return D.truyVan(f"SELECT {self._COT} FROM XE ORDER BY maXe", XeDTO)

    def timKiem(self, tuKhoa, loaiXe=None, tinhTrang=None):
        """Tìm theo biển số, hãng hoặc dòng xe (chứa chuỗi), có thể lọc thêm loại xe và tình trạng."""
        return D.truyVan(f"""SELECT {self._COT} FROM XE
                             WHERE (bienSo LIKE %(tk)s OR dongXe LIKE %(tk)s OR hangXe LIKE %(tk)s)
                               AND (%(loai)s IS NULL OR loaiXe = %(loai)s)
                               AND (%(tt)s IS NULL OR tinhTrang = %(tt)s)
                             ORDER BY maXe""", XeDTO,
                         tk="%" + (tuKhoa or "").strip() + "%", loai=loaiXe or None, tt=tinhTrang or None)

    def getById(self, maXe):
        return D.truyVanMot(f"SELECT {self._COT} FROM XE WHERE maXe = %(ma)s", XeDTO, ma=maXe)

    def getByBienSo(self, bienSo):
        return D.truyVanMot(f"SELECT {self._COT} FROM XE WHERE bienSo = %(bs)s", XeDTO, bs=bienSo)

    def getXeCoTheChoThue(self, loaiXe):
        """Xe thuộc loại yêu cầu có thể đưa vào xét lịch (UC03): chỉ loại xe đang
        "Cần sửa chữa / Bảo dưỡng"; xe đang cho thuê vẫn được xét vì có thể trống
        trong khoảng thời gian khách yêu cầu."""
        return D.truyVan(f"SELECT {self._COT} FROM XE WHERE loaiXe = %(loai)s AND tinhTrang <> %(bd)s "
                         "ORDER BY donGiaThue, maXe", XeDTO, loai=loaiXe, bd=TinhTrangXe.CanSuaChua)

    def khoaXe(self, maXe):
        """Khóa dòng XE đến hết giao dịch (SELECT ... FOR UPDATE). Hai giao dịch cùng giữ lịch
        cho một xe sẽ chạy lần lượt, nên không thể cùng vượt qua bước kiểm tra trùng lịch."""
        return D.layGiaTri("SELECT maXe FROM XE WHERE maXe = %(ma)s FOR UPDATE", ma=maXe) is not None

    def taoMaMoi(self):
        return D.sinhMa("XE", "maXe", "XE", 3)

    def insert(self, xe):
        return D.thucThi(f"INSERT INTO XE ({self._COT}) VALUES (%(maXe)s, %(bienSo)s, %(loaiXe)s, %(hangXe)s, "
                         "%(dongXe)s, %(soCho)s, %(donGiaThue)s, %(tinhTrang)s)", **vars(xe)) == 1

    def update(self, xe):
        return D.thucThi("UPDATE XE SET bienSo = %(bienSo)s, loaiXe = %(loaiXe)s, hangXe = %(hangXe)s, "
                         "dongXe = %(dongXe)s, soCho = %(soCho)s, donGiaThue = %(donGiaThue)s, tinhTrang = %(tinhTrang)s "
                         "WHERE maXe = %(maXe)s", **vars(xe)) == 1

    def delete(self, maXe):
        return D.thucThi("DELETE FROM XE WHERE maXe = %(ma)s", ma=maXe) == 1

    def capNhatTinhTrang(self, maXe, tinhTrang):
        return D.thucThi("UPDATE XE SET tinhTrang = %(tt)s WHERE maXe = %(ma)s", tt=tinhTrang, ma=maXe) == 1

    def demThamChieu(self, maXe):
        """Số phiếu đặt và hợp đồng tham chiếu tới xe (xe đã có lịch sử thì không xóa vật lý)."""
        return int(D.layGiaTri("SELECT (SELECT COUNT(*) FROM PHIEUDATXE WHERE maXe = %(ma)s) "
                               "+ (SELECT COUNT(*) FROM HOPDONG WHERE maXe = %(ma)s)", ma=maXe) or 0)
