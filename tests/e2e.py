#!/usr/bin/env python3
"""Kiểm thử toàn luồng so-chung-cu-p2p.html bằng Playwright (Chromium headless), trên OPFS.

Chạy:  python3 tests/e2e.py                 # mọi kịch bản
       python3 tests/e2e.py add edit        # chỉ vài kịch bản (tên hàm bỏ tiền tố s_)
       python3 tests/e2e.py --headed        # mở cửa sổ để xem

Không cần server: Playwright trả trang cho http://localhost:8765/ (OPFS cần localhost).
Không đụng sổ thật: mọi tệp nằm trong OPFS của hồ sơ trình duyệt tạm, xoá khi đóng.
"""
import json, os, pathlib, sys, time, traceback
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
PAGE = pathlib.Path(os.environ.get("SO_PAGE") or HERE.parent / "so-chung-cu-p2p.html")   # SO_PAGE: thử một bản khác của trang
HARNESS = (HERE / "harness.js").read_text(encoding="utf-8")
URL = "http://localhost:8765/so-chung-cu-p2p.html"

CSP_PROBE = """
window.__csp = []; window.__alerts = [];
document.addEventListener('securitypolicyviolation', e => window.__csp.push(e.violatedDirective + ' ' + e.blockedURI));
"""

results = []   # (tên, đạt?, ghi chú)


class Ctx:
    def __init__(self, pw, headed=False, viewport=(1280, 900), init="", channel=None):
        self.browser = pw.chromium.launch(headless=not headed, channel=channel)
        self.ctx = self.browser.new_context(viewport={"width": viewport[0], "height": viewport[1]}, locale="vi-VN",
                                            timezone_id="Asia/Ho_Chi_Minh")
        body = PAGE.read_bytes()
        self.ctx.route("http://localhost:8765/**", lambda r: r.fulfill(body=body, content_type="text/html; charset=utf-8"))
        self.ctx.add_init_script(CSP_PROBE + init)
        self.page = self.ctx.new_page()
        self.errors, self.dialogs, self.requests = [], [], []
        self.accept = True
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("console", lambda m: m.type == "error" and self.errors.append("console: " + m.text))
        self.page.on("request", lambda r: not r.url.startswith(("http://localhost:8765/", "blob:", "data:")) and self.requests.append(r.url))

        def on_dialog(d):
            self.dialogs.append(d.message)
            d.accept() if self.accept else d.dismiss()
        self.page.on("dialog", on_dialog)

    def load(self):
        self.page.goto(URL)
        self.wait("typeof renderAll === 'function'")
        self.page.evaluate(HARNESS)
        return self

    def js(self, code, arg=None):
        return self.page.evaluate(code, arg)

    def wait(self, expr, timeout=5):
        # page.wait_for_function dùng eval, bị CSP của trang chặn: tự hỏi lại bằng evaluate
        end = time.time() + timeout
        while time.time() < end:
            if self.page.evaluate(expr):
                return True
            self.page.wait_for_timeout(20)
        return False

    def close(self):
        self.browser.close()


def check(name, cond, note=""):
    results.append((name, bool(cond), note))
    print(("  ✓ " if cond else "  ✗ ") + name + (f" — {note}" if note and not cond else ""))


def ev_files(c, prefix="chung-cu/"):
    return sorted(k for k, v in c.js("T.ls()").items() if v >= 0 and k.startswith(prefix))


# ---------------------------------------------------------------- kịch bản

def s_boot(pw, headed):
    """Mở trang chưa có sổ, trình duyệt không hỗ trợ, phím đổi trang, nhớ trang."""
    c = Ctx(pw, headed).load()
    p = c.page
    check("chưa mở sổ: banner chọn thư mục", "Chọn thư mục sổ" in p.inner_text("#bannerText"))
    check("chưa mở sổ: form bị khoá", c.js("$('#formBody').disabled && $('#btnAdd').disabled"))
    check("chưa mở sổ: nhãn sổ ẩn", c.js("$('#fileInfo').classList.contains('hidden')"))
    check("chưa mở sổ: bảng nhắc chọn thư mục", "Chọn thư mục sổ để bắt đầu" in p.inner_text("#tbl"))
    p.keyboard.press("2")
    check("phím 2 sang Thêm lệnh", c.js("$('#tab-them').classList.contains('active')"))
    check("banner theo sang trang đang xem", c.js("$('#tab-them .hero').nextElementSibling.id === 'banner'"))
    p.wait_for_timeout(100)
    p.reload(); c.wait("typeof renderAll === 'function'"); p.wait_for_timeout(200)
    check("nhớ trang đang xem sau khi tải lại", c.js("$('#tab-them').classList.contains('active')"))
    p.keyboard.press("1")
    check("phím 1 về Sổ giao dịch", c.js("$('#tab-so').classList.contains('active')"))
    check("không lỗi trang, không vi phạm CSP", not c.errors and not c.js("window.__csp.length"), str(c.errors) + str(c.js("window.__csp")))
    c.close()

    c = Ctx(pw, headed, init="delete Window.prototype.showDirectoryPicker; delete window.showDirectoryPicker;").load()
    check("trình duyệt không hỗ trợ: báo đổi Chrome/Edge", "Chrome" in c.page.inner_text("#bannerText") and c.js("$('#btnPick').disabled"))
    c.close()


