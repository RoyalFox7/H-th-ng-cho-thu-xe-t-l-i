"""Chức năng lập hợp đồng (UC04, mục 3.5.3)."""
from decimal import Decimal

from ..dao import DataProvider, HopDongDAO, PhieuDatXeDAO, XeDAO, BienBanDAO
from ..dto import VaiTro, TrangThaiPhieuDat, TrangThaiHopDong, LoaiBienBan, HopDongDTO
from .ho_tro import KetQuaXuLy, PhanQuyen, ThoiGianHeThong, tien
from .giao_dich_bus import GiaoDichBUS


class HopDongBUS:
    def __init__(self):
        self.hopDongDAO = HopDongDAO()
        self.phieuDatXeDAO = PhieuDatXeDAO()
        self.xeDAO = XeDAO()
        self.bienBanDAO = BienBanDAO()
        self.giaoDichBUS = GiaoDichBUS()

    def layHopDong(self, maHopDong):
        return self.hopDongDAO.getById(maHopDong)

    def layTheoTrangThai(self, trangThai):
        return self.hopDongDAO.getTheoTrangThai(trangThai)

    def layHopDongCuaKhach(self, maKhachHang):
        """Hợp đồng đã có hiệu lực của khách (bỏ bản nháp) để khách theo dõi trên trang khách hàng."""
        return [hd for hd in self.hopDongDAO.getByKhachHang(maKhachHang) if hd.trangThai != TrangThaiHopDong.Nhap]

    def layThongTinPhieuDat(self, maPhieuDat):
        """Tạo bản nháp gợi ý từ phiếu đặt: thời gian, đơn giá theo xe (bước 1 của UC04)."""
        pd = self.phieuDatXeDAO.getById(maPhieuDat)
        if pd is None:
            return KetQuaXuLy.loi(f"Không tìm thấy phiếu đặt {maPhieuDat}.")
        daCo = self.hopDongDAO.getByPhieuDat(maPhieuDat)
        if daCo is not None:
            return KetQuaXuLy.dat(f"Phiếu đặt đã có hợp đồng {daCo.maHopDong}.", daCo)
        if pd.trangThai != TrangThaiPhieuDat.DaXacNhan:
            return KetQuaXuLy.loi('Phiếu đặt không ở trạng thái "Đã xác nhận".')
        xe = self.xeDAO.getById(pd.maXe)
        return KetQuaXuLy.dat("Đã nạp thông tin phiếu đặt.", HopDongDTO(
            maPhieuDat=pd.maPhieuDat, maKhachHang=pd.maKhachHang, maXe=pd.maXe, ngayNhan=pd.thoiGianNhanDuKien,
            ngayTra=pd.thoiGianTraDuKien, donGia=xe.donGiaThue, trangThai=TrangThaiHopDong.Nhap))

    def luuBanNhap(self, hd, nguoiThucHien):
        """Lưu bản nháp hợp đồng (bước 2 của UC04). Chưa có mã thì thêm mới, đã có thì cập nhật."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue)
        if loi:
            return KetQuaXuLy.loi(loi)
        pd = self.phieuDatXeDAO.getById(hd.maPhieuDat)
        if pd is None or pd.trangThai != TrangThaiPhieuDat.DaXacNhan:
            return KetQuaXuLy.loi('Chỉ lập hợp đồng từ phiếu đặt ở trạng thái "Đã xác nhận".')
        # ràng buộc nhất quán: khách hàng và xe lấy theo phiếu đặt
        hd.maKhachHang, hd.maXe = pd.maKhachHang, pd.maXe
        hd.donGia, hd.tienCoc = Decimal(hd.donGia), Decimal(hd.tienCoc)
        if hd.ngayTra <= hd.ngayNhan:
            return KetQuaXuLy.loi("Ngày trả phải sau ngày nhận.")
        if hd.donGia <= 0:
            return KetQuaXuLy.loi("Đơn giá phải lớn hơn 0.")
        if hd.tienCoc <= 0:
            return KetQuaXuLy.loi("Tiền cọc yêu cầu phải lớn hơn 0.")
        if hd.ngayNhan != pd.thoiGianNhanDuKien or hd.ngayTra != pd.thoiGianTraDuKien:
            # thời gian thay đổi so với phiếu đặt: kiểm tra lại lịch, bỏ qua chính phiếu này
            if self.phieuDatXeDAO.demLichTrung(hd.maXe, hd.ngayNhan, hd.ngayTra, boQuaPhieuDat=pd.maPhieuDat) > 0:
                return KetQuaXuLy.loi("Thời gian mới trùng lịch xe khác, vui lòng điều chỉnh.")
        hienCo = self.hopDongDAO.getByPhieuDat(hd.maPhieuDat)
        if hienCo is None:
            hd.maHopDong = self.hopDongDAO.taoMaMoi()
            hd.maNhanVienLap = nguoiThucHien.maNhanVien
            hd.ngayLap = ThoiGianHeThong.now()
            hd.trangThai = TrangThaiHopDong.Nhap
            self.hopDongDAO.insert(hd)
            return KetQuaXuLy.dat(f"Đã lưu bản nháp hợp đồng {hd.maHopDong}.", hd.maHopDong)
        if hienCo.trangThai != TrangThaiHopDong.Nhap:
            return KetQuaXuLy.loi('Hợp đồng không còn ở trạng thái "Nháp".')
        if self.giaoDichBUS.tongTienCocDaThu(hienCo.maHopDong) > hd.tienCoc:
            return KetQuaXuLy.loi("Mức cọc mới nhỏ hơn số tiền cọc đã thu.")
        hd.maHopDong = hienCo.maHopDong
        self.hopDongDAO.updateBanNhap(hd)
        return KetQuaXuLy.dat(f"Đã cập nhật bản nháp hợp đồng {hd.maHopDong}.", hd.maHopDong)

    def hoanTatHopDong(self, maHopDong, khachDaDongY, nguoiThucHien):
        """Hoàn tất hợp đồng (bước 5 của UC04): khách đã đồng ý điều khoản và đã thu đủ cọc thì
        kích hoạt; chưa đủ cọc thì không kích hoạt (luồng A2)."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue)
        if loi:
            return KetQuaXuLy.loi(loi)
        hd = self.hopDongDAO.getById(maHopDong)
        if hd is None or hd.trangThai != TrangThaiHopDong.Nhap:
            return KetQuaXuLy.loi('Chỉ hoàn tất hợp đồng đang ở trạng thái "Nháp".')
        if not khachDaDongY:
            return KetQuaXuLy.loi("Khách hàng chưa đồng ý điều khoản (luồng A1).")
        daThu = self.giaoDichBUS.tongTienCocDaThu(maHopDong)
        if daThu < hd.tienCoc:
            return KetQuaXuLy.loi(f"Chưa thu đủ tiền cọc: đã thu {tien(daThu)}đ / {tien(hd.tienCoc)}đ. "
                                  "Hợp đồng chưa được kích hoạt.")
        with DataProvider.batDauGiaoDich() as gd:
            self.xeDAO.khoaXe(hd.maXe)
            # lịch đang được giữ bởi phiếu đặt; bỏ qua chính phiếu đó khi kiểm tra
            if self.phieuDatXeDAO.demLichTrung(hd.maXe, hd.ngayNhan, hd.ngayTra, boQuaPhieuDat=hd.maPhieuDat) > 0:
                return KetQuaXuLy.loi("Lịch xe đã bị trùng, không thể kích hoạt hợp đồng.")
            if not self.hopDongDAO.kichHoat(maHopDong):
                return KetQuaXuLy.loi("Không kích hoạt được hợp đồng.")
            gd.hoanTat()
        return KetQuaXuLy.dat(f"Hợp đồng {maHopDong} đã có hiệu lực.")

    def huyPhieuDat(self, maPhieuDat, nguoiThucHien):
        """Hủy phiếu đặt khi khách không nộp đủ cọc hoặc từ chối thuê (luồng A2 của UC04, A5 của UC02)."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue)
        if loi:
            return KetQuaXuLy.loi(loi)
        pd = self.phieuDatXeDAO.getById(maPhieuDat)
        if pd is None or pd.trangThai != TrangThaiPhieuDat.DaXacNhan:
            return KetQuaXuLy.loi('Chỉ hủy được phiếu đặt đang ở trạng thái "Đã xác nhận".')
        with DataProvider.batDauGiaoDich() as gd:
            self.phieuDatXeDAO.capNhatTrangThai(maPhieuDat, TrangThaiPhieuDat.DaHuy)
            hd = self.hopDongDAO.getByPhieuDat(maPhieuDat)
            if hd is not None and hd.trangThai == TrangThaiHopDong.Nhap:
                self.hopDongDAO.capNhatTrangThai(hd.maHopDong, TrangThaiHopDong.DaHuy)
            gd.hoanTat()
        return KetQuaXuLy.dat(f"Đã hủy phiếu đặt {maPhieuDat} và giải phóng lịch xe.")

    def huyHopDong(self, maHopDong, nguoiThucHien):
        """Hủy hợp đồng đã có hiệu lực khi khách chưa nhận xe (luồng A3 của UC04)."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.NhanVienChoThue)
        if loi:
            return KetQuaXuLy.loi(loi)
        hd = self.hopDongDAO.getById(maHopDong)
        if hd is None or hd.trangThai != TrangThaiHopDong.ChuaThanhLy:
            return KetQuaXuLy.loi('Chỉ hủy hợp đồng đang ở trạng thái "Chưa thanh lý".')
        if self.bienBanDAO.getByHopDong(maHopDong, LoaiBienBan.BanGiao) is not None:
            return KetQuaXuLy.loi("Khách đã nhận xe, không thể hủy hợp đồng.")
        self.hopDongDAO.capNhatTrangThai(maHopDong, TrangThaiHopDong.DaHuy)
        return KetQuaXuLy.dat(f"Đã hủy hợp đồng {maHopDong}; Kế toán xử lý khoản cọc theo điều khoản hợp đồng.")
