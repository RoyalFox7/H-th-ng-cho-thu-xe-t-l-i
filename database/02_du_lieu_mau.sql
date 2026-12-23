/* =====================================================================
   Dữ liệu mẫu ban đầu (chạy sau 01_tao_csdl.sql)
   10 nhân viên, 40 xe, 25 khách hàng.
   Mật khẩu của tất cả tài khoản: Abc@123 (băm PBKDF2-SHA256, đổi sau khi đăng nhập).
   Khách hàng KH0016 (Tô Hữu Nghĩa) có GPLX đã hết hạn, dùng để thử luồng A1 của UC02.
   ===================================================================== */
USE thuexetulai;
SET NAMES utf8mb4;

INSERT INTO NHANVIEN (maNhanVien, hoTen, vaiTro, soDienThoai, tenDangNhap, matKhauHash) VALUES
 ('NV001', 'Phạm Quốc Bảo', 'Quản lý', '0901000001', 'quanly', '10000.GfJqMgMVlTqm7MkSAn3etQ==.8c9OGDBCYDmNn/wxKFV7XpATDfrbvBiId34c1FeY52c='),
 ('NV002', 'Lê Thu Trang', 'Nhân viên cho thuê', '0901000002', 'nhanvien', '10000.GfJqMgMVlTqm7MkSAn3etQ==.8c9OGDBCYDmNn/wxKFV7XpATDfrbvBiId34c1FeY52c='),
 ('NV003', 'Ngô Mỹ Hạnh', 'Kế toán', '0901000003', 'ketoan', '10000.GfJqMgMVlTqm7MkSAn3etQ==.8c9OGDBCYDmNn/wxKFV7XpATDfrbvBiId34c1FeY52c='),
 ('NV004', 'Đỗ Thành Long', 'Quản lý', '0901000004', 'quanly2', '10000.GfJqMgMVlTqm7MkSAn3etQ==.8c9OGDBCYDmNn/wxKFV7XpATDfrbvBiId34c1FeY52c='),
 ('NV005', 'Trương Gia Huy', 'Nhân viên cho thuê', '0901000005', 'nhanvien2', '10000.GfJqMgMVlTqm7MkSAn3etQ==.8c9OGDBCYDmNn/wxKFV7XpATDfrbvBiId34c1FeY52c='),
 ('NV006', 'Huỳnh Ngọc Ánh', 'Nhân viên cho thuê', '0901000006', 'nhanvien3', '10000.GfJqMgMVlTqm7MkSAn3etQ==.8c9OGDBCYDmNn/wxKFV7XpATDfrbvBiId34c1FeY52c='),
 ('NV007', 'Phan Đức Tài', 'Nhân viên cho thuê', '0901000007', 'nhanvien4', '10000.GfJqMgMVlTqm7MkSAn3etQ==.8c9OGDBCYDmNn/wxKFV7XpATDfrbvBiId34c1FeY52c='),
 ('NV008', 'Lâm Bảo Ngọc', 'Nhân viên cho thuê', '0901000008', 'nhanvien5', '10000.GfJqMgMVlTqm7MkSAn3etQ==.8c9OGDBCYDmNn/wxKFV7XpATDfrbvBiId34c1FeY52c='),
 ('NV009', 'Đinh Thị Thu Hà', 'Kế toán', '0901000009', 'ketoan2', '10000.GfJqMgMVlTqm7MkSAn3etQ==.8c9OGDBCYDmNn/wxKFV7XpATDfrbvBiId34c1FeY52c='),
 ('NV010', 'Vương Minh Quân', 'Kế toán', '0901000010', 'ketoan3', '10000.GfJqMgMVlTqm7MkSAn3etQ==.8c9OGDBCYDmNn/wxKFV7XpATDfrbvBiId34c1FeY52c=');