def s_add(pw, headed):
    """Thêm lệnh bằng thao tác thật: gõ phím, bấm dropdown, lịch, ô giờ, tìm ngân hàng, thả tệp."""
    c = Ctx(pw, headed).load(); p = c.page
    c.js("async () => { await T.wipe(); await T.open(); }")
    check("mở sổ OPFS: tạo sổ mới", c.js("rows.length === 0") and "Đã tạo sổ mới" in p.inner_text("#verifyMsg"))
    check("nhãn sổ hiện sau khi mở", c.js("!$('#fileInfo').classList.contains('hidden') && $('#fileInfo').dataset.link === 'ok'"))
    p.click("#tabs button[data-tab=them]")
    # Sàn: mở dropdown, chọn OKX
    p.click("label:has(select[name=san]) .dd-btn"); p.click("label:has(select[name=san]) .ac .opt:has-text('OKX')")
    check("dropdown sàn chọn OKX", c.js("form.san.value") == "OKX")
    p.click("input[name=ma_lenh]"); p.keyboard.type("OKX-REAL-1")
    check("loại mặc định là Bán", c.js("form.loai.value") == "BÁN")
    # Thời gian: lịch → Hôm qua, rồi gõ giờ 930 và rời ô
    p.click(".dd-date .dd-btn"); p.dispatch_event(".ac.cal.open .cal-q:has-text('Hôm qua')", "mousedown")
    p.fill(".dt-time", ""); p.click(".dt-time"); p.keyboard.type("930"); p.keyboard.press("Tab")
    yday = c.js("(() => { const d = new Date(); d.setDate(d.getDate()-1); return dayKey(d); })()")
    check("lịch + ô giờ: hôm qua 09:30", c.js("form.thoi_gian.value") == yday + "T09:30", c.js("form.thoi_gian.value"))
    p.click("input[name=so_luong]"); p.keyboard.type("700")
    p.click("input[name=don_gia]"); p.keyboard.type("26450")
    check("ô số định dạng khi gõ", c.js("form.don_gia.value") == "26.450")
    check("tự tính tổng", c.js("form.tong_vnd.value") == "18.515.000")
    p.click("input[name=phi]"); p.keyboard.type("0.1")   # phím . thành dấu phẩy
    check("phím . thành dấu phẩy thập phân", c.js("form.phi.value") == "0,1")
    p.click("input[name=doi_tac_nick]"); p.keyboard.type("RealMerchant")
    p.click("input[name=doi_tac_ten]"); p.keyboard.type("LE VAN REAL")
    # Ngân hàng đối tác: tìm "vcb" rồi Enter
    p.click("label:has(input[name=doi_tac_nh]) .dd-btn"); p.keyboard.type("vcb"); p.keyboard.press("Enter")
    check("tìm ngân hàng bằng viết tắt VCB", c.js("form.doi_tac_nh.value") == "Vietcombank")
    p.click("input[name=doi_tac_stk]"); p.keyboard.type("0071000123")
    p.click("label:has(input[name=nh_cua_toi]) .dd-btn"); p.keyboard.type("mb")
    first = p.inner_text("label:has(input[name=nh_cua_toi]) .ac.open .opt.act b")
    check("tìm 'mb': MBBank đứng đầu", first == "MBBank", first)
    p.keyboard.press("Escape")
    p.click("label:has(input[name=nh_cua_toi]) .dd-btn"); p.keyboard.type("tcb"); p.keyboard.press("Enter")
    p.click("input[name=tk_cua_toi]"); p.keyboard.type("19030000001")
    p.click("input[name=ten_cua_toi]"); p.keyboard.type("CHU SO")
    p.click("input[name=ma_gd_nh]"); p.keyboard.type("FT-REAL")
    p.click("input[name=loi_nhan]"); p.keyboard.type("REAL 1")
    c.js("async () => { T.drop(1, [await T.png('chi-tiet.png')]); T.drop(4, [await T.png('nhan-tien.png', '#0a0')]); }")
    check("tệp hiện trong đúng ô loại", c.js("[...document.querySelectorAll('#evPickerMain .evcat')].map(b => b.querySelectorAll('.evitem').length).join()") == "1,0,0,1,0,0")
    p.click("#btnAdd")
    c.js("T.waitIdle()")
    r = c.js("rows[0]")
    check("CSV lưu số dạng chuẩn JS", (r["so_luong"], r["don_gia"], r["tong_vnd"], r["phi"]) == ("700", "26450", "18515000", "0.1"), str(r))
    check("CSV lưu thời gian dạng YYYY-MM-DD HH:mm", r["thoi_gian"] == yday + " 09:30")
    check("CSV lưu tên ngắn ngân hàng", (r["doi_tac_nh"], r["nh_cua_toi"]) == ("Vietcombank", "Techcombank"))
    files = ev_files(c)
    y, m = yday[:4], yday[5:7]
    want = [f"chung-cu/{y}/{m}/OKX_OKX-REAL-1/_danh-sach-chung-cu.txt",
            f"chung-cu/{y}/{m}/OKX_OKX-REAL-1/bien-nhan-ngan-hang-cua-toi/nhan-tien.png",
            f"chung-cu/{y}/{m}/OKX_OKX-REAL-1/thong-tin-lenh/chi-tiet.png"]
    check("tệp nằm đúng thư mục loại + danh sách chứng cứ", files == want, str(files))
    toast = p.inner_text("#toast")
    check("toast báo đã lưu", "Đã lưu lệnh OKX OKX-REAL-1 và 2 tệp chứng cứ." in toast, toast)
    check("form xoá trắng về mặc định", c.js("form.ma_lenh.value === '' && form.san.value === 'Binance' && form.coin.value === 'USDT' && form.loai.value === 'BÁN' && !!form.thoi_gian.value && pickerMain.get().length === 0"))
    check("vẫn ở trang Thêm lệnh", c.js("$('#tab-them').classList.contains('active')"))
    manifest = c.js(f"T.text('{want[0]}')")
    check("danh sách chứng cứ có SHA-256", r["chung_cu_sha256"].split(" | ")[0] in manifest)
    # Gợi ý: gõ "real" ở Nickname → Enter điền thương nhân
    p.click("input[name=doi_tac_nick]"); p.keyboard.type("real")
    check("ô gợi ý thương nhân mở", c.js("!!document.querySelector('.sug .ac.open')"))
    p.keyboard.press("Enter")
    check("chọn gợi ý điền đủ thương nhân", c.js("[form.doi_tac_nick.value, form.doi_tac_ten.value, form.doi_tac_nh.value, form.doi_tac_stk.value].join('|')") == "RealMerchant|LE VAN REAL|Vietcombank|0071000123")
    p.click("input[name=tk_cua_toi]")
    check("gợi ý STK của tôi khi focus", "19030000001" in (c.js("document.querySelector('.sug .ac.open')?.innerText") or ""))
    p.keyboard.press("ArrowDown"); p.keyboard.press("Enter")
    check("chọn gợi ý STK của tôi điền ngân hàng + tên", c.js("[form.nh_cua_toi.value, form.tk_cua_toi.value, form.ten_cua_toi.value].join('|')") == "Techcombank|19030000001|CHU SO")
    # Trùng sàn + mã lệnh bị chặn khi thêm
    c.js("T.fill(T.full({san:'OKX', ma_lenh:'OKX-REAL-1'}))")
    c.js("async () => T.drop(1, [await T.png('x.png')])")
    out = c.js("T.submit()")
    check("trùng sàn + mã lệnh bị chặn khi thêm", "đã có trong sổ" in out["msg"] and c.js("rows.length") == 1, out["msg"])
    # Thiếu ô bắt buộc: trình duyệt chặn, dropdown viền đỏ
    c.js("form.reset()"); p.wait_for_timeout(50)
    c.js("T.fill(T.full({doi_tac_nh:''}))")
    c.js("form.requestSubmit()"); p.wait_for_timeout(50)
    check("ô ngân hàng bắt buộc chưa chọn thì viền đỏ", c.js("document.querySelector('label:has(input[name=doi_tac_nh]) .dd').classList.contains('bad')") and c.js("rows.length") == 1)
    # Đã huỷ: Mã GD và Lời nhắn không bắt buộc
    c.js("form.trang_thai.value = 'Đã huỷ'; form.trang_thai.dispatchEvent(new Event('change'))")
    check("Đã huỷ: mã GD, lời nhắn không bắt buộc", c.js("!form.ma_gd_nh.required && !form.loi_nhan.required"))
    # Số âm / 0 bị từ chối
    c.js("form.reset()"); p.wait_for_timeout(50)
    c.js("T.fill(T.full({ma_lenh:'NEG', so_luong:'0'}))")
    out = c.js("async () => { T.drop(1, [await T.png('x.png')]); return T.submit(); }")
    check("số lượng 0 bị từ chối", "phải là số dương" in out["msg"], out["msg"])
    # Không có tệp: hỏi confirm, từ chối thì không thêm
    c.js("form.reset()"); p.wait_for_timeout(50)
    c.js("T.fill(T.full({ma_lenh:'NOFILE'}))"); c.accept = False
    c.js("T.submit()"); c.accept = True
    check("không có tệp: hỏi xác nhận, huỷ thì không thêm", any("chưa có tệp" in d for d in c.dialogs) and c.js("rows.length") == 1)
    check("không lỗi trang, không vi phạm CSP, không gọi mạng", not c.errors and not c.js("window.__csp.length") and not c.requests, str(c.errors + c.requests))
    c.close()


