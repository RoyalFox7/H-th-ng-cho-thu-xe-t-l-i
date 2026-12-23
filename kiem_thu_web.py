"""Kiểm thử giao diện web: đi trọn các màn hình bằng Flask test client trên một CSDL riêng.

Cách chạy:  python kiem_thu_web.py
Chương trình đọc thông số máy chủ trong ketnoi.json nhưng dùng CSDL riêng thuexetulai_kiemthu_web:
xóa (nếu có) rồi tạo lại từ hai script trong thư mục database. Đồng hồ hệ thống được điều khiển
để thực hiện được bàn giao, nhận trả trễ hạn trong cùng một lần chạy.
"""
import os
import re
import sys
from datetime import datetime, timedelta

import pymysql
from werkzeug.datastructures import MultiDict

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from database import doc_cau_hinh, tao_csdl  # noqa: E402
from thuexetulai.bus import ThoiGianHeThong  # noqa: E402
from thuexetulai.dao import DataProvider  # noqa: E402

TEN_CSDL = "thuexetulai_kiemthu_web"
try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass
cauHinh = doc_cau_hinh()
cauHinh["database"] = TEN_CSDL
with pymysql.connect(**{k: v for k, v in cauHinh.items() if k != "database"}, charset="utf8mb4") as kn:
    with kn.cursor() as cur:
        cur.execute(f"DROP DATABASE IF EXISTS `{TEN_CSDL}`")
tao_csdl(cauHinh)
DataProvider.cauHinh(**cauHinh)
from rental_web import app  # noqa: E402

app.config["TESTING"] = True
ok = fail = 0


def check(desc, cond, detail=""):
    global ok, fail
    ok += bool(cond); fail += not cond
    print(("  [ĐẠT]   " if cond else "  [TRƯỢT] ") + desc + ("" if cond else f" -> {detail}"))


def clock(t):
    ThoiGianHeThong.layHienTai = staticmethod(lambda: t)


def flashes(html):
    return " | ".join(re.sub(r"\s+", " ", m).strip()
                      for m in re.findall(r'class="notice[^"]*"[^>]*>.*?<span>(.*?)</span>', html, re.S))


class C:
    def __init__(self, user):
        self.c = app.test_client()
        r = self.c.get("/dang-nhap")
        self.csrf = re.search(r'name="csrf" value="([^"]+)"', r.text).group(1)
        r = self.c.post("/dang-nhap", data=dict(csrf=self.csrf, ten=user, mat_khau="Abc@123"), follow_redirects=True)
        self.csrf = re.search(r'name="csrf" value="([^"]+)"', r.text).group(1)

    def get(self, url):
        return self.c.get(url, follow_redirects=True)

    def post(self, url, data=None, **kw):
        d = MultiDict(data or [])
        for k, v in kw.items():
            d[k] = v
        d.setdefault("csrf", self.csrf)
        return self.c.post(url, data=d, follow_redirects=True)


f = lambda d: d.strftime("%Y-%m-%dT%H:%M")
now = datetime.now().replace(second=0, microsecond=0)
clock(now)
nv, kt = C("nhanvien"), C("ketoan")

r = nv.c.post("/dat-xe", data=dict(csrf="sai", action="lookup"))
check("Sai mã CSRF -> báo phiên hết hiệu lực", r.status_code == 400 and "Phiên thao tác hết hiệu lực" in r.text)
r = nv.post("/dat-xe", action="khong-co")
check("Thao tác không tồn tại -> báo yêu cầu không hợp lệ", r.status_code == 400 and "Yêu cầu không hợp lệ" in r.text)

r = nv.get("/dat-xe")
nhanMacDinh = re.search(r'name="nhan"[^>]*value="([^"]*)"', r.text).group(1)
check("Giờ nhận mặc định tròn giờ", nhanMacDinh.endswith(":00"), nhanMacDinh)


