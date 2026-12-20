"""Chức năng xử lý đặt xe (UC02, UC03, mục 3.5.2)."""
import math
from dataclasses import dataclass, field
from datetime import timedelta

from ..dao import DataProvider, XeDAO, PhieuDatXeDAO, KhachHangDAO
from ..dto import VaiTro, TinhTrangXe, TrangThaiPhieuDat, PhieuDatXeDTO
from .ho_tro import KetQuaXuLy, PhanQuyen, ThoiGianHeThong
from .khach_hang_bus import KhachHangBUS


@dataclass
class KetQuaKiemTraXe:
    """Kết quả kiểm tra khả năng đáp ứng (UC03)."""
    xeDapUng: list = field(default_factory=list)
    xeTrungLich: list = field(default_factory=list)   # xe cùng loại bị loại do trùng lịch
    soNgayThue: int = 0


class PhieuDatXeBUS:
    def __init__(self):
        self.xeDAO = XeDAO()
        self.phieuDatXeDAO = PhieuDatXeDAO()
        self.khachHangDAO = KhachHangDAO()
        self.khachHangBUS = KhachHangBUS()

    @staticmethod
    def tinhSoNgayThue(nhan, tra):
        """Số ngày tính tiền: làm tròn lên theo từng 24 giờ, tối thiểu 1 ngày."""
        gio = (tra - nhan).total_seconds() / 3600
        return max(1, math.ceil(gio / 24 - 1e-9))

    def kiemTraXeTrong(self, loaiXe, tgNhan, tgTra):
        """UC03: các xe thuộc loại yêu cầu, không bảo dưỡng và không trùng lịch."""
        if not loaiXe or not loaiXe.strip():
            return KetQuaXuLy.loi("Chưa chọn loại xe.")
        if tgTra <= tgNhan:
            return KetQuaXuLy.loi("Thời gian trả phải sau thời gian nhận.")
        if tgNhan < ThoiGianHeThong.now() - timedelta(minutes=30):
            return KetQuaXuLy.loi("Thời gian nhận xe đã qua.")
        kq = KetQuaKiemTraXe(soNgayThue=self.tinhSoNgayThue(tgNhan, tgTra))
        for xe in self.xeDAO.getXeCoTheChoThue(loaiXe):
            if self.phieuDatXeDAO.demLichTrung(xe.maXe, tgNhan, tgTra) == 0:
                kq.xeDapUng.append(xe)
            else:
                kq.xeTrungLich.append(xe)
        if not kq.xeDapUng:
            return KetQuaXuLy.dat("Không có xe đáp ứng; hãy đề xuất loại xe hoặc khung giờ khác (luồng A2).", kq)
        return KetQuaXuLy.dat(f"Có {len(kq.xeDapUng)} xe đáp ứng.", kq)

    def lapPhieuDat(self, kh, maXe, tgNhan, tgTra, nguoiThucHien):
        """UC02: lưu hồ sơ khách, kiểm tra lại lịch xe lần cuối và lập phiếu đặt "Đã xác nhận".
        Dòng XE được khóa (FOR UPDATE) trong giao dịch, nên hai nhân viên không thể
        giữ cùng một xe cho hai khoảng thời gian giao nhau."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue)
        if loi:
            return KetQuaXuLy.loi(loi)
        if tgTra <= tgNhan:
            return KetQuaXuLy.loi("Thời gian trả phải sau thời gian nhận.")
        loiHoSo = self.khachHangBUS.kiemTraHoSo(kh, tgNhan, tgTra)
        if loiHoSo:
            return KetQuaXuLy.loi("Hồ sơ chưa hợp lệ: " + " ".join(loiHoSo))
        xe = self.xeDAO.getById(maXe)
        if xe is None:
            return KetQuaXuLy.loi(f"Không tìm thấy xe {maXe}.")
        if xe.tinhTrang == TinhTrangXe.CanSuaChua:
            return KetQuaXuLy.loi("Xe đang sửa chữa / bảo dưỡng.")

        with DataProvider.batDauGiaoDich() as gd:
            self.xeDAO.khoaXe(maXe)
            luuKh = self.khachHangBUS.luuKhachHang(kh, nguoiThucHien)
            if not luuKh.thanhCong:
                return luuKh
            if self.phieuDatXeDAO.demLichTrung(maXe, tgNhan, tgTra) > 0:
                return KetQuaXuLy.loi("Xe vừa có lịch khác trùng thời gian, vui lòng chọn phương án khác (luồng A4).")
            pd = PhieuDatXeDTO(maPhieuDat=self.phieuDatXeDAO.taoMaMoi(), maKhachHang=luuKh.duLieu, maXe=maXe,
                               maNhanVienTiepNhan=nguoiThucHien.maNhanVien, thoiGianNhanDuKien=tgNhan,
                               thoiGianTraDuKien=tgTra, ngayDat=ThoiGianHeThong.now(),
                               trangThai=TrangThaiPhieuDat.DaXacNhan)
            self.phieuDatXeDAO.insert(pd)
            gd.hoanTat()
            return KetQuaXuLy.dat(f"Đã lập phiếu đặt {pd.maPhieuDat} và giữ lịch xe.", pd.maPhieuDat)

    def doiPhieuDat(self, maPhieuDat, maXeMoi, tgNhan, tgTra, nguoiThucHien):
        """Đổi xe hoặc thời gian của phiếu đặt còn hiệu lực (luồng A5 của UC02)."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue)
        if loi:
            return KetQuaXuLy.loi(loi)
        pd = self.phieuDatXeDAO.getById(maPhieuDat)
        if pd is None or pd.trangThai != TrangThaiPhieuDat.DaXacNhan:
            return KetQuaXuLy.loi('Chỉ đổi được phiếu đặt đang ở trạng thái "Đã xác nhận".')
        if tgTra <= tgNhan:
            return KetQuaXuLy.loi("Thời gian trả phải sau thời gian nhận.")
        loiHoSo = self.khachHangBUS.kiemTraHoSo(self.khachHangDAO.getById(pd.maKhachHang), tgNhan, tgTra)
        if loiHoSo:
            return KetQuaXuLy.loi(" ".join(loiHoSo))
        xe = self.xeDAO.getById(maXeMoi)
        if xe is None or xe.tinhTrang == TinhTrangXe.CanSuaChua:
            return KetQuaXuLy.loi("Xe được chọn không thể cho thuê.")
        with DataProvider.batDauGiaoDich() as gd:
            self.xeDAO.khoaXe(maXeMoi)
            if self.phieuDatXeDAO.demLichTrung(maXeMoi, tgNhan, tgTra, boQuaPhieuDat=maPhieuDat) > 0:
                return KetQuaXuLy.loi("Xe không còn trống trong khoảng thời gian mới.")
            self.phieuDatXeDAO.capNhatLich(maPhieuDat, maXeMoi, tgNhan, tgTra)
            gd.hoanTat()
        return KetQuaXuLy.dat(f"Đã cập nhật phiếu {maPhieuDat} sang xe {maXeMoi}, "
                              f"{tgNhan:%d/%m/%Y %H:%M} - {tgTra:%d/%m/%Y %H:%M}.")

    def layPhieuDatDaXacNhan(self):
        return self.phieuDatXeDAO.getDaXacNhan()

    def layPhieuDat(self, maPhieuDat):
        return self.phieuDatXeDAO.getById(maPhieuDat)