def s_big(pw, headed):
    """Video lớn ≥ 80 MB: chép nguyên byte, hash đúng."""
    c = Ctx(pw, headed).load()
    c.js("async () => { await T.wipe(); await T.open(); }")
    c.js("T.fill(T.full({ma_lenh:'BIG'}))")
    t0 = time.time()
    out = c.js("async () => { window.__big = T.big('quay-man-hinh.mp4', 85); T.drop(1, [window.__big, await T.png('a.png')]); return T.submit(); }")
    dt = time.time() - t0
    info = c.js("""async () => { const r = rows[0]; const p = r.chung_cu.split(' | '); const h = r.chung_cu_sha256.split(' | ');
      return {p, h, again: await T.sha(p[0]), size: (await T.ls())[p[0]], src: await streamHash(window.__big, null)}; }""")
    check("video 85 MB lưu đúng thư mục", info["p"][0].endswith("/thong-tin-lenh/quay-man-hinh.mp4"), str(info["p"]))
    check("video 85 MB: kích thước và SHA-256 khớp bản gốc", info["size"] == 85 * 1048576 and info["h"][0] == info["again"] == info["src"])
    print(f"    (thêm lệnh kèm 85 MB mất {dt:.1f} s)")
    check("không lỗi trang", not c.errors, str(c.errors))
    c.close()


