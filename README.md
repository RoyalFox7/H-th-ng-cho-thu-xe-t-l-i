# Hệ thống quản lý cho thuê xe tự lái

Đồ án học phần Phân tích thiết kế hướng đối tượng của Nhóm 06 (Văn Thành Nam, Phạm Văn Hợp, Lê Hoàng Huy).

Đây là một ứng dụng web chạy cục bộ. Chương trình Python (Flask) phục vụ các trang web tại `http://127.0.0.1:8000/` và lưu dữ liệu trong MySQL. Người dùng làm việc hoàn toàn trên trình duyệt.

Hệ thống có hai khu vực:

- **Khu vực nhân viên** (`/`) dành cho ba vai trò là Quản lý, Nhân viên cho thuê và Kế toán.
- **Khu vực khách hàng** (`/khach`) cho khách tìm xe trống, gửi yêu cầu đặt xe và theo dõi đơn thuê.

## Mục lục

1. [Cấu trúc thư mục](#1-cấu-trúc-thư-mục)
2. [Yêu cầu phần mềm](#2-yêu-cầu-phần-mềm)
3. [Cài đặt lần đầu](#3-cài-đặt-lần-đầu)
4. [Chạy phần mềm](#4-chạy-phần-mềm)
5. [Tài khoản dùng thử](#5-tài-khoản-dùng-thử)
6. [Chạy thử một lượt thuê xe](#6-chạy-thử-một-lượt-thuê-xe)
7. [Kiểm thử tự động](#7-kiểm-thử-tự-động)
8. [Xử lý lỗi thường gặp](#8-xử-lý-lỗi-thường-gặp)
9. [Quy tắc nghiệp vụ cần lưu ý khi demo](#9-quy-tắc-nghiệp-vụ-cần-lưu-ý-khi-demo)
10. [Đưa thay đổi lên GitHub](#10-đưa-thay-đổi-lên-github)

## 1. Cấu trúc thư mục

| Thư mục / tệp | Nội dung |
| --- | --- |
| `app.py` | Khởi động ứng dụng, nhận thêm các lệnh `--init-db`, `--check-db`, `--reset-db` |
| `rental_web/` | Các trang web: định tuyến, mẫu trang HTML (`templates/`), `app.css`, `app.js` (`static/`) |
| `thuexetulai/` | Tầng nghiệp vụ (`bus/`), truy cập dữ liệu (`dao/`) và lớp dữ liệu (`dto/`) |
| `database/` | `01_tao_csdl.sql`, `02_du_lieu_mau.sql` và công cụ tạo, kiểm tra CSDL |
| `requirements.txt` | Thư viện Python cần cài |
| `kiem_thu.py`, `kiem_thu_dong_thoi.py`, `kiem_thu_web.py` | Chương trình kiểm thử tự động |
| `ketnoi.json` | Cấu hình kết nối MySQL của từng máy. Tệp được tự tạo ở lần chạy đầu và **không đưa lên GitHub** |
| `.secret_key` | Khóa giữ phiên đăng nhập. Tệp được tự tạo ở lần chạy đầu và **không đưa lên GitHub** |

## 2. Yêu cầu phần mềm

| Phần mềm | Phiên bản | Ghi chú |
| --- | --- | --- |
| Python | 3.9 trở lên | Khi cài, đánh dấu ô **Add python.exe to PATH** |
| MySQL Server | 8.0.16 trở lên | Ghi nhớ mật khẩu tài khoản `root` đặt lúc cài |
| Trình duyệt | Chrome, Edge hoặc Firefox bản mới | |
| Visual Studio Code | Bất kỳ | Không bắt buộc, dùng để mở thư mục và Terminal cho tiện |
| MySQL Workbench | Bất kỳ | Không bắt buộc, chỉ cần khi muốn tạo CSDL bằng script SQL |

Bản tích hợp đã được chạy thử trên MySQL 8.4. Bước cài thư viện cần kết nối Internet.

Các lệnh dưới đây viết cho **PowerShell trên Windows** và đều chạy tại thư mục có `app.py`.

## 3. Cài đặt lần đầu

### Bước 1. Lấy mã nguồn

Bạn có thể giải nén tệp mã nguồn vào một thư mục, ví dụ `D:\ThueXeTuLai`, hoặc tải từ GitHub:

```powershell
git clone https://github.com/RoyalFox7/H-th-ng-cho-thu-xe-t-l-i.git ThueXeTuLai
cd ThueXeTuLai
```

Thư mục đang mở phải chứa trực tiếp tệp `app.py`. Nếu dùng VS Code, chọn **File → Open Folder**, mở thư mục này rồi chọn **Terminal → New Terminal**.

### Bước 2. Tạo môi trường ảo và cài thư viện

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

- Nếu máy không có lệnh `py`, dùng `python -m venv .venv`.
- Các thư viện được cài gồm Flask, PyMySQL và cryptography.
- Từ đây, mọi lệnh đều gọi `.\.venv\Scripts\python.exe` để chạy đúng Python của môi trường ảo, nên không cần kích hoạt môi trường.

### Bước 3. Cấu hình kết nối MySQL

1. Kiểm tra dịch vụ MySQL đang chạy: mở **Services** của Windows, dịch vụ `MySQL80` (hoặc `MySQL84`) phải ở trạng thái **Running**.
2. Chạy lệnh kiểm tra một lần:

   ```powershell
   .\.venv\Scripts\python.exe app.py --check-db
   ```

   Nếu chưa có `ketnoi.json`, chương trình tự tạo tệp này với nội dung mặc định:

   ```json
   {
       "host": "localhost",
       "port": 3306,
       "user": "root",
       "password": "",
       "database": "thuexetulai"
   }
   ```

   Lần chạy này sẽ báo `MySQL từ chối đăng nhập`, vì mật khẩu còn trống. Đây là điều bình thường.
3. Mở `ketnoi.json`, điền mật khẩu MySQL của máy vào `password`, rồi lưu tệp.

| Trường | Ý nghĩa | Khi nào cần sửa |
| --- | --- | --- |
| `host` | Máy chạy MySQL | Khi MySQL ở máy khác |
| `port` | Cổng MySQL, mặc định 3306 | Khi lúc cài đã đổi cổng |
| `user` | Tài khoản MySQL | Khi không dùng `root` |
| `password` | Mật khẩu của tài khoản trên | Luôn phải điền |
| `database` | Tên CSDL của hệ thống | Khi muốn dùng CSDL tên khác, ví dụ `thuexetulai_demo` |

Tài khoản MySQL cần quyền tạo CSDL, bảng và trigger. Tài khoản `root` có đủ các quyền này.

### Bước 4. Tạo cơ sở dữ liệu và dữ liệu mẫu

**Cách 1 – dùng lệnh của chương trình (khuyên dùng)**

```powershell
.\.venv\Scripts\python.exe app.py --init-db
```

Lệnh này tạo CSDL gồm 11 bảng, khóa, ràng buộc và trigger, rồi nạp dữ liệu mẫu. Khi thành công, Terminal in ra (phiên bản MySQL tùy máy):

```text
Đã kết nối CSDL thuexetulai trên 8.4.7.
Đã tạo các bảng và nạp dữ liệu mẫu.
Dữ liệu hiện có: NHANVIEN 10, XE 40, KHACHHANG 25, PHIEUDATXE 0, HOPDONG 0.
```

`--init-db` chỉ dùng khi CSDL chưa tồn tại. Nếu CSDL đã có, lệnh báo `CSDL đã tồn tại` và không thay đổi gì.

**Cách 2 – dùng MySQL Workbench**

1. Mở và chạy toàn bộ `database/01_tao_csdl.sql` (bấm biểu tượng tia sét).
2. Mở và chạy toàn bộ `database/02_du_lieu_mau.sql`.
3. Giữ `"database": "thuexetulai"` trong `ketnoi.json`, vì hai script luôn tạo CSDL tên này.
4. Chạy `.\.venv\Scripts\python.exe app.py --check-db` để xác nhận.

### Kiểm tra hoặc tạo lại CSDL

| Lệnh | Tác dụng |
| --- | --- |
| `.\.venv\Scripts\python.exe app.py --check-db` | Kiểm tra kết nối, các bảng, các cột và in số bản ghi hiện có. Lệnh không thay đổi dữ liệu |
| `.\.venv\Scripts\python.exe app.py --reset-db` | Xóa CSDL đang có, tạo lại các bảng và nạp lại dữ liệu mẫu. Lệnh hỏi xác nhận, gõ `CO` để đồng ý |

Dùng `--reset-db` khi:

- muốn đưa dữ liệu về trạng thái mẫu trước buổi demo;
- CSDL được tạo từ phiên bản cũ của dự án (lệnh `--check-db` báo `CSDL đang theo bản cũ` hoặc `CSDL thiếu bảng`);
- trang quản lý không hiện chiếc xe nào (lệnh `--check-db` báo `CSDL chưa có dữ liệu mẫu`).

> **Lưu ý:** `--reset-db` xóa mọi dữ liệu đã nhập thêm.

## 4. Chạy phần mềm

```powershell
.\.venv\Scripts\python.exe app.py
```

Chương trình kiểm tra CSDL trước, rồi mới khởi động máy chủ web:

```text
Đã kết nối CSDL thuexetulai trên 8.4.7.
Dữ liệu hiện có: NHANVIEN 10, XE 40, KHACHHANG 25, PHIEUDATXE 0, HOPDONG 0.
 * Serving Flask app 'rental_web'
 * Debug mode: off
 * Running on http://127.0.0.1:8000
Press CTRL+C to quit
```

Dòng `WARNING: This is a development server` do Flask in ra là bình thường với ứng dụng chạy cục bộ.

Trình duyệt tự mở trang đăng nhập nhân viên. Nếu không, nhập địa chỉ:

| Khu vực | Địa chỉ |
| --- | --- |
| Đăng nhập nhân viên | http://127.0.0.1:8000/ |
| Trang khách hàng | http://127.0.0.1:8000/khach |

- Muốn **dừng** phần mềm, nhấn **Ctrl+C** trong Terminal.
- Những lần sau, chỉ cần mở Terminal tại thư mục dự án và chạy lại `.\.venv\Scripts\python.exe app.py`, không phải lặp lại các bước cài đặt.
- Đăng nhập nhân viên và đăng nhập khách hàng dùng phiên riêng: đăng nhập vai trò này thì vai trò kia tự đăng xuất.

## 5. Tài khoản dùng thử

Dữ liệu mẫu có 10 nhân viên, 40 xe và 25 khách hàng. Đội xe gồm Sedan, SUV, MPV, Hatchback, bán tải, xe điện và xe 16 chỗ; trong đó 4 xe đang ở tình trạng "Cần sửa chữa / Bảo dưỡng".

**Nhân viên** – mọi tài khoản đều dùng mật khẩu `Abc@123`:

| Vai trò | Tài khoản | Chức năng chính |
| --- | --- | --- |
| Quản lý | `quanly`, `quanly2` | Xem, lọc, thêm, sửa, xóa xe |
| Nhân viên cho thuê | `nhanvien`, `nhanvien2` … `nhanvien5` | Duyệt yêu cầu đặt xe, lập phiếu đặt, hợp đồng, bàn giao, nhận trả xe, ghi phát sinh |
| Kế toán | `ketoan`, `ketoan2`, `ketoan3` | Thu cọc, thanh toán, hoàn cọc, công nợ, hóa đơn và thanh lý |

**Khách hàng** – đăng nhập bằng số điện thoại, mật khẩu `Khach@123`:

| Khách hàng | Số điện thoại |
| --- | --- |
| Trần Minh Khoa | `0912345678` |
| Nguyễn Văn An | `0987654321` |
| Võ Thị Mai | `0933111222` |

Một số dữ liệu dùng để thử nghiệp vụ:

- Các khách hàng mẫu khác chỉ có hồ sơ tại quầy. Họ có thể tự đăng ký ở trang khách hàng bằng đúng CCCD và số điện thoại trong hồ sơ để dùng lại hồ sơ cũ.
- CCCD `079203004567` (Trần Minh Khoa) dùng để thử tra cứu khách hàng tại quầy.
- CCCD `079095133445` (Tô Hữu Nghĩa) có giấy phép lái xe đã hết hạn, dùng để thử trường hợp hồ sơ không hợp lệ.

## 6. Chạy thử một lượt thuê xe

Mỗi bước đăng nhập bằng tài khoản ở mục 5. Để đổi vai trò, bấm nút **Đăng xuất** cạnh tên người dùng ở cuối thanh bên trái.

1. **Khách hàng** vào `/khach`, chọn loại xe và thời gian thuê, đăng nhập bằng `0912345678` rồi gửi yêu cầu đặt một xe. Yêu cầu có trạng thái "Chờ xác nhận" và giữ lịch xe. Khách có thể tự hủy khi cửa hàng chưa xác nhận.
2. **Nhân viên cho thuê** (`nhanvien`) mở trang **Đặt xe**; menu hiện số yêu cầu đang chờ. Nhân viên xác nhận yêu cầu, hoặc từ chối và ghi lý do. Ở trang này cũng có thể tra CCCD `079203004567`, kiểm tra xe trống và lập phiếu đặt tại quầy.
3. Nhân viên cho thuê mở trang **Hợp đồng**, chọn phiếu đặt, điền điều khoản và mức cọc, rồi lưu bản nháp.
4. **Kế toán** (`ketoan`) mở trang **Hợp đồng**, chọn hợp đồng nháp và ghi nhận đủ tiền cọc.
5. Nhân viên cho thuê hoàn tất hợp đồng. Sau đó, ở trang **Giao nhận xe**, lập biên bản bàn giao, rồi lập biên bản nhận trả và ghi khoản phát sinh nếu có.
6. Kế toán mở trang **Thanh toán**, xem quyết toán, ghi nhận thanh toán, hoàn cọc, rồi lập hóa đơn và thanh lý hợp đồng.
7. Khách hàng xem trạng thái, hợp đồng, quyết toán và hóa đơn ở trang **Đơn thuê của tôi**.

Trang **Quản lý đội xe** (`quanly`) lọc ngay khi chọn loại xe, trạng thái hoặc hãng; ô tìm kiếm tự lọc sau khi ngừng gõ.

## 7. Kiểm thử tự động

Chạy theo thứ tự:

```powershell
.\.venv\Scripts\python.exe kiem_thu.py
.\.venv\Scripts\python.exe kiem_thu_dong_thoi.py
.\.venv\Scripts\python.exe kiem_thu_web.py
```

| Chương trình | Nội dung | CSDL dùng |
| --- | --- | --- |
| `kiem_thu.py` | 161 phép kiểm tra theo 13 kịch bản nghiệp vụ | `thuexetulai_kiemthu` |
| `kiem_thu_dong_thoi.py` | Nhiều nhân viên cùng đặt một xe trong cùng khoảng thời gian; chỉ được đúng một phiếu thành công (cần chạy `kiem_thu.py` trước) | `thuexetulai_kiemthu` |
| `kiem_thu_web.py` | 47 phép kiểm tra qua các trang của nhân viên và khách hàng | `thuexetulai_kiemthu_web` |

- Các chương trình kiểm thử dùng CSDL riêng, nên không ảnh hưởng dữ liệu đang dùng. Tài khoản MySQL cần quyền tạo và xóa CSDL.
- Cuối mỗi chương trình có một dòng tổng kết, ví dụ `TỔNG KẾT: 47 phép kiểm tra, 47 đạt, 0 trượt.`

## 8. Xử lý lỗi thường gặp

| Thông báo hoặc hiện tượng | Nguyên nhân | Cách xử lý |
| --- | --- | --- |
| `MySQL từ chối đăng nhập` | Sai tài khoản hoặc mật khẩu trong `ketnoi.json` | Sửa `user`, `password`, lưu tệp rồi chạy lại |
| `Không kết nối được MySQL` | Dịch vụ MySQL chưa chạy, hoặc sai `host`, `port` | Bật dịch vụ MySQL trong Services, kiểm tra cổng |
| `CSDL chưa tồn tại` | Chưa tạo CSDL, hoặc `database` khác tên CSDL đã tạo | Chạy `app.py --init-db`, hoặc sửa tên trong `ketnoi.json` |
| `CSDL đã tồn tại` | Chạy `--init-db` khi đã có CSDL | Dùng `--check-db`; muốn tạo lại thì dùng `--reset-db` |
| `CSDL thiếu bảng …` hoặc `CSDL đang theo bản cũ …` | CSDL tạo từ phiên bản cũ của dự án | Chạy `app.py --reset-db`, gõ `CO` |
| `CSDL chưa có dữ liệu mẫu`, trang quản lý không có xe | Các bảng đang trống | Chạy `app.py --reset-db`, gõ `CO` |
| `No module named 'flask'` hoặc `'pymysql'` | Chưa cài thư viện, hoặc chạy bằng Python khác | Làm lại bước 2; luôn dùng `.\.venv\Scripts\python.exe` |
| `py` hoặc `python` không được nhận diện | Python chưa có trong PATH | Cài lại Python, đánh dấu **Add python.exe to PATH** |
| Cổng 8000 đang được dùng (`Address already in use`) | Lần chạy trước chưa dừng | Nhấn Ctrl+C ở Terminal cũ hoặc đóng nó, rồi chạy lại |
| Bị đăng xuất sau khi xóa `.secret_key` | Khóa phiên mới được tạo | Đăng nhập lại |

## 9. Quy tắc nghiệp vụ cần lưu ý khi demo

- Hợp đồng phải có mức tiền cọc lớn hơn 0 và chỉ hoàn tất khi Kế toán đã thu đủ cọc.
- Biên bản bàn giao được lập sớm nhất 60 phút trước giờ nhận ghi trong hợp đồng. Thời điểm ghi trên biên bản không được ở tương lai.
- Khi còn khoản phát sinh "Chờ xác nhận", Kế toán chưa thể hoàn cọc. Cần xác nhận các khoản này ở trang Giao nhận xe trước.
- Hợp đồng bị hủy sau khi đã thu cọc xuất hiện ở mục "Tiền cọc của hợp đồng đã hủy" trên trang Thanh toán, để Kế toán hoàn cọc theo điều khoản.
- Khi nhận trả trễ hạn, bấm **Đối chiếu hiện trạng** để hệ thống tính số giờ trễ, rồi dùng nút **Thêm phí trả trễ** để ghi khoản phí theo điều khoản hợp đồng.
- Mỗi khách hàng có tối đa 3 yêu cầu "Chờ xác nhận" cùng lúc. Yêu cầu chờ duyệt cũng giữ lịch xe, nên nhân viên cần duyệt hoặc từ chối sớm để trả lịch cho khách khác.
- Khi từ chối yêu cầu, nhân viên phải ghi lý do; khách xem lý do ở trang "Đơn thuê của tôi". Khách chỉ tự hủy được yêu cầu đang chờ; phiếu đã xác nhận phải liên hệ cửa hàng để hủy.