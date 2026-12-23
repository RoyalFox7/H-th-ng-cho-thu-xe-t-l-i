"""Khởi động ứng dụng web hoặc chuẩn bị cơ sở dữ liệu của dự án."""
import argparse
from threading import Timer
from webbrowser import open as open_browser

from pymysql import MySQLError

from database import doc_cau_hinh, kiem_tra_csdl, tao_csdl
from rental_web import app
from thuexetulai.dao import DataProvider

HOST = "127.0.0.1"
PORT = 8000


def main():
    parser = argparse.ArgumentParser(description="Hệ thống quản lý cho thuê xe tự lái")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--init-db", action="store_true", help="Tạo CSDL mới và nạp dữ liệu mẫu.")
    options.add_argument("--check-db", action="store_true", help="Kiểm tra kết nối MySQL và các bảng.")
    args = parser.parse_args()

    try:
        config = doc_cau_hinh()
        if args.init_db:
            tao_csdl(config)
        server_version = kiem_tra_csdl(config)
    except FileNotFoundError:
        parser.exit(1, "Sao chép ketnoi.example.json thành ketnoi.json rồi điền cấu hình MySQL.\n")
    except MySQLError as error:
        code = error.args[0] if error.args else None
        messages = {
            1007: "CSDL đã tồn tại. Dùng --check-db để kiểm tra, hoặc chọn tên khác để tạo CSDL mới.",
            1045: "MySQL từ chối đăng nhập. Kiểm tra tên tài khoản và mật khẩu trong ketnoi.json.",
            1049: "CSDL chưa tồn tại. Chạy app.py --init-db để tạo CSDL và nạp dữ liệu mẫu.",
            2003: "Không kết nối được MySQL. Kiểm tra dịch vụ MySQL, host và port.",
        }
        parser.exit(1, messages.get(code, f"MySQL báo lỗi khi chuẩn bị CSDL ({code}): {error.args[-1]}") + "\n")
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Cấu hình hoặc lược đồ CSDL chưa hợp lệ. {error}\n")

    print(f"Đã kết nối CSDL {config['database']} trên {server_version}.")
    if args.init_db:
        print("Đã tạo các bảng và nạp dữ liệu mẫu.")
    if args.init_db or args.check_db:
        return

    DataProvider.cauHinh(**config)
    address = f"http://{HOST}:{PORT}/"
    timer = Timer(0.8, open_browser, args=(address,))
    timer.daemon = True
    timer.start()
    app.run(host=HOST, port=PORT, debug=False)


if __name__ == "__main__":
    main()