def s_edit(pw, headed):
    """Sửa lệnh: đổi tháng, đổi loại một tệp, bỏ một tệp, thêm một tệp. Trùng mã khi sửa."""
    c = Ctx(pw, headed).load(); p = c.page
    c.js("async () => { await T.wipe(); await T.open(); }")
    c.js("T.fill(T.full({ma_lenh:'E1'}))")
    c.js("async () => { T.drop(1, [await T.png('a.png')]); T.drop(3, [await T.png('chat.png')]); T.drop(6, [await T.png('khac.png')]); return T.submit(); }")
    c.js("form.reset()"); p.wait_for_timeout(50)
    c.js("T.fill(T.full({ma_lenh:'E2', thoi_gian:'2026-09-01T10:00'}))")
    c.js("async () => { T.drop(1, [await T.png('b.png')]); return T.submit(); }")
    check("hai lệnh đã thêm", c.js("rows.length") == 2)
    # Trùng khi sửa: đổi E2 thành E1
    c.js("startEdit(1)")
    c.js("form.ma_lenh.value = 'E1'")
    out = c.js("T.submit()")
    check("trùng sàn + mã lệnh bị chặn khi sửa", "đã có trong sổ" in out["msg"], out["msg"])
    c.js("cancelEdit()")
    # Sửa E1 bằng thao tác thật trên giao diện
    p.click("#tabs button[data-tab=so]")
    p.click("tr[data-row='0'] button[data-edit]")
    check("Sửa: sang trang Thêm lệnh, tiêu đề Sửa lệnh", c.js("$('#tab-them').classList.contains('active') && $('#formTitle').textContent === 'Sửa lệnh' && $('#tabFormLabel').textContent === 'Sửa lệnh'"))
    check("Sửa: ô số hiện kiểu Việt Nam", c.js("form.don_gia.value") == "26.350")
    c.js("form.thoi_gian.value = '2026-12-03T08:00'")
    # đổi loại chat.png → Bằng chứng giao dịch qua dropdown của tệp
    p.click("#evPickerMain .evcat:nth-child(3) .evitem .dd-btn")
    p.click("#evPickerMain .evcat:nth-child(3) .evitem .ac.open .opt:has-text('Bằng chứng giao dịch')")
    # bỏ khac.png
    p.click("#evPickerMain .evcat:nth-child(6) .evitem button[data-rm]")
    c.js("async () => T.drop(2, [await T.png('bien-lai.png')])")
    p.click("#btnAdd"); c.js("T.waitIdle()")
    files = ev_files(c)
    base = "chung-cu/2026/12/Binance_E1/"
    want = sorted([base + "_danh-sach-chung-cu.txt", base + "thong-tin-lenh/a.png", base + "bang-chung-giao-dich/chat.png",
                   base + "bien-lai-giao-dich/bien-lai.png", "chung-cu/2026/09/Binance_E2/thong-tin-lenh/b.png",
                   "chung-cu/2026/09/Binance_E2/_danh-sach-chung-cu.txt"])
    check("Sửa: tệp sang thư mục tháng mới, đúng loại", files == want, str(files))
    alls = c.js("T.ls()")
    check("Sửa: thư mục tháng cũ bị dọn", not any(k.startswith("chung-cu/2026/10/") for k in alls), str([k for k in alls if '2026/10' in k]))
    trash = [k for k, v in alls.items() if k.startswith("thung-rac/") and v >= 0]
    check("Sửa: tệp bỏ nằm trong thung-rac/<thời điểm> Binance_E1/khac/", len(trash) == 1 and trash[0].endswith("Binance_E1/khac/khac.png"), str(trash))
    check("Sửa: về Sổ giao dịch, toast báo", c.js("$('#tab-so').classList.contains('active')") and "1 tệp đã bỏ được chuyển vào thư mục thung-rac" in p.inner_text("#toast"), p.inner_text("#toast"))
    r = c.js("rows[0]")
    check("Sửa: giữ ghi_luc, có sua_luc, số không đổi giữ chuỗi cũ", r["ghi_luc"] and r["sua_luc"] and r["don_gia"] == "26350" and r["thoi_gian"] == "2026-12-03 08:00")
    msg = c.js("T.verify()")
    check("Sửa: kiểm tra toàn vẹn sạch", "đều nguyên vẹn" in msg, msg)
    # Huỷ sửa
    c.js("startEdit(1)"); p.click("#btnCancelEdit")
    check("Huỷ sửa: về sổ, form về Thêm lệnh", c.js("$('#tab-so').classList.contains('active') && $('#formTitle').textContent === 'Thêm lệnh' && editIdx === null"))
    # Xoá lệnh E1
    p.click("tr[data-row='0'] button[data-del]"); c.js("T.waitIdle()")
    alls = c.js("T.ls()")
    check("Xoá: dòng mất khỏi sổ", c.js("rows.length") == 1 and c.js("rows[0].ma_lenh") == "E2")
    check("Xoá: thư mục lệnh bị dọn", not any(k.startswith("chung-cu/2026/12") for k in alls), str([k for k in alls if '2026/12' in k]))
    trash = sorted(k for k, v in alls.items() if k.startswith("thung-rac/") and v >= 0)
    check("Xoá: 3 tệp của lệnh vào thung-rac", len(trash) == 4, str(trash))
    check("Xoá: thông báo", "Đã xoá lệnh E1. 3 tệp đã chuyển vào thư mục thung-rac." in p.inner_text("#verifyMsg"), p.inner_text("#verifyMsg"))
    msg = c.js("T.verify()")
    check("Xoá: kiểm tra toàn vẹn sạch", "đều nguyên vẹn" in msg, msg)
    check("không lỗi trang", not c.errors and not c.js("window.__csp.length"), str(c.errors))
    c.close()


def s_tamper(pw, headed):
    """Sửa 1 byte một tệp, xoá một tệp, sửa số tiền trong CSV; sửa tệp rồi đổi loại nó."""
    c = Ctx(pw, headed).load(); p = c.page
    c.js("T.seed()")
    msg = c.js("T.verify()")
    check("sổ mẫu sạch", "Toàn bộ 5 dòng sổ và 6 tệp chứng cứ đều nguyên vẹn." in msg, msg)
    c.js("""async () => {
      const p = rows[0].chung_cu.split(' | '), q = rows[2].chung_cu.split(' | ');
      await T.flipByte(p[0]); await T.remove(q[1]);
      const t = await T.text('so-chung-cu-p2p.csv'); await T.writeFile('so-chung-cu-p2p.csv', t.replace(',9994000000,', ',9994000001,'));
      await T.open(); }""")
    check("mở lại sổ bị sửa ngoài: báo 1 dòng", "1 dòng bị sửa ngoài trang" in p.inner_text("#verifyMsg"), p.inner_text("#verifyMsg"))
    msg = c.js("T.verify()")
    check("kiểm tra: 1 dòng sửa, 1 tệp mất, 1 tệp sửa", "1 dòng sổ bị sửa, 1 tệp bị mất, 1 tệp bị sửa" in msg, msg)
    flags = c.js("[0,2,3].map(i => flagsOf(rows[i], i, groupEvidenceTypes()).map(f => f[1]).join(','))")
    check("cảnh báo đúng dòng", "1 tệp bị sửa" in flags[0] and "Mất 1 tệp" in flags[1] and "Dòng sổ bị sửa" in flags[2], str(flags))
    check("hàng bị sửa tô đỏ", c.js("document.querySelector('tr[data-row=\"3\"]').classList.contains('broken')"))
    check("số đỏ trên tab", p.inner_text("#cntBad") != "")
    # Sửa lệnh khi sổ có dòng bị sửa ngoài: hỏi xác nhận; tệp đã sửa đổi loại vẫn bị phát hiện
    c.js("startEdit(0)")
    p.click("#evPickerMain .evcat:nth-child(1) .evitem .dd-btn")
    p.click("#evPickerMain .evcat:nth-child(1) .evitem .ac.open .opt:has-text('Khác')")
    n0 = len(c.dialogs)
    c.js("T.submit()")
    check("sửa khi sổ có dòng sửa ngoài: hỏi xác nhận", any("bị sửa bên ngoài" in d for d in c.dialogs[n0:]))
    check("tệp chuyển chỗ giữ hash gốc", c.js("rows[0].chung_cu.includes('/khac/')"))
    msg = c.js("T.verify()")
    check("tệp bị sửa rồi đổi loại: vẫn báo 1 tệp bị sửa", "0 dòng sổ bị sửa, 1 tệp bị mất, 1 tệp bị sửa" in msg, msg)
    # Hộp xem chứng cứ hiện nhãn Mất tệp / Tệp đã bị sửa
    c.js("openView(2)"); p.wait_for_timeout(300)
    g = p.inner_text("#gallery")
    check("hộp xem: nhãn Mất tệp, Khớp hash", "Mất tệp" in g and "Khớp hash" in g and "Không tìm thấy tệp" in g, g[:300])
    check("không lỗi trang", not c.errors, str(c.errors))
    c.close()