INSERT INTO XE (maXe, bienSo, loaiXe, hangXe, dongXe, soCho, donGiaThue, tinhTrang) VALUES
 ('XE010', '51A-678.90', 'SUV', 'Toyota', 'Fortuner', 7, 1400000, 'Sẵn sàng'),
 ('XE011', '51G-112.34', 'Sedan', 'Honda', 'City', 5, 850000, 'Sẵn sàng'),
 ('XE012', '51H-234.56', 'Sedan', 'Toyota', 'Vios', 5, 900000, 'Sẵn sàng'),
 ('XE013', '51K-456.78', 'MPV', 'Mitsubishi', 'Xpander', 7, 1100000, 'Cần sửa chữa / Bảo dưỡng'),
 ('XE014', '51F-901.23', 'Hatchback', 'Kia', 'Morning', 4, 650000, 'Sẵn sàng'),
 ('XE015', '51L-345.67', 'SUV', 'Hyundai', 'Tucson', 5, 1300000, 'Sẵn sàng'),
 ('XE016', '51A-102.45', 'Sedan', 'Hyundai', 'Accent', 5, 800000, 'Sẵn sàng'),
 ('XE017', '51G-218.77', 'Sedan', 'Mazda', 'Mazda3', 5, 1000000, 'Sẵn sàng'),
 ('XE018', '51H-330.12', 'Sedan', 'Kia', 'K3', 5, 900000, 'Sẵn sàng'),
 ('XE019', '51K-412.08', 'Sedan', 'Toyota', 'Camry', 5, 1600000, 'Sẵn sàng'),
 ('XE020', '51F-505.61', 'Sedan', 'Honda', 'Civic', 5, 1150000, 'Sẵn sàng'),
 ('XE021', '51L-617.29', 'Sedan', 'Mitsubishi', 'Attrage', 5, 700000, 'Sẵn sàng'),
 ('XE022', '51A-723.84', 'Sedan', 'VinFast', 'Lux A2.0', 5, 1200000, 'Cần sửa chữa / Bảo dưỡng'),
 ('XE023', '51G-834.16', 'Hatchback', 'Hyundai', 'Grand i10', 5, 650000, 'Sẵn sàng'),
 ('XE024', '51H-946.03', 'Hatchback', 'Toyota', 'Wigo', 5, 600000, 'Sẵn sàng'),
 ('XE025', '51K-158.92', 'Hatchback', 'Mazda', 'Mazda2', 5, 750000, 'Sẵn sàng'),
 ('XE026', '51F-267.40', 'Hatchback', 'Honda', 'Brio', 5, 650000, 'Sẵn sàng'),
 ('XE027', '51L-379.55', 'Hatchback', 'Suzuki', 'Swift', 5, 700000, 'Sẵn sàng'),
 ('XE028', '51A-481.36', 'SUV', 'Mazda', 'CX-5', 5, 1300000, 'Sẵn sàng'),
 ('XE029', '51G-592.71', 'SUV', 'Honda', 'CR-V', 7, 1500000, 'Sẵn sàng'),
 ('XE030', '51H-604.88', 'SUV', 'Ford', 'Everest', 7, 1600000, 'Sẵn sàng'),
 ('XE031', '51K-715.24', 'SUV', 'Kia', 'Seltos', 5, 1000000, 'Sẵn sàng'),
 ('XE032', '51F-826.97', 'SUV', 'Toyota', 'Corolla Cross', 5, 1100000, 'Sẵn sàng'),
 ('XE033', '51L-937.10', 'SUV', 'Hyundai', 'Santa Fe', 7, 1700000, 'Cần sửa chữa / Bảo dưỡng'),
 ('XE034', '51A-149.63', 'SUV', 'Mitsubishi', 'Pajero Sport', 7, 1500000, 'Sẵn sàng'),
 ('XE035', '51G-250.48', 'MPV', 'Toyota', 'Innova', 7, 1100000, 'Sẵn sàng'),
 ('XE036', '51H-362.15', 'MPV', 'Kia', 'Carnival', 7, 2200000, 'Sẵn sàng'),
 ('XE037', '51K-473.82', 'MPV', 'Suzuki', 'Ertiga', 7, 850000, 'Sẵn sàng'),
 ('XE038', '51F-584.39', 'MPV', 'Toyota', 'Veloz Cross', 7, 1000000, 'Sẵn sàng'),
 ('XE039', '51L-695.06', 'MPV', 'Hyundai', 'Stargazer', 7, 900000, 'Sẵn sàng'),
 ('XE040', '51A-707.73', 'Bán tải', 'Ford', 'Ranger', 5, 1200000, 'Sẵn sàng'),
 ('XE041', '51G-818.50', 'Bán tải', 'Toyota', 'Hilux', 5, 1100000, 'Sẵn sàng'),
 ('XE042', '51H-929.27', 'Bán tải', 'Mitsubishi', 'Triton', 5, 1000000, 'Sẵn sàng'),
 ('XE043', '51K-131.94', 'Xe điện', 'VinFast', 'VF 5', 5, 700000, 'Sẵn sàng'),
 ('XE044', '51F-242.61', 'Xe điện', 'VinFast', 'VF 6', 5, 950000, 'Sẵn sàng'),
 ('XE045', '51L-353.28', 'Xe điện', 'VinFast', 'VF 8', 5, 1500000, 'Sẵn sàng'),
 ('XE046', '51A-464.05', 'Xe điện', 'VinFast', 'VF e34', 5, 850000, 'Cần sửa chữa / Bảo dưỡng'),
 ('XE047', '51G-575.72', 'Xe 16 chỗ', 'Ford', 'Transit', 16, 2000000, 'Sẵn sàng'),
 ('XE048', '51H-686.49', 'Xe 16 chỗ', 'Hyundai', 'Solati', 16, 2100000, 'Sẵn sàng'),
 ('XE049', '51K-797.16', 'Sedan', 'Kia', 'Soluto', 5, 650000, 'Sẵn sàng');

