# Hệ thống quản lý cho thuê xe tự lái

Dự án web của Nhóm 06 sử dụng Python, Flask và MySQL. Hệ thống hỗ trợ ba vai trò là Quản lý, Nhân viên cho thuê và Kế toán.

| Thành phần | Nội dung |
| --- | --- |
| `app.py` | Khởi động ứng dụng web cục bộ |
| `rental_web/` | Định tuyến, giao diện HTML và tài nguyên tĩnh |
| `thuexetulai/` | Lớp nghiệp vụ, truy cập dữ liệu và các lớp dữ liệu |
| `database/` | Công cụ khởi tạo và kiểm tra MySQL, kèm hai script SQL |
| `requirements.txt` | Thư viện Python của dự án |
| `ketnoi.example.json` | Cấu hình kết nối MySQL mẫu |

## Chạy trên Windows

Cần Python 3.9 trở lên và MySQL Server 8.0.16 trở lên. Bản tích hợp đã chạy thử trên MySQL 8.4.7. Mở thư mục có `app.py` trong VS Code và chạy trong Terminal PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Tạo cơ sở dữ liệu lần đầu

1. Sao chép `ketnoi.example.json` thành `ketnoi.json`. Điền tài khoản và mật khẩu MySQL, đồng thời kiểm tra `host`, `port` và tên `database`.
2. Chạy lệnh dưới đây để tạo 11 bảng, khóa, ràng buộc, trigger và nạp xe, khách hàng, tài khoản mẫu. Tài khoản MySQL cần quyền tạo CSDL, bảng và trigger.

   ```powershell
   .\.venv\Scripts\python.exe app.py --init-db
   ```

Lệnh khởi tạo yêu cầu tên CSDL mới. Để giữ dữ liệu đã có, chép `ketnoi.json` từ dự án trước và chạy `app.py --check-db` thay cho bước khởi tạo. Muốn tạo một CSDL demo riêng trên cùng máy, đổi giá trị `database` trong cấu hình, ví dụ `thuexetulai_demo`, rồi chạy lệnh khởi tạo.

Các tệp `database/01_tao_csdl.sql` và `database/02_du_lieu_mau.sql` có thể mở trong MySQL Workbench nếu cần xem hoặc chạy từng script khi thiết lập CSDL mới.

### Mở ứng dụng

```powershell
.\.venv\Scripts\python.exe app.py
```

Ứng dụng kiểm tra kết nối và các bảng trước khi mở [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Nhấn **Ctrl+C** trong Terminal để dừng ứng dụng. Kết nối MySQL được đọc từ `ketnoi.json` của máy chạy.

## Tài khoản mẫu

Sau khi nạp dữ liệu mẫu, cả ba tài khoản dùng mật khẩu `Abc@123`.

| Tài khoản | Vai trò | Chức năng |
| --- | --- | --- |
| `quanly` | Quản lý | Xem, lọc, thêm, sửa và xóa xe |
| `nhanvien` | Nhân viên cho thuê | Đặt xe, lập hợp đồng, bàn giao và nhận trả xe |
| `ketoan` | Kế toán | Thu cọc, thanh toán, hoàn cọc, công nợ và thanh lý |

## Luồng demo theo vai trò

1. **Quản lý** lọc hoặc mở chi tiết xe trong danh sách.
2. **Nhân viên cho thuê** tra CCCD mẫu `079203004567`, kiểm tra lịch xe trống, lập phiếu và lưu hợp đồng nháp.
3. **Kế toán** chọn hợp đồng nháp và ghi nhận tiền cọc. **Nhân viên cho thuê** hoàn tất hợp đồng, lập biên bản bàn giao và nhận trả xe, ghi nhận phát sinh nếu có.
4. **Kế toán** xem quyết toán, ghi nhận thanh toán và hoàn cọc, rồi lập hóa đơn và thanh lý khi đủ điều kiện.

## Kiểm thử backend

Từ Terminal tại thư mục dự án:

```powershell
.\.venv\Scripts\python.exe kiem_thu.py
.\.venv\Scripts\python.exe kiem_thu_dong_thoi.py
```

Hai script sử dụng CSDL kiểm thử riêng `thuexetulai_kiemthu`. Chạy `kiem_thu.py` trước để tạo dữ liệu cần cho kiểm thử đồng thời. Tài khoản MySQL dùng cho kiểm thử cần quyền tạo và xóa CSDL kiểm thử.
