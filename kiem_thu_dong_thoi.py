"""Kiểm tra giữ lịch khi nhiều nhân viên cùng đặt một xe (luồng A4 của UC02).

Chạy sau kiem_thu.py (dùng lại CSDL thuexetulai_kiemthu):  python kiem_thu_dong_thoi.py
Lượt 1: tám luồng cùng lúc lập phiếu đặt XE015 cho cùng một khoảng thời gian; chỉ được
phép có đúng một phiếu thành công.
Lượt 2: ba luồng cùng lúc đặt ba xe khác nhau đang sẵn sàng; cả ba phải thành công với mã phiếu và
mã khách hàng không trùng nhau.
"""
import json
import os
import sys
import threading
from datetime import date, datetime

from thuexetulai.bus import NhanVienBUS, PhieuDatXeBUS, ThoiGianHeThong
from thuexetulai.dao import DataProvider, PhieuDatXeDAO
from thuexetulai.dto import KhachHangDTO

SO_LUONG = 8


def main():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ketnoi.json"), encoding="utf-8") as f:
        ch = json.load(f)
    ch["database"] = "thuexetulai_kiemthu"
    DataProvider.cauHinh(**ch)
    ThoiGianHeThong.layHienTai = staticmethod(lambda: datetime(2026, 12, 24, 9))
    nv = NhanVienBUS().dangNhap("nhanvien", "Abc@123").duLieu

    def chayDongThoi(dsYeuCau):
        ketQua, rao = [None] * len(dsYeuCau), threading.Barrier(len(dsYeuCau))

        def datXe(i, maXe, nhan, tra, soCccd):
            kh = KhachHangDTO(hoTen=f"Khách thử {soCccd}", CCCD=f"0790000000{soCccd:02d}",
                              soDienThoai=f"09000000{soCccd:02d}", GPLX=f"7900000000{soCccd:02d}",
                              hanGPLX=date(2030, 1, 1))
            rao.wait()   # các luồng bắt đầu cùng lúc
            try:
                ketQua[i] = PhieuDatXeBUS().lapPhieuDat(kh, maXe, nhan, tra, nv)
            except Exception as ex:   # lỗi CSDL không mong muốn
                ketQua[i] = ex

        luong = [threading.Thread(target=datXe, args=(i, *yc)) for i, yc in enumerate(dsYeuCau)]
        for t in luong:
            t.start()
        for t in luong:
            t.join()
        return ketQua

    ok = True
    nhan, tra = datetime(2027, 1, 5, 8), datetime(2027, 1, 7, 8)
    kq1 = chayDongThoi([("XE015", nhan, tra, i) for i in range(SO_LUONG)])
    soThanhCong = sum(1 for k in kq1 if getattr(k, "thanhCong", False))
    soLoi = sum(1 for k in kq1 if isinstance(k, Exception))
    soLich = PhieuDatXeDAO().demLichTrung("XE015", nhan, tra)
    print(f"Lượt 1: {SO_LUONG} yêu cầu đặt XE015 cùng lúc: {soThanhCong} thành công, "
          f"{SO_LUONG - soThanhCong - soLoi} bị từ chối do trùng lịch, {soLoi} lỗi; số lịch giữ XE015: {soLich}.")
    ok &= soThanhCong == 1 and soLoi == 0 and soLich == 1

    nhan2, tra2 = datetime(2027, 2, 1, 8), datetime(2027, 2, 3, 8)
    dsXe = ["XE010", "XE014", "XE015"]   # các xe còn "Sẵn sàng" sau kiem_thu.py
    kq2 = chayDongThoi([(ma, nhan2, tra2, 20 + i) for i, ma in enumerate(dsXe)])
    maPhieu = [k.duLieu for k in kq2 if getattr(k, "thanhCong", False)]
    soLoi2 = sum(1 for k in kq2 if isinstance(k, Exception))
    print(f"Lượt 2: {len(dsXe)} yêu cầu đặt {len(dsXe)} xe khác nhau cùng lúc: {len(maPhieu)} thành công, {soLoi2} lỗi; "
          f"mã phiếu: {', '.join(sorted(maPhieu))}.")
    ok &= len(maPhieu) == len(dsXe) and len(set(maPhieu)) == len(dsXe) and soLoi2 == 0

    print("KẾT QUẢ: " + ("ĐẠT" if ok else "TRƯỢT"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