def s_old(pw, headed):
    """Sổ cũ: nhãn loại cũ, tệp nằm phẳng, dòng Bổ sung chứng cứ, 'VCB 1903…' trong tk_cua_toi."""
    c = Ctx(pw, headed).load(); p = c.page
    c.js("""async () => {
      await T.wipe();
      const dirp = 'chung-cu/2026/10/Binance_OLD1/';
      const f1 = await T.png('chat.png'), f2 = await T.png('saoke.png', '#090'), f3 = await T.png('man-hinh.png', '#009');
      await T.writeFile(dirp + 'chat.png', f1); await T.writeFile(dirp + 'saoke.png', f2); await T.writeFile(dirp + 'man-hinh.png', f3);
      const h = async f => streamHash(f, null);
      const base = {loai_dong:'Lệnh', ma_lenh:'OLD1', san:'Binance', loai:'MUA', thoi_gian:'2026-10-01 12:00', coin:'USDT',
        so_luong:'100', don_gia:'26000', tong_vnd:'2600000', trang_thai:'Hoàn thành', doi_tac_ten:'NGUYEN A', ten_thuc_te:'NGUYỄN A',
        tk_cua_toi:'VCB 1903 5555', thue_tncn:'2600', ghi_luc:'2026-10-01 12:05:00',
        chung_cu: dirp + 'chat.png | ' + dirp + 'man-hinh.png', chung_cu_loai:'Tin nhắn với đối tác | Ảnh/video màn hình lệnh',
        chung_cu_sha256: (await h(f1)) + ' | ' + (await h(f3))};
      const supp = {loai_dong:'Bổ sung chứng cứ', ma_lenh:'OLD1', san:'Binance', loai:'MUA', thoi_gian:'2026-10-01 12:00',
        chung_cu: dirp + 'saoke.png', chung_cu_loai:'Sao kê ngân hàng', chung_cu_sha256: await h(f2), ghi_luc:'2026-10-02 08:00:00'};
      const list = [Object.assign(blankRow(), base), Object.assign(blankRow(), supp)];
      let prev = GENESIS; for (const r of list){ r.hash_truoc = prev; r.hash_dong = rowHash(prev, r); prev = r.hash_dong; }
      // Sổ cũ: thứ tự cột khác, thiếu các cột mới (ten_cua_toi, loi_nhan)
      const keys = KEYS.filter(k => !['ten_cua_toi','loi_nhan','nh_cua_toi'].includes(k));
      const lines = [keys.map(k => esc(COLS.find(c => c[0] === k)[1])).join(',')].concat(list.map(r => keys.map(k => esc(r[k])).join(',')));
      await T.writeFile('so-chung-cu-p2p.csv', '\\ufeff' + lines.join('\\r\\n') + '\\r\\n');
      await T.open(); }""")
    check("sổ cũ mở ra: chuỗi hash sạch", c.js("brokenIdx.size") == 0 and c.js("rows.length") == 2)
    msg = c.js("T.verify()")
    check("sổ cũ: kiểm tra toàn vẹn sạch", "Toàn bộ 2 dòng sổ và 3 tệp chứng cứ đều nguyên vẹn." in msg, msg)
    check("sổ cũ: dòng bổ sung hiện nhãn Bổ sung, không Sửa/Xoá", "Bổ sung" in p.inner_text("tr[data-row='1']") and not c.js("!!document.querySelector('tr[data-row=\"1\"] button[data-edit]')"))
    check("sổ cũ: lệnh có chứng từ NH nhờ dòng bổ sung", "Thiếu chứng từ NH" not in c.js("flagsOf(rows[0],0,groupEvidenceTypes()).map(f=>f[1]).join()"))
    check("sổ cũ: cảnh báo Bên thứ ba không bật khi chỉ khác dấu", "Bên thứ ba" not in c.js("flagsOf(rows[0],0,groupEvidenceTypes()).map(f=>f[1]).join()"))
    c.js("openOrder(0)")
    od = p.inner_text("#odBody")
    check("chi tiết: tên trên sao kê của dòng cũ có hiện; TXID không có thì ẩn", "Tên trên sao kê" in od and "TXID" not in od)
    check("chi tiết: đếm chứng cứ cả dòng bổ sung", "Xem 3 tệp chứng cứ" in od, od[-300:])
    c.js("dlgOrder.close()")
    c.js("startEdit(0)")
    check("Sửa dòng cũ: tách 'VCB 1903…'", c.js("[form.nh_cua_toi.value, form.tk_cua_toi.value].join('|')") == "Vietcombank|1903 5555")
    check("Sửa dòng cũ: nhãn loại cũ vào đúng ô", c.js("[...document.querySelectorAll('#evPickerMain .evcat')].map(b => b.querySelectorAll('.evitem').length).join()") == "1,0,1,0,1,0")
    c.js("T.fill({doi_tac_nick:'Old', doi_tac_nh:'ACB', doi_tac_stk:'1', ten_cua_toi:'CHU', ma_gd_nh:'FT', loi_nhan:'x'})")
    out = c.js("T.submit()")
    files = ev_files(c)
    d = "chung-cu/2026/10/Binance_OLD1/"
    want = sorted([d + "_danh-sach-chung-cu.txt", d + "doan-chat/chat.png", d + "thong-tin-lenh/man-hinh.png", d + "bang-chung-giao-dich/saoke.png"])
    check("Sửa dòng cũ: tệp phẳng được sắp vào thư mục loại", files == want, str(files) + out["msg"])
    r = c.js("rows")
    check("Sửa dòng cũ: dòng bổ sung được gộp", len(r) == 1 and len(r[0]["chung_cu"].split(" | ")) == 3)
    check("Sửa dòng cũ: giữ ten_thuc_te, bỏ thue_tncn, nhãn loại mới", r[0]["ten_thuc_te"] == "NGUYỄN A" and r[0]["thue_tncn"] == "" and "Tin nhắn" not in r[0]["chung_cu_loai"])
    msg = c.js("T.verify()")
    check("Sửa dòng cũ: kiểm tra toàn vẹn sạch", "đều nguyên vẹn" in msg, msg)
    check("không lỗi trang", not c.errors, str(c.errors))
    c.close()


