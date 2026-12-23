/* =====================================================================
   HỆ THỐNG QUẢN LÝ CHO THUÊ XE TỰ LÁI - Nhóm 06
   Script tạo cơ sở dữ liệu trên MySQL 8.0.16 trở lên
   (từ bản 8.0.16 MySQL mới thực thi ràng buộc CHECK).
   Script xóa và tạo lại toàn bộ bảng: chạy lại sẽ mất dữ liệu đang có.
   Chạy trong MySQL Workbench (File > Run SQL Script) hoặc:
       mysql -u root -p < 01_tao_csdl.sql
   ===================================================================== */
CREATE DATABASE IF NOT EXISTS thuexetulai
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE thuexetulai;
SET NAMES utf8mb4;

/* Xóa bảng cũ (theo thứ tự phụ thuộc) để có thể chạy lại script */
DROP TABLE IF EXISTS CONGNO, HOADON, GIAODICHTHANHTOAN, PHATSINH, BIENBANGIAONHAN,
                     HOPDONG, PHIEUDATXE, NHANVIEN, XE, KHACHHANG, MASINH;

CREATE TABLE KHACHHANG (
    maKhachHang  VARCHAR(10)   NOT NULL,
    hoTen        VARCHAR(100)  NOT NULL,
    CCCD         CHAR(12)      NOT NULL,
    soDienThoai  VARCHAR(15)   NOT NULL,
    GPLX         VARCHAR(20)   NOT NULL,
    hanGPLX      DATE          NOT NULL,
    /* Mật khẩu tài khoản trên trang khách hàng; NULL khi khách chỉ được nhân viên
       lập hồ sơ tại quầy và chưa đăng ký tài khoản. Đăng nhập bằng số điện thoại. */
    matKhauHash  VARCHAR(200)  NULL,
    CONSTRAINT PK_KHACHHANG PRIMARY KEY (maKhachHang),
    CONSTRAINT UQ_KHACHHANG_CCCD UNIQUE (CCCD),
    CONSTRAINT CK_KHACHHANG_CCCD CHECK (CCCD REGEXP '^[0-9]{12}$')
) ENGINE = InnoDB;

CREATE TABLE XE (
    maXe        VARCHAR(10)   NOT NULL,
    bienSo      VARCHAR(15)   NOT NULL,
    loaiXe      VARCHAR(30)   NOT NULL,
    hangXe      VARCHAR(50)   NOT NULL,
    dongXe      VARCHAR(50)   NOT NULL,
    soCho       INT           NOT NULL,
    donGiaThue  DECIMAL(18,2) NOT NULL,
    tinhTrang   VARCHAR(30)   NOT NULL,
    CONSTRAINT PK_XE PRIMARY KEY (maXe),
    CONSTRAINT UQ_XE_BIENSO UNIQUE (bienSo),
    CONSTRAINT CK_XE_SOCHO CHECK (soCho BETWEEN 2 AND 16),
    CONSTRAINT CK_XE_DONGIA CHECK (donGiaThue >= 0),
    CONSTRAINT CK_XE_TINHTRANG CHECK (tinhTrang IN ('Sẵn sàng', 'Đang thuê', 'Cần sửa chữa / Bảo dưỡng'))
) ENGINE = InnoDB;

CREATE TABLE NHANVIEN (
    maNhanVien   VARCHAR(10)   NOT NULL,
    hoTen        VARCHAR(100)  NOT NULL,
    vaiTro       VARCHAR(30)   NOT NULL,
    soDienThoai  VARCHAR(15)   NULL,
    tenDangNhap  VARCHAR(50)   NOT NULL,
    matKhauHash  VARCHAR(200)  NOT NULL,
    CONSTRAINT PK_NHANVIEN PRIMARY KEY (maNhanVien),
    CONSTRAINT UQ_NHANVIEN_TENDANGNHAP UNIQUE (tenDangNhap),
    CONSTRAINT CK_NHANVIEN_VAITRO CHECK (vaiTro IN ('Quản lý', 'Nhân viên cho thuê', 'Kế toán'))
) ENGINE = InnoDB;

