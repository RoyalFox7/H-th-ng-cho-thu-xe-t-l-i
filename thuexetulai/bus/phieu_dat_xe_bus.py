"""Chức năng xử lý đặt xe (UC02, UC03, mục 3.5.2) và yêu cầu đặt xe của khách hàng (UC15, UC16, UC17)."""
import math
from dataclasses import dataclass, field
from datetime import timedelta

from ..dao import DataProvider, XeDAO, PhieuDatXeDAO, KhachHangDAO
from ..dto import VaiTro, TinhTrangXe, TrangThaiPhieuDat, PhieuDatXeDTO
from .ho_tro import KetQuaXuLy, PhanQuyen, ThoiGianHeThong
from .khach_hang_bus import KhachHangBUS


SO_YEU_CAU_CHO_TOI_DA = 3   # số yêu cầu "Chờ xác nhận" tối đa của một khách hàng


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

    # ------------------------------------------------------------ yêu cầu đặt xe của khách hàng
    def guiYeuCauDat(self, maKhachHang, maXe, tgNhan, tgTra):
        """UC15: khách gửi yêu cầu đặt xe trên trang khách hàng. Phiếu ở trạng thái "Chờ xác nhận",
        chưa có nhân viên tiếp nhận và giữ lịch xe cho đến khi nhân viên duyệt hoặc từ chối."""
        kh = self.khachHangDAO.getById(maKhachHang)
        if kh is None:
            return KetQuaXuLy.loi("Chưa đăng nhập tài khoản khách hàng.")
        if tgTra <= tgNhan:
            return KetQuaXuLy.loi("Thời gian trả phải sau thời gian nhận.")
        if tgNhan < ThoiGianHeThong.now():
            return KetQuaXuLy.loi("Thời gian nhận xe phải sau thời điểm hiện tại.")
        loiHoSo = self.khachHangBUS.kiemTraHoSo(kh, tgNhan, tgTra)
        if loiHoSo:
            return KetQuaXuLy.loi("Hồ sơ chưa hợp lệ: " + " ".join(loiHoSo))
        if self.phieuDatXeDAO.demChoXacNhanCuaKhach(maKhachHang) >= SO_YEU_CAU_CHO_TOI_DA:
            return KetQuaXuLy.loi(f"Bạn đang có {SO_YEU_CAU_CHO_TOI_DA} yêu cầu chờ xác nhận. "
                                  "Vui lòng chờ cửa hàng phản hồi hoặc hủy bớt yêu cầu.")
        xe = self.xeDAO.getById(maXe)
        if xe is None or xe.tinhTrang == TinhTrangXe.CanSuaChua:
            return KetQuaXuLy.loi("Xe được chọn hiện không cho thuê.")
        with DataProvider.batDauGiaoDich() as gd:
            self.xeDAO.khoaXe(maXe)
            if self.phieuDatXeDAO.demLichTrung(maXe, tgNhan, tgTra) > 0:
                return KetQuaXuLy.loi("Xe vừa được đặt trong khoảng thời gian này, vui lòng chọn xe khác.")
            pd = PhieuDatXeDTO(maPhieuDat=self.phieuDatXeDAO.taoMaMoi(), maKhachHang=maKhachHang, maXe=maXe,
                               maNhanVienTiepNhan=None, thoiGianNhanDuKien=tgNhan, thoiGianTraDuKien=tgTra,
                               ngayDat=ThoiGianHeThong.now(), trangThai=TrangThaiPhieuDat.ChoXacNhan)
            self.phieuDatXeDAO.insert(pd)
            gd.hoanTat()
        return KetQuaXuLy.dat(f"Đã gửi yêu cầu {pd.maPhieuDat}. Cửa hàng sẽ liên hệ để xác nhận.", pd.maPhieuDat)

    def huyYeuCau(self, maPhieuDat, maKhachHang, lyDo=None):
        """UC16: khách hủy yêu cầu của mình khi yêu cầu còn "Chờ xác nhận"."""
        pd = self.phieuDatXeDAO.getById(maPhieuDat)
        if pd is None or pd.maKhachHang != maKhachHang:
            return KetQuaXuLy.loi("Không tìm thấy yêu cầu đặt xe.")
        if pd.trangThai != TrangThaiPhieuDat.ChoXacNhan:
            return KetQuaXuLy.loi("Chỉ hủy được yêu cầu đang chờ xác nhận. "
                                  "Phiếu đã xác nhận vui lòng liên hệ cửa hàng.")
        self.phieuDatXeDAO.capNhatTrangThai(maPhieuDat, TrangThaiPhieuDat.DaHuy,
                                             (lyDo or "").strip()[:300] or "Khách hủy yêu cầu")
        return KetQuaXuLy.dat(f"Đã hủy yêu cầu {maPhieuDat}.")

    def layPhieuDatCuaKhach(self, maKhachHang):
        return self.phieuDatXeDAO.getByKhachHang(maKhachHang)

    def layYeuCauChoXacNhan(self):
        return self.phieuDatXeDAO.getChoXacNhan()

    def duyetYeuCau(self, maPhieuDat, nguoiThucHien):
        """Nhân viên cho thuê duyệt yêu cầu của khách (UC17): kiểm tra lại hồ sơ,
        tình trạng xe và lịch trùng rồi chuyển phiếu sang "Đã xác nhận"."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue)
        if loi:
            return KetQuaXuLy.loi(loi)
        pd = self.phieuDatXeDAO.getById(maPhieuDat)
        if pd is None or pd.trangThai != TrangThaiPhieuDat.ChoXacNhan:
            return KetQuaXuLy.loi("Yêu cầu không còn ở trạng thái chờ xác nhận.")
        loiHoSo = self.khachHangBUS.kiemTraHoSo(self.khachHangDAO.getById(pd.maKhachHang),
                                                pd.thoiGianNhanDuKien, pd.thoiGianTraDuKien)
        if loiHoSo:
            return KetQuaXuLy.loi("Hồ sơ khách chưa hợp lệ: " + " ".join(loiHoSo) + " Hãy từ chối và nêu lý do.")
        xe = self.xeDAO.getById(pd.maXe)
        if xe is None or xe.tinhTrang == TinhTrangXe.CanSuaChua:
            return KetQuaXuLy.loi("Xe của yêu cầu đang sửa chữa / bảo dưỡng. Hãy từ chối và đề xuất xe khác.")
        with DataProvider.batDauGiaoDich() as gd:
            self.xeDAO.khoaXe(pd.maXe)
            if self.phieuDatXeDAO.demLichTrung(pd.maXe, pd.thoiGianNhanDuKien, pd.thoiGianTraDuKien,
                                               boQuaPhieuDat=maPhieuDat) > 0:
                return KetQuaXuLy.loi("Xe đã có lịch khác trùng thời gian. Hãy từ chối yêu cầu.")
            if not self.phieuDatXeDAO.xacNhanYeuCau(maPhieuDat, nguoiThucHien.maNhanVien):
                return KetQuaXuLy.loi("Yêu cầu vừa được xử lý bởi người khác.")
            gd.hoanTat()
        return KetQuaXuLy.dat(f"Đã xác nhận yêu cầu {maPhieuDat}; phiếu đặt đã giữ lịch xe.", maPhieuDat)

    def tuChoiYeuCau(self, maPhieuDat, lyDo, nguoiThucHien):
        """Nhân viên từ chối yêu cầu của khách, bắt buộc ghi lý do để khách xem trên trang khách hàng."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue)
        if loi:
            return KetQuaXuLy.loi(loi)
        if not lyDo or not lyDo.strip():
            return KetQuaXuLy.loi("Nhập lý do từ chối để khách hàng biết.")
        pd = self.phieuDatXeDAO.getById(maPhieuDat)
        if pd is None or pd.trangThai != TrangThaiPhieuDat.ChoXacNhan:
            return KetQuaXuLy.loi("Yêu cầu không còn ở trạng thái chờ xác nhận.")
        self.phieuDatXeDAO.capNhatTrangThai(maPhieuDat, TrangThaiPhieuDat.BiTuChoi, lyDo.strip()[:300])
        return KetQuaXuLy.dat(f"Đã từ chối yêu cầu {maPhieuDat}.")

    def layPhieuDatDaXacNhan(self):
        return self.phieuDatXeDAO.getDaXacNhan()

    def layPhieuDat(self, maPhieuDat):
        return self.phieuDatXeDAO.getById(maPhieuDat)