def s_failure(pw, headed):
    """Giả lỗi: ghi CSV lỗi khi thêm/sửa; mở sổ lỗi khác NotFound; thư mục có chung-cu mà mất CSV."""
    c = Ctx(pw, headed).load(); p = c.page
    c.js("T.seed()")
    before = c.js("T.text('so-chung-cu-p2p.csv')"); files0 = ev_files(c)
    c.js("T.failWrites('so-chung-cu-p2p.csv')")
    c.js("T.fill(T.full({ma_lenh:'FAIL1'}))")
    out = c.js("async () => { T.drop(1, [await T.png('f.png')]); return T.submit(); }")
    check("thêm khi ghi CSV lỗi: báo lỗi, gợi ý Excel", "Không lưu được" in out["msg"] and "Excel" in out["msg"], out["msg"])
    check("thêm khi ghi CSV lỗi: rows không đổi, tệp vừa chép bị xoá", c.js("rows.length") == 5 and ev_files(c) == files0, str(set(ev_files(c)) ^ set(files0)))
    p.wait_for_timeout(800)
    check("thêm khi ghi CSV lỗi: biểu tượng sổ đỏ", c.js("$('#fileInfo').dataset.link") == "error")
    c.js("form.reset()"); p.wait_for_timeout(50)
    c.js("startEdit(0)"); c.js("form.thoi_gian.value = '2026-08-01T08:00'")
    out = c.js("T.submit()")
    check("sửa khi ghi CSV lỗi: tệp cũ giữ nguyên, bản chép bị xoá", "Không lưu được" in out["msg"] and ev_files(c) == files0 and c.js("rows[0].thoi_gian") == "2026-11-14 16:00", str(set(ev_files(c)) ^ set(files0)))
    c.js("T.restore(); cancelEdit()")
    check("CSV không đổi sau các lần lỗi", c.js("T.text('so-chung-cu-p2p.csv')") == before)
    # Mở sổ: lỗi khác NotFound thì không ghi đè
    c.js("T.failOpen('so-chung-cu-p2p.csv', 'NotReadableError')")
    err = c.js("async () => { try { await T.open(); return ''; } catch(e) { return e.message; } }")
    c.js("T.restore()")
    check("mở sổ lỗi NotReadable: báo lỗi, không ghi đè", "Sổ chưa bị thay đổi" in err and c.js("T.text('so-chung-cu-p2p.csv')") == before and c.js("rows.length") == 5, err)
    # Có chung-cu mà mất CSV: hỏi, từ chối thì không tạo
    c.js("T.remove('so-chung-cu-p2p.csv')"); c.accept = False
    err = c.js("async () => { try { await T.open(); return ''; } catch(e) { return e.message; } }")
    c.accept = True
    check("mất CSV nhưng còn chung-cu: hỏi trước, từ chối thì không tạo", "Chưa mở sổ" in err and "so-chung-cu-p2p.csv" not in c.js("T.ls()"), err)
    check("mất CSV: sổ đang mở giữ nguyên", c.js("rows.length") == 5)
    c.js("T.writeFile('so-chung-cu-p2p.csv', '\\ufeffSàn,Loại\\r\\nOKX,MUA\\r\\n')")
    err = c.js("async () => { try { await T.open(); return ''; } catch(e) { return e.message; } }")
    check("CSV sai mẫu: báo thiếu cột, không ghi đè", "không đúng mẫu" in err and "OKX,MUA" in c.js("T.text('so-chung-cu-p2p.csv')"), err)
    check("không lỗi trang", not c.errors, str(c.errors))
    c.close()


def s_view(pw, headed):
    """Hộp chi tiết, hộp xem chứng cứ: ảnh, video WebM, PDF; tiêu đề loại dính; đóng bằng Esc / bấm ngoài."""
    c = Ctx(pw, headed).load(); p = c.page
    c.js("async () => { await T.wipe(); await T.open(); }")
    c.js("T.fill(T.full({ma_lenh:'V1', txid:'0xdeadbeef'}))")
    c.js("""async () => { T.drop(1, [await T.png('a.png'), await T.webm('clip.webm')]); T.drop(2, [T.pdf('bien-lai.pdf')]);
      T.drop(3, [await T.png('c1.png'), await T.png('c2.png'), await T.png('c3.png')]); T.drop(6, [new File(['hello'], 'ghi.txt', {type:'text/plain'})]); return T.submit(); }""")
    p.click("#tabs button[data-tab=so]")
    p.click("tr[data-row='0'] td:nth-child(5)")
    check("bấm vào hàng mở chi tiết", c.js("dlgOrder.open"))
    od = p.inner_text("#odBody")
    check("chi tiết: số lượng có đơn vị, TXID hiện", "500 USDT" in od and "26.350 VND" in od and "0xdeadbeef" in od, od[:400])
    check("chi tiết: ô trống hiện —", "—" in od)
    check("khoá cuộn trang khi mở hộp", c.js("getComputedStyle(document.documentElement).overflow") == "hidden")
    p.keyboard.press("Escape")
    check("Esc đóng hộp", not c.js("dlgOrder.open"))
    p.click("tr[data-row='0'] button[data-more]"); p.click("#odView")
    p.wait_for_timeout(1500)
    g = c.js("""(() => { const v = document.querySelector('#gallery video'); return {imgs: document.querySelectorAll('#gallery img').length,
      video: v ? v.readyState : -1, pdf: document.querySelectorAll('#gallery iframe').length, heads: [...document.querySelectorAll('.gal-h')].map(h => h.textContent),
      other: document.querySelector('#gallery a[download]')?.textContent}; })()""")
    check("hộp xem: 4 ảnh, 1 PDF, tệp khác có nút tải", g["imgs"] == 4 and g["pdf"] == 1 and "Tải tệp" in (g["other"] or ""), str(g))
    check("hộp xem: video WebM phát được (readyState 4)", g["video"] == 4, str(g["video"]))
    check("hộp xem: nhóm theo loại, đúng thứ tự", g["heads"] == ["Thông tin lệnh (2)", "Biên lai giao dịch (1)", "Đoạn chat (3)", "Khác (1)"], str(g["heads"]))
    # tiêu đề loại dính khi cuộn
    st = c.js("""async () => { const b = document.querySelector('#dlgView .dlg-body'), h = [...document.querySelectorAll('.gal-h')][2];
      b.scrollTop = h.offsetTop + 300; await T.sleep(50); return [getComputedStyle(h).position, Math.round(h.getBoundingClientRect().top - b.getBoundingClientRect().top)]; }""")
    check("tiêu đề loại dính ở đầu vùng cuộn", st[0] == "sticky" and st[1] == 0, str(st))
    # bấm ra ngoài hộp: đóng; kéo từ trong ra ngoài: không đóng
    box = p.locator("#dlgView").bounding_box()
    p.mouse.move(box["x"] + 50, box["y"] + 30); p.mouse.down(); p.mouse.move(5, 5); p.mouse.up()
    check("kéo chọn chữ ra ngoài không đóng hộp", c.js("dlgView.open"))
    p.mouse.click(5, 5)
    check("bấm vùng tối đóng hộp, thu hồi URL", c.wait("!dlgView.open && urls.length === 0"), str([c.js("dlgView.open"), c.js("urls.length"), c.js("document.elementFromPoint(5,5)?.tagName")]))
    # Đóng rồi mở lại ngay (sự kiện close đến trễ): hộp mới không bị xoá trắng
    c.js("T.fill(T.full({ma_lenh:'V2'}))")
    c.js("async () => { T.drop(5, [await T.png('v2.png')]); return T.submit(); }")
    c.js("openView(0)"); p.wait_for_timeout(500)
    c.js("dlgView.close(); openView(1)"); p.wait_for_timeout(500)
    g = c.js("[document.querySelectorAll('#gallery .ev').length, $('#viewTitle').textContent, urls.length]")
    check("đóng rồi mở lại ngay: hộp hiện đúng tệp của lệnh mới", g[0] == 1 and g[1].endswith("V2") and g[2] == 1, str(g))
    check("không lỗi trang, không vi phạm CSP", not c.errors and not c.js("window.__csp.length"), str(c.errors) + str(c.js("window.__csp")))
    c.close()