CREATE TABLE PHIEUDATXE (
    maPhieuDat          VARCHAR(10)  NOT NULL,
    maKhachHang         VARCHAR(10)  NOT NULL,
    maXe                VARCHAR(10)  NOT NULL,
    /* NULL khi phiếu do khách gửi qua trang khách hàng và chưa được nhân viên duyệt */
    maNhanVienTiepNhan  VARCHAR(10)  NULL,
    thoiGianNhanDuKien  DATETIME     NOT NULL,
    thoiGianTraDuKien   DATETIME     NOT NULL,
    ngayDat             DATETIME     NOT NULL,
    trangThai           VARCHAR(30)  NOT NULL,
    ghiChu              VARCHAR(300) NULL,
    CONSTRAINT PK_PHIEUDATXE PRIMARY KEY (maPhieuDat),
    CONSTRAINT FK_PHIEUDATXE_KH FOREIGN KEY (maKhachHang) REFERENCES KHACHHANG (maKhachHang),
    CONSTRAINT FK_PHIEUDATXE_XE FOREIGN KEY (maXe) REFERENCES XE (maXe),
    CONSTRAINT FK_PHIEUDATXE_NV FOREIGN KEY (maNhanVienTiepNhan) REFERENCES NHANVIEN (maNhanVien),
    CONSTRAINT CK_PHIEUDATXE_TRANGTHAI CHECK (trangThai IN ('Chờ xác nhận', 'Đã xác nhận', 'Đã lập hợp đồng',
                                                            'Đã hủy', 'Bị từ chối')),
    /* Phiếu đã xác nhận hoặc đã lập hợp đồng phải có nhân viên tiếp nhận */
    CONSTRAINT CK_PHIEUDATXE_NHANVIEN CHECK (maNhanVienTiepNhan IS NOT NULL
                                             OR trangThai IN ('Chờ xác nhận', 'Đã hủy', 'Bị từ chối')),
    CONSTRAINT CK_PHIEUDATXE_THOIGIAN CHECK (thoiGianTraDuKien > thoiGianNhanDuKien),
    INDEX IX_PHIEUDATXE_LICH (maXe, trangThai, thoiGianNhanDuKien, thoiGianTraDuKien)
) ENGINE = InnoDB;

CREATE TABLE HOPDONG (
    maHopDong      VARCHAR(10)    NOT NULL,
    maPhieuDat     VARCHAR(10)    NOT NULL,
    maKhachHang    VARCHAR(10)    NOT NULL,
    maXe           VARCHAR(10)    NOT NULL,
    maNhanVienLap  VARCHAR(10)    NOT NULL,
    ngayLap        DATETIME       NOT NULL,
    ngayNhan       DATETIME       NOT NULL,
    ngayTra        DATETIME       NOT NULL,
    donGia         DECIMAL(18,2)  NOT NULL,
    tienCoc        DECIMAL(18,2)  NOT NULL,
    dieuKhoan      TEXT           NULL,
    trangThai      VARCHAR(30)    NOT NULL,
    CONSTRAINT PK_HOPDONG PRIMARY KEY (maHopDong),
    CONSTRAINT UQ_HOPDONG_PHIEUDAT UNIQUE (maPhieuDat),
    CONSTRAINT FK_HOPDONG_PD FOREIGN KEY (maPhieuDat) REFERENCES PHIEUDATXE (maPhieuDat),
    CONSTRAINT FK_HOPDONG_KH FOREIGN KEY (maKhachHang) REFERENCES KHACHHANG (maKhachHang),
    CONSTRAINT FK_HOPDONG_XE FOREIGN KEY (maXe) REFERENCES XE (maXe),
    CONSTRAINT FK_HOPDONG_NV FOREIGN KEY (maNhanVienLap) REFERENCES NHANVIEN (maNhanVien),
    CONSTRAINT CK_HOPDONG_DONGIA CHECK (donGia >= 0),
    CONSTRAINT CK_HOPDONG_TIENCOC CHECK (tienCoc >= 0),
    CONSTRAINT CK_HOPDONG_TRANGTHAI CHECK (trangThai IN ('Nháp', 'Chưa thanh lý', 'Đã thanh lý', 'Đã hủy')),
    CONSTRAINT CK_HOPDONG_THOIGIAN CHECK (ngayTra > ngayNhan),
    INDEX IX_HOPDONG_LICH (maXe, trangThai, ngayNhan, ngayTra)
) ENGINE = InnoDB;

