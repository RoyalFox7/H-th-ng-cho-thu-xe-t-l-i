"""Truy cập bảng BIENBANGIAONHAN."""
from ..dto import BienBanGiaoNhanDTO
from .data_provider import DataProvider as D


class BienBanDAO:
    _COT = "maBienBan, maHopDong, maNhanVien, loaiBienBan, thoiGian, soKm, mucNhienLieuPin, tinhTrangXe, giayToPhuKien"

    def getByHopDong(self, maHopDong, loaiBienBan):
        return D.truyVanMot(f"SELECT {self._COT} FROM BIENBANGIAONHAN WHERE maHopDong = %(hd)s AND loaiBienBan = %(loai)s",
                            BienBanGiaoNhanDTO, hd=maHopDong, loai=loaiBienBan)

    def getById(self, maBienBan):
        return D.truyVanMot(f"SELECT {self._COT} FROM BIENBANGIAONHAN WHERE maBienBan = %(ma)s",
                            BienBanGiaoNhanDTO, ma=maBienBan)

    def taoMaMoi(self):
        return D.sinhMa("BIENBANGIAONHAN", "maBienBan", "BB", 4)

    def insert(self, bb):
        """Thêm biên bản, trả về mã biên bản."""
        if not bb.maBienBan:
            bb.maBienBan = self.taoMaMoi()
        D.thucThi(f"INSERT INTO BIENBANGIAONHAN ({self._COT}) VALUES (%(maBienBan)s, %(maHopDong)s, %(maNhanVien)s, "
                  "%(loaiBienBan)s, %(thoiGian)s, %(soKm)s, %(mucNhienLieuPin)s, %(tinhTrangXe)s, %(giayToPhuKien)s)",
                  **vars(bb))
        return bb.maBienBan
