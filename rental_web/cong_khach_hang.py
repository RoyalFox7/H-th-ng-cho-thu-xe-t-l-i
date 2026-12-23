"""Trang dành cho khách hàng: xem xe trống, đăng ký, đăng nhập, gửi và theo dõi yêu cầu đặt xe.

Các trang dùng chung tầng BUS với trang nhân viên. Phiên đăng nhập của khách lưu khóa "customer",
tách biệt với phiên nhân viên ("user"); đăng nhập loại này sẽ đăng xuất loại kia.
"""
from datetime import date, datetime, timedelta
from functools import wraps
from urllib.parse import urlsplit

from flask import abort, flash, g, redirect, render_template, request, session, url_for

from thuexetulai.bus import (GiaoDichBUS, HopDongBUS, KhachHangBUS, PhieuDatXeBUS, ThanhToanBUS,
                             XeBUS)
from thuexetulai.dto import KhachHangDTO, TinhTrangXe, TrangThaiHopDong, TrangThaiPhieuDat

from . import NV, app, field, flash_result, iso, required, role, stamp, time_value

PD, HD = TrangThaiPhieuDat, TrangThaiHopDong
BOOKING_TONE = {PD.ChoXacNhan: "amber", PD.DaXacNhan: "blue", PD.DaLapHopDong: "green",
                PD.DaHuy: "slate", PD.BiTuChoi: "danger-pill"}
CONTRACT_TONE = {HD.ChuaThanhLy: "blue", HD.DaThanhLy: "green", HD.DaHuy: "slate"}
CUSTOMER_NAV = (("customer_home", "Thuê xe", "car"), ("customer_orders", "Đơn thuê của tôi", "file"),
                ("customer_account", "Tài khoản", "user"))


def customer_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not g.customer:
            flash("Vui lòng đăng nhập tài khoản khách hàng.", "info")
            return redirect(url_for("customer_login", next=request.full_path))
        return view(*args, **kwargs)
    return wrapper


def safe_next(target):
    """Chỉ cho quay lại các trang khách hàng trong cùng ứng dụng."""
    parts = urlsplit(target or "")
    if parts.scheme or parts.netloc or not parts.path.startswith("/khach"):
        return url_for("customer_home")
    return parts.path + ("?" + parts.query if parts.query else "")


def sign_in(kh):
    session.clear()
    session["customer"] = dict(maKhachHang=kh.maKhachHang, hoTen=kh.hoTen)


@app.context_processor
def customer_layout():
    return dict(customer_nav=CUSTOMER_NAV, booking_tone=BOOKING_TONE, contract_tone=CONTRACT_TONE,
                pending_requests=len(PhieuDatXeBUS().layYeuCauChoXacNhan()) if g.get("user") and g.user.vaiTro == NV else 0)


# ---------------------------------------------------------------------- tìm xe và gửi yêu cầu
@app.route("/khach")
def customer_home():
    bus = PhieuDatXeBUS()
    cars = [xe for xe in XeBUS().layDanhSachXe() if xe.tinhTrang != TinhTrangXe.CanSuaChua]
    kinds = {}
    for xe in cars:
        item = kinds.setdefault(xe.loaiXe, {"count": 0, "low": xe.donGiaThue, "high": xe.donGiaThue, "seats": set()})
        item["count"] += 1
        item["low"], item["high"] = min(item["low"], xe.donGiaThue), max(item["high"], xe.donGiaThue)
        item["seats"].add(xe.soCho)
    start = (datetime.now() + timedelta(days=1)).replace(hour=8, minute=0, second=0, microsecond=0)
    values = {"loai": request.args.get("loai", ""), "nhan": request.args.get("nhan") or iso(start),
              "tra": request.args.get("tra") or iso(start + timedelta(days=2))}
    results, days, searched = [], 0, bool(request.args.get("loai"))
    if searched:
        try:
            nhan, tra = time_value(values["nhan"], "Nhận xe"), time_value(values["tra"], "Trả xe")
            kq = bus.kiemTraXeTrong(values["loai"], nhan, tra)
            if kq.thanhCong:
                results, days = kq.duLieu.xeDapUng, kq.duLieu.soNgayThue
            else:
                flash_result(kq)
        except ValueError as error:
            flash(str(error), "error")
    return render_template("customer_home.html", title="Thuê xe tự lái", kinds=sorted(kinds.items()),
                           values=values, results=results, days=days, searched=searched,
                           pickup=stamp(time_value(values["nhan"], "Nhận xe")) if days else "",
                           dropoff=stamp(time_value(values["tra"], "Trả xe")) if days else "")


@app.post("/khach/dat-xe")
@customer_required
def customer_request():
    back = url_for("customer_home", loai=field("loai"), nhan=field("nhan"), tra=field("tra"))
    try:
        nhan, tra = time_value(field("nhan"), "Nhận xe"), time_value(field("tra"), "Trả xe")
        result = PhieuDatXeBUS().guiYeuCauDat(g.customer.maKhachHang, required(field("xe"), "Chọn xe cần đặt."),
                                              nhan, tra)
    except ValueError as error:
        flash(str(error), "error")
        return redirect(back, code=303)
    if flash_result(result):
        return redirect(url_for("customer_orders"), code=303)
    return redirect(back, code=303)


