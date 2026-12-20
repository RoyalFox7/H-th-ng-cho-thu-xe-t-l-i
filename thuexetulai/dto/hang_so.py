"""Giá trị của các thuộc tính kiểu Enum (Bảng 3.2 của tiểu luận).

Giao diện và tầng nghiệp vụ dùng các hằng này thay vì gõ chuỗi trực tiếp.
"""


class VaiTro:
    QuanLy = "Quản lý"
    NhanVienChoThue = "Nhân viên cho thuê"
    KeToan = "Kế toán"


class TinhTrangXe:
    SanSang = "Sẵn sàng"
    DangThue = "Đang thuê"
    CanSuaChua = "Cần sửa chữa / Bảo dưỡng"


class TrangThaiPhieuDat:
    DaXacNhan = "Đã xác nhận"
    DaLapHopDong = "Đã lập hợp đồng"
    DaHuy = "Đã hủy"


class TrangThaiHopDong:
    Nhap = "Nháp"
    ChuaThanhLy = "Chưa thanh lý"
    DaThanhLy = "Đã thanh lý"
    DaHuy = "Đã hủy"


class LoaiBienBan:
    BanGiao = "Bàn giao"
    NhanTra = "Nhận trả"


class TrangThaiPhatSinh:
    ChoXacNhan = "Chờ xác nhận"
    DaXacNhan = "Đã xác nhận"


class LoaiGiaoDich:
    ThuCoc = "Thu cọc"
    ThanhToanTienThue = "Thanh toán tiền thuê"
    HoanTraTienCoc = "Hoàn trả tiền cọc"


class PhuongThucThanhToan:
    TienMat = "Tiền mặt"
    ChuyenKhoan = "Chuyển khoản"


class TrangThaiGiaoDich:
    DaXacNhan = "Đã xác nhận"
    ChoXuLy = "Chờ xử lý"


class TrangThaiCongNo:
    ConNo = "Còn nợ"
    DaThanhToan = "Đã thanh toán"
