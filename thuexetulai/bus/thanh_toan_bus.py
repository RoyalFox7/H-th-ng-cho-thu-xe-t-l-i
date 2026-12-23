"""Chức năng thanh toán của Kế toán (UC08, UC09, UC10, UC12, UC13, mục 3.5.6).

Quy tắc quyết toán (mục 1.3.2): tiền thuê được tính riêng và đối chiếu với các khoản đã
thanh toán; tiền cọc chỉ dùng để khấu trừ phụ phí đã xác nhận, phần dư hoàn trả cho khách.
"""
from decimal import Decimal

from ..dao import DataProvider, HopDongDAO, PhatSinhDAO, GiaoDichDAO, HoaDonDAO, CongNoDAO, BienBanDAO
from ..dto import (VaiTro, TrangThaiHopDong, LoaiBienBan, TrangThaiPhatSinh, LoaiGiaoDich, TrangThaiGiaoDich,
                   TrangThaiCongNo, GiaoDichThanhToanDTO, HoaDonDTO, CongNoDTO, KetQuaQuyetToanDTO)
from .ho_tro import KetQuaXuLy, PhanQuyen, ThoiGianHeThong, tien
from .giao_dich_bus import kiemTraPhuongThuc
from .phieu_dat_xe_bus import PhieuDatXeBUS


