"""Chương trình kiểm thử tự động tầng BUS/DAO theo các kịch bản của Chương 2 và Chương 3.

Cách chạy:  python kiem_thu.py
Chương trình đọc thông số máy chủ trong ketnoi.json nhưng luôn dùng một CSDL riêng tên
thuexetulai_kiemthu: tạo lại CSDL này từ database/01_tao_csdl.sql, nạp dữ liệu mẫu rồi chạy
lần lượt các kịch bản. CSDL thật (thuexetulai) không bị đụng tới.
"""
import json
import os
import platform
import re
import sys
from datetime import date, datetime
from decimal import Decimal

import pymysql

from thuexetulai.bus import (BienBanBUS, GiaoDichBUS, HopDongBUS, KhachHangBUS, MatKhau, NhanVienBUS,
                             PhatSinhBUS, PhieuDatXeBUS, ThanhToanBUS, ThoiGianHeThong, XeBUS, tien)
from thuexetulai.dao import BienBanDAO, DataProvider, HopDongDAO, NhanVienDAO, PhieuDatXeDAO, XeDAO
from thuexetulai.dto import (BienBanGiaoNhanDTO, HopDongDTO, KhachHangDTO, LoaiBienBan, NhanVienDTO, PhatSinhDTO,
                             PhuongThucThanhToan, TinhTrangXe, TrangThaiHopDong, TrangThaiPhatSinh,
                             TrangThaiPhieuDat, VaiTro, XeDTO)

THU_MUC = os.path.dirname(os.path.abspath(__file__))
TEN_CSDL_KIEM_THU = "thuexetulai_kiemthu"

_dat = 0
_truot = 0
_loi = []
_nhom = ""


def nhom(ten):
    global _nhom
    _nhom = ten
    print()
    print("== " + ten)


def kiem(moTa, dieuKien, chiTiet=None):
    global _dat, _truot
    if dieuKien:
        _dat += 1
        print("  [ĐẠT]   " + moTa)
    else:
        _truot += 1
        s = "  [TRƯỢT] " + moTa + (" -> " + str(chiTiet) if chiTiet is not None else "")
        print(s)
        _loi.append(_nhom + ": " + s.strip())


def dat(moTa, kq):
    kiem(moTa + " | " + kq.thongBao, kq.thanhCong, kq.thongBao)


def tuChoi(moTa, kq):
    kiem(moTa + " | " + kq.thongBao, not kq.thanhCong, "đáng lẽ bị từ chối")


def T(ngay, thang, gio, phut=0):
    return datetime(2026, thang, ngay, gio, phut)


def datGio(t):
    ThoiGianHeThong.layHienTai = staticmethod(lambda: t)


# ---------------------------------------------------------------------- chuẩn bị CSDL
def chayScriptSql(ketNoi, duongDan, thayTenCSDL=None):
    """Chạy một tệp .sql có lệnh DELIMITER (như khi chạy bằng mysql hoặc MySQL Workbench)."""
    with open(duongDan, encoding="utf-8") as f:
        noiDung = f.read()
    noiDung = re.sub(r"/\*.*?\*/", "", noiDung, flags=re.S)
    if thayTenCSDL:
        noiDung = re.sub(r"\bthuexetulai\b", thayTenCSDL, noiDung)
    dauPhanCach, lenh = ";", []
    with ketNoi.cursor() as cur:
        for dong in noiDung.splitlines():
            d = dong.strip()
            if d.upper().startswith("DELIMITER"):
                dauPhanCach = d.split()[1]
                continue
            if d.startswith("--") or not d:
                continue
            lenh.append(dong)
            if d.endswith(dauPhanCach):
                cauLenh = "\n".join(lenh).rstrip()[: -len(dauPhanCach)]
                cur.execute(cauLenh)
                lenh = []


def chuanBiCSDL():
    with open(os.path.join(THU_MUC, "ketnoi.json"), encoding="utf-8") as f:
        ch = json.load(f)
    ch["database"] = TEN_CSDL_KIEM_THU
    kn = pymysql.connect(host=ch.get("host", "localhost"), port=int(ch.get("port", 3306)), user=ch["user"],
                         password=ch.get("password", ""), charset="utf8mb4", autocommit=True)
    try:
        with kn.cursor() as cur:
            cur.execute("SELECT VERSION()")
            phienBan = cur.fetchone()[0]
            cur.execute(f"DROP DATABASE IF EXISTS {TEN_CSDL_KIEM_THU}")
        chayScriptSql(kn, os.path.join(THU_MUC, "database", "01_tao_csdl.sql"), TEN_CSDL_KIEM_THU)
    finally:
        kn.close()
    DataProvider.cauHinh(**ch)
    return phienBan


QL = NV = KT = None


def napDuLieuMau():
    nvDAO = NhanVienDAO()
    mk = MatKhau.bam("Abc@123")
    nvDAO.insert(NhanVienDTO("NV001", "Phạm Quốc Bảo", VaiTro.QuanLy, "0901000001", "quanly", mk))
    nvDAO.insert(NhanVienDTO("NV002", "Lê Thu Trang", VaiTro.NhanVienChoThue, "0901000002", "nhanvien", mk))
    nvDAO.insert(NhanVienDTO("NV003", "Ngô Mỹ Hạnh", VaiTro.KeToan, "0901000003", "ketoan", mk))
    xeDAO = XeDAO()
    for ma, bs, loai, hang, dong, cho, gia in [
            ("XE010", "51A-678.90", "SUV", "Toyota", "Fortuner", 7, 1400000),
            ("XE011", "51G-112.34", "Sedan", "Honda", "City", 5, 850000),
            ("XE012", "51H-234.56", "Sedan", "Toyota", "Vios", 5, 900000),
            ("XE013", "51K-456.78", "MPV", "Mitsubishi", "Xpander", 7, 1100000),
            ("XE014", "51F-901.23", "Hatchback", "Kia", "Morning", 4, 650000),
            ("XE015", "51L-345.67", "SUV", "Hyundai", "Tucson", 5, 1300000)]:
        xeDAO.insert(XeDTO(ma, bs, loai, hang, dong, cho, Decimal(gia), TinhTrangXe.SanSang))
    xeDAO.capNhatTinhTrang("XE013", TinhTrangXe.CanSuaChua)
    print("Đã nạp dữ liệu mẫu: 3 nhân viên, 6 xe.")