def lap_hop_dong(cccd, nhan, tra, coc):
    r = nv.post("/dat-xe", action="lookup", CCCD=cccd, loai="Sedan", nhan=f(nhan), tra=f(tra))
    hs = dict(re.findall(r'name="(CCCD|hoTen|soDienThoai|GPLX|hanGPLX)"[^>]*value="([^"]*)"', r.text))
    r = nv.post("/dat-xe", action="check", **hs, loai="Sedan", nhan=f(nhan), tra=f(tra))
    xe = re.findall(r'name="xe" value="(XE\d+)"', r.text)[0]
    r = nv.post("/dat-xe", action="save", **hs, loai="Sedan", nhan=f(nhan), tra=f(tra), xe=xe)
    pd = re.search(r"phieu=(PD\d+)", r.request.full_path).group(1)
    r = nv.get(f"/hop-dong?ma={pd}")
    form = dict(re.findall(r'name="(nhan|tra|don_gia|tien_coc)"[^>]*value="([^"]*)"', r.text))
    return pd, form


nhan = (now + timedelta(days=1)).replace(hour=8, minute=0)
tra = nhan + timedelta(days=2)
pd, form = lap_hop_dong("079203004567", nhan, tra, 0)
check("Ô tiền cọc của hợp đồng mới để trống", form.get("tien_coc") == "", form)
form["dieu_khoan"] = "Trả trễ phụ thu theo giờ."
form["tien_coc"] = "0"
r = nv.post(f"/hop-dong?ma={pd}", action="draft", **form)
check("Lưu nháp tiền cọc 0đ bị từ chối", "Tiền cọc yêu cầu phải lớn hơn 0" in flashes(r.text), flashes(r.text))
form["tien_coc"] = "3000000"
r = nv.post(f"/hop-dong?ma={pd}", action="draft", **form)
hd = re.search(r"<strong>(HD\d+)</strong>", r.text).group(1)
kt.post(f"/hop-dong?ma={hd}", action="deposit", so_tien="3000000", phuong_thuc="Tiền mặt")
r = nv.post(f"/hop-dong?ma={pd}", action="activate", dong_y="on", **form)
check("Hoàn tất hợp đồng sau khi thu đủ cọc", "đã có hiệu lực" in flashes(r.text), flashes(r.text))

bg = dict(km="20000", nhien_lieu="100", tinh_trang="Bình thường", phu_kien="Đủ giấy tờ")
r = nv.post(f"/giao-nhan?ma={hd}&tab=out", action="out", luc=f(now), **bg)
check("Bàn giao trước giờ nhận một ngày bị từ chối", "Chưa đến giờ nhận xe" in flashes(r.text), flashes(r.text))
r = nv.post(f"/giao-nhan?ma={hd}&tab=out", action="out", luc=f(nhan - timedelta(minutes=20)), **bg)
check("Thời điểm biên bản ở tương lai bị từ chối", "tương lai" in flashes(r.text), flashes(r.text))
clock(nhan - timedelta(minutes=20))
r = nv.post(f"/giao-nhan?ma={hd}&tab=out", action="out", luc=f(nhan - timedelta(minutes=20)), **bg)
check("Bàn giao sớm 20 phút được chấp nhận", "Đã lập biên bản bàn giao" in flashes(r.text), flashes(r.text))

traThucTe = tra + timedelta(hours=3, minutes=10)
clock(traThucTe)
nt = dict(luc=f(traThucTe), km="20600", nhien_lieu="90", tinh_trang="Bẩn nội thất", phu_kien="Đủ giấy tờ",
          sau_nhan="Sẵn sàng")
r = nv.post(f"/giao-nhan?ma={hd}&tab=return", action="compare", **nt)
check("Nhãn trễ hiển thị đúng số giờ", "Trả trễ 3 giờ" in r.text and "trở lên" not in r.text)
check("Có nút Thêm phí trả trễ điền sẵn mô tả", 'data-mo-ta="Trả xe trễ 3 giờ"' in r.text)
r = nv.post(f"/giao-nhan?ma={hd}&tab=return", data=[
    ("action", "return"), *nt.items(),
    ("mo_ta", "Trả xe trễ 3 giờ"), ("can_cu", "Điều khoản trả trễ"), ("muc_phi", "300000"), ("anh", ""), ("xac_nhan", "yes"),
    ("mo_ta", "Vệ sinh nội thất"), ("can_cu", "Khách chưa đồng ý"), ("muc_phi", "500000"), ("anh", ""), ("xac_nhan", "no")])
check("Nhận trả kèm 2 khoản phát sinh", "2 khoản phát sinh" in flashes(r.text), flashes(r.text))

