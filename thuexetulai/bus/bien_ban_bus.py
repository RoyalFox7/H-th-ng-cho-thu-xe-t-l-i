"""Chức năng bàn giao / nhận trả xe (UC06, UC07, mục 3.5.4)."""
import math
from datetime import timedelta
from decimal import Decimal

from ..dao import DataProvider, HopDongDAO, KhachHangDAO, GiaoDichDAO, BienBanDAO, PhatSinhDAO, XeDAO
from ..dto import VaiTro, TinhTrangXe, TrangThaiHopDong, LoaiBienBan, LoaiGiaoDich, TrangThaiPhatSinh
from .ho_tro import KetQuaXuLy, PhanQuyen, ThoiGianHeThong, tien, ngay

# Bàn giao sớm hơn giờ nhận trong hợp đồng tối đa 60 phút (thời gian chuẩn bị xe, làm thủ tục).
BAN_GIAO_SOM_TOI_DA = timedelta(minutes=60)
# Sai lệch đồng hồ cho phép khi kiểm tra thời điểm biên bản không ở tương lai.
SAI_LECH_DONG_HO = timedelta(minutes=5)


def _soGon(x):
    """100.00 -> '100', 62.50 -> '62.5'."""
    s = f"{Decimal(x):.1f}"
    return s[:-2] if s.endswith(".0") else s


class BienBanBUS:
    def __init__(self):
        self.hopDongDAO = HopDongDAO()
        self.khachHangDAO = KhachHangDAO()
        self.giaoDichDAO = GiaoDichDAO()
        self.bienBanDAO = BienBanDAO()
        self.phatSinhDAO = PhatSinhDAO()
        self.xeDAO = XeDAO()

    def kiemTraDieuKienBanGiao(self, maHopDong, thoiDiemGiao):
        """Bước 1 của UC06: hợp đồng hiệu lực, GPLX còn hạn, đã thu đủ cọc, xe sẵn sàng."""
        hd = self.hopDongDAO.getById(maHopDong)
        if hd is None:
            return KetQuaXuLy.loi(f"Không tìm thấy hợp đồng {maHopDong}.")
        if hd.trangThai != TrangThaiHopDong.ChuaThanhLy:
            return KetQuaXuLy.loi("Hợp đồng chưa có hiệu lực hoặc đã kết thúc.")
        if self.bienBanDAO.getByHopDong(maHopDong, LoaiBienBan.BanGiao) is not None:
            return KetQuaXuLy.loi("Hợp đồng đã có biên bản bàn giao.")
        if thoiDiemGiao < hd.ngayNhan - BAN_GIAO_SOM_TOI_DA:
            return KetQuaXuLy.loi(f"Chưa đến giờ nhận xe theo hợp đồng ({hd.ngayNhan:%d/%m/%Y %H:%M}); "
                                  "chỉ được bàn giao sớm tối đa 60 phút.")
        if thoiDiemGiao >= hd.ngayTra:
            return KetQuaXuLy.loi("Thời điểm bàn giao đã qua thời gian trả xe của hợp đồng.")
        kh = self.khachHangDAO.getById(hd.maKhachHang)
        if ngay(kh.hanGPLX) < ngay(thoiDiemGiao):
            return KetQuaXuLy.loi("Giấy phép lái xe của khách đã hết hiệu lực.")
        tongCoc = self.giaoDichDAO.tongTheoLoai(maHopDong, LoaiGiaoDich.ThuCoc)
        if tongCoc < hd.tienCoc:
            return KetQuaXuLy.loi(f"Chưa thu đủ tiền cọc ({tien(tongCoc)}đ / {tien(hd.tienCoc)}đ).")
        xe = self.xeDAO.getById(hd.maXe)
        if xe.tinhTrang != TinhTrangXe.SanSang:
            return KetQuaXuLy.loi(f'Xe đang ở tình trạng "{xe.tinhTrang}", chưa thể bàn giao.')
        return KetQuaXuLy.dat("Đủ điều kiện bàn giao.")

    def lapBienBanBanGiao(self, bb, nguoiThucHien):
        """Lập biên bản bàn giao và chuyển xe sang "Đang thuê" trong cùng một giao dịch."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue) or self._kiemTraThongSo(bb)
        if loi:
            return KetQuaXuLy.loi(loi)
        dk = self.kiemTraDieuKienBanGiao(bb.maHopDong, bb.thoiGian)
        if not dk.thanhCong:
            return dk
        hd = self.hopDongDAO.getById(bb.maHopDong)
        with DataProvider.batDauGiaoDich() as gd:
            bb.loaiBienBan = LoaiBienBan.BanGiao
            bb.maNhanVien = nguoiThucHien.maNhanVien
            bb.maBienBan = None
            ma = self.bienBanDAO.insert(bb)
            self.xeDAO.capNhatTinhTrang(hd.maXe, TinhTrangXe.DangThue)
            gd.hoanTat()
        return KetQuaXuLy.dat(f"Đã lập biên bản bàn giao {ma}.", ma)

    def layBienBanBanGiao(self, maHopDong):
        return self.bienBanDAO.getByHopDong(maHopDong, LoaiBienBan.BanGiao)

    def layBienBanNhanTra(self, maHopDong):
        return self.bienBanDAO.getByHopDong(maHopDong, LoaiBienBan.NhanTra)

    def tinhSoGioTre(self, maHopDong, thoiDiemTra):
        """Số giờ trả trễ (làm tròn xuống) so với ngày trả trong hợp đồng; 0 nếu không trễ."""
        hd = self.hopDongDAO.getById(maHopDong)
        if hd is None or thoiDiemTra <= hd.ngayTra:
            return 0
        return math.floor((thoiDiemTra - hd.ngayTra).total_seconds() / 3600)

    def doiChieuHienTrang(self, bbGiao, bbTra):
        """Đối chiếu hiện trạng lúc nhận trả với biên bản bàn giao (UC07). Mỗi dòng là một chênh lệch."""
        ds = []
        if bbGiao is None or bbTra is None:
            return ds
        ds.append(f"Số km: {tien(bbGiao.soKm)} → {tien(bbTra.soKm)} (đã chạy {tien(bbTra.soKm - bbGiao.soKm)} km)")
        if bbTra.mucNhienLieuPin < bbGiao.mucNhienLieuPin:
            ds.append(f"Nhiên liệu/pin giảm: {_soGon(bbGiao.mucNhienLieuPin)}% → {_soGon(bbTra.mucNhienLieuPin)}%")
        if (bbGiao.tinhTrangXe or "").strip().lower() != (bbTra.tinhTrangXe or "").strip().lower():
            ds.append(f'Tình trạng xe: "{bbGiao.tinhTrangXe}" → "{bbTra.tinhTrangXe}"')
        if (bbGiao.giayToPhuKien or "").strip().lower() != (bbTra.giayToPhuKien or "").strip().lower():
            ds.append(f'Giấy tờ / phụ kiện: "{bbGiao.giayToPhuKien}" → "{bbTra.giayToPhuKien}"')
        return ds

    def lapBienBanNhanTra(self, bb, dsPhatSinh, tinhTrangXeSauNhan, nguoiThucHien):
        """Lập biên bản nhận trả cùng các khoản phát sinh và cập nhật tình trạng xe,
        tất cả trong một giao dịch (bước 3-5 của UC06, luồng A3)."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue) or self._kiemTraThongSo(bb)
        if loi:
            return KetQuaXuLy.loi(loi)
        if tinhTrangXeSauNhan not in (TinhTrangXe.SanSang, TinhTrangXe.CanSuaChua):
            return KetQuaXuLy.loi('Tình trạng xe sau khi nhận chỉ là "Sẵn sàng" hoặc "Cần sửa chữa / Bảo dưỡng".')
        hd = self.hopDongDAO.getById(bb.maHopDong)
        if hd is None or hd.trangThai != TrangThaiHopDong.ChuaThanhLy:
            return KetQuaXuLy.loi("Hợp đồng không ở trạng thái đang thuê.")
        bbGiao = self.bienBanDAO.getByHopDong(bb.maHopDong, LoaiBienBan.BanGiao)
        if bbGiao is None:
            return KetQuaXuLy.loi("Chưa có biên bản bàn giao để đối chiếu.")
        if self.bienBanDAO.getByHopDong(bb.maHopDong, LoaiBienBan.NhanTra) is not None:
            return KetQuaXuLy.loi("Hợp đồng đã có biên bản nhận trả.")
        if bb.thoiGian < bbGiao.thoiGian:
            return KetQuaXuLy.loi("Thời điểm nhận trả không được trước thời điểm bàn giao.")
        if bb.soKm < bbGiao.soKm:
            return KetQuaXuLy.loi("Số km lúc trả không được nhỏ hơn lúc bàn giao.")
        dsPhatSinh = dsPhatSinh or []
        for ps in dsPhatSinh:
            if (not ps.moTa or not ps.moTa.strip() or not ps.canCuTinhPhi or not ps.canCuTinhPhi.strip()
                    or ps.soTien < 0
                    or ps.trangThaiXacNhan not in (TrangThaiPhatSinh.DaXacNhan, TrangThaiPhatSinh.ChoXacNhan)):
                return KetQuaXuLy.loi("Có khoản phát sinh chưa hợp lệ; hãy kiểm tra lại qua PhatSinhBUS.kiemTraPhatSinh.")
        with DataProvider.batDauGiaoDich() as gd:
            bb.loaiBienBan = LoaiBienBan.NhanTra
            bb.maNhanVien = nguoiThucHien.maNhanVien
            bb.maBienBan = None
            ma = self.bienBanDAO.insert(bb)
            for ps in dsPhatSinh:
                ps.maPhatSinh = None
                ps.maBienBan = ma
                ps.maNhanVien = ps.maNhanVien or nguoiThucHien.maNhanVien
                self.phatSinhDAO.insert(ps)
            self.xeDAO.capNhatTinhTrang(hd.maXe, tinhTrangXeSauNhan)
            gd.hoanTat()
        return KetQuaXuLy.dat(f"Đã lập biên bản nhận trả {ma} với {len(dsPhatSinh)} khoản phát sinh.", ma)

    @staticmethod
    def _kiemTraThongSo(bb):
        if bb is None or not bb.maHopDong:
            return "Chưa chọn hợp đồng."
        if bb.thoiGian is None:
            return "Chưa nhập thời điểm."
        if bb.thoiGian > ThoiGianHeThong.now() + SAI_LECH_DONG_HO:
            return "Thời điểm lập biên bản không được ở tương lai."
        if bb.soKm < 0:
            return "Số km không hợp lệ."
        if not 0 <= bb.mucNhienLieuPin <= 100:
            return "Mức nhiên liệu/pin phải từ 0 đến 100%."
        if not bb.tinhTrangXe or not bb.tinhTrangXe.strip():
            return "Chưa ghi tình trạng xe."
        return None
