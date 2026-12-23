"""Quản lý kết nối MySQL cho toàn bộ tầng DAO.

Chương trình chính (giao diện hoặc chương trình kiểm thử) gọi một lần khi khởi động:
    DataProvider.cauHinhTuTep()            # đọc ketnoi.json
hoặc
    DataProvider.cauHinh(host=..., user=..., password=..., database=...)

Câu lệnh SQL dùng tham số dạng %(ten)s; giá trị luôn được truyền qua tham số,
không ghép chuỗi, để tránh SQL injection.
"""
import json
import os
import threading

import pymysql
from pymysql.constants import CLIENT
from pymysql.cursors import DictCursor


class DataProvider:
    _cauHinh = None
    _cucBo = threading.local()   # giao dịch đang mở của từng luồng

    # ------------------------------------------------------------------ cấu hình
    @classmethod
    def cauHinh(cls, host="localhost", port=3306, user="root", password="", database="thuexetulai"):
        cls._cauHinh = dict(host=host, port=int(port), user=user, password=password, database=database)

    @classmethod
    def cauHinhTuTep(cls, duongDanTep=None):
        """Đọc thông số kết nối từ tệp JSON (mặc định ketnoi.json ở thư mục gốc dự án)."""
        if duongDanTep is None:
            duongDanTep = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                                       "ketnoi.json")
        if not os.path.exists(duongDanTep):   # lần chạy đầu: tạo ketnoi.json với cấu hình mặc định
            with open(duongDanTep, "w", encoding="utf-8") as f:
                json.dump(dict(host="localhost", port=3306, user="root", password="", database="thuexetulai"),
                          f, indent=4, ensure_ascii=False)
        if not os.path.exists(duongDanTep):
            raise RuntimeError("Không tìm thấy tệp cấu hình kết nối: " + duongDanTep)
        with open(duongDanTep, encoding="utf-8") as f:
            cls.cauHinh(**json.load(f))

    @classmethod
    def _taoKetNoi(cls):
        if cls._cauHinh is None:
            raise RuntimeError("Chưa cấu hình kết nối CSDL: hãy gọi DataProvider.cauHinh(...) "
                               "hoặc DataProvider.cauHinhTuTep() khi chương trình khởi động.")
        return pymysql.connect(**cls._cauHinh, charset="utf8mb4", cursorclass=DictCursor,
                               autocommit=True,
                               # rowcount trả về số dòng khớp điều kiện, kể cả khi giá trị không đổi
                               client_flag=CLIENT.FOUND_ROWS,
                               init_command="SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED")

    # ------------------------------------------------------------------ giao dịch
    @classmethod
    def batDauGiaoDich(cls):
        """Mở một giao dịch, dùng với câu lệnh with:

            with DataProvider.batDauGiaoDich() as gd:
                ...các lệnh DAO...
                gd.hoanTat()          # commit; thoát khối mà chưa gọi thì rollback

        Mọi lệnh DAO gọi bên trong khối dùng chung kết nối và giao dịch này.
        Nếu đang có giao dịch thì giao dịch mới lồng vào giao dịch ngoài.
        """
        if getattr(cls._cucBo, "phien", None) is not None:
            return PhienGiaoDich(None, longNhau=True)
        kn = cls._taoKetNoi()
        kn.begin()
        phien = PhienGiaoDich(kn, longNhau=False)
        cls._cucBo.phien = phien
        return phien

    @classmethod
    def _ketThucPhien(cls, phien):
        if getattr(cls._cucBo, "phien", None) is phien:
            cls._cucBo.phien = None

    @classmethod
    def _chay(cls, cauLenh, thamSo, xuLy):
        phien = getattr(cls._cucBo, "phien", None)
        if phien is not None:
            with phien.ketNoi.cursor() as cur:
                if cauLenh:
                    cur.execute(cauLenh, thamSo or None)
                return xuLy(cur)
        kn = cls._taoKetNoi()
        try:
            with kn.cursor() as cur:
                if cauLenh:
                    cur.execute(cauLenh, thamSo or None)
                return xuLy(cur)
        finally:
            kn.close()

    # ------------------------------------------------------------------ thực thi
    @classmethod
    def thucThi(cls, cauLenh, **thamSo):
        """INSERT/UPDATE/DELETE, trả về số dòng bị ảnh hưởng."""
        return cls._chay(cauLenh, thamSo, lambda cur: cur.rowcount)

    @classmethod
    def layGiaTri(cls, cauLenh, **thamSo):
        """Câu lệnh trả về một giá trị (COUNT, SUM, MAX...); None nếu không có."""
        def xuLy(cur):
            dong = cur.fetchone()
            return None if dong is None else next(iter(dong.values()))
        return cls._chay(cauLenh, thamSo, xuLy)

    @classmethod
    def truyVan(cls, cauLenh, lopDTO=None, **thamSo):
        """SELECT; trả về danh sách đối tượng lopDTO (hoặc dict nếu không truyền lớp)."""
        def xuLy(cur):
            ds = cur.fetchall()
            return [lopDTO(**d) for d in ds] if lopDTO else list(ds)
        return cls._chay(cauLenh, thamSo, xuLy)

    @classmethod
    def truyVanMot(cls, cauLenh, lopDTO=None, **thamSo):
        ds = cls.truyVan(cauLenh, lopDTO, **thamSo)
        return ds[0] if ds else None

    @classmethod
    def sinhMa(cls, bang, cotMa, tienTo, doDaiSo):
        """Sinh mã mới dạng TIENTO + số thứ tự, ví dụ XE016, HD0013.

        Số thứ tự lấy từ bảng MASINH bằng một lệnh tăng nguyên tử (LAST_INSERT_ID), nên hai
        người dùng thêm dữ liệu cùng lúc không nhận trùng mã. Số mới không nhỏ hơn mã lớn
        nhất đang có trong bảng, kể cả các dòng được nạp sẵn bằng script.
        """
        def xuLy(cur):
            cur.execute(f"SELECT MAX({cotMa}) AS m FROM {bang} WHERE {cotMa} LIKE %(tt)s", {"tt": tienTo + "%"})
            lonNhat = cur.fetchone()["m"]
            phanSo = lonNhat[len(tienTo):] if lonNhat else ""
            tiepTheo = (int(phanSo) if phanSo.isdigit() else 0) + 1
            cur.execute("INSERT INTO MASINH (bang, so) VALUES (%(b)s, LAST_INSERT_ID(%(n)s)) "
                        "ON DUPLICATE KEY UPDATE so = LAST_INSERT_ID(GREATEST(so + 1, %(n)s))",
                        {"b": bang, "n": tiepTheo})
            cur.execute("SELECT LAST_INSERT_ID() AS so")
            return tienTo + str(cur.fetchone()["so"]).zfill(doDaiSo)
        return cls._chay(None, None, xuLy)


class PhienGiaoDich:
    """Một giao dịch CSDL đang mở (xem DataProvider.batDauGiaoDich)."""

    def __init__(self, ketNoi, longNhau):
        self.ketNoi = ketNoi
        self._longNhau = longNhau
        self._daHoanTat = False

    def hoanTat(self):
        if not self._longNhau:
            self.ketNoi.commit()
        self._daHoanTat = True

    def __enter__(self):
        return self

    def __exit__(self, loaiLoi, loi, vet):
        if self._longNhau:
            return False
        try:
            if not self._daHoanTat:
                self.ketNoi.rollback()
        finally:
            self.ketNoi.close()
            DataProvider._ketThucPhien(self)
        return False