def khoa():
    return KhachHangDTO(hoTen="Trần Minh Khoa", CCCD="079203004567", soDienThoai="0912345678",
                        GPLX="790123456789", hanGPLX=date(2030, 5, 20))


# ---------------------------------------------------------------------- kịch bản
def chayKichBan():
    global QL, NV, KT
    nvBUS, xeBUS, pdBUS, hdBUS = NhanVienBUS(), XeBUS(), PhieuDatXeBUS(), HopDongBUS()
    gdBUS, bbBUS, psBUS, ttBUS = GiaoDichBUS(), BienBanBUS(), PhatSinhBUS(), ThanhToanBUS()
    pdDAO = PhieuDatXeDAO()
    TM, CK = PhuongThucThanhToan.TienMat, PhuongThucThanhToan.ChuyenKhoan

    nhom("KB01 - Đăng nhập và phân quyền")
    dn = nvBUS.dangNhap("quanly", "Abc@123")
    dat("Quản lý đăng nhập đúng mật khẩu", dn)
    QL = dn.duLieu
    tuChoi("Đăng nhập sai mật khẩu", nvBUS.dangNhap("quanly", "sai"))
    tuChoi("Đăng nhập tài khoản không tồn tại", nvBUS.dangNhap("khongco", "Abc@123"))
    NV = nvBUS.dangNhap("nhanvien", "Abc@123").duLieu
    KT = nvBUS.dangNhap("ketoan", "Abc@123").duLieu
    kiem("Vai trò trả về đúng (Quản lý / Nhân viên cho thuê / Kế toán)",
         QL.vaiTro == VaiTro.QuanLy and NV.vaiTro == VaiTro.NhanVienChoThue and KT.vaiTro == VaiTro.KeToan)
    kiem("Chuỗi băm mật khẩu không gửi lên giao diện", QL.matKhauHash is None)

    datGio(T(10, 12, 9))
    nhom("KB02 - UC01 Quản lý thông tin xe")
    them = xeBUS.themXe(XeDTO(bienSo="51B-555.66", loaiXe="Sedan", hangXe="Hyundai", dongXe="Accent", soCho=5,
                              donGiaThue=Decimal(800000)), QL)
    dat("Thêm xe mới hợp lệ, sinh mã tự động", them)
    kiem("Mã xe mới là XE016", them.duLieu == "XE016", them.duLieu)
    tuChoi("Thêm xe trùng biển số 51H-234.56 (luồng A1)",
           xeBUS.themXe(XeDTO(bienSo="51H-234.56", loaiXe="Sedan", hangXe="Toyota", dongXe="Vios", soCho=5,
                              donGiaThue=Decimal(900000)), QL))
    tuChoi("Thêm xe có biển số sai định dạng",
           xeBUS.themXe(XeDTO(bienSo="ABC", loaiXe="Sedan", hangXe="X", dongXe="Y", soCho=5, donGiaThue=Decimal(1)), QL))
    tuChoi("Thêm xe có đơn giá bằng 0",
           xeBUS.themXe(XeDTO(bienSo="51B-555.67", loaiXe="Sedan", hangXe="X", dongXe="Y", soCho=5, donGiaThue=Decimal(0)), QL))
    tuChoi("Nhân viên cho thuê không được thêm xe",
           xeBUS.themXe(XeDTO(bienSo="51B-555.68", loaiXe="Sedan", hangXe="X", dongXe="Y", soCho=5, donGiaThue=Decimal(1)), NV))
    xe12 = xeBUS.layXe("XE012")
    xe12.donGiaThue = Decimal(900000)
    dat("Sửa xe giữ nguyên biển số của chính nó", xeBUS.capNhatXe(xe12, QL))
    xe11 = xeBUS.layXe("XE011")
    xe11.bienSo = "51H-234.56"
    tuChoi("Sửa xe sang biển số đã thuộc xe khác", xeBUS.capNhatXe(xe11, QL))
    kiem('Tìm kiếm theo dòng xe "Vios" trả về XE012', [x.maXe for x in xeBUS.timKiemXe("Vios")] == ["XE012"])
    dat("Xóa xe chưa có lịch sử (XE016)", xeBUS.xoaXe("XE016", QL))

    nhom("KB03 - UC03 Kiểm tra khả năng đáp ứng")
    kt1 = pdBUS.kiemTraXeTrong("Sedan", T(15, 12, 8), T(18, 12, 8))
    kiem("Sedan 15/12 08:00 - 18/12 08:00 có 2 xe đáp ứng (XE011, XE012)",
         kt1.thanhCong and sorted(x.maXe for x in kt1.duLieu.xeDapUng) == ["XE011", "XE012"], kt1.thongBao)
    kiem("Số ngày thuê tính được là 3", kt1.duLieu.soNgayThue == 3)
    kt2 = pdBUS.kiemTraXeTrong("MPV", T(15, 12, 8), T(18, 12, 8))
    kiem("Xe MPV đang bảo dưỡng (XE013) bị lọc bỏ", kt2.thanhCong and len(kt2.duLieu.xeDapUng) == 0, kt2.thongBao)
    tuChoi("Thời gian trả trước thời gian nhận", pdBUS.kiemTraXeTrong("Sedan", T(18, 12, 8), T(15, 12, 8)))

    nhom("KB04 - UC02 Xử lý đặt xe")
    khHetHan = khoa()
    khHetHan.CCCD, khHetHan.hanGPLX = "079203009999", date(2026, 12, 16)
    tuChoi("Khách có GPLX hết hạn trước ngày trả xe (luồng A1)",
           pdBUS.lapPhieuDat(khHetHan, "XE012", T(15, 12, 8), T(18, 12, 8), NV))
    khSaiCccd = khoa()
    khSaiCccd.CCCD = "12345"
    tuChoi("CCCD không đủ 12 chữ số", pdBUS.lapPhieuDat(khSaiCccd, "XE012", T(15, 12, 8), T(18, 12, 8), NV))
    tuChoi("Kế toán không được lập phiếu đặt", pdBUS.lapPhieuDat(khoa(), "XE012", T(15, 12, 8), T(18, 12, 8), KT))
    pd1 = pdBUS.lapPhieuDat(khoa(), "XE012", T(15, 12, 8), T(18, 12, 8), NV)
    dat("Lập phiếu đặt XE012 cho khách Trần Minh Khoa", pd1)
    kt3 = pdBUS.kiemTraXeTrong("Sedan", T(16, 12, 8), T(17, 12, 8))
    kiem("Sau khi giữ lịch, XE012 bị loại vì trùng lịch",
         any(x.maXe == "XE012" for x in kt3.duLieu.xeTrungLich) and all(x.maXe != "XE012" for x in kt3.duLieu.xeDapUng))
    khKhac = KhachHangDTO(hoTen="Nguyễn Văn An", CCCD="079201001234", soDienThoai="0987654321",
                          GPLX="790555666777", hanGPLX=date(2029, 1, 1))
    tuChoi("Đặt XE012 trùng một phần thời gian (17/12 - 19/12) bị từ chối (luồng A4)",
           pdBUS.lapPhieuDat(khKhac, "XE012", T(17, 12, 8), T(19, 12, 8), NV))
    pdKe = pdBUS.lapPhieuDat(khKhac, "XE012", T(18, 12, 8), T(20, 12, 8), NV)
    dat("Đặt XE012 bắt đầu đúng lúc phiếu trước kết thúc (18/12 08:00) được chấp nhận", pdKe)
    dat("Hủy phiếu đặt liền kề, giải phóng lịch", hdBUS.huyPhieuDat(pdKe.duLieu, NV))
    kiem("Phiếu đã hủy không còn giữ lịch", pdDAO.demLichTrung("XE012", T(18, 12, 8), T(20, 12, 8)) == 0)
    khDem = KhachHangBUS().timTheoCCCD("079203004567")
    kiem("Hồ sơ khách được lưu và tìm lại theo CCCD", khDem is not None and khDem.hoTen == "Trần Minh Khoa")

    datGio(T(14, 12, 8, 12))
    nhom("KB05 - UC04, UC05 Lập hợp đồng và thu cọc")
    nap = hdBUS.layThongTinPhieuDat(pd1.duLieu)
    kiem("Nạp thông tin từ phiếu đặt: đơn giá 900.000đ, thời gian đúng phiếu",
         nap.thanhCong and nap.duLieu.donGia == 900000 and nap.duLieu.ngayNhan == T(15, 12, 8))
    hd = nap.duLieu
    hd.tienCoc = Decimal(5000000)
    hd.dieuKhoan = ("Điều 4. Trả xe trễ: phụ thu 150.000đ cho mỗi giờ trễ. Điều 6. Hư hỏng do khách gây ra: "
                    "khách chịu chi phí sửa chữa theo báo giá.")
    luu = hdBUS.luuBanNhap(hd, NV)
    dat("Lưu bản nháp hợp đồng", luu)
    maHd = luu.duLieu
    kiem('Hợp đồng ở trạng thái "Nháp"', hdBUS.layHopDong(maHd).trangThai == TrangThaiHopDong.Nhap)
    tuChoi("Hoàn tất khi khách chưa đồng ý điều khoản (luồng A1)", hdBUS.hoanTatHopDong(maHd, False, NV))
    tuChoi("Hoàn tất khi chưa thu cọc (luồng A2)", hdBUS.hoanTatHopDong(maHd, True, NV))
    tuChoi("Nhân viên cho thuê không được ghi nhận thu cọc", gdBUS.ghiNhanThuCoc(maHd, 5000000, CK, NV))
    dat("Kế toán thu cọc đợt 1: 3.000.000đ tiền mặt", gdBUS.ghiNhanThuCoc(maHd, 3000000, TM, KT))
    tuChoi("Hoàn tất khi mới thu 3.000.000đ / 5.000.000đ", hdBUS.hoanTatHopDong(maHd, True, NV))
    tuChoi("Thu cọc vượt mức hợp đồng", gdBUS.ghiNhanThuCoc(maHd, 2500000, CK, KT))
    dat("Kế toán thu cọc đợt 2: 2.000.000đ chuyển khoản", gdBUS.ghiNhanThuCoc(maHd, 2000000, CK, KT))
    dat("Hoàn tất hợp đồng sau khi đã thu đủ cọc", hdBUS.hoanTatHopDong(maHd, True, NV))
    kiem('Hợp đồng chuyển "Chưa thanh lý", phiếu đặt chuyển "Đã lập hợp đồng"',
         hdBUS.layHopDong(maHd).trangThai == TrangThaiHopDong.ChuaThanhLy
         and pdBUS.layPhieuDat(pd1.duLieu).trangThai == TrangThaiPhieuDat.DaLapHopDong)
    kiem("Lượt thuê chỉ được tính một lần khi kiểm tra trùng lịch",
         pdDAO.demLichTrung("XE012", T(16, 12, 8), T(17, 12, 8)) == 1)

    nhom("KB06 - UC06 Bàn giao xe")
    datGio(T(15, 12, 8, 5))
    def bbGiaoMoi():
        return BienBanGiaoNhanDTO(maHopDong=maHd, thoiGian=T(15, 12, 8, 5), soKm=45120, mucNhienLieuPin=Decimal(100),
                                  tinhTrangXe="Không trầy xước",
                                  giayToPhuKien="Đăng ký, bảo hiểm, lốp dự phòng, bộ sơ cứu")
    tuChoi("Kế toán không được lập biên bản", bbBUS.lapBienBanBanGiao(bbGiaoMoi(), KT))
    dat("Lập biên bản bàn giao", bbBUS.lapBienBanBanGiao(bbGiaoMoi(), NV))
    kiem('Xe XE012 chuyển sang "Đang thuê"', xeBUS.layXe("XE012").tinhTrang == TinhTrangXe.DangThue)
    tuChoi("Không lập biên bản bàn giao lần hai", bbBUS.lapBienBanBanGiao(bbGiaoMoi(), NV))
    tuChoi('Quản lý không được tự chuyển xe đang thuê sang "Sẵn sàng"',
           xeBUS.capNhatXe(XeDTO("XE012", "51H-234.56", "Sedan", "Toyota", "Vios", 5, Decimal(900000),
                                 TinhTrangXe.SanSang), QL))
    tuChoi("Không xóa xe đang cho thuê (luồng A2 của UC01)", xeBUS.xoaXe("XE012", QL))

    datGio(T(18, 12, 10, 10))
    nhom("KB07 - UC06, UC07, UC11 Nhận trả xe và ghi nhận phát sinh")
    gioTre = bbBUS.tinhSoGioTre(maHd, T(18, 12, 10, 10))
    kiem("Trả lúc 18/12 10:10, hạn 08:00: trễ 2 giờ", gioTre == 2, gioTre)
    ps1 = psBUS.kiemTraPhatSinh(PhatSinhDTO(moTa="Trầy cản sau khoảng 10 cm",
                                            canCuTinhPhi="Báo giá sơn dặm cản sau của garage", soTien=800000), True, NV)
    ps2 = psBUS.kiemTraPhatSinh(PhatSinhDTO(moTa="Trả xe trễ 2 giờ", canCuTinhPhi="Điều 4 hợp đồng: 150.000đ/giờ x 2 giờ",
                                            soTien=gioTre * 150000), True, NV)
    dat("Khoản trầy cản 800.000đ hợp lệ", ps1)
    dat("Khoản trả trễ 300.000đ hợp lệ", ps2)
    tuChoi("Khoản phát sinh thiếu căn cứ tính phí",
           psBUS.kiemTraPhatSinh(PhatSinhDTO(moTa="Bẩn nội thất", canCuTinhPhi="", soTien=100000), True, NV))
    bbTra = BienBanGiaoNhanDTO(maHopDong=maHd, thoiGian=T(18, 12, 10, 10), soKm=45890, mucNhienLieuPin=Decimal(100),
                               tinhTrangXe="Trầy cản sau khoảng 10 cm",
                               giayToPhuKien="Đăng ký, bảo hiểm, lốp dự phòng, bộ sơ cứu")
    doiChieu = bbBUS.doiChieuHienTrang(bbBUS.layBienBanBanGiao(maHd), bbTra)
    kiem("Đối chiếu phát hiện 770 km đã chạy và thay đổi tình trạng ngoại thất",
         any("770" in d for d in doiChieu) and any(d.startswith("Tình trạng xe") for d in doiChieu), " | ".join(doiChieu))
    tuChoi("Số km lúc trả nhỏ hơn lúc giao",
           bbBUS.lapBienBanNhanTra(BienBanGiaoNhanDTO(maHopDong=maHd, thoiGian=T(18, 12, 10, 10), soKm=100,
                                                      mucNhienLieuPin=Decimal(100), tinhTrangXe="x"),
                                   None, TinhTrangXe.SanSang, NV))
    tra = bbBUS.lapBienBanNhanTra(bbTra, [ps1.duLieu, ps2.duLieu], TinhTrangXe.CanSuaChua, NV)
    dat("Lập biên bản nhận trả kèm 2 khoản phát sinh", tra)
    kiem('Xe chuyển "Cần sửa chữa / Bảo dưỡng" vì trầy cản', xeBUS.layXe("XE012").tinhTrang == TinhTrangXe.CanSuaChua)

    nhom("KB08 - UC09 Tính tiền thuê và phụ phí (số liệu Hình 3.7)")
    q = ttBUS.tinhQuyetToan(maHd).duLieu
    kiem("Tiền thuê = 3 ngày x 900.000đ = 2.700.000đ", q.tienThue == 2700000, tien(q.tienThue))
    kiem("Tổng phụ phí đã xác nhận = 1.100.000đ", q.tongPhuPhi == 1100000, tien(q.tongPhuPhi))
    kiem("Tiền cọc đã thu = 5.000.000đ", q.tienCoc == 5000000)
    kiem("Khách còn phải trả 2.700.000đ tiền thuê", q.phaiThuThem == 2700000, tien(q.phaiThuThem))
    kiem("Tiền cọc hoàn trả = 5.000.000 - 1.100.000 = 3.900.000đ", q.tienHoanCoc == 3900000, tien(q.tienHoanCoc))

    nhom("KB09 - UC08, UC10, UC12 Thanh toán, hoàn cọc, thanh lý")
    lyDo = ttBUS.kiemTraDieuKienThanhLy(maHd)
    kiem("Chưa thanh toán thì chưa thể thanh lý (luồng A1 của UC10)", len(lyDo) == 2, " ".join(lyDo))
    tuChoi("Lập hóa đơn khi chưa đủ điều kiện", ttBUS.lapHoaDonVaThanhLy(maHd, KT))
    tuChoi("Nhân viên cho thuê không được ghi nhận thanh toán", ttBUS.ghiNhanThanhToan(maHd, 2700000, TM, NV))
    tuChoi("Thanh toán vượt số phải thu", ttBUS.ghiNhanThanhToan(maHd, 3000000, TM, KT))
    dat("Ghi nhận khách thanh toán 2.700.000đ", ttBUS.ghiNhanThanhToan(maHd, 2700000, CK, KT))
    tuChoi("Hoàn cọc vượt số còn phải hoàn", ttBUS.hoanTraCoc(maHd, 4000000, CK, True, KT))
    hoan = ttBUS.hoanTraCoc(maHd, 3900000, CK, False, KT)
    dat('Hoàn cọc chuyển khoản chưa thành công được lưu "Chờ xử lý" (luồng A1 của UC12)', hoan)
    tuChoi("Có khoản hoàn cọc chờ xử lý thì chưa thanh lý", ttBUS.lapHoaDonVaThanhLy(maHd, KT))
    dat("Xác nhận khoản hoàn cọc sau khi chuyển khoản thành công", ttBUS.xacNhanHoanCoc(hoan.duLieu, KT))
    dat("Lập hóa đơn và thanh lý hợp đồng", ttBUS.lapHoaDonVaThanhLy(maHd, KT))
    hdn = ttBUS.layHoaDon(maHd)
    kiem("Hóa đơn ghi tổng 3.800.000đ (tiền thuê + phụ phí)", hdn is not None and hdn.tongTien == 3800000,
         None if hdn is None else tien(hdn.tongTien))
    kiem('Hợp đồng chuyển "Đã thanh lý"', hdBUS.layHopDong(maHd).trangThai == TrangThaiHopDong.DaThanhLy)
    kiem("Hợp đồng đã thanh lý không còn giữ lịch xe", pdDAO.demLichTrung("XE012", T(16, 12, 8), T(17, 12, 8)) == 0)

    datGio(T(19, 12, 9))
    nhom("KB10 - UC09 A2, UC13 Phụ phí vượt cọc, khoản chờ xác nhận và công nợ")
    khB = KhachHangDTO(hoTen="Võ Thị Mai", CCCD="079304007788", soDienThoai="0933111222", GPLX="790888999000",
                       hanGPLX=date(2031, 3, 1))
    pd2 = pdBUS.lapPhieuDat(khB, "XE011", T(20, 12, 8), T(22, 12, 8), NV)
    dat("Lập phiếu đặt XE011 (2 ngày)", pd2)
    hd2 = hdBUS.layThongTinPhieuDat(pd2.duLieu).duLieu
    hd2.tienCoc, hd2.dieuKhoan = Decimal(1000000), "Theo mẫu hợp đồng của đơn vị."
    maHd2 = hdBUS.luuBanNhap(hd2, NV).duLieu
    gdBUS.ghiNhanThuCoc(maHd2, 1000000, TM, KT)
    dat("Kích hoạt hợp đồng thứ hai", hdBUS.hoanTatHopDong(maHd2, True, NV))
    datGio(T(20, 12, 8))
    dat("Bàn giao XE011", bbBUS.lapBienBanBanGiao(BienBanGiaoNhanDTO(
        maHopDong=maHd2, thoiGian=T(20, 12, 8), soKm=30000, mucNhienLieuPin=Decimal(90), tinhTrangXe="Bình thường",
        giayToPhuKien="Đủ"), NV))
    datGio(T(22, 12, 7, 30))
    psA = psBUS.kiemTraPhatSinh(PhatSinhDTO(moTa="Vỡ đèn hậu trái", canCuTinhPhi="Báo giá thay đèn hậu",
                                            soTien=1500000), True, NV).duLieu
    psB = psBUS.kiemTraPhatSinh(PhatSinhDTO(moTa="Thiếu bộ sơ cứu", canCuTinhPhi="Giá mua mới, khách chưa đồng ý",
                                            soTien=200000), False, NV).duLieu
    kiem('Khoản chưa thống nhất nhận trạng thái "Chờ xác nhận"', psB.trangThaiXacNhan == TrangThaiPhatSinh.ChoXacNhan)
    dat("Nhận trả XE011 kèm 2 khoản phát sinh", bbBUS.lapBienBanNhanTra(BienBanGiaoNhanDTO(
        maHopDong=maHd2, thoiGian=T(22, 12, 7, 30), soKm=30420, mucNhienLieuPin=Decimal(80),
        tinhTrangXe="Vỡ đèn hậu trái", giayToPhuKien="Thiếu bộ sơ cứu"), [psA, psB], TinhTrangXe.CanSuaChua, NV))
    q2r = ttBUS.tinhQuyetToan(maHd2)
    q2 = q2r.duLieu
    kiem("Có cảnh báo 1 khoản chờ xác nhận (luồng A2 của UC09)",
         q2.soKhoanChoXacNhan == 1 and "chờ xác nhận" in q2r.thongBao)
    kiem("Khoản chờ xác nhận không được cộng: phụ phí = 1.500.000đ", q2.tongPhuPhi == 1500000, tien(q2.tongPhuPhi))
    kiem("Cọc 1.000.000đ khấu trừ hết, không hoàn cọc", q2.khauTruTuCoc == 1000000 and q2.tienHoanCoc == 0)
    kiem("Phải thu = 1.700.000đ tiền thuê + 500.000đ phụ phí vượt cọc = 2.200.000đ", q2.phaiThuThem == 2200000,
         tien(q2.phaiThuThem))
    dat("Khách trả trước 1.200.000đ", ttBUS.ghiNhanThanhToan(maHd2, 1200000, TM, KT))
    dat("Ghi nhận công nợ 1.000.000đ", ttBUS.ghiNhanCongNo(maHd2, "Hẹn thanh toán trước 31/12/2026", KT))
    dsNo = ttBUS.layCongNoConNo()
    kiem("Danh sách công nợ có 1 khoản 1.000.000đ", len(dsNo) == 1 and dsNo[0].soTienConNo == 1000000)
    tuChoi("Còn công nợ và khoản chờ xác nhận thì chưa thanh lý", ttBUS.lapHoaDonVaThanhLy(maHd2, KT))
    dat("Xác nhận khoản thiếu bộ sơ cứu 200.000đ", psBUS.xacNhanChiPhi(psB.maPhatSinh, 200000, NV))
    q3 = ttBUS.tinhQuyetToan(maHd2).duLieu
    kiem("Sau khi xác nhận, còn phải thu 1.200.000đ", q3.phaiThuThem == 1200000, tien(q3.phaiThuThem))
    dat("Cập nhật công nợ theo số mới", ttBUS.ghiNhanCongNo(maHd2, "Cập nhật sau khi xác nhận phụ phí", KT))
    dat("Khách trả nốt 1.200.000đ", ttBUS.ghiNhanThanhToan(maHd2, 1200000, CK, KT))
    tuChoi("Không ghi nhận công nợ khi đã trả đủ (luồng A1 của UC13)", ttBUS.ghiNhanCongNo(maHd2, "", KT))
    dat("Thanh lý hợp đồng thứ hai", ttBUS.lapHoaDonVaThanhLy(maHd2, KT))
    kiem('Công nợ chuyển "Đã thanh toán" khi thanh lý', len(ttBUS.layCongNoConNo()) == 0)
    kiem("Hóa đơn thứ hai ghi tổng 3.400.000đ", ttBUS.layHoaDon(maHd2).tongTien == 3400000,
         tien(ttBUS.layHoaDon(maHd2).tongTien))

    nhom("KB11 - UC04 luồng A3 và ràng buộc ở mức CSDL")
    datGio(T(23, 12, 9))
    pd3 = pdBUS.lapPhieuDat(khKhac, "XE014", T(26, 12, 8), T(27, 12, 8), NV)
    hd3 = hdBUS.layThongTinPhieuDat(pd3.duLieu).duLieu
    hd3.tienCoc = Decimal(500000)
    maHd3 = hdBUS.luuBanNhap(hd3, NV).duLieu
    gdBUS.ghiNhanThuCoc(maHd3, 500000, TM, KT)
    hdBUS.hoanTatHopDong(maHd3, True, NV)
    dat("Hủy hợp đồng khi khách chưa nhận xe", hdBUS.huyHopDong(maHd3, NV))
    kiem("Hợp đồng đã hủy giải phóng lịch XE014", pdDAO.demLichTrung("XE014", T(26, 12, 8), T(27, 12, 8)) == 0)
    kiem("CSDL chặn đơn giá âm bằng ràng buộc CHECK (ghi trực tiếp qua DAO)",
         biChan(lambda: XeDAO().insert(XeDTO("XE099", "51Z-000.01", "Sedan", "X", "Y", 5, Decimal(-1),
                                             TinhTrangXe.SanSang))))
    kiem("CSDL chặn biên bản bàn giao thứ hai của cùng hợp đồng (UNIQUE)",
         biChan(lambda: BienBanDAO().insert(BienBanGiaoNhanDTO(
             maHopDong=maHd, maNhanVien="NV002", loaiBienBan=LoaiBienBan.BanGiao, thoiGian=T(23, 12, 9), soKm=1,
             mucNhienLieuPin=Decimal(50), tinhTrangXe="x"))))
    kiem("CSDL chặn hợp đồng có xe khác với phiếu đặt (trigger TRG_HOPDONG_NHATQUAN_INS)",
         biChan(lambda: HopDongDAO().insert(HopDongDTO(
             maHopDong="HD9999", maPhieuDat=pd3.duLieu, maKhachHang=hd3.maKhachHang, maXe="XE010",
             maNhanVienLap="NV002", ngayLap=T(23, 12, 9), ngayNhan=T(26, 12, 8), ngayTra=T(27, 12, 8),
             donGia=Decimal(1400000), tienCoc=Decimal(0), trangThai=TrangThaiHopDong.Nhap))))


    nhom("KB12 - Ràng buộc bổ sung: tiền cọc, thời điểm bàn giao, hoàn cọc")
    datGio(T(24, 12, 9))
    pd4 = pdBUS.lapPhieuDat(khKhac, "XE014", T(26, 12, 8), T(28, 12, 8), NV)
    dat("Lập phiếu đặt XE014 (26/12 - 28/12)", pd4)
    hd4 = hdBUS.layThongTinPhieuDat(pd4.duLieu).duLieu
    hd4.dieuKhoan, hd4.tienCoc = "Theo mẫu hợp đồng của đơn vị.", Decimal(0)
    tuChoi("Lưu nháp hợp đồng với tiền cọc 0đ", hdBUS.luuBanNhap(hd4, NV))
    hd4.tienCoc = Decimal(2000000)
    luu4 = hdBUS.luuBanNhap(hd4, NV)
    dat("Lưu nháp với tiền cọc 2.000.000đ", luu4)
    maHd4 = luu4.duLieu
    gdBUS.ghiNhanThuCoc(maHd4, 2000000, TM, KT)
    dat("Kích hoạt hợp đồng XE014", hdBUS.hoanTatHopDong(maHd4, True, NV))

    def bbGiao4(luc):
        return BienBanGiaoNhanDTO(maHopDong=maHd4, thoiGian=luc, soKm=8000, mucNhienLieuPin=Decimal(100),
                                  tinhTrangXe="Bình thường", giayToPhuKien="Đủ")
    datGio(T(25, 12, 8))
    tuChoi("Bàn giao sớm một ngày so với giờ nhận trong hợp đồng", bbBUS.lapBienBanBanGiao(bbGiao4(T(25, 12, 8)), NV))
    tuChoi("Thời điểm biên bản ở tương lai", bbBUS.lapBienBanBanGiao(bbGiao4(T(26, 12, 8)), NV))
    datGio(T(26, 12, 7, 30))
    dat("Bàn giao sớm 30 phút được chấp nhận", bbBUS.lapBienBanBanGiao(bbGiao4(T(26, 12, 7, 30)), NV))

    datGio(T(28, 12, 8))
    psX = psBUS.kiemTraPhatSinh(PhatSinhDTO(moTa="Bẩn nội thất", canCuTinhPhi="Phí vệ sinh, khách chưa đồng ý",
                                            soTien=300000), False, NV).duLieu
    dat("Nhận trả XE014 kèm 1 khoản chờ xác nhận", bbBUS.lapBienBanNhanTra(BienBanGiaoNhanDTO(
        maHopDong=maHd4, thoiGian=T(28, 12, 8), soKm=8300, mucNhienLieuPin=Decimal(90), tinhTrangXe="Bẩn nội thất",
        giayToPhuKien="Đủ"), [psX], TinhTrangXe.SanSang, NV))
    tuChoi("Hoàn cọc khi còn khoản phát sinh chờ xác nhận", ttBUS.hoanTraCoc(maHd4, 2000000, TM, True, KT))
    dat("Xác nhận phí vệ sinh 300.000đ", psBUS.xacNhanChiPhi(psX.maPhatSinh, 300000, NV))
    q4 = ttBUS.tinhQuyetToan(maHd4).duLieu
    kiem("Cọc còn phải hoàn = 2.000.000 - 300.000 = 1.700.000đ", q4.conPhaiHoan == 1700000, tien(q4.conPhaiHoan))
    dat("Hoàn cọc 1.700.000đ sau khi chốt phát sinh", ttBUS.hoanTraCoc(maHd4, 1700000, TM, True, KT))

    huy = dict((hd.maHopDong, coc) for hd, coc in ttBUS.layHopDongHuyConCoc())
    kiem("Hợp đồng đã hủy ở KB11 còn 500.000đ tiền cọc chờ xử lý",
         maHd3 in huy and huy[maHd3]["conLai"] == 500000, huy.get(maHd3))
    tuChoi("Nhân viên cho thuê không được hoàn cọc", ttBUS.hoanCocHopDongHuy(maHd3, 500000, TM, True, NV))
    tuChoi("Hoàn vượt tiền cọc còn lại", ttBUS.hoanCocHopDongHuy(maHd3, 600000, TM, True, KT))
    tuChoi("Không dùng cho hợp đồng chưa bị hủy", ttBUS.hoanCocHopDongHuy(maHd4, 100000, TM, True, KT))
    hoan3 = ttBUS.hoanCocHopDongHuy(maHd3, 500000, CK, False, KT)
    dat('Hoàn cọc hợp đồng đã hủy, chuyển khoản lưu "Chờ xử lý"', hoan3)
    kiem("Khoản chờ xử lý vẫn được theo dõi",
         any(hd.maHopDong == maHd3 for hd, _ in ttBUS.layHopDongHuyConCoc()))
    dat("Xác nhận đã chuyển khoản hoàn cọc", ttBUS.xacNhanHoanCoc(hoan3.duLieu, KT))
    kiem("Hoàn xong thì hợp đồng đã hủy rời khỏi danh sách",
         all(hd.maHopDong != maHd3 for hd, _ in ttBUS.layHopDongHuyConCoc()))

    kichBanKhachHang(pdBUS, hdBUS, NV, KT)


