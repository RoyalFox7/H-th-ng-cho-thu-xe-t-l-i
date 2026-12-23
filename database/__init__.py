"""Cài đặt lược đồ và kiểm tra kết nối MySQL của đồ án."""
import json
import re
from pathlib import Path

import pymysql

SQL_DIR = Path(__file__).resolve().parent
CONFIG_PATH = SQL_DIR.parent / "ketnoi.json"
COT_BAT_BUOC = (("KHACHHANG", "matKhauHash"), ("PHIEUDATXE", "ghiChu"))
TABLES = {
    "KHACHHANG", "XE", "NHANVIEN", "PHIEUDATXE", "HOPDONG", "BIENBANGIAONHAN",
    "PHATSINH", "GIAODICHTHANHTOAN", "HOADON", "CONGNO", "MASINH",
}


MAC_DINH = {"host": "localhost", "port": 3306, "user": "root", "password": "", "database": "thuexetulai"}


def tao_tep_cau_hinh(duong_dan=CONFIG_PATH):
    """Lần chạy đầu chưa có ketnoi.json thì tạo tệp với cấu hình mặc định để người dùng điền mật khẩu."""
    duong_dan = Path(duong_dan)
    if not duong_dan.exists():
        duong_dan.write_text(json.dumps(MAC_DINH, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
        return True
    return False


def doc_cau_hinh():
    """Đọc ketnoi.json; lần chạy đầu chưa có tệp này thì tự tạo với cấu hình mặc định."""
    tao_tep_cau_hinh()
    with CONFIG_PATH.open(encoding="utf-8-sig") as config:
        data = json.load(config)
    if not isinstance(data, dict):
        raise ValueError("ketnoi.json phải chứa một đối tượng JSON.")
    data.setdefault("database", "thuexetulai")
    data["port"] = int(data.get("port", 3306))
    if not 1 <= data["port"] <= 65535:
        raise ValueError("Cổng MySQL phải nằm từ 1 đến 65535.")
    ten_csdl(data["database"])
    return data


def ten_csdl(name):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", name):
        raise ValueError("Tên CSDL phải bắt đầu bằng chữ và chỉ chứa chữ, số hoặc dấu gạch dưới.")
    return name


def chay_script_sql(ket_noi, duong_dan, database="thuexetulai"):
    """Đọc hai script của dự án, gồm cả khối trigger dùng DELIMITER."""
    name = ten_csdl(database)
    source = Path(duong_dan).read_text(encoding="utf-8-sig")
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    source = re.sub(r"(?im)^(CREATE DATABASE IF NOT EXISTS |USE )thuexetulai\b",
                    lambda match: match[1] + f"`{name}`", source)
    delimiter, lines = ";", []
    with ket_noi.cursor() as cursor:
        for line in source.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("--"):
                continue
            if stripped.upper().startswith("DELIMITER "):
                if lines:
                    raise ValueError(f"Câu lệnh SQL chưa kết thúc trong {Path(duong_dan).name}.")
                delimiter = stripped.split()[1]
                continue
            lines.append(line)
            if stripped.endswith(delimiter):
                cursor.execute("\n".join(lines).rstrip()[:-len(delimiter)])
                lines.clear()
    if lines:
        raise ValueError(f"Câu lệnh SQL chưa kết thúc trong {Path(duong_dan).name}.")


def tao_csdl(config):
    """Tạo một CSDL mới và nạp dữ liệu mẫu. MySQL từ chối nếu tên đã tồn tại."""
    name = ten_csdl(config["database"])
    server_config = {key: value for key, value in config.items() if key != "database"}
    with pymysql.connect(**server_config, charset="utf8mb4", connect_timeout=5) as connection:
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        try:
            chay_script_sql(connection, SQL_DIR / "01_tao_csdl.sql", name)
            chay_script_sql(connection, SQL_DIR / "02_du_lieu_mau.sql", name)
            connection.commit()
        except (OSError, ValueError, pymysql.MySQLError):
            try:
                connection.rollback()
                with connection.cursor() as cursor:
                    cursor.execute(f"DROP DATABASE `{name}`")
            except pymysql.MySQLError as error:
                raise ValueError(f"Khởi tạo thất bại và còn CSDL tạo dở tên {name}. "
                                 "Kiểm tra quyền MySQL hoặc chọn tên khác khi chạy lại.") from error
            raise


def kiem_tra_csdl(config):
    with pymysql.connect(**config, charset="utf8mb4", connect_timeout=5) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'")
            present = {row[0].upper() for row in cursor}
            missing = sorted(TABLES - present)
            if missing:
                raise ValueError("CSDL thiếu bảng: " + ", ".join(missing)
                                 + ". Chạy python app.py --reset-db để tạo lại CSDL.")
            for table, column in COT_BAT_BUOC:
                cursor.execute(f"SHOW COLUMNS FROM {table} LIKE %s", (column,))
                if cursor.fetchone() is None:
                    raise ValueError(f"CSDL đang theo bản cũ (bảng {table} chưa có cột {column} của trang khách hàng). "
                                     "Chạy python app.py --reset-db để tạo lại CSDL.")
            cursor.execute("SELECT VERSION()")
            return cursor.fetchone()[0]


def dem_du_lieu(config):
    """Số bản ghi của các bảng chính, để biết CSDL đã có dữ liệu mẫu chưa."""
    with pymysql.connect(**config, charset="utf8mb4", connect_timeout=5) as connection:
        with connection.cursor() as cursor:
            ket_qua = {}
            for table in ("NHANVIEN", "XE", "KHACHHANG", "PHIEUDATXE", "HOPDONG"):
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                ket_qua[table] = cursor.fetchone()[0]
            return ket_qua


def xoa_csdl(config):
    name = ten_csdl(config["database"])
    server_config = {key: value for key, value in config.items() if key != "database"}
    with pymysql.connect(**server_config, charset="utf8mb4", connect_timeout=5) as connection:
        with connection.cursor() as cursor:
            cursor.execute(f"DROP DATABASE IF EXISTS `{name}`")
