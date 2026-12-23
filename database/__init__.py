"""Cài đặt lược đồ và kiểm tra kết nối MySQL của đồ án."""
import json
import re
from pathlib import Path

import pymysql

SQL_DIR = Path(__file__).resolve().parent
CONFIG_PATH = SQL_DIR.parent / "ketnoi.json"
TABLES = {
    "KHACHHANG", "XE", "NHANVIEN", "PHIEUDATXE", "HOPDONG", "BIENBANGIAONHAN",
    "PHATSINH", "GIAODICHTHANHTOAN", "HOADON", "CONGNO", "MASINH",
}


def doc_cau_hinh():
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
                raise ValueError("CSDL thiếu bảng: " + ", ".join(missing))
            cursor.execute("SELECT VERSION()")
            return cursor.fetchone()[0]