def kichBanKhachHang(pdBUS, hdBUS, NV, KT):
    """KB13: trang khách hàng - đăng ký, đăng nhập, gửi, hủy yêu cầu đặt xe; nhân viên duyệt, từ chối."""
    nhom("KB13 - UC14 - UC17 Tài khoản khách hàng và yêu cầu đặt xe trực tuyến")
    datGio(T(29, 12, 9))
    khBUS, pdDAO = KhachHangBUS(), PhieuDatXeDAO()

    def moi(cccd="079299123456", sdt="0911222333", han=date(2031, 1, 1)):
        return KhachHangDTO(hoTen="Lâm Gia Huy", CCCD=cccd, soDienThoai=sdt, GPLX="799123123123", hanGPLX=han)

    tuChoi("Mật khẩu nhập lại không khớp", khBUS.dangKy(moi(), "Huy@2026", "Huy@2027"))
    tuChoi("Mật khẩu dưới 6 ký tự", khBUS.dangKy(moi(), "abc", "abc"))
    tuChoi("CCCD không đủ 12 chữ số", khBUS.dangKy(moi(cccd="0792"), "Huy@2026", "Huy@2026"))
    tuChoi("GPLX đã hết hạn", khBUS.dangKy(moi(han=date(2026, 12, 1)), "Huy@2026", "Huy@2026"))
    dk = khBUS.dangKy(moi(), "Huy@2026", "Huy@2026")
    dat("Khách mới tự đăng ký tài khoản", dk)
    kiem("Kết quả đăng ký không mang chuỗi băm mật khẩu", dk.thanhCong and dk.duLieu.matKhauHash is None)
    HUY = dk.duLieu.maKhachHang
    tuChoi("Đăng ký lại cùng CCCD", khBUS.dangKy(moi(), "Huy@2026", "Huy@2026"))
    tuChoi("Đăng ký CCCD khác nhưng trùng số điện thoại đã có tài khoản",
           khBUS.dangKy(moi(cccd="079299654321"), "Huy@2026", "Huy@2026"))
    cuKhoa = khBUS.timTheoCCCD("079203004567")
    tuChoi("Hồ sơ lập tại quầy: số điện thoại không khớp thì không gắn tài khoản",
           khBUS.dangKy(KhachHangDTO(hoTen="Trần Minh Khoa", CCCD="079203004567", soDienThoai="0900000000",
                                     GPLX="790123456789", hanGPLX=date(2030, 5, 20)), "Khoa@123", "Khoa@123"))
    dkKhoa = khBUS.dangKy(khoa(), "Khoa@123", "Khoa@123")
    dat("Hồ sơ lập tại quầy được gắn tài khoản khi CCCD và số điện thoại khớp", dkKhoa)
    kiem("Tài khoản dùng lại đúng mã khách hàng cũ", dkKhoa.thanhCong and dkKhoa.duLieu.maKhachHang == cuKhoa.maKhachHang)
    KHOA = cuKhoa.maKhachHang
    dat("Đăng nhập bằng số điện thoại", khBUS.dangNhap("0911222333", "Huy@2026"))
    tuChoi("Đăng nhập sai mật khẩu", khBUS.dangNhap("0911222333", "sai-mat-khau"))
    tuChoi("Nhân viên không được gán số điện thoại đã dùng cho tài khoản khác",
           khBUS.luuKhachHang(KhachHangDTO(hoTen="Khách quầy", CCCD="079288111222", soDienThoai="0911222333",
                                           GPLX="791111111111", hanGPLX=date(2030, 1, 1)), NV))

    n1, t1 = datetime(2027, 1, 5, 8), datetime(2027, 1, 7, 8)
    tuChoi("Không gửi yêu cầu cho thời điểm đã qua",
           pdBUS.guiYeuCauDat(HUY, "XE014", T(28, 12, 8), T(30, 12, 8)))
    yc1 = pdBUS.guiYeuCauDat(HUY, "XE014", n1, t1)
    dat("Khách gửi yêu cầu đặt XE014", yc1)
    p1 = pdDAO.getById(yc1.duLieu)
    kiem('Yêu cầu ở trạng thái "Chờ xác nhận", chưa có nhân viên tiếp nhận',
         p1.trangThai == TrangThaiPhieuDat.ChoXacNhan and p1.maNhanVienTiepNhan is None)
    kt = pdBUS.kiemTraXeTrong("Hatchback", datetime(2027, 1, 6, 8), datetime(2027, 1, 8, 8))
    kiem("Yêu cầu chờ duyệt giữ lịch: XE014 không còn trống", all(x.maXe != "XE014" for x in kt.duLieu.xeDapUng))
    tuChoi("Khách khác gửi yêu cầu trùng lịch XE014",
           pdBUS.guiYeuCauDat(KHOA, "XE014", datetime(2027, 1, 6, 8), datetime(2027, 1, 8, 8)))
    tuChoi("Nhân viên lập phiếu trùng lịch với yêu cầu đang chờ",
           pdBUS.lapPhieuDat(khoa(), "XE014", datetime(2027, 1, 6, 8), datetime(2027, 1, 8, 8), NV))
    tuChoi("Khách không hủy được yêu cầu của người khác", pdBUS.huyYeuCau(yc1.duLieu, KHOA))
    dat("Khách hủy yêu cầu của mình", pdBUS.huyYeuCau(yc1.duLieu, HUY))
    kiem("Yêu cầu đã hủy giải phóng lịch", pdDAO.demLichTrung("XE014", n1, t1) == 0)

    ds = [pdBUS.guiYeuCauDat(HUY, "XE014", datetime(2027, 1, d, 8), datetime(2027, 1, d + 1, 8)) for d in (10, 12, 14)]
    kiem("Gửi được 3 yêu cầu chờ xác nhận", all(k.thanhCong for k in ds), [k.thongBao for k in ds])
    tuChoi("Yêu cầu thứ tư khi còn 3 yêu cầu chờ bị từ chối",
           pdBUS.guiYeuCauDat(HUY, "XE014", datetime(2027, 1, 16, 8), datetime(2027, 1, 17, 8)))
    kiem("Danh sách chờ duyệt có đủ 3 yêu cầu theo thứ tự gửi",
         [p.maPhieuDat for p in pdBUS.layYeuCauChoXacNhan()] == [k.duLieu for k in ds])
    tuChoi("Kế toán không được duyệt yêu cầu", pdBUS.duyetYeuCau(ds[0].duLieu, KT))
    dat("Nhân viên cho thuê xác nhận yêu cầu", pdBUS.duyetYeuCau(ds[0].duLieu, NV))
    p2 = pdDAO.getById(ds[0].duLieu)
    kiem("Phiếu chuyển Đã xác nhận và ghi nhân viên tiếp nhận",
         p2.trangThai == TrangThaiPhieuDat.DaXacNhan and p2.maNhanVienTiepNhan == NV.maNhanVien)
    dat("Phiếu đã duyệt dùng được để lập hợp đồng", hdBUS.layThongTinPhieuDat(ds[0].duLieu))
    tuChoi("Khách không tự hủy phiếu đã được xác nhận", pdBUS.huyYeuCau(ds[0].duLieu, HUY))
    tuChoi("Từ chối phải có lý do", pdBUS.tuChoiYeuCau(ds[1].duLieu, "  ", NV))
    dat("Nhân viên từ chối yêu cầu kèm lý do", pdBUS.tuChoiYeuCau(ds[1].duLieu, "Xe phải bảo dưỡng định kỳ", NV))
    p3 = pdDAO.getById(ds[1].duLieu)
    kiem("Phiếu bị từ chối lưu lý do để khách xem",
         p3.trangThai == TrangThaiPhieuDat.BiTuChoi and p3.ghiChu == "Xe phải bảo dưỡng định kỳ")
    tuChoi("Không duyệt lại yêu cầu đã bị từ chối", pdBUS.duyetYeuCau(ds[1].duLieu, NV))
    kiem("Khách xem được toàn bộ phiếu của mình", len(pdBUS.layPhieuDatCuaKhach(HUY)) == 4)
    kiem("CSDL chặn phiếu Đã xác nhận thiếu nhân viên tiếp nhận",
         biChan(lambda: DataProvider.thucThi(
             "UPDATE PHIEUDATXE SET maNhanVienTiepNhan = NULL WHERE maPhieuDat = %(ma)s", ma=ds[0].duLieu)))
    dat("Khách đổi mật khẩu", khBUS.doiMatKhau(HUY, "Huy@2026", "Huy@2027", "Huy@2027"))
    dat("Đăng nhập bằng mật khẩu mới", khBUS.dangNhap("0911222333", "Huy@2027"))
    tuChoi("Khách cập nhật số điện thoại trùng tài khoản khác",
           khBUS.capNhatThongTin(HUY, "0912345678", "799123123123", date(2031, 1, 1)))
    dat("Khách gia hạn giấy phép lái xe", khBUS.capNhatThongTin(HUY, "0911222333", "799123123123", date(2033, 1, 1)))


def biChan(hanhDong):
    """True nếu MySQL từ chối thao tác ghi (vi phạm ràng buộc hoặc trigger)."""
    try:
        hanhDong()
        return False
    except pymysql.MySQLError:
        return True


def main():
    global _truot
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    print("KIỂM THỬ BACK-END HỆ THỐNG QUẢN LÝ CHO THUÊ XE TỰ LÁI")
    try:
        phienBan = chuanBiCSDL()
        print(f"CSDL: MySQL {phienBan}, cơ sở dữ liệu {TEN_CSDL_KIEM_THU}")
        print(f"Python {platform.python_version()}, PyMySQL {pymysql.__version__}")
        print("Thời điểm chạy: " + datetime.now().strftime("%d/%m/%Y %H:%M:%S"))
        napDuLieuMau()
        chayKichBan()
    except Exception as ex:  # lỗi ngoài dự kiến cũng tính là trượt
        import traceback
        traceback.print_exc()
        _truot += 1
        _loi.append("Ngoại lệ: " + str(ex))
    print()
    print(f"TỔNG KẾT: {_dat + _truot} phép kiểm tra, {_dat} đạt, {_truot} trượt.")
    for l in _loi:
        print("  " + l)
    return 0 if _truot == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