r = kt.get(f"/thanh-toan?ma={hd}")
check("Nút hoàn cọc bị khóa khi còn khoản chờ xác nhận",
      re.search(r'value="refund" name="action" disabled', r.text) is not None)
r = kt.post(f"/thanh-toan?ma={hd}", action="refund", so_tien="2700000", phuong_thuc="Tiền mặt", da_hoan="on")
check("Gửi thẳng yêu cầu hoàn cọc cũng bị từ chối", "trước khi hoàn cọc" in flashes(r.text), flashes(r.text))
ps = re.search(r'name="ma_phi" value="([^"]+)"', nv.get(f"/giao-nhan?ma={hd}&tab=return").text).group(1)
nv.post(f"/giao-nhan?ma={hd}&tab=return", action="confirm_fee", ma_phi=ps, so_tien="500000")
r = kt.get(f"/thanh-toan?ma={hd}")
vals = re.findall(r'name="so_tien"[^>]*value="([^"]*)"', r.text)
check("Sau khi chốt phí, cọc còn hoàn = 3.000.000 - 800.000 = 2.200.000đ", vals[1] == "2200000", vals)
kt.post(f"/thanh-toan?ma={hd}", action="pay", so_tien=vals[0], phuong_thuc="Tiền mặt")
kt.post(f"/thanh-toan?ma={hd}", action="refund", so_tien=vals[1], phuong_thuc="Tiền mặt", da_hoan="on")
r = kt.post(f"/thanh-toan?ma={hd}", action="close")
check("Thanh lý hợp đồng", "đã thanh lý" in flashes(r.text), flashes(r.text))

# Hợp đồng bị hủy sau khi thu cọc
clock(now)
nhan2 = (now + timedelta(days=5)).replace(hour=9, minute=0)
pd2, form2 = lap_hop_dong("079201001234", nhan2, nhan2 + timedelta(days=1), 0)
form2.update(tien_coc="1500000", dieu_khoan="Hủy trước 3 ngày hoàn 100% cọc.")
r = nv.post(f"/hop-dong?ma={pd2}", action="draft", **form2)
hd2 = re.search(r"<strong>(HD\d+)</strong>", r.text).group(1)
kt.post(f"/hop-dong?ma={hd2}", action="deposit", so_tien="1500000", phuong_thuc="Chuyển khoản")
nv.post(f"/hop-dong?ma={pd2}", action="activate", dong_y="on", **form2)
r = nv.post("/hop-dong", action="cancel_contract", hop_dong=hd2)
check("Nhân viên hủy hợp đồng chưa giao xe", "Đã hủy hợp đồng" in flashes(r.text), flashes(r.text))
r = kt.get("/thanh-toan")
check("Hợp đồng đã hủy hiện trong mục tiền cọc cần xử lý", f'<option value="{hd2}">' in r.text)
r = kt.post("/thanh-toan", action="refund_cancelled", hop_dong_huy=hd2, so_tien="2000000",
            phuong_thuc="Chuyển khoản", da_hoan="pending")
check("Hoàn vượt tiền cọc bị từ chối", "vượt quá" in flashes(r.text), flashes(r.text))
r = kt.post("/thanh-toan", action="refund_cancelled", hop_dong_huy=hd2, so_tien="1500000",
            phuong_thuc="Chuyển khoản", da_hoan="pending")
check("Hoàn cọc chuyển khoản lưu Chờ xử lý", "Chờ xử lý" in flashes(r.text), flashes(r.text))
gd = re.search(r'name="giao_dich"><option value="(GD\d+)"', r.text).group(1)
r = kt.post("/thanh-toan", action="confirm_cancelled", giao_dich=gd)
check("Xác nhận đã hoàn cọc", "Đã xác nhận hoàn cọc" in flashes(r.text), flashes(r.text))
check("Hợp đồng đã hủy rời khỏi danh sách", "Không có hợp đồng đã hủy nào còn tiền cọc" in r.text)

r = nv.post("/thanh-toan", action="refund_cancelled")
check("Nhân viên cho thuê không vào được trang Thanh toán", r.status_code == 403)
print(f"\nTỔNG KẾT: {ok + fail} phép kiểm tra, {ok} đạt, {fail} trượt.")
sys.exit(0 if fail == 0 else 1)