def s_table(pw, headed):
    """Bộ lọc, sắp xếp, XSS, cảnh báo +N."""
    c = Ctx(pw, headed).load(); p = c.page
    c.js("T.seed()")
    order = lambda: c.js("[...document.querySelectorAll('#tbl tbody tr[data-row]')].map(t => +t.dataset.row)")
    check("mặc định xếp thời gian mới nhất trên", order() == [4, 0, 2, 1, 3], str(order()))
    p.click(".th-sort[data-sort=time]")
    check("bấm Thời gian: đảo chiều", order() == [3, 1, 2, 0, 4])
    p.click(".th-sort[data-sort=no]")
    check("bấm #: tăng dần", order() == [0, 1, 2, 3, 4])
    p.click(".th-sort[data-sort=no]")
    check("bấm # lần nữa: giảm dần", order() == [4, 3, 2, 1, 0])
    p.reload(); c.wait("typeof renderAll === 'function'"); p.evaluate(HARNESS); c.js("T.open()")
    check("tải lại: về thời gian mới nhất trên", order() == [4, 0, 2, 1, 3])
    p.fill("#q", "an trader")   # không khớp vì nickname là AnTrader (không dấu cách)
    check("tìm 'an trader' không khớp", order() == [])
    p.fill("#q", "nguyen van an")
    check("tìm tên KYC bỏ dấu", sorted(order()) == [0, 2])
    p.fill("#q", "trần thị <i>c")
    check("tìm có dấu khớp sau khi bỏ dấu", order() == [1])
    p.fill("#q", "")
    p.click(".toolbar .dd:has(#fSan) .dd-btn"); p.click(".toolbar .dd:has(#fSan) .opt:has-text('OKX')")
    check("lọc sàn OKX", sorted(order()) == [1, 4])
    p.click(".toolbar .dd:has(#fSan) .dd-btn"); p.click(".toolbar .dd:has(#fSan) .opt:has-text('Mọi sàn')")
    p.click(".toolbar .dd:has(#fLoai) .dd-btn"); p.click(".toolbar .dd:has(#fLoai) .opt b:text-is('Mua')")
    check("lọc loại Mua", sorted(order()) == [1, 2])
    c.js("$('#fLoai').value = ''; $('#fLoai').dispatchEvent(new Event('input'))")
    p.click(".dd-month .dd-btn")
    marks = c.js("[...document.querySelectorAll('.ac.open .mon.has')].map(b => b.dataset.k)")
    check("bảng tháng: chấm xanh ở tháng có lệnh", "2026-10" in marks and "2026-11" in marks and "2026-09" in marks, str(marks))
    p.dispatch_event(".ac.open .mon[data-k='2026-10']", "mousedown")
    check("lọc tháng 10/2026", sorted(order()) == [1, 2] and "Tháng 10/2026" in p.inner_text(".dd-month .dd-btn"))
    p.click(".dd-month .dd-btn"); p.dispatch_event(".ac.open .cal-q:has-text('Mọi tháng')", "mousedown")
    p.check("#fFlag")
    check("lọc Có cảnh báo", sorted(order()) == [1, 2, 4], str(order()))
    p.uncheck("#fFlag")
    c.js("openOrder(1)")
    check("XSS: không có thẻ lạ trong bảng và chi tiết", not c.js("[...document.querySelectorAll('#tbl b, #tbl i, #odBody b, #odBody i, .sug b')].some(e => e.textContent === 'Tran' || e.textContent === 'C')"))
    check("XSS: chữ hiện nguyên văn", "<b>Tran</b>" in p.inner_text("#odBody"))
    c.js("dlgOrder.close()")
    more = c.js("document.querySelector('tr[data-row=\"2\"] .flag.more')?.title")
    check("cảnh báo dư gộp +N, rê chuột xem", bool(more), str(more))
    stats = c.js("[...document.querySelectorAll('#stats .stat')].map(s => s.innerText.replace(/\\n/g, ': '))")
    check("Tổng quan: 5 thẻ", len(stats) == 5 and "Lệnh hoàn thành: 3" in stats[0], str(stats))
    check("số đỏ trên tab = dòng cảnh báo nặng", p.inner_text("#cntBad") == "1", p.inner_text("#cntBad"))
    check("không lỗi trang", not c.errors, str(c.errors))
    c.close()