CREATE TABLE BIENBANGIAONHAN (
    maBienBan        VARCHAR(10)   NOT NULL,
    maHopDong        VARCHAR(10)   NOT NULL,
    maNhanVien       VARCHAR(10)   NOT NULL,
    loaiBienBan      VARCHAR(20)   NOT NULL,
    thoiGian         DATETIME      NOT NULL,
    soKm             INT           NOT NULL,
    mucNhienLieuPin  DECIMAL(5,2)  NOT NULL,
    tinhTrangXe      VARCHAR(500)  NULL,
    giayToPhuKien    VARCHAR(500)  NULL,
    CONSTRAINT PK_BIENBAN PRIMARY KEY (maBienBan),
    CONSTRAINT FK_BIENBAN_HD FOREIGN KEY (maHopDong) REFERENCES HOPDONG (maHopDong),
    CONSTRAINT FK_BIENBAN_NV FOREIGN KEY (maNhanVien) REFERENCES NHANVIEN (maNhanVien),
    CONSTRAINT CK_BIENBAN_LOAI CHECK (loaiBienBan IN ('Bàn giao', 'Nhận trả')),
    CONSTRAINT CK_BIENBAN_SOKM CHECK (soKm >= 0),
    CONSTRAINT CK_BIENBAN_NHIENLIEU CHECK (mucNhienLieuPin BETWEEN 0 AND 100),
    /* Mỗi hợp đồng tối đa một biên bản Bàn giao và một biên bản Nhận trả */
    CONSTRAINT UQ_BIENBAN_HOPDONG_LOAI UNIQUE (maHopDong, loaiBienBan)
) ENGINE = InnoDB;

CREATE TABLE PHATSINH (
    maPhatSinh        VARCHAR(10)   NOT NULL,
    maBienBan         VARCHAR(10)   NOT NULL,
    maNhanVien        VARCHAR(10)   NOT NULL,
    moTa              VARCHAR(500)  NOT NULL,
    canCuTinhPhi      VARCHAR(500)  NOT NULL,
    soTien            DECIMAL(18,2) NOT NULL,
    hinhAnh           VARCHAR(300)  NULL,
    trangThaiXacNhan  VARCHAR(20)   NOT NULL,
    CONSTRAINT PK_PHATSINH PRIMARY KEY (maPhatSinh),
    CONSTRAINT FK_PHATSINH_BB FOREIGN KEY (maBienBan) REFERENCES BIENBANGIAONHAN (maBienBan),
    CONSTRAINT FK_PHATSINH_NV FOREIGN KEY (maNhanVien) REFERENCES NHANVIEN (maNhanVien),
    CONSTRAINT CK_PHATSINH_SOTIEN CHECK (soTien >= 0),
    CONSTRAINT CK_PHATSINH_TRANGTHAI CHECK (trangThaiXacNhan IN ('Chờ xác nhận', 'Đã xác nhận'))
) ENGINE = InnoDB;

CREATE TABLE GIAODICHTHANHTOAN (
    maGiaoDich    VARCHAR(10)   NOT NULL,
    maHopDong     VARCHAR(10)   NOT NULL,
    maNhanVien    VARCHAR(10)   NOT NULL,
    loaiGiaoDich  VARCHAR(30)   NOT NULL,
    soTien        DECIMAL(18,2) NOT NULL,
    thoiDiem      DATETIME      NOT NULL,
    phuongThuc    VARCHAR(20)   NOT NULL,
    trangThai     VARCHAR(20)   NOT NULL,
    CONSTRAINT PK_GIAODICH PRIMARY KEY (maGiaoDich),
    CONSTRAINT FK_GIAODICH_HD FOREIGN KEY (maHopDong) REFERENCES HOPDONG (maHopDong),
    CONSTRAINT FK_GIAODICH_NV FOREIGN KEY (maNhanVien) REFERENCES NHANVIEN (maNhanVien),
    CONSTRAINT CK_GIAODICH_LOAI CHECK (loaiGiaoDich IN ('Thu cọc', 'Thanh toán tiền thuê', 'Hoàn trả tiền cọc')),
    CONSTRAINT CK_GIAODICH_SOTIEN CHECK (soTien > 0),
    CONSTRAINT CK_GIAODICH_PHUONGTHUC CHECK (phuongThuc IN ('Tiền mặt', 'Chuyển khoản')),
    CONSTRAINT CK_GIAODICH_TRANGTHAI CHECK (trangThai IN ('Đã xác nhận', 'Chờ xử lý')),
    INDEX IX_GIAODICH_HOPDONG (maHopDong, loaiGiaoDich, trangThai)
) ENGINE = InnoDB;

CREATE TABLE HOADON (
    maHoaDon    VARCHAR(10)    NOT NULL,
    maHopDong   VARCHAR(10)    NOT NULL,
    maNhanVien  VARCHAR(10)    NOT NULL,
    ngayLap     DATETIME       NOT NULL,
    tongTien    DECIMAL(18,2)  NOT NULL,
    noiDung     TEXT           NULL,
    CONSTRAINT PK_HOADON PRIMARY KEY (maHoaDon),
    CONSTRAINT UQ_HOADON_HOPDONG UNIQUE (maHopDong),
    CONSTRAINT FK_HOADON_HD FOREIGN KEY (maHopDong) REFERENCES HOPDONG (maHopDong),
    CONSTRAINT FK_HOADON_NV FOREIGN KEY (maNhanVien) REFERENCES NHANVIEN (maNhanVien),
    CONSTRAINT CK_HOADON_TONGTIEN CHECK (tongTien >= 0)
) ENGINE = InnoDB;

