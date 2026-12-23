"""Khởi động ứng dụng web hoặc chuẩn bị cơ sở dữ liệu của dự án."""
import argparse
from threading import Timer
from webbrowser import open as open_browser

from pymysql import MySQLError

from database import dem_du_lieu, doc_cau_hinh, kiem_tra_csdl, tao_csdl, xoa_csdl
from rental_web import app
from thuexetulai.dao import DataProvider

HOST = "127.0.0.1"
PORT = 8000


def main():
    parser = argparse.ArgumentParser(description="Hệ thống quản lý cho thuê xe tự lái")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--init-db", action="store_true", help="Tạo CSDL mới và nạp dữ liệu mẫu.")
    options.add_argument("--check-db", action="store_true", help="Kiểm tra kết nối MySQL và các bảng.")
    options.add_argument("--reset-db", action="store_true",
                         help="Xóa CSDL đang có rồi tạo lại và nạp dữ liệu mẫu (mất toàn bộ dữ liệu cũ).")
    args = parser.parse_args()

    try:
        config = doc_cau_hinh()
        if args.reset_db:
            tra_loi = input(f"Xóa toàn bộ CSDL {config['database']} và tạo lại với dữ liệu mẫu? Gõ CO để đồng ý: ")
            if tra_loi.strip().upper() != "CO":
                parser.exit(0, "Đã hủy, CSDL không thay đổi.\n")
            xoa_csdl(config)
        if args.init_db or args.reset_db:
            tao_csdl(config)
        server_version = kiem_tra_csdl(config)
    except FileNotFoundError:
        parser.exit(1, "Không tạo được tệp ketnoi.json trong thư mục dự án.\n")
    except MySQLError as error:
        code = error.args[0] if error.args else None
        messages = {
            1007: "CSDL đã tồn tại. Dùng --check-db để kiểm tra, hoặc --reset-db để xóa và tạo lại với dữ liệu mẫu.",
            1045: "MySQL từ chối đăng nhập. Mở ketnoi.json, điền đúng tài khoản và mật khẩu MySQL rồi chạy lại.",
            1049: "CSDL chưa tồn tại. Chạy python app.py --init-db để tạo CSDL và nạp dữ liệu mẫu.",
            2003: "Không kết nối được MySQL. Kiểm tra dịch vụ MySQL, host và port.",
        }
        parser.exit(1, messages.get(code, f"MySQL báo lỗi khi chuẩn bị CSDL ({code}): {error.args[-1]}") + "\n")
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Cấu hình hoặc lược đồ CSDL chưa hợp lệ. {error}\n")

    print(f"Đã kết nối CSDL {config['database']} trên {server_version}.")
    if args.init_db or args.reset_db:
        print("Đã tạo các bảng và nạp dữ liệu mẫu.")
    so_luong = dem_du_lieu(config)
    print("Dữ liệu hiện có: " + ", ".join(f"{bang} {so}" for bang, so in so_luong.items()) + ".")
    if so_luong["XE"] == 0 or so_luong["NHANVIEN"] == 0:
        print("CSDL chưa có dữ liệu mẫu. Chạy python app.py --reset-db để nạp lại.")
    if args.init_db or args.check_db or args.reset_db:
        return

    DataProvider.cauHinh(**config)
    address = f"http://{HOST}:{PORT}/"
    timer = Timer(0.8, open_browser, args=(address,))
    timer.daemon = True
    timer.start()
    app.run(host=HOST, port=PORT, debug=False)


if __name__ == "__main__":
    main()