def s_reopen(pw, headed):
    """Nhớ thư mục trong IndexedDB, nút Mở lại sổ nhấp nháy, bấm thì mở."""
    c = Ctx(pw, headed).load(); p = c.page
    c.js("T.seed()")
    p.reload(); c.wait("typeof renderAll === 'function'"); p.wait_for_timeout(200)
    check("tải lại: hiện nút Mở lại sổ (thanh trên và khung)", c.js("!$('#btnReopen').classList.contains('hidden') && !$('#btnReopen2').classList.contains('hidden') && $('#btnReopen2').classList.contains('pulse')"))
    p.click("#btnReopen2")
    check("đang kết nối: nút đổi chữ, có hiệu ứng sync", c.wait("$('#btnReopen2').textContent.includes('Đang kết nối') && $('#btnReopen2').dataset.link === 'sync'"))
    c.wait("rows.length === 5")
    p.wait_for_timeout(800)
    check("bấm Mở lại sổ: mở được, nút ẩn, banner ẩn", c.js("$('#btnReopen').classList.contains('hidden') && !$('#banner').offsetParent && $('#btnPick').textContent === 'Đổi thư mục sổ'"))
    check("nhãn sổ có số lệnh", "5 lệnh" in p.inner_text("#fileText"))
    check("không lỗi trang", not c.errors, str(c.errors))
    c.close()


def s_layout(pw, headed):
    """Cửa sổ 1130px với mã 14 số và tổng hàng chục tỷ; điện thoại 375px."""
    for w, h, name in [(1130, 800, "1130px"), (375, 812, "điện thoại 375px"), (768, 1024, "máy tính bảng")]:
        c = Ctx(pw, headed, viewport=(w, h)).load(); p = c.page
        c.js("T.seed()")
        c.js("""async () => { const next = rows.map(r => ({...r}));
          for (let i = 0; i < 12; i++) next.push(Object.assign(blankRow(), next[3], {ma_lenh: String(22450000000100 + i), tong_vnd: String(98765432100 + i), trang_thai:'Khiếu nại', ma_gd_nh:''}));
          await commitRows(next); renderAll(); }""")
        m = c.js("""(() => { const d = document.documentElement, t = document.querySelector('.tablewrap');
          const v = [...document.querySelectorAll('#stats .v')];
          return {page: d.scrollWidth - d.clientWidth, table: t.scrollWidth - t.clientWidth,
            stats: v.filter(x => x.scrollWidth > x.clientWidth).length, n: getComputedStyle(document.querySelector('#stats')).getPropertyValue('--n')}; })()""")
        check(f"{name}: trang không cuộn ngang", m["page"] <= 0, str(m))
        if w >= 1130:
            check(f"{name}: bảng không tràn ngang", m["table"] <= 0, str(m))
        check(f"{name}: số Tổng quan không bị cắt", m["stats"] == 0, str(m))
        p.click("#tabs button[data-tab=them]")
        m2 = c.js("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        check(f"{name}: trang Thêm lệnh không cuộn ngang", m2 <= 0, str(m2))
        c.js("startEdit(0)")
        p.click("label:has(input[name=nh_cua_toi]) .dd-btn")
        m3 = c.js("(() => { const r = document.querySelector('.ac.open').getBoundingClientRect(); return [r.left, r.right, innerWidth]; })()")
        check(f"{name}: danh sách ngân hàng nằm trong màn hình", m3[0] >= 0 and m3[1] <= m3[2], str(m3))
        p.keyboard.press("Escape")
        c.js("openOrder(0)")
        m4 = c.js("(() => { const b = document.querySelector('#odBody'); return b.scrollWidth - b.clientWidth; })()")
        check(f"{name}: hộp chi tiết không tràn ngang", m4 <= 0, str(m4))
        check(f"{name}: không lỗi trang", not c.errors, str(c.errors))
        c.close()


def s_h264(pw, headed):
    """Video H.264 (MP4 avc1) phát được. Cần Google Chrome cài trên máy (Chromium của Playwright không có H.264)."""
    try:
        c = Ctx(pw, headed, channel="chrome").load()
    except Exception as e:
        print("    (bỏ qua: không mở được Google Chrome —", str(e).splitlines()[0], ")")
        return
    p = c.page
    c.js("async () => { await T.wipe(); await T.open(); }")
    c.js("T.fill(T.full({ma_lenh:'H264'}))")
    info = c.js("""async () => {
      const cv = document.createElement('canvas'); cv.width = 320; cv.height = 240; const g = cv.getContext('2d');
      const rec = new MediaRecorder(cv.captureStream(25), {mimeType: 'video/mp4;codecs=avc1'}); const parts = [];
      rec.ondataavailable = e => parts.push(e.data);
      let t = 0; const iv = setInterval(() => { g.fillStyle = `hsl(${t++ * 9},80%,50%)`; g.fillRect(0, 0, 320, 240); }, 40);
      rec.start(200); await T.sleep(1500); rec.stop(); await new Promise(r => rec.onstop = r); clearInterval(iv);
      const f = new File(parts, 'iphone.mp4', {type: 'video/mp4'});
      T.drop(1, [f]); await T.submit(); return [rec.mimeType, f.size]; }""")
    c.js("openView(0)")
    ok = c.wait("document.querySelector('#gallery video')?.readyState === 4", 8)
    check("video H.264 (MP4 avc1) phát được trong hộp xem", ok and "avc1" in info[0] and info[1] > 0, str(info))
    check("không lỗi trang", not c.errors, str(c.errors))
    c.close()


# ---------------------------------------------------------------- chạy

SCENARIOS = [(n[2:], f) for n, f in list(globals().items()) if n.startswith("s_")]

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    headed = "--headed" in sys.argv
    with sync_playwright() as pw:
        for name, fn in SCENARIOS:
            if args and name not in args:
                continue
            print(f"\n[{name}] {fn.__doc__.strip().splitlines()[0]}")
            try:
                fn(pw, headed)
            except Exception as e:
                traceback.print_exc()
                results.append((name + ": lỗi kịch bản", False, str(e)))
    bad = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(bad)}/{len(results)} đạt")
    for n, _, note in bad:
        print("  ✗", n, note)
    sys.exit(1 if bad else 0)
