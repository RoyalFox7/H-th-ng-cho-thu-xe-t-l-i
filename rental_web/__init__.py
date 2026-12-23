"""Giao diện web cục bộ cho backend Thuê Xe Tự Lái."""
from datetime import date, datetime, timedelta
from decimal import Decimal
from functools import wraps
import hmac
import os
import re
import secrets
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from pymysql import MySQLError

from thuexetulai.bus import (
    BienBanBUS, GiaoDichBUS, HopDongBUS, KhachHangBUS, NhanVienBUS,
    PhatSinhBUS, PhieuDatXeBUS, ThanhToanBUS, XeBUS, tien,
)
from thuexetulai.dao import DataProvider
from thuexetulai.dto import (
    BienBanGiaoNhanDTO, KhachHangDTO, LoaiGiaoDich, NhanVienDTO, PhatSinhDTO, PhuongThucThanhToan,
    TinhTrangXe, TrangThaiGiaoDich, TrangThaiHopDong, TrangThaiPhatSinh, VaiTro, XeDTO,
)



def secret_key():
    """Khóa ký phiên đăng nhập. Lấy từ biến môi trường THUEXE_SECRET_KEY, nếu không có thì đọc
    (hoặc tạo lần đầu) tệp .secret_key ở thư mục dự án, để khởi động lại ứng dụng không làm mất phiên."""
    key = os.environ.get("THUEXE_SECRET_KEY", "").strip()
    if key:
        return key
    path = Path(__file__).resolve().parent.parent / ".secret_key"
    try:
        key = path.read_text(encoding="ascii").strip()
        if key:
            return key
    except (OSError, UnicodeDecodeError):
        pass
    key = secrets.token_hex(32)
    try:
        path.write_text(key, encoding="ascii")
    except OSError:
        pass  # không ghi được thì dùng khóa tạm, phiên sẽ mất khi khởi động lại
    return key


app = Flask(__name__, instance_relative_config=True)
app.config.update(SECRET_KEY=secret_key(), SESSION_COOKIE_NAME="thuexe_session",
                  SESSION_COOKIE_SAMESITE="Strict", MAX_CONTENT_LENGTH=256 * 1024)

QL, NV, KT = VaiTro.QuanLy, VaiTro.NhanVienChoThue, VaiTro.KeToan
READY, RENTED, REPAIR = TinhTrangXe.SanSang, TinhTrangXe.DangThue, TinhTrangXe.CanSuaChua
STATES = (READY, RENTED, REPAIR)
METHODS = (PhuongThucThanhToan.TienMat, PhuongThucThanhToan.ChuyenKhoan)
NAV = {
    QL: (("fleet", "Quản lý xe", "car"),),
    NV: (("booking", "Đặt xe", "calendar"), ("contract", "Hợp đồng", "file"), ("handover", "Giao nhận xe", "key")),
    KT: (("contract", "Hợp đồng", "file"), ("settlement", "Thanh toán", "wallet")),
}


def required(value, label):
    if not value:
        raise ValueError(label)
    return value


def field(name):
    return request.form.get(name, "").strip()


def number(value, label, integer=False):
    pattern = r"[0-9]{1,16}" if integer else r"[0-9]{1,16}(?:[.,][0-9]{1,2})?"
    if not re.fullmatch(pattern, value.strip()):
        raise ValueError(f"{label} cần là số hợp lệ.")
    return int(value) if integer else Decimal(value.replace(",", "."))


def time_value(value, label):
    try:
        result = datetime.fromisoformat(value)
    except ValueError:
        raise ValueError(f"Kiểm tra ngày giờ ở ô {label}.") from None
    return required(result if result.tzinfo is None else None, f"Kiểm tra ngày giờ ở ô {label}.")


def iso(value):
    if isinstance(value, datetime):
        return value.isoformat(timespec="seconds" if value.second else "minutes")
    return value.isoformat() if value else ""


def stamp(value):
    return value.strftime("%d/%m/%Y %H:%M") if value else "—"


def plain(value):
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    return value if value is not None else ""


def money(value):
    value = Decimal(value)
    fraction = f"{value:.2f}".partition(".")[2].rstrip("0")
    return f"{tien(int(value))}{',' + fraction if fraction else ''} ₫"


def car_name(xe):
    return f"{xe.hangXe} {xe.dongXe}" if xe else "—"


def flash_result(result):
    flash(result.thongBao, "success" if result.thanhCong else "error")
    return result.thanhCong


