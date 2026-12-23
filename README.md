# Hệ thống quản lý cho thuê xe tự lái

Dự án web của Nhóm 06 sử dụng Python, Flask và MySQL. Hệ thống hỗ trợ ba vai trò là Quản lý, Nhân viên cho thuê và Kế toán.

| Thành phần | Nội dung |
| --- | --- |
| `app.py` | Khởi động ứng dụng web cục bộ |
| `rental_web/` | Định tuyến, giao diện HTML và tài nguyên tĩnh |
| `thuexetulai/` | Lớp nghiệp vụ, truy cập dữ liệu và các lớp dữ liệu |
| `database/` | Công cụ khởi tạo và kiểm tra MySQL, kèm hai script SQL |
| `requirements.txt` | Thư viện Python của dự án |
| `ketnoi.json` | Cấu hình kết nối MySQL của từng máy (tự tạo ở lần chạy đầu, không đưa lên GitHub) |

## Chạy trên Windows

Cần Python 3.9 trở lên và MySQL Server 8.0.16 trở lên. Bản tích hợp đã chạy thử trên MySQL 8.4.7. Mở thư mục có `app.py` trong VS Code và chạy trong Terminal PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Tạo cơ sở dữ liệu lần đầu

1. Chạy `.\.venv\Scripts\python.exe app.py --check-db` một lần: nếu chưa có `ketnoi.json`, ứng dụng tự tạo tệp này với `localhost`, cổng `3306`, tài khoản `root`, mật khẩu trống. Mở `ketnoi.json`, điền mật khẩu MySQL của máy mình (sửa `host`, `port`, `database` nếu khác). Tệp này nằm trong `.gitignore` nên mật khẩu không bị đưa lên GitHub.
2. Chạy lệnh dưới đây để tạo 11 bảng, khóa, ràng buộc, trigger và nạp xe, khách hàng, tài khoản mẫu. Tài khoản MySQL cần quyền tạo CSDL, bảng và trigger.

   ```powershell
   .\.venv\Scripts\python.exe app.py --init-db
   ```

Lệnh khởi tạo yêu cầu tên CSDL mới. Để giữ dữ liệu đã có, chép `ketnoi.json` từ dự án trước và chạy `app.py --check-db` thay cho bước khởi tạo. Muốn tạo một CSDL demo riêng trên cùng máy, đổi giá trị `database` trong cấu hình, ví dụ `thuexetulai_demo`, rồi chạy lệnh khởi tạo.

Có thể tạo CSDL bằng MySQL Workbench thay cho lệnh trên: chạy lần lượt `database/01_tao_csdl.sql` và `database/02_du_lieu_mau.sql`. Hai script này luôn tạo CSDL tên `thuexetulai`, nên khi dùng cách này hãy để `"database": "thuexetulai"` trong `ketnoi.json`. Chạy lại hai script sẽ xóa và tạo lại toàn bộ bảng, dùng khi cần đưa dữ liệu về trạng thái mẫu trước buổi demo.

`ketnoi.json` chứa mật khẩu MySQL của từng máy nên không được đưa lên GitHub (đã có trong `.gitignore`).

Kiểm tra CSDL bất cứ lúc nào bằng `.\.venv\Scripts\python.exe app.py --check-db`: lệnh báo kết nối, số nhân viên, xe, khách hàng hiện có, và báo nếu CSDL còn theo bản cũ (chưa có cột của trang khách hàng) hoặc chưa có dữ liệu mẫu. Khi đó, hoặc khi muốn đưa dữ liệu về trạng thái mẫu, chạy `.\.venv\Scripts\python.exe app.py --reset-db` và gõ `CO` để xác nhận: lệnh xóa CSDL đang có, tạo lại các bảng và nạp dữ liệu mẫu.

### Mở ứng dụng

```powershell
.\.venv\Scripts\python.exe app.py
```

