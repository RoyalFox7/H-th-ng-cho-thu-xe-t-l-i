# Hệ thống quản lý cho thuê xe tự lái – Back-end Python (Nhóm 06)

Back-end gồm ba tầng DTO, DAO và BUS theo thiết kế ở mục 3.5 của tiểu luận, viết bằng Python và dùng cơ sở dữ liệu MySQL. Bạn làm phần giao diện (GUI) chỉ cần gọi các lớp trong `thuexetulai.bus`; giao diện không truy cập CSDL trực tiếp.

## Cấu trúc

| Thư mục / tệp | Nội dung |
|---|---|
| `database/01_tao_csdl.sql` | Tạo CSDL `thuexetulai`: 10 bảng, khóa, ràng buộc CHECK/UNIQUE, chỉ mục, 4 trigger và bảng phụ `MASINH` để sinh mã |
| `database/02_du_lieu_mau.sql` | Dữ liệu mẫu: 3 tài khoản, 6 xe, 3 khách hàng |
| `thuexetulai/dto` | Lớp dữ liệu (`XeDTO`, `HopDongDTO`…) và hằng số trạng thái (`TinhTrangXe`, `TrangThaiHopDong`…) |
| `thuexetulai/dao` | Truy cập dữ liệu; `DataProvider` quản lý kết nối và giao dịch |
| `thuexetulai/bus` | Nghiệp vụ, kiểm tra ràng buộc và phân quyền |
| `kiem_thu.py` | Chương trình kiểm thử tự động (100 phép kiểm tra) |
| `kiem_thu_dong_thoi.py` | Kiểm tra nhiều nhân viên cùng đặt xe một lúc |
| `ketnoi.json` | Thông số kết nối MySQL |

## Cài đặt

Cần Python 3.9 trở lên và MySQL 8.0.16 trở lên (từ bản này MySQL mới thực thi ràng buộc CHECK).

1. Tạo CSDL: mở MySQL Workbench, chọn File → Open SQL Script, mở `database/01_tao_csdl.sql` và bấm nút tia sét để chạy. Làm tương tự với `database/02_du_lieu_mau.sql`. Nếu dùng dòng lệnh:
   ```
   mysql -u root -p < database/01_tao_csdl.sql
   mysql -u root -p < database/02_du_lieu_mau.sql
   ```
2. Cài thư viện (trong thư mục dự án):
   ```
   pip install -r requirements.txt
   ```
3. Sửa `ketnoi.json`: đổi `password` thành mật khẩu MySQL trên máy bạn, các mục khác giữ nguyên nếu MySQL cài mặc định.

Tài khoản mẫu (mật khẩu `Abc@123`): `quanly` (Quản lý), `nhanvien` (Nhân viên cho thuê), `ketoan` (Kế toán).

## Gọi back-end từ giao diện

Đặt thư mục giao diện cạnh thư mục `thuexetulai` (hoặc trong cùng dự án), rồi khi chương trình khởi động:

```python
from thuexetulai.dao import DataProvider
from thuexetulai.bus import NhanVienBUS, XeBUS

DataProvider.cauHinhTuTep()          # đọc ketnoi.json ở thư mục dự án

kq = NhanVienBUS().dangNhap("quanly", "Abc@123")
if kq.thanhCong:
    nguoiDung = kq.duLieu            # NhanVienDTO, giữ lại để truyền vào các thao tác ghi
    danhSachXe = XeBUS().layDanhSachXe()
else:
    print(kq.thongBao)               # hiển thị lý do bằng messagebox
```

- Các thao tác trả về `KetQuaXuLy` gồm `thanhCong`, `thongBao` và `duLieu`. Nếu `thanhCong` là `False` thì hiển thị `thongBao`, vì đó là lý do theo luồng phụ trong đặc tả. Dữ liệu trả về (mã phiếu, danh sách xe…) nằm ở `duLieu`.
- Mọi thao tác ghi đều nhận tham số `nguoiThucHien` là `NhanVienDTO` lấy khi đăng nhập. BUS sẽ từ chối nếu vai trò không đúng.
- Giá trị trạng thái lấy từ các hằng trong `thuexetulai.dto` (ví dụ `TinhTrangXe.SanSang`). Không gõ chuỗi trực tiếp.
- Tiền dùng kiểu `Decimal`, thời điểm dùng `datetime`. Hàm `thuexetulai.bus.tien(5000000)` trả về chuỗi `"5.000.000"` để hiển thị.
- Tên lớp và tên phương thức giữ đúng như sơ đồ ở mục 3.5 (ví dụ `capNhatXe`, `getXeCoTheChoThue`), nên tên viết kiểu camelCase thay vì kiểu snake_case thường gặp trong Python.