class ThanhToanBUS:
    def __init__(self):
        self.hopDongDAO = HopDongDAO()
        self.phatSinhDAO = PhatSinhDAO()
        self.giaoDichDAO = GiaoDichDAO()
        self.hoaDonDAO = HoaDonDAO()
        self.congNoDAO = CongNoDAO()
        self.bienBanDAO = BienBanDAO()

    def layHopDongChoQuyetToan(self):
        return self.hopDongDAO.getChoQuyetToan()

    def tinhQuyetToan(self, maHopDong):
        """UC09: tính kết quả quyết toán của hợp đồng; duLieu là KetQuaQuyetToanDTO."""
        hd = self.hopDongDAO.getById(maHopDong)
        if hd is None:
            return KetQuaXuLy.loi(f"Không tìm thấy hợp đồng {maHopDong}.")
        if self.bienBanDAO.getByHopDong(maHopDong, LoaiBienBan.NhanTra) is None:
            return KetQuaXuLy.loi("Xe chưa được nhận trả, chưa thể quyết toán.")
        dsPhatSinh = self.phatSinhDAO.getTheoHopDong(maHopDong)
        dsGiaoDich = self.giaoDichDAO.getByHopDong(maHopDong)

        def tong(loai, tt):
            return sum((g.soTien for g in dsGiaoDich if g.loaiGiaoDich == loai and g.trangThai == tt), Decimal(0))

        kq = KetQuaQuyetToanDTO(
            maHopDong=maHopDong,
            donGia=hd.donGia,
            soNgayThue=PhieuDatXeBUS.tinhSoNgayThue(hd.ngayNhan, hd.ngayTra),
            tongPhuPhi=sum((p.soTien for p in dsPhatSinh if p.trangThaiXacNhan == TrangThaiPhatSinh.DaXacNhan), Decimal(0)),
            soKhoanChoXacNhan=sum(1 for p in dsPhatSinh if p.trangThaiXacNhan == TrangThaiPhatSinh.ChoXacNhan),
            tienCoc=tong(LoaiGiaoDich.ThuCoc, TrangThaiGiaoDich.DaXacNhan),
            daThanhToan=tong(LoaiGiaoDich.ThanhToanTienThue, TrangThaiGiaoDich.DaXacNhan),
            daHoanCoc=tong(LoaiGiaoDich.HoanTraTienCoc, TrangThaiGiaoDich.DaXacNhan),
            hoanCocChoXuLy=tong(LoaiGiaoDich.HoanTraTienCoc, TrangThaiGiaoDich.ChoXuLy))
        kq.tienThue = kq.soNgayThue * kq.donGia
        kq.khauTruTuCoc = min(kq.tongPhuPhi, kq.tienCoc)
        phuPhiVuotCoc = kq.tongPhuPhi - kq.khauTruTuCoc
        kq.phaiThuThem = max(Decimal(0), kq.tienThue + phuPhiVuotCoc - kq.daThanhToan)
        kq.tienHoanCoc = kq.tienCoc - kq.khauTruTuCoc
        kq.conPhaiHoan = max(Decimal(0), kq.tienHoanCoc - kq.daHoanCoc - kq.hoanCocChoXuLy)

        thongBao = "Đã tính quyết toán."
        if kq.soKhoanChoXacNhan > 0:
            thongBao = (f"Còn {kq.soKhoanChoXacNhan} khoản phát sinh chờ xác nhận chưa được tính; "
                        "hãy kiểm tra trước khi chốt (luồng A2 của UC09).")
        return KetQuaXuLy.dat(thongBao, kq)

    def _kiemTraTruocThanhToan(self, maHopDong, nv):
        loi = PhanQuyen.kiemTra(nv, VaiTro.KeToan)
        if loi:
            return KetQuaXuLy.loi(loi)
        hd = self.hopDongDAO.getById(maHopDong)
        if hd is None or hd.trangThai != TrangThaiHopDong.ChuaThanhLy:
            return KetQuaXuLy.loi('Hợp đồng không ở trạng thái "Chưa thanh lý".')
        return self.tinhQuyetToan(maHopDong)

    def ghiNhanThanhToan(self, maHopDong, soTien, phuongThuc, nguoiThucHien):
        """UC08 bước 3: ghi nhận khoản khách thanh toán (tiền thuê và phụ phí vượt cọc).
        duLieu là số tiền khách còn thiếu sau lần thanh toán này."""
        kt = self._kiemTraTruocThanhToan(maHopDong, nguoiThucHien)
        if not kt.thanhCong:
            return kt
        loi = kiemTraPhuongThuc(phuongThuc)
        if loi:
            return KetQuaXuLy.loi(loi)
        soTien = Decimal(soTien)
        q = kt.duLieu
        if soTien <= 0:
            return KetQuaXuLy.loi("Số tiền phải lớn hơn 0.")
        if q.phaiThuThem == 0:
            return KetQuaXuLy.loi("Hợp đồng không còn khoản phải thu.")
        if soTien > q.phaiThuThem:
            return KetQuaXuLy.loi(f"Số tiền vượt quá số còn phải thu ({tien(q.phaiThuThem)}đ).")
        self.giaoDichDAO.insert(GiaoDichThanhToanDTO(
            maHopDong=maHopDong, maNhanVien=nguoiThucHien.maNhanVien, loaiGiaoDich=LoaiGiaoDich.ThanhToanTienThue,
            soTien=soTien, thoiDiem=ThoiGianHeThong.now(), phuongThuc=phuongThuc, trangThai=TrangThaiGiaoDich.DaXacNhan))
        conThieu = q.phaiThuThem - soTien
        return KetQuaXuLy.dat("Khách đã thanh toán đủ." if conThieu == 0 else f"Khách còn thiếu {tien(conThieu)}đ.",
                              conThieu)

    def hoanTraCoc(self, maHopDong, soTien, phuongThuc, thanhCong, nguoiThucHien):
        """UC12: hoàn trả tiền cọc. thanhCong=False khi chuyển khoản thất bại hoặc chưa thực hiện được:
        giao dịch lưu "Chờ xử lý" và hợp đồng chưa được thanh lý (luồng A1)."""
        kt = self._kiemTraTruocThanhToan(maHopDong, nguoiThucHien)
        if not kt.thanhCong:
            return kt
        loi = kiemTraPhuongThuc(phuongThuc)
        if loi:
            return KetQuaXuLy.loi(loi)
        if kt.duLieu.soKhoanChoXacNhan > 0:
            return KetQuaXuLy.loi("Còn khoản phát sinh chờ xác nhận; hãy chốt các khoản này trước khi hoàn cọc "
                                  "để không hoàn thừa tiền cọc.")
        soTien = Decimal(soTien)
        if soTien <= 0:
            return KetQuaXuLy.loi("Số tiền hoàn phải lớn hơn 0.")
        if soTien > kt.duLieu.conPhaiHoan:
            return KetQuaXuLy.loi(f"Số tiền hoàn vượt quá số cọc còn phải hoàn ({tien(kt.duLieu.conPhaiHoan)}đ).")
        gd = GiaoDichThanhToanDTO(
            maHopDong=maHopDong, maNhanVien=nguoiThucHien.maNhanVien, loaiGiaoDich=LoaiGiaoDich.HoanTraTienCoc,
            soTien=soTien, thoiDiem=ThoiGianHeThong.now(), phuongThuc=phuongThuc,
            trangThai=TrangThaiGiaoDich.DaXacNhan if thanhCong else TrangThaiGiaoDich.ChoXuLy)
        self.giaoDichDAO.insert(gd)
        return KetQuaXuLy.dat("Đã hoàn trả tiền cọc." if thanhCong else
                              'Khoản hoàn cọc đang ở trạng thái "Chờ xử lý"; hợp đồng chưa được thanh lý.', gd.maGiaoDich)

    def xacNhanHoanCoc(self, maGiaoDich, nguoiThucHien):
        """Xác nhận một khoản hoàn cọc đang "Chờ xử lý" sau khi đã hoàn tiền thành công."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.KeToan)
        if loi:
            return KetQuaXuLy.loi(loi)
        gd = self.giaoDichDAO.getById(maGiaoDich)
        if gd is None or gd.loaiGiaoDich != LoaiGiaoDich.HoanTraTienCoc or gd.trangThai != TrangThaiGiaoDich.ChoXuLy:
            return KetQuaXuLy.loi('Chỉ xác nhận được giao dịch hoàn cọc đang "Chờ xử lý".')
        self.giaoDichDAO.capNhatTrangThai(maGiaoDich, TrangThaiGiaoDich.DaXacNhan)
        return KetQuaXuLy.dat(f"Đã xác nhận hoàn cọc {maGiaoDich}.")

    def ghiNhanCongNo(self, maHopDong, ghiChu, nguoiThucHien):
        """UC13: ghi nhận công nợ khi khách chưa trả đủ; hợp đồng giữ trạng thái "Chưa thanh lý".
        Gọi lại khi số phải thu thay đổi để cập nhật số nợ."""
        kt = self._kiemTraTruocThanhToan(maHopDong, nguoiThucHien)
        if not kt.thanhCong:
            return kt
        conNo = kt.duLieu.phaiThuThem
        if conNo <= 0:
            return KetQuaXuLy.loi("Khách đã thanh toán đủ, không cần ghi nhận công nợ (luồng A1 của UC13).")
        cu = self.congNoDAO.getByHopDong(maHopDong)
        if cu is not None:
            self.congNoDAO.capNhat(cu.maCongNo, conNo, TrangThaiCongNo.ConNo)
            return KetQuaXuLy.dat(f"Đã cập nhật công nợ {cu.maCongNo}: còn nợ {tien(conNo)}đ.", cu.maCongNo)
        cn = CongNoDTO(maHopDong=maHopDong, maNhanVien=nguoiThucHien.maNhanVien, soTienConNo=conNo,
                       ngayGhiNhan=ThoiGianHeThong.now(), ghiChu=ghiChu, trangThai=TrangThaiCongNo.ConNo)
        self.congNoDAO.insert(cn)
        return KetQuaXuLy.dat(f"Đã ghi nhận công nợ {cn.maCongNo}: {tien(conNo)}đ.", cn.maCongNo)

    def kiemTraDieuKienThanhLy(self, maHopDong):
        """Các lý do chưa được thanh lý; danh sách rỗng là đủ điều kiện (UC10, luồng A1)."""
        hd = self.hopDongDAO.getById(maHopDong)
        if hd is None:
            return ["Không tìm thấy hợp đồng."]
        if hd.trangThai != TrangThaiHopDong.ChuaThanhLy:
            return ['Hợp đồng không ở trạng thái "Chưa thanh lý".']
        kq = self.tinhQuyetToan(maHopDong)
        if not kq.thanhCong:
            return [kq.thongBao]
        q, ds = kq.duLieu, []
        if q.soKhoanChoXacNhan > 0:
            ds.append(f"Còn {q.soKhoanChoXacNhan} khoản phát sinh chờ xác nhận.")
        if q.phaiThuThem > 0:
            ds.append(f"Khách còn phải thanh toán {tien(q.phaiThuThem)}đ.")
        if q.hoanCocChoXuLy > 0:
            ds.append(f"Còn {tien(q.hoanCocChoXuLy)}đ hoàn cọc đang chờ xử lý.")
        if q.conPhaiHoan > 0:
            ds.append(f"Chưa hoàn {tien(q.conPhaiHoan)}đ tiền cọc cho khách.")
        return ds

    def lapHoaDonVaThanhLy(self, maHopDong, nguoiThucHien):
        """UC10: lập hóa đơn quyết toán và chuyển hợp đồng sang "Đã thanh lý" trong một giao dịch."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.KeToan)
        if loi:
            return KetQuaXuLy.loi(loi)
        lyDo = self.kiemTraDieuKienThanhLy(maHopDong)
        if lyDo:
            return KetQuaXuLy.loi("Chưa thể thanh lý: " + " ".join(lyDo))
        q = self.tinhQuyetToan(maHopDong).duLieu
        with DataProvider.batDauGiaoDich() as gd:
            hdn = HoaDonDTO(
                maHopDong=maHopDong, maNhanVien=nguoiThucHien.maNhanVien, ngayLap=ThoiGianHeThong.now(),
                tongTien=q.tienThue + q.tongPhuPhi,
                noiDung=(f"Tiền thuê {q.soNgayThue} ngày x {tien(q.donGia)}đ = {tien(q.tienThue)}đ; "
                         f"phụ phí đã xác nhận {tien(q.tongPhuPhi)}đ; tiền cọc {tien(q.tienCoc)}đ, "
                         f"khấu trừ {tien(q.khauTruTuCoc)}đ, hoàn trả {tien(q.daHoanCoc)}đ; "
                         f"khách đã thanh toán {tien(q.daThanhToan)}đ."))
            ma = self.hoaDonDAO.insert(hdn)
            self.hopDongDAO.capNhatTrangThai(maHopDong, TrangThaiHopDong.DaThanhLy)
            cn = self.congNoDAO.getByHopDong(maHopDong)
            if cn is not None and cn.trangThai == TrangThaiCongNo.ConNo:
                self.congNoDAO.capNhat(cn.maCongNo, cn.soTienConNo, TrangThaiCongNo.DaThanhToan)
            gd.hoanTat()
        return KetQuaXuLy.dat(f"Đã lập hóa đơn {ma}, hợp đồng {maHopDong} đã thanh lý.", ma)

    # ------------------------------------------------------------ hợp đồng đã hủy còn tiền cọc
    def tinhCocHopDongHuy(self, maHopDong):
        """Tiền cọc của hợp đồng "Đã hủy": đã thu, đã hoàn, đang chờ xử lý và phần còn lại."""
        ds = self.giaoDichDAO.getByHopDong(maHopDong)

        def tong(loai, tt):
            return sum((g.soTien for g in ds if g.loaiGiaoDich == loai and g.trangThai == tt), Decimal(0))

        daThu = tong(LoaiGiaoDich.ThuCoc, TrangThaiGiaoDich.DaXacNhan)
        daHoan = tong(LoaiGiaoDich.HoanTraTienCoc, TrangThaiGiaoDich.DaXacNhan)
        choXuLy = tong(LoaiGiaoDich.HoanTraTienCoc, TrangThaiGiaoDich.ChoXuLy)
        return dict(daThu=daThu, daHoan=daHoan, choXuLy=choXuLy, conLai=max(Decimal(0), daThu - daHoan - choXuLy))

    def layHopDongHuyConCoc(self):
        """Hợp đồng "Đã hủy" mà tiền cọc chưa hoàn hết hoặc còn khoản hoàn đang chờ xử lý."""
        kq = []
        for hd in self.hopDongDAO.getTheoTrangThai(TrangThaiHopDong.DaHuy):
            coc = self.tinhCocHopDongHuy(hd.maHopDong)
            if coc["conLai"] > 0 or coc["choXuLy"] > 0:
                kq.append((hd, coc))
        return kq

    def hoanCocHopDongHuy(self, maHopDong, soTien, phuongThuc, thanhCong, nguoiThucHien):
        """Hoàn tiền cọc cho hợp đồng đã hủy (luồng A3 của UC04). Số tiền hoàn do Kế toán xác định
        theo điều khoản hợp đồng, không vượt quá phần cọc còn lại."""
        loi = PhanQuyen.kiemTra(nguoiThucHien, VaiTro.KeToan)
        if loi:
            return KetQuaXuLy.loi(loi)
        hd = self.hopDongDAO.getById(maHopDong)
        if hd is None or hd.trangThai != TrangThaiHopDong.DaHuy:
            return KetQuaXuLy.loi('Chỉ dùng chức năng này cho hợp đồng ở trạng thái "Đã hủy".')
        loi = kiemTraPhuongThuc(phuongThuc)
        if loi:
            return KetQuaXuLy.loi(loi)
        soTien = Decimal(soTien)
        conLai = self.tinhCocHopDongHuy(maHopDong)["conLai"]
        if soTien <= 0:
            return KetQuaXuLy.loi("Số tiền hoàn phải lớn hơn 0.")
        if soTien > conLai:
            return KetQuaXuLy.loi(f"Số tiền hoàn vượt quá tiền cọc còn lại ({tien(conLai)}đ).")
        gd = GiaoDichThanhToanDTO(
            maHopDong=maHopDong, maNhanVien=nguoiThucHien.maNhanVien, loaiGiaoDich=LoaiGiaoDich.HoanTraTienCoc,
            soTien=soTien, thoiDiem=ThoiGianHeThong.now(), phuongThuc=phuongThuc,
            trangThai=TrangThaiGiaoDich.DaXacNhan if thanhCong else TrangThaiGiaoDich.ChoXuLy)
        self.giaoDichDAO.insert(gd)
        return KetQuaXuLy.dat(f"Đã hoàn {tien(soTien)}đ tiền cọc của hợp đồng {maHopDong}." if thanhCong else
                              'Khoản hoàn cọc đang ở trạng thái "Chờ xử lý".', gd.maGiaoDich)

    def layHoaDon(self, maHopDong):
        return self.hoaDonDAO.getByHopDong(maHopDong)

    def layCongNoConNo(self):
        return self.congNoDAO.getConNo()
