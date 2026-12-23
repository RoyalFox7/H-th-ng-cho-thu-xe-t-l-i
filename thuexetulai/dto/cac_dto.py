"""Các lớp DTO: mỗi lớp ứng với một bảng của mô hình dữ liệu (mục 3.2.1).

Tên thuộc tính trùng tên cột trong CSDL để tầng DAO ánh xạ trực tiếp.
Tiền dùng kiểu Decimal, thời điểm dùng datetime, ngày dùng date.
"""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Optional


@dataclass
class KhachHangDTO:
    maKhachHang: Optional[str] = None
    hoTen: Optional[str] = None
    CCCD: Optional[str] = None
    soDienThoai: Optional[str] = None
    GPLX: Optional[str] = None
    hanGPLX: Optional[date] = None
    matKhauHash: Optional[str] = None   # chỉ tầng BUS dùng để đăng nhập; không đưa lên giao diện


@dataclass
class XeDTO:
    maXe: Optional[str] = None
    bienSo: Optional[str] = None
    loaiXe: Optional[str] = None
    hangXe: Optional[str] = None
    dongXe: Optional[str] = None
    soCho: int = 0
    donGiaThue: Decimal = Decimal(0)
    tinhTrang: Optional[str] = None


@dataclass
class NhanVienDTO:
    maNhanVien: Optional[str] = None
    hoTen: Optional[str] = None
    vaiTro: Optional[str] = None
    soDienThoai: Optional[str] = None
    tenDangNhap: Optional[str] = None
    matKhauHash: Optional[str] = None


@dataclass
class PhieuDatXeDTO:
    maPhieuDat: Optional[str] = None
    maKhachHang: Optional[str] = None
    maXe: Optional[str] = None
    maNhanVienTiepNhan: Optional[str] = None
    thoiGianNhanDuKien: Optional[datetime] = None
    thoiGianTraDuKien: Optional[datetime] = None
    ngayDat: Optional[datetime] = None
    trangThai: Optional[str] = None
    ghiChu: Optional[str] = None        # lý do từ chối hoặc hủy yêu cầu đặt xe


@dataclass
class HopDongDTO:
    maHopDong: Optional[str] = None
    maPhieuDat: Optional[str] = None
    maKhachHang: Optional[str] = None
    maXe: Optional[str] = None
    maNhanVienLap: Optional[str] = None
    ngayLap: Optional[datetime] = None
    ngayNhan: Optional[datetime] = None
    ngayTra: Optional[datetime] = None
    donGia: Decimal = Decimal(0)
    tienCoc: Decimal = Decimal(0)
    dieuKhoan: Optional[str] = None
    trangThai: Optional[str] = None


@dataclass
class BienBanGiaoNhanDTO:
    maBienBan: Optional[str] = None
    maHopDong: Optional[str] = None
    maNhanVien: Optional[str] = None
    loaiBienBan: Optional[str] = None
    thoiGian: Optional[datetime] = None
    soKm: int = 0
    mucNhienLieuPin: Decimal = Decimal(0)
    tinhTrangXe: Optional[str] = None
    giayToPhuKien: Optional[str] = None


@dataclass
class PhatSinhDTO:
    maPhatSinh: Optional[str] = None
    maBienBan: Optional[str] = None
    maNhanVien: Optional[str] = None
    moTa: Optional[str] = None
    canCuTinhPhi: Optional[str] = None
    soTien: Decimal = Decimal(0)
    hinhAnh: Optional[str] = None
    trangThaiXacNhan: Optional[str] = None


@dataclass
class GiaoDichThanhToanDTO:
    maGiaoDich: Optional[str] = None
    maHopDong: Optional[str] = None
    maNhanVien: Optional[str] = None
    loaiGiaoDich: Optional[str] = None
    soTien: Decimal = Decimal(0)
    thoiDiem: Optional[datetime] = None
    phuongThuc: Optional[str] = None
    trangThai: Optional[str] = None


@dataclass
class HoaDonDTO:
    maHoaDon: Optional[str] = None
    maHopDong: Optional[str] = None
    maNhanVien: Optional[str] = None
    ngayLap: Optional[datetime] = None
    tongTien: Decimal = Decimal(0)
    noiDung: Optional[str] = None


@dataclass
class CongNoDTO:
    maCongNo: Optional[str] = None
    maHopDong: Optional[str] = None
    maNhanVien: Optional[str] = None
    soTienConNo: Decimal = Decimal(0)
    ngayGhiNhan: Optional[datetime] = None
    ghiChu: Optional[str] = None
    trangThai: Optional[str] = None


@dataclass
class KetQuaQuyetToanDTO:
    """Kết quả tính quyết toán của một hợp đồng (UC09), trả về cho màn hình thanh toán."""
    maHopDong: Optional[str] = None
    soNgayThue: int = 0
    donGia: Decimal = Decimal(0)
    tienThue: Decimal = Decimal(0)        # số ngày thuê theo hợp đồng × đơn giá
    tongPhuPhi: Decimal = Decimal(0)      # tổng khoản phát sinh "Đã xác nhận"
    tienCoc: Decimal = Decimal(0)         # tổng giao dịch "Thu cọc" đã xác nhận
    khauTruTuCoc: Decimal = Decimal(0)    # phần phụ phí được khấu trừ vào tiền cọc
    daThanhToan: Decimal = Decimal(0)     # tổng giao dịch "Thanh toán tiền thuê" đã xác nhận
    phaiThuThem: Decimal = Decimal(0)     # tiền thuê + phụ phí vượt cọc - đã thanh toán
    tienHoanCoc: Decimal = Decimal(0)     # tiền cọc phải hoàn sau khi khấu trừ phụ phí
    daHoanCoc: Decimal = Decimal(0)       # tiền cọc đã hoàn thành công
    hoanCocChoXuLy: Decimal = Decimal(0)  # tiền cọc hoàn đang "Chờ xử lý"
    conPhaiHoan: Decimal = Decimal(0)     # tienHoanCoc - daHoanCoc - hoanCocChoXuLy
    soKhoanChoXacNhan: int = 0            # số khoản phát sinh "Chờ xác nhận" (luồng A2 của UC09)
