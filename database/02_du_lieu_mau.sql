/* =====================================================================
   Dữ liệu mẫu ban đầu (chạy sau 01_tao_csdl.sql)
   Mật khẩu của cả 3 tài khoản: Abc@123 (băm PBKDF2-SHA256, đổi sau khi đăng nhập)
   ===================================================================== */
USE thuexetulai;
SET NAMES utf8mb4;

INSERT INTO NHANVIEN (maNhanVien, hoTen, vaiTro, soDienThoai, tenDangNhap, matKhauHash) VALUES
 ('NV001', 'Phạm Quốc Bảo', 'Quản lý',            '0901000001', 'quanly',   '10000.GfJqMgMVlTqm7MkSAn3etQ==.8c9OGDBCYDmNn/wxKFV7XpATDfrbvBiId34c1FeY52c='),
 ('NV002', 'Lê Thu Trang',  'Nhân viên cho thuê', '0901000002', 'nhanvien', '10000.GfJqMgMVlTqm7MkSAn3etQ==.8c9OGDBCYDmNn/wxKFV7XpATDfrbvBiId34c1FeY52c='),
 ('NV003', 'Ngô Mỹ Hạnh',   'Kế toán',            '0901000003', 'ketoan',   '10000.GfJqMgMVlTqm7MkSAn3etQ==.8c9OGDBCYDmNn/wxKFV7XpATDfrbvBiId34c1FeY52c=');

INSERT INTO XE (maXe, bienSo, loaiXe, hangXe, dongXe, soCho, donGiaThue, tinhTrang) VALUES
 ('XE010', '51A-678.90', 'SUV',       'Toyota',     'Fortuner', 7, 1400000, 'Sẵn sàng'),
 ('XE011', '51G-112.34', 'Sedan',     'Honda',      'City',     5,  850000, 'Sẵn sàng'),
 ('XE012', '51H-234.56', 'Sedan',     'Toyota',     'Vios',     5,  900000, 'Sẵn sàng'),
 ('XE013', '51K-456.78', 'MPV',       'Mitsubishi', 'Xpander',  7, 1100000, 'Cần sửa chữa / Bảo dưỡng'),
 ('XE014', '51F-901.23', 'Hatchback', 'Kia',        'Morning',  4,  650000, 'Sẵn sàng'),
 ('XE015', '51L-345.67', 'SUV',       'Hyundai',    'Tucson',   5, 1300000, 'Sẵn sàng');

INSERT INTO KHACHHANG (maKhachHang, hoTen, CCCD, soDienThoai, GPLX, hanGPLX) VALUES
 ('KH0001', 'Trần Minh Khoa', '079203004567', '0912345678', '790123456789', '2030-05-20'),
 ('KH0002', 'Nguyễn Văn An',  '079201001234', '0987654321', '790555666777', '2029-01-01'),
 ('KH0003', 'Võ Thị Mai',     '079304007788', '0933111222', '790888999000', '2031-03-01');