CREATE TABLE CONGNO (
    maCongNo     VARCHAR(10)    NOT NULL,
    maHopDong    VARCHAR(10)    NOT NULL,
    maNhanVien   VARCHAR(10)    NOT NULL,
    soTienConNo  DECIMAL(18,2)  NOT NULL,
    ngayGhiNhan  DATETIME       NOT NULL,
    ghiChu       VARCHAR(500)   NULL,
    trangThai    VARCHAR(20)    NOT NULL,
    CONSTRAINT PK_CONGNO PRIMARY KEY (maCongNo),
    CONSTRAINT UQ_CONGNO_HOPDONG UNIQUE (maHopDong),
    CONSTRAINT FK_CONGNO_HD FOREIGN KEY (maHopDong) REFERENCES HOPDONG (maHopDong),
    CONSTRAINT FK_CONGNO_NV FOREIGN KEY (maNhanVien) REFERENCES NHANVIEN (maNhanVien),
    CONSTRAINT CK_CONGNO_SOTIEN CHECK (soTienConNo > 0),
    CONSTRAINT CK_CONGNO_TRANGTHAI CHECK (trangThai IN ('Còn nợ', 'Đã thanh toán'))
) ENGINE = InnoDB;

/* Bảng phụ dùng để sinh mã tự động (XE016, PD0001...) an toàn khi nhiều người
   dùng thêm dữ liệu cùng lúc; không thuộc mô hình dữ liệu nghiệp vụ. */
CREATE TABLE MASINH (
    bang  VARCHAR(30) NOT NULL,
    so    INT         NOT NULL,
    CONSTRAINT PK_MASINH PRIMARY KEY (bang)
) ENGINE = InnoDB;

/* ---------------------------------------------------------------------
   Trigger kiểm tra các ràng buộc liên bảng không biểu diễn được bằng CHECK
   (tầng BUS đã kiểm tra; trigger là lớp bảo vệ thứ hai ở mức CSDL)
   --------------------------------------------------------------------- */
DROP TRIGGER IF EXISTS TRG_HOPDONG_NHATQUAN_INS;
DROP TRIGGER IF EXISTS TRG_HOPDONG_NHATQUAN_UPD;
DROP TRIGGER IF EXISTS TRG_PHATSINH_BIENBAN_INS;
DROP TRIGGER IF EXISTS TRG_PHATSINH_BIENBAN_UPD;

DELIMITER //

/* Khách hàng và xe của hợp đồng phải trùng với phiếu đặt */
CREATE TRIGGER TRG_HOPDONG_NHATQUAN_INS BEFORE INSERT ON HOPDONG FOR EACH ROW
BEGIN
    IF NOT EXISTS (SELECT 1 FROM PHIEUDATXE p WHERE p.maPhieuDat = NEW.maPhieuDat
                   AND p.maKhachHang = NEW.maKhachHang AND p.maXe = NEW.maXe) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Khach hang hoac xe cua hop dong khong khop voi phieu dat xe.';
    END IF;
END//

CREATE TRIGGER TRG_HOPDONG_NHATQUAN_UPD BEFORE UPDATE ON HOPDONG FOR EACH ROW
BEGIN
    IF NOT EXISTS (SELECT 1 FROM PHIEUDATXE p WHERE p.maPhieuDat = NEW.maPhieuDat
                   AND p.maKhachHang = NEW.maKhachHang AND p.maXe = NEW.maXe) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Khach hang hoac xe cua hop dong khong khop voi phieu dat xe.';
    END IF;
END//

/* Khoản phát sinh chỉ gắn với biên bản Nhận trả */
CREATE TRIGGER TRG_PHATSINH_BIENBAN_INS BEFORE INSERT ON PHATSINH FOR EACH ROW
BEGIN
    IF NOT EXISTS (SELECT 1 FROM BIENBANGIAONHAN b WHERE b.maBienBan = NEW.maBienBan
                   AND b.loaiBienBan = 'Nhận trả') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Khoan phat sinh chi duoc gan voi bien ban Nhan tra.';
    END IF;
END//

CREATE TRIGGER TRG_PHATSINH_BIENBAN_UPD BEFORE UPDATE ON PHATSINH FOR EACH ROW
BEGIN
    IF NOT EXISTS (SELECT 1 FROM BIENBANGIAONHAN b WHERE b.maBienBan = NEW.maBienBan
                   AND b.loaiBienBan = 'Nhận trả') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Khoan phat sinh chi duoc gan voi bien ban Nhan tra.';
    END IF;
END//

DELIMITER ;
