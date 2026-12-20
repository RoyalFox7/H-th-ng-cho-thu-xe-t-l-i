"""Chức năng quản lý thông tin xe (UC01, mục 3.5.1)."""
import re

from ..dao import XeDAO, PhieuDatXeDAO, HopDongDAO
from ..dto import VaiTro, TinhTrangXe
from .ho_tro import KetQuaXuLy, PhanQuyen

_MAU_BIEN_SO = re.compile(r"^\d{2}[A-Z]{1,2}\d?-\d{3}\.\d{2}$|^\d{2}[A-Z]{1,2}\d?-\d{4,5}$")


class XeBUS:
    def __init__(self):
        self.xeDAO = XeDAO()
        self.phieuDatXeDAO = PhieuDatXeDAO()
        self.hopDongDAO = HopDongDAO()

    def layDanhSachXe(self):
        return self.xeDAO.getAll()

    def timKiemXe(self, tuKhoa, loaiXe=None, tinhTrang=None):
        return self.xeDAO.timKiem(tuKhoa, loaiXe, tinhTrang)

    def layXe(self, maXe):
        return self.xeDAO.getById(maXe)

    def themXe(self, xe, nguoiThucHien):
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.QuanLy) or self._kiemTraHopLe(xe, None)
        if loi:
            return KetQuaXuLy.loi(loi)
        if not xe.tinhTrang:
            xe.tinhTrang = TinhTrangXe.SanSang
        if xe.tinhTrang == TinhTrangXe.DangThue:
            return KetQuaXuLy.loi('Xe mới chỉ nhận tình trạng "Sẵn sàng" hoặc "Cần sửa chữa / Bảo dưỡng".')
        xe.maXe = self.xeDAO.taoMaMoi()
        self.xeDAO.insert(xe)
        return KetQuaXuLy.dat(f"Đã thêm xe {xe.maXe}.", xe.maXe)

    def capNhatXe(self, xe, nguoiThucHien):
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.QuanLy)
        if loi:
            return KetQuaXuLy.loi(loi)
        cu = self.xeDAO.getById(xe.maXe)
        if cu is None:
            return KetQuaXuLy.loi(f"Không tìm thấy xe {xe.maXe}.")
        loi = self._kiemTraHopLe(xe, xe.maXe)
        if loi:
            return KetQuaXuLy.loi(loi)
        if cu.tinhTrang == TinhTrangXe.DangThue and xe.tinhTrang != TinhTrangXe.DangThue:
            return KetQuaXuLy.loi("Xe đang cho thuê; tình trạng chỉ thay đổi khi lập biên bản nhận trả.")
        if cu.tinhTrang != TinhTrangXe.DangThue and xe.tinhTrang == TinhTrangXe.DangThue:
            return KetQuaXuLy.loi('Không chuyển thủ công sang "Đang thuê"; trạng thái này do biên bản bàn giao cập nhật.')
        self.xeDAO.update(xe)
        return KetQuaXuLy.dat(f"Đã lưu thông tin xe {xe.maXe}.")

    def xoaXe(self, maXe, nguoiThucHien):
        """Xóa xe; từ chối khi còn phiếu đặt hiệu lực hoặc đang cho thuê (luồng A2 của UC01)."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.QuanLy)
        if loi:
            return KetQuaXuLy.loi(loi)
        if self.xeDAO.getById(maXe) is None:
            return KetQuaXuLy.loi(f"Không tìm thấy xe {maXe}.")
        soPhieu = self.phieuDatXeDAO.demPhieuConHieuLuc(maXe)
        soHopDong = self.hopDongDAO.demHopDongDangThue(maXe)
        if soPhieu > 0 or soHopDong > 0:
            return KetQuaXuLy.loi(f"Không thể xóa: xe còn {soPhieu} phiếu đặt hiệu lực và {soHopDong} hợp đồng chưa thanh lý.")
        if self.xeDAO.demThamChieu(maXe) > 0:
            return KetQuaXuLy.loi("Không thể xóa: xe đã có lịch sử đặt/thuê cần lưu vết. Hãy chuyển tình trạng xe "
                                  'sang "Cần sửa chữa / Bảo dưỡng" để ngừng phục vụ.')
        self.xeDAO.delete(maXe)
        return KetQuaXuLy.dat(f"Đã xóa xe {maXe}.")

    def _kiemTraHopLe(self, xe, maXeDangSua):
        if xe is None:
            return "Thiếu thông tin xe."
        if not all(s and s.strip() for s in (xe.bienSo, xe.loaiXe, xe.hangXe, xe.dongXe)):
            return "Biển số, loại xe, hãng xe và dòng xe không được để trống."
        xe.bienSo = xe.bienSo.strip().upper()
        if not _MAU_BIEN_SO.match(xe.bienSo):
            return "Biển số không đúng định dạng (ví dụ 51H-234.56)."
        if not 2 <= xe.soCho <= 16:
            return "Số chỗ phải từ 2 đến 16."
        if xe.donGiaThue <= 0:
            return "Đơn giá thuê phải lớn hơn 0."
        if xe.tinhTrang and xe.tinhTrang not in (TinhTrangXe.SanSang, TinhTrangXe.DangThue, TinhTrangXe.CanSuaChua):
            return "Tình trạng xe không hợp lệ."
        trung = self.xeDAO.getByBienSo(xe.bienSo)
        if trung is not None and trung.maXe != maXeDangSua:
            return f"Biển số {xe.bienSo} đã thuộc xe {trung.maXe}."
        return None