def form_errors(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        try:
            return view(*args, **kwargs)
        except ValueError as error:
            flash(str(error), "error")
            return redirect(request.full_path, code=303)
    return wrapper


def role(*roles):
    def decorate(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not g.user:
                return redirect(url_for("login"))
            if g.user.vaiTro not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapper
    return decorate


@app.before_request
def authorize():
    if request.endpoint == "static":
        return
    g.user = NhanVienDTO(**session["user"]) if "user" in session else None
    g.customer = KhachHangDTO(**session["customer"]) if "customer" in session else None
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    if request.method == "POST":
        token = request.form.get("csrf", "")
        if not hmac.compare_digest(token.encode("utf-8"), session["csrf"].encode("ascii")):
            abort(400, description="csrf")


@app.context_processor
def layout():
    return dict(nav=NAV.get(g.user.vaiTro, ()) if g.user else (), csrf=session["csrf"],
                today=date.today().strftime("%d/%m/%Y"), states=STATES, ready=READY, rented=RENTED,
                repair=REPAIR, methods=METHODS, staff=NV, accounts=KT, draft=TrangThaiHopDong.Nhap,
                waiting_fee=TrangThaiPhatSinh.ChoXacNhan, money=money, stamp=stamp, iso=iso,
                plain=plain, car_name=car_name)


@app.errorhandler(MySQLError)
def database_error(error):
    app.logger.warning("Database error %s", error.args[0] if error.args else type(error).__name__)
    return render_template("error.html", title="Không truy cập được dữ liệu",
                           message="Kiểm tra dịch vụ MySQL và cấu hình trong ketnoi.json rồi thử lại."), 503


@app.errorhandler(400)
@app.errorhandler(403)
def request_error(error):
    messages = {
        "csrf": ("Phiên thao tác hết hiệu lực", "Tải lại trang trước khi gửi lại biểu mẫu."),
        400: ("Yêu cầu không hợp lệ", "Thao tác gửi lên không đúng với trang hiện tại. Tải lại trang rồi thử lại."),
        403: ("Chức năng giới hạn theo vai trò", "Bạn có thể mở các chức năng trong menu của tài khoản."),
    }
    title, message = messages["csrf" if error.description == "csrf" else error.code]
    return render_template("error.html", title=title, message=message), error.code


@app.route("/")
def index():
    if g.customer:
        return redirect(url_for("customer_home"))
    return redirect(url_for(NAV[g.user.vaiTro][0][0] if g.user else "login"))


@app.route("/dang-nhap", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("index"))
    if request.method == "POST":
        result = NhanVienBUS().dangNhap(field("ten"), request.form.get("mat_khau", ""))
        if result.thanhCong and result.duLieu.vaiTro in NAV:
            nv = result.duLieu
            session.clear()
            session["user"] = dict(maNhanVien=nv.maNhanVien, hoTen=nv.hoTen, vaiTro=nv.vaiTro)
            return redirect(url_for("index"), code=303)
        flash(result.thongBao if not result.thanhCong else "Vai trò chưa được hỗ trợ.", "error")
    return render_template("login.html", title="Đăng nhập")


@app.post("/dang-xuat")
def logout():
    session.clear()
    return redirect(url_for("login"), code=303)


@app.route("/quan-ly-xe", methods=["GET", "POST"])
@role(QL)
def fleet():
    bus = XeBUS()
    term, kind, status = (request.args.get(key, "").strip() for key in ("q", "loai", "tt"))
    selected = request.args.get("xe", "")
    values = {}
    if request.method == "POST":
        action = field("action")
        selected = field("maXe")
        if action == "delete":
            if flash_result(bus.xoaXe(selected, g.user)):
                return redirect(url_for("fleet", q=term, loai=kind, tt=status), code=303)
        elif action == "save":
            keys = ("maXe", "bienSo", "loaiXe", "hangXe", "dongXe", "soCho", "donGiaThue", "tinhTrang")
            values = {key: field(key) for key in keys}
            try:
                xe = XeDTO(**{**values, "maXe": selected or None,
                              "soCho": number(values["soCho"], "Số chỗ", True),
                              "donGiaThue": number(values["donGiaThue"], "Đơn giá")})
                kq = bus.capNhatXe(xe, g.user) if selected else bus.themXe(xe, g.user)
                if flash_result(kq):
                    return redirect(url_for("fleet", xe=xe.maXe, q=term, loai=kind, tt=status), code=303)
            except ValueError as error:
                flash(str(error), "error")
        else:
            abort(400)

    all_cars = bus.layDanhSachXe()
    kinds = sorted({xe.loaiXe for xe in all_cars if xe.loaiXe})
    cars = bus.timKiemXe(term, kind or None, status or None) if term or kind or status else all_cars
    current = next((xe for xe in all_cars if xe.maXe == selected), None)
    if request.method == "GET" and selected == "" and "xe" not in request.args and not request.args.get("moi") and cars:
        current = cars[0]
    summary = {state: sum(xe.tinhTrang == state for xe in all_cars) for state in STATES}
    return render_template("fleet.html", title="Quản lý đội xe", cars=cars, total=len(all_cars), kinds=kinds,
                           term=term, kind=kind, status=status, current=current, summary=summary,
                           values=values or (vars(current) if current else {"tinhTrang": READY}))


@app.route("/dat-xe", methods=["GET", "POST"])
@role(NV)
def booking():
    bus, customers, fleet_bus = PhieuDatXeBUS(), KhachHangBUS(), XeBUS()
    bookings = bus.layPhieuDatDaXacNhan()
    requests_waiting = [(item, customers.layKhachHang(item.maKhachHang), fleet_bus.layXe(item.maXe))
                        for item in bus.layYeuCauChoXacNhan()]
    chosen = request.args.get("phieu", "")
    pd = next((item for item in bookings if item.maPhieuDat == chosen), None)
    if chosen and not pd:
        flash("Phiếu đặt đã chọn không còn ở trạng thái Đã xác nhận.", "error")
        return redirect(url_for("booking"), code=303)
    kinds = sorted({xe.loaiXe for xe in fleet_bus.layDanhSachXe() if xe.loaiXe})
    now = (datetime.now() + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
    values = {"loai": "", "nhan": iso(now), "tra": iso(now + timedelta(days=1))}
    if pd:
        customer = customers.layKhachHang(pd.maKhachHang)
        xe = fleet_bus.layXe(pd.maXe)
        values.update(vars(customer) if customer else {})
        values.update(loai=xe.loaiXe if xe else "", nhan=iso(pd.thoiGianNhanDuKien), tra=iso(pd.thoiGianTraDuKien))
    results, overlaps, days, profile_valid = [], [], 0, False

    if request.method == "POST":
        values = request.form.to_dict()
        action = field("action")
        try:
            if action == "lookup":
                kh = customers.timTheoCCCD(required(field("CCCD"), "Nhập số CCCD của khách hàng."))
                if kh:
                    values.update(vars(kh))
                flash("Đã nạp hồ sơ khách hàng." if kh else "Chưa có hồ sơ. Bạn có thể nhập thông tin khách.",
                      "success" if kh else "info")
            elif action == "cancel":
                required(pd, "Chọn phiếu đặt cần hủy.")
                if flash_result(HopDongBUS().huyPhieuDat(pd.maPhieuDat, g.user)):
                    return redirect(url_for("booking"), code=303)
            elif action in ("check", "profile", "save"):
                nhan = time_value(field("nhan"), "Nhận xe")
                tra = time_value(field("tra"), "Trả xe")
                required(tra > nhan, "Thời gian trả phải sau thời gian nhận.")
                if action == "profile" or (action == "save" and not pd):
                    expiry = field("hanGPLX")
                    kh = KhachHangDTO(hoTen=field("hoTen"), CCCD=field("CCCD"), soDienThoai=field("soDienThoai"),
                                     GPLX=field("GPLX"), hanGPLX=date.fromisoformat(expiry) if expiry else None)
                    loi = customers.kiemTraHoSo(kh, nhan, tra)
                    required(not loi, " ".join(loi))
                if action == "profile":
                    profile_valid = True
                else:
                    kq = bus.kiemTraXeTrong(field("loai"), nhan, tra)
                    if kq.thanhCong:
                        days = kq.duLieu.soNgayThue
                        results = [(xe, False) for xe in kq.duLieu.xeDapUng]
                        overlaps = kq.duLieu.xeTrungLich
                        if pd:
                            current = [xe for xe in overlaps if xe.maXe == pd.maXe]
                            results += [(xe, True) for xe in current]
                            overlaps = [xe for xe in overlaps if xe.maXe != pd.maXe]
                        if action == "save":
                            code = field("xe")
                            required(any(xe.maXe == code for xe, _ in results), "Chọn xe còn trống theo lịch hiện tại.")
                            result = (bus.doiPhieuDat(pd.maPhieuDat, code, nhan, tra, g.user) if pd
                                      else bus.lapPhieuDat(kh, code, nhan, tra, g.user))
                            if flash_result(result):
                                return redirect(url_for("booking", phieu=pd.maPhieuDat if pd else result.duLieu), code=303)
                    else:
                        flash_result(kq)
            else:
                abort(400)
        except ValueError as error:
            flash(str(error), "error")

    expiry = values.get("hanGPLX")
    if isinstance(expiry, date):
        values["hanGPLX"] = iso(expiry)
    if days:
        selected_xe = next((xe for xe, _ in results if xe.maXe == values.get("xe")), None)
        if selected_xe is None and results:
            selected_xe = results[0][0]
    else:
        selected_xe = None
    return render_template("booking.html", title="Xử lý đặt xe", values=values, kinds=kinds, pd=pd,
                           bookings=bookings, requests_waiting=requests_waiting, results=results, overlaps=overlaps, days=days,
                           profile_valid=profile_valid, selected_xe=selected_xe,
                           pickup=stamp(time_value(values["nhan"], "Nhận xe")) if days else "",
                           dropoff=stamp(time_value(values["tra"], "Trả xe")) if days else "")


@app.route("/hop-dong", methods=["GET", "POST"])
@role(NV, KT)
@form_errors
def contract():
    bus, payments = HopDongBUS(), GiaoDichBUS()
    accounting = g.user.vaiTro == KT
    chosen = request.args.get("ma", "")
    editable = False
    hd = None
    if accounting:
        choices = [(item.maHopDong, item.maPhieuDat) for item in bus.layTheoTrangThai(TrangThaiHopDong.Nhap)]
        hd = bus.layHopDong(chosen) if chosen else None
        if hd and hd.trangThai != TrangThaiHopDong.Nhap:
            hd = None
    else:
        choices = [(pd.maPhieuDat, pd.maXe) for pd in PhieuDatXeBUS().layPhieuDatDaXacNhan()]
        if chosen:
            result = bus.layThongTinPhieuDat(chosen)
            if result.thanhCong:
                hd = result.duLieu
                editable = hd.trangThai == TrangThaiHopDong.Nhap
            else:
                flash_result(result)

    if request.method == "POST":
        action = field("action")
        if not accounting and action == "cancel_contract":
            kq = bus.huyHopDong(required(field("hop_dong"), "Chọn hợp đồng cần hủy."), g.user)
            flash_result(kq)
            return redirect(url_for("contract"), code=303)
        required(hd, "Nạp hồ sơ trước khi tiếp tục.")
        if not accounting and action == "cancel_booking":
            if flash_result(bus.huyPhieuDat(hd.maPhieuDat, g.user)):
                return redirect(url_for("contract"), code=303)
        elif accounting and action == "deposit":
            flash_result(payments.ghiNhanThuCoc(hd.maHopDong, number(field("so_tien"), "Tiền thực nhận"),
                                                field("phuong_thuc"), g.user))
        elif editable and action in ("draft", "activate"):
            data = (time_value(field("nhan"), "Ngày nhận"), time_value(field("tra"), "Ngày trả"),
                    number(field("don_gia"), "Đơn giá"), number(field("tien_coc"), "Tiền cọc"), field("dieu_khoan"))
            if action == "draft":
                hd.ngayNhan, hd.ngayTra, hd.donGia, hd.tienCoc, hd.dieuKhoan = data
                flash_result(bus.luuBanNhap(hd, g.user))
            else:
                required(data == (hd.ngayNhan, hd.ngayTra, hd.donGia, hd.tienCoc, (hd.dieuKhoan or "").strip()),
                         "Lưu thay đổi nội dung trước khi hoàn tất hợp đồng.")
                kq = bus.hoanTatHopDong(required(hd.maHopDong, "Lưu nháp trước khi hoàn tất."),
                                       field("dong_y") == "on", g.user)
                if flash_result(kq):
                    return redirect(url_for("handover", ma=hd.maHopDong), code=303)
        else:
            abort(403)
        return redirect(url_for("contract", ma=chosen), code=303)

    paid = payments.tongTienCocDaThu(hd.maHopDong) if hd and hd.maHopDong else Decimal(0)
    logs = [item for item in payments.layGiaoDich(hd.maHopDong) if item.loaiGiaoDich == LoaiGiaoDich.ThuCoc
            ] if hd and hd.maHopDong else []
    customer = KhachHangBUS().layKhachHang(hd.maKhachHang) if hd else None
    xe = XeBUS().layXe(hd.maXe) if hd else None
    cancellable = [] if accounting else [item for item in bus.layTheoTrangThai(TrangThaiHopDong.ChuaThanhLy)
                                         if not BienBanBUS().layBienBanBanGiao(item.maHopDong)]
    return render_template("contract.html", title="Thu tiền cọc" if accounting else "Hợp đồng và thu cọc", hd=hd, paid=paid,
                           remaining=max(hd.tienCoc - paid, 0) if hd else 0, logs=logs, editable=editable,
                           choices=choices, chosen=chosen, accounting=accounting, cancellable=cancellable,
                           customer=customer, xe=xe)


def read_report(hd):
    return BienBanGiaoNhanDTO(
        maHopDong=hd.maHopDong, thoiGian=time_value(field("luc"), "Thời điểm"),
        soKm=number(field("km"), "Số km", True), mucNhienLieuPin=number(field("nhien_lieu"), "Mức nhiên liệu/pin"),
        tinhTrangXe=field("tinh_trang"), giayToPhuKien=field("phu_kien"),
    )


def read_fees(bus):
    names = ("mo_ta", "can_cu", "muc_phi", "anh", "xac_nhan")
    columns = [request.form.getlist(name) for name in names]
    required(len({len(column) for column in columns}) == 1, "Dữ liệu khoản phát sinh chưa đầy đủ.")
    fees = []
    for description, basis, amount, photo, confirmed in zip(*columns):
        if not any(value.strip() for value in (description, basis, amount, photo)):
            continue
        item = PhatSinhDTO(moTa=description.strip(), canCuTinhPhi=basis.strip(),
                          soTien=number(amount, "Số tiền phát sinh"), hinhAnh=photo.strip() or None)
        result = bus.kiemTraPhatSinh(item, confirmed == "yes", g.user)
        required(result.thanhCong, result.thongBao)
        fees.append(result.duLieu)
    return fees


@app.route("/giao-nhan", methods=["GET", "POST"])
@role(NV)
def handover():
    contracts, records, fees = HopDongBUS(), BienBanBUS(), PhatSinhBUS()
    chosen = request.args.get("ma", "")
    options = contracts.layTheoTrangThai(TrangThaiHopDong.ChuaThanhLy)
    hd = next((item for item in options if item.maHopDong == chosen), None)
    start = records.layBienBanBanGiao(chosen) if hd else None
    end = records.layBienBanNhanTra(chosen) if hd else None
    tab = request.args.get("tab") or ("return" if start else "out")
    saved_fees = fees.layTheoHopDong(chosen) if end else []
    fields = {}
    draft_fees = []
    compared = end
    late = ""
    late_hours = 0
    if request.method == "POST":
        fields = request.form
        draft_fees = list(zip(*(request.form.getlist(key) for key in ("mo_ta", "can_cu", "muc_phi", "anh", "xac_nhan"))))
        action = field("action")
        try:
            required(hd, "Chọn hợp đồng có hiệu lực.")
            if action == "eligible":
                flash_result(records.kiemTraDieuKienBanGiao(chosen, time_value(field("luc"), "Thời điểm bàn giao")))
            elif action == "out":
                if flash_result(records.lapBienBanBanGiao(read_report(hd), g.user)):
                    return redirect(url_for("handover", ma=chosen, tab="return"), code=303)
            elif action == "compare":
                required(start, "Hợp đồng chưa có biên bản bàn giao.")
                compared = read_report(hd)
            elif action == "return":
                result = records.lapBienBanNhanTra(read_report(hd), read_fees(fees), field("sau_nhan"), g.user)
                if flash_result(result):
                    return redirect(url_for("handover", ma=chosen, tab="return"), code=303)
            elif action == "confirm_fee":
                code = field("ma_phi")
                required(any(item.maPhatSinh == code for item in saved_fees), "Chọn khoản phát sinh của hợp đồng.")
                if flash_result(fees.xacNhanChiPhi(code, number(field("so_tien"), "Số tiền thống nhất"), g.user)):
                    return redirect(url_for("handover", ma=chosen, tab="return"), code=303)
            else:
                abort(400)
        except ValueError as error:
            flash(str(error), "error")
    customer = KhachHangBUS().layKhachHang(hd.maKhachHang) if hd else None
    xe = XeBUS().layXe(hd.maXe) if hd else None
    report = end if tab == "return" else start
    if hd and start and compared:
        if compared.thoiGian > hd.ngayTra:
            late_hours = records.tinhSoGioTre(chosen, compared.thoiGian)
            late = f"Trả trễ {late_hours} giờ" if late_hours else "Trả trễ dưới 1 giờ"
        else:
            late = "Trả đúng hạn"
    return render_template("handover.html", title="Bàn giao và nhận trả xe", chosen=chosen, hd=hd, tab=tab,
                           options=options, start=start, end=end, saved_fees=saved_fees, customer=customer,
                           xe=xe, report=report, now=iso(datetime.now().replace(second=0, microsecond=0)),
                           fields=fields, draft_fees=draft_fees, compared=compared, late=late, late_hours=late_hours)


@app.route("/thanh-toan", methods=["GET", "POST"])
@role(KT)
@form_errors
def settlement():
    bus = ThanhToanBUS()
    chosen = request.args.get("ma", "")
    invoice_for = request.args.get("hoa_don", "")
    choices = bus.layHopDongChoQuyetToan()
    hd = next((item for item in choices if item.maHopDong == chosen), None)
    pending = []
    q = None
    if hd:
        kq = bus.tinhQuyetToan(chosen)
        if kq.thanhCong:
            q = kq.duLieu
        else:
            flash_result(kq)
        pending = [gd for gd in GiaoDichBUS().layGiaoDich(chosen)
                   if gd.loaiGiaoDich == LoaiGiaoDich.HoanTraTienCoc and gd.trangThai == TrangThaiGiaoDich.ChoXuLy]
    cancelled = bus.layHopDongHuyConCoc()
    cancelled_pending = [gd for item, _ in cancelled for gd in GiaoDichBUS().layGiaoDich(item.maHopDong)
                         if gd.loaiGiaoDich == LoaiGiaoDich.HoanTraTienCoc and gd.trangThai == TrangThaiGiaoDich.ChoXuLy]
    if request.method == "POST":
        action = field("action")
        if action == "refund_cancelled":
            code = field("hop_dong_huy")
            required(any(item.maHopDong == code for item, _ in cancelled), "Chọn hợp đồng đã hủy còn tiền cọc.")
            flash_result(bus.hoanCocHopDongHuy(code, number(field("so_tien"), "Số tiền hoàn"),
                                               field("phuong_thuc"), field("da_hoan") == "on", g.user))
            return redirect(url_for("settlement", ma=chosen) + "#coc-hop-dong-huy", code=303)
        if action == "confirm_cancelled":
            code = field("giao_dich")
            required(any(gd.maGiaoDich == code for gd in cancelled_pending), "Chọn khoản hoàn cọc đang chờ.")
            flash_result(bus.xacNhanHoanCoc(code, g.user))
            return redirect(url_for("settlement", ma=chosen) + "#coc-hop-dong-huy", code=303)
        required(hd and q, "Chọn hợp đồng đã nhận trả xe để xem quyết toán.")
        if action == "pay":
            result = bus.ghiNhanThanhToan(chosen, number(field("so_tien"), "Số tiền"),
                                         field("phuong_thuc"), g.user)
        elif action == "refund":
            result = bus.hoanTraCoc(chosen, number(field("so_tien"), "Số tiền hoàn"),
                                    field("phuong_thuc"), field("da_hoan") == "on", g.user)
        elif action == "confirm_refund":
            code = field("giao_dich")
            required(any(gd.maGiaoDich == code for gd in pending), "Chọn khoản hoàn cọc đang chờ của hợp đồng này.")
            result = bus.xacNhanHoanCoc(code, g.user)
        elif action == "debt":
            result = bus.ghiNhanCongNo(chosen, field("ghi_chu"), g.user)
        elif action == "close":
            result = bus.lapHoaDonVaThanhLy(chosen, g.user)
            if result.thanhCong:
                flash_result(result)
                return redirect(url_for("settlement", hoa_don=chosen), code=303)
        else:
            abort(400)
        flash_result(result)
        return redirect(url_for("settlement", ma=chosen), code=303)
    invoice = bus.layHoaDon(invoice_for) if invoice_for else None
    customer = KhachHangBUS().layKhachHang(hd.maKhachHang) if hd else None
    return render_template("settlement.html", title="Thanh toán và quyết toán", hd=hd, q=q, pending=pending,
                           choices=choices, chosen=chosen, debts=bus.layCongNoConNo(),
                           invoice=invoice, customer=customer, cancelled=cancelled,
                           cancelled_pending=cancelled_pending)


def configure_database():
    DataProvider.cauHinhTuTep()


from . import cong_khach_hang  # noqa: E402,F401  (đăng ký các trang khách hàng)