## Hàm BUS theo từng màn hình (mục 3.3)

| Màn hình | Lớp và hàm |
|---|---|
| Đăng nhập | `NhanVienBUS.dangNhap`, `doiMatKhau` |
| Quản lý thông tin xe | `XeBUS.layDanhSachXe`, `timKiemXe(tuKhoa, loaiXe, tinhTrang)`, `themXe`, `capNhatXe`, `xoaXe` |
| Xử lý đặt xe | `KhachHangBUS.timTheoCCCD`, `kiemTraHoSo`; `PhieuDatXeBUS.kiemTraXeTrong(loaiXe, nhan, tra)` (trả `xeDapUng`, `xeTrungLich`, `soNgayThue`), `lapPhieuDat`, `doiPhieuDat` |
| Lập hợp đồng và thu cọc | `HopDongBUS.layThongTinPhieuDat`, `luuBanNhap`, `hoanTatHopDong(ma, khachDaDongY, nv)`, `huyPhieuDat`, `huyHopDong`; khung thu cọc: `GiaoDichBUS.ghiNhanThuCoc`, `tongTienCocDaThu` |
| Bàn giao / nhận trả | `BienBanBUS.kiemTraDieuKienBanGiao`, `lapBienBanBanGiao`, `layBienBanBanGiao`, `doiChieuHienTrang`, `tinhSoGioTre`, `lapBienBanNhanTra(bb, dsPhatSinh, tinhTrangSauNhan, nv)` |
| Hộp thoại phát sinh | `PhatSinhBUS.kiemTraPhatSinh(ps, daThongNhat, nv)` (giữ lại `duLieu` để truyền vào `lapBienBanNhanTra`), `xacNhanChiPhi` |
| Thanh toán | `ThanhToanBUS.layHopDongChoQuyetToan`, `tinhQuyetToan` (trả `KetQuaQuyetToanDTO`), `ghiNhanThanhToan`, `hoanTraCoc(ma, soTien, phuongThuc, thanhCong, nv)`, `xacNhanHoanCoc`, `ghiNhanCongNo`, `kiemTraDieuKienThanhLy`, `lapHoaDonVaThanhLy`, `layCongNoConNo` |

## Chạy kiểm thử

```
python kiem_thu.py
python kiem_thu_dong_thoi.py
```

`kiem_thu.py` đọc máy chủ, tài khoản trong `ketnoi.json` nhưng luôn tạo lại một CSDL riêng tên `thuexetulai_kiemthu`, nên không đụng tới dữ liệu trong `thuexetulai`. Tài khoản MySQL trong `ketnoi.json` cần có quyền tạo và xóa CSDL (tài khoản `root` có sẵn quyền này). `kiem_thu_dong_thoi.py` chạy sau, dùng lại CSDL kiểm thử đó.

## Quy tắc nghiệp vụ được cài đặt

- **Số ngày tính tiền:** làm tròn lên theo từng 24 giờ, tính từ ngày nhận đến ngày trả ghi trong hợp đồng, tối thiểu 1 ngày. Phần trả trễ được ghi thành khoản phát sinh. `tinhSoGioTre` cho biết số giờ trễ, còn mức phí lấy theo điều khoản hợp đồng.
- **Quyết toán:** tiền thuê được tính riêng; tiền cọc chỉ dùng để khấu trừ phụ phí đã xác nhận; phụ phí vượt quá tiền cọc được cộng vào số khách phải trả; phần cọc còn dư được hoàn lại cho khách.
- **Trùng lịch:** hai khoảng thời gian bị coi là trùng khi giao nhau. Một lượt thuê bắt đầu đúng lúc lượt trước kết thúc thì không tính là trùng. Khi lập phiếu đặt, dòng XE được khóa (`SELECT ... FOR UPDATE`) cho đến khi lưu xong phiếu, nên hai nhân viên không thể cùng giữ một xe.
- **Thanh lý:** chỉ được thanh lý khi đã thu đủ, đã hoàn hết cọc và không còn khoản phát sinh "Chờ xác nhận". Khi thanh lý, công nợ (nếu có) chuyển sang "Đã thanh toán".
- **Mật khẩu:** băm bằng PBKDF2-SHA256, 10.000 vòng, có muối ngẫu nhiên.