Lần chạy đầu, ứng dụng tạo tệp `.secret_key` để giữ phiên đăng nhập qua các lần khởi động lại (tệp này cũng không đưa lên GitHub). Ứng dụng kiểm tra kết nối và các bảng trước khi mở [http://127.0.0.1:8000/](http://127.0.0.1:8000/) (trang đăng nhập nhân viên). Trang dành cho khách hàng ở [http://127.0.0.1:8000/khach](http://127.0.0.1:8000/khach). Nhấn **Ctrl+C** trong Terminal để dừng ứng dụng. Kết nối MySQL được đọc từ `ketnoi.json` của máy chạy.

## Dữ liệu mẫu và tài khoản

`database/02_du_lieu_mau.sql` nạp 10 nhân viên, 40 xe (Sedan, SUV, MPV, Hatchback, bán tải, xe điện, xe 16 chỗ; 4 xe đang ở tình trạng "Cần sửa chữa / Bảo dưỡng") và 25 khách hàng. Khách hàng Tô Hữu Nghĩa (CCCD `079095133445`) có giấy phép lái xe đã hết hạn, dùng để thử trường hợp hồ sơ không hợp lệ khi đặt xe.

Tất cả tài khoản nhân viên dùng mật khẩu `Abc@123`.

| Vai trò | Tài khoản | Chức năng |
| --- | --- | --- |
| Quản lý | `quanly`, `quanly2` | Xem, lọc, thêm, sửa và xóa xe |
| Nhân viên cho thuê | `nhanvien`, `nhanvien2` … `nhanvien5` | Đặt xe, lập hợp đồng, bàn giao và nhận trả xe |
| Kế toán | `ketoan`, `ketoan2`, `ketoan3` | Thu cọc, thanh toán, hoàn cọc, công nợ và thanh lý |

Trang khách hàng đăng nhập bằng số điện thoại. Ba khách hàng mẫu đã có tài khoản, mật khẩu `Khach@123`: Trần Minh Khoa (`0912345678`), Nguyễn Văn An (`0987654321`), Võ Thị Mai (`0933111222`). Các khách hàng còn lại chỉ có hồ sơ tại quầy; họ có thể tự đăng ký bằng đúng CCCD và số điện thoại trong hồ sơ để dùng lại hồ sơ cũ.

## Luồng demo theo vai trò

0. **Khách hàng** vào `/khach`, tìm xe trống theo loại xe và thời gian, đăng nhập (hoặc đăng ký) rồi gửi yêu cầu đặt xe. Yêu cầu ở trạng thái "Chờ xác nhận" và giữ lịch xe; khách có thể hủy khi cửa hàng chưa xác nhận. **Nhân viên cho thuê** thấy yêu cầu ở đầu trang Đặt xe (menu hiện số yêu cầu chờ), xác nhận hoặc từ chối kèm lý do. Phiếu đã xác nhận được xử lý tiếp như các bước dưới; khách theo dõi trạng thái, hợp đồng, quyết toán và hóa đơn ở trang "Đơn thuê của tôi".
1. **Quản lý** lọc hoặc mở chi tiết xe trong danh sách.
2. **Nhân viên cho thuê** tra CCCD mẫu `079203004567`, kiểm tra lịch xe trống, lập phiếu và lưu hợp đồng nháp.
3. **Kế toán** chọn hợp đồng nháp và ghi nhận tiền cọc. **Nhân viên cho thuê** hoàn tất hợp đồng, lập biên bản bàn giao và nhận trả xe, ghi nhận phát sinh nếu có.
4. **Kế toán** xem quyết toán, ghi nhận thanh toán và hoàn cọc, rồi lập hóa đơn và thanh lý khi đủ điều kiện.

## Kiểm thử backend

Từ Terminal tại thư mục dự án:

```powershell
.\.venv\Scripts\python.exe kiem_thu.py
.\.venv\Scripts\python.exe kiem_thu_dong_thoi.py
.\.venv\Scripts\python.exe kiem_thu_web.py
```

`kiem_thu.py` gồm 161 phép kiểm tra theo 13 kịch bản. `kiem_thu_web.py` đi trọn các màn hình web của nhân viên và khách hàng bằng Flask test client (47 phép kiểm tra) trên CSDL riêng `thuexetulai_kiemthu_web`. `kiem_thu.py` và `kiem_thu_dong_thoi.py` dùng CSDL kiểm thử riêng `thuexetulai_kiemthu`. Chạy `kiem_thu.py` trước để tạo dữ liệu cần cho kiểm thử đồng thời. Tài khoản MySQL dùng cho kiểm thử cần quyền tạo và xóa CSDL kiểm thử.

## Một số quy tắc nghiệp vụ cần lưu ý khi demo

- Hợp đồng phải có mức tiền cọc lớn hơn 0 và chỉ hoàn tất khi Kế toán đã thu đủ cọc.
- Biên bản bàn giao được lập sớm nhất 60 phút trước giờ nhận ghi trong hợp đồng. Thời điểm của biên bản không được ở tương lai.
- Khi còn khoản phát sinh "Chờ xác nhận", Kế toán chưa thể hoàn cọc. Cần xác nhận các khoản này ở màn hình Giao nhận xe trước.
- Hợp đồng bị hủy sau khi đã thu cọc xuất hiện ở mục "Tiền cọc của hợp đồng đã hủy" trên màn hình Thanh toán để Kế toán hoàn cọc theo điều khoản.
- Khi nhận trả trễ hạn, bấm "Đối chiếu hiện trạng" để hệ thống tính số giờ trễ, sau đó dùng nút "Thêm phí trả trễ" để ghi khoản phí theo điều khoản hợp đồng.
- Mỗi khách hàng có tối đa 3 yêu cầu đặt xe "Chờ xác nhận" cùng lúc. Yêu cầu chờ duyệt giữ lịch xe như phiếu đã xác nhận, nên nhân viên duyệt nhanh hoặc từ chối để trả lịch cho khách khác.
- Từ chối yêu cầu phải ghi lý do; khách xem lý do ở trang "Đơn thuê của tôi". Khách chỉ tự hủy được yêu cầu đang chờ, phiếu đã xác nhận phải liên hệ cửa hàng.