# ---------------------------------------------------------------------- đơn thuê
@app.route("/khach/don-thue", methods=["GET", "POST"])
@customer_required
def customer_orders():
    bus = PhieuDatXeBUS()
    if request.method == "POST":
        if field("action") != "cancel":
            abort(400)
        flash_result(bus.huyYeuCau(field("ma"), g.customer.maKhachHang, field("ly_do")))
        return redirect(url_for("customer_orders"), code=303)
    fleet = {xe.maXe: xe for xe in XeBUS().layDanhSachXe()}
    bookings = [(pd, fleet.get(pd.maXe), PhieuDatXeBUS.tinhSoNgayThue(pd.thoiGianNhanDuKien, pd.thoiGianTraDuKien))
                for pd in bus.layPhieuDatCuaKhach(g.customer.maKhachHang)]
    payments, settlement = GiaoDichBUS(), ThanhToanBUS()
    contracts = []
    for hd in HopDongBUS().layHopDongCuaKhach(g.customer.maKhachHang):
        q = settlement.tinhQuyetToan(hd.maHopDong)
        contracts.append(dict(hd=hd, xe=fleet.get(hd.maXe), paid=payments.tongTienCocDaThu(hd.maHopDong),
                              q=q.duLieu if q.thanhCong else None, invoice=settlement.layHoaDon(hd.maHopDong)))
    return render_template("customer_orders.html", title="Đơn thuê của tôi", bookings=bookings,
                           contracts=contracts, waiting=PD.ChoXacNhan)


# ---------------------------------------------------------------------- tài khoản
@app.route("/khach/dang-nhap", methods=["GET", "POST"])
def customer_login():
    target = safe_next(request.values.get("next"))
    if g.customer:
        return redirect(target)
    if request.method == "POST":
        result = KhachHangBUS().dangNhap(field("so_dien_thoai"), request.form.get("mat_khau", ""))
        if result.thanhCong:
            sign_in(result.duLieu)
            return redirect(target, code=303)
        flash_result(result)
    return render_template("customer_login.html", title="Đăng nhập khách hàng", target=target)


@app.route("/khach/dang-ky", methods=["GET", "POST"])
def customer_register():
    if g.customer:
        return redirect(url_for("customer_home"))
    values = {}
    if request.method == "POST":
        values = request.form.to_dict()
        values.pop("mat_khau", None)
        values.pop("nhap_lai", None)
        try:
            expiry = field("hanGPLX")
            kh = KhachHangDTO(hoTen=field("hoTen"), CCCD=field("CCCD"), soDienThoai=field("soDienThoai"),
                              GPLX=field("GPLX"), hanGPLX=date.fromisoformat(expiry) if expiry else None)
        except ValueError:
            flash("Kiểm tra lại hạn giấy phép lái xe.", "error")
        else:
            result = KhachHangBUS().dangKy(kh, request.form.get("mat_khau", ""), request.form.get("nhap_lai", ""))
            if flash_result(result):
                sign_in(result.duLieu)
                flash(result.thongBao, "success")
                return redirect(url_for("customer_home"), code=303)
    return render_template("customer_register.html", title="Đăng ký tài khoản", values=values)


@app.post("/khach/dang-xuat")
def customer_logout():
    session.clear()
    return redirect(url_for("customer_home"), code=303)


@app.route("/khach/tai-khoan", methods=["GET", "POST"])
@customer_required
def customer_account():
    bus = KhachHangBUS()
    if request.method == "POST":
        action = field("action")
        if action == "profile":
            try:
                expiry = date.fromisoformat(field("hanGPLX")) if field("hanGPLX") else None
            except ValueError:
                flash("Kiểm tra lại hạn giấy phép lái xe.", "error")
            else:
                flash_result(bus.capNhatThongTin(g.customer.maKhachHang, field("soDienThoai"), field("GPLX"), expiry))
        elif action == "password":
            flash_result(bus.doiMatKhau(g.customer.maKhachHang, request.form.get("mat_khau_cu", ""),
                                        request.form.get("mat_khau_moi", ""), request.form.get("nhap_lai", "")))
        else:
            abort(400)
        return redirect(url_for("customer_account"), code=303)
    kh = bus.layKhachHang(g.customer.maKhachHang)
    return render_template("customer_account.html", title="Tài khoản", kh=kh, expiry=iso(kh.hanGPLX))


# ---------------------------------------------------------------------- nhân viên duyệt yêu cầu
@app.post("/dat-xe/yeu-cau")
@role(NV)
def booking_requests():
    bus, code, action = PhieuDatXeBUS(), field("ma"), field("action")
    if action == "approve":
        result = bus.duyetYeuCau(code, g.user)
        if flash_result(result):
            return redirect(url_for("booking", phieu=code), code=303)
    elif action == "reject":
        flash_result(bus.tuChoiYeuCau(code, field("ly_do"), g.user))
    else:
        abort(400)
    return redirect(url_for("booking") + "#yeu-cau", code=303)