INSERT INTO KHACHHANG (maKhachHang, hoTen, CCCD, soDienThoai, GPLX, hanGPLX) VALUES
 ('KH0001', 'Trần Minh Khoa', '079203004567', '0912345678', '790123456789', '2030-05-20'),
 ('KH0002', 'Nguyễn Văn An', '079201001234', '0987654321', '790555666777', '2029-01-01'),
 ('KH0003', 'Võ Thị Mai', '079304007788', '0933111222', '790888999000', '2031-03-01'),
 ('KH0004', 'Lê Hoàng Phúc', '079202011223', '0905112233', '790201112233', '2032-08-15'),
 ('KH0005', 'Phạm Thị Thanh Hương', '079305022334', '0918223344', '790302223344', '2030-11-30'),
 ('KH0006', 'Hoàng Gia Bảo', '079099033445', '0938334455', '790403334455', '2029-06-10'),
 ('KH0007', 'Đặng Quốc Việt', '079198044556', '0977445566', '790504445566', '2033-02-28'),
 ('KH0008', 'Bùi Ngọc Trâm', '079301055667', '0909556677', '790605556677', '2031-09-05'),
 ('KH0009', 'Ngô Thanh Tùng', '079096066778', '0913667788', '790706667788', '2028-12-31'),
 ('KH0010', 'Huỳnh Thị Kim Ngân', '079302077889', '0935778899', '790807778899', '2032-04-18'),
 ('KH0011', 'Trịnh Minh Đức', '079200088990', '0966889900', '790908889900', '2030-07-22'),
 ('KH0012', 'Lý Thị Hồng Nhung', '079303099001', '0908990011', '791009990011', '2029-10-14'),
 ('KH0013', 'Phan Văn Hậu', '079097100112', '0919001122', '791100001122', '2031-01-09'),
 ('KH0014', 'Mai Anh Tuấn', '079199111223', '0932112233', '791201112233', '2033-05-26'),
 ('KH0015', 'Dương Thị Lan Anh', '079300122334', '0974223344', '791302223344', '2030-03-03'),
 ('KH0016', 'Tô Hữu Nghĩa', '079095133445', '0903334455', '791403334455', '2026-06-30'),
 ('KH0017', 'Châu Mỹ Linh', '079306144556', '0916445566', '791504445566', '2032-12-12'),
 ('KH0018', 'Lương Văn Thịnh', '079201155667', '0937556677', '791605556677', '2029-08-08'),
 ('KH0019', 'Đoàn Thị Bích Ngọc', '079303166778', '0968667788', '791706667788', '2031-11-20'),
 ('KH0020', 'Vũ Đình Khang', '079198177889', '0907778899', '791807778899', '2030-02-17'),
 ('KH0021', 'Kiều Thị Phương Thảo', '079305188990', '0915889900', '791908889900', '2033-07-01'),
 ('KH0022', 'Quách Minh Nhật', '079202199001', '0939990011', '792009990011', '2031-04-25'),
 ('KH0023', 'Hà Thị Thu Trang', '079304200112', '0976001122', '792100001122', '2029-09-19'),
 ('KH0024', 'Tạ Quang Vinh', '079097211223', '0906112233', '792201112233', '2032-10-31'),
 ('KH0025', 'Lại Thị Diễm My', '079301222334', '0917223344', '792302223344', '2030-12-24');

/* Tài khoản mẫu trên trang khách hàng (đăng nhập bằng số điện thoại, mật khẩu Khach@123).
   Các khách hàng còn lại chưa đăng ký tài khoản. */
UPDATE KHACHHANG SET matKhauHash = '10000.S2hhY2hIYW5nTWF1MjAyNg==.JZqwpF7T5u9bGdjb5qPnLTDWyHG/NmHeT7dAUDxTqO0='
 WHERE maKhachHang IN ('KH0001', 'KH0002', 'KH0003');
