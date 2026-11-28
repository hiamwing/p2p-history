#!/usr/bin/env python3
"""Chụp nội dung chữ của mọi vùng hiển thị qua nhiều kịch bản, để so trước/sau khi refactor.

Chạy:  python3 tests/snapshot.py truoc.json
       (sửa mã)
       python3 tests/snapshot.py sau.json
       python3 tests/snapshot.py --diff truoc.json sau.json

Dữ liệu là sổ mẫu cố định T.seed() (tests/harness.js). Thời điểm thay đổi theo lần chạy
(ghi_luc, sua_luc, tên thư mục thùng rác, hash dòng) được thay bằng ký hiệu trước khi lưu.
"""
import json, re, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from e2e import Ctx

STAMP = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}|\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}")


def norm(v):
    if isinstance(v, str):
        return STAMP.sub("<lúc>", v)
    if isinstance(v, list):
        return [norm(x) for x in v]
    if isinstance(v, dict):
        return {k: norm(x) for k, x in v.items()}
    return v


def capture():
    snap = {}
    with sync_playwright() as pw:
        c = Ctx(pw).load(); p = c.page
        T = lambda sel: c.js(f"document.querySelector({json.dumps(sel)})?.innerText ?? null")
        regions = lambda: {s: T(s) for s in ["#bannerText", "#fileText", "#stats", "#tbl", "#cntBad", "#verifyMsg", "#tabs"]}
        snap["0 chưa mở sổ"] = regions()
        c.js("T.seed()")
        snap["1 sổ mẫu"] = regions()
        tbl = lambda: T("#tbl")
        for label, js in [
            ("lọc chữ 'an'", "$('#q').value = 'an'"), ("lọc sàn OKX", "$('#q').value = ''; $('#fSan').value = 'OKX'"),
            ("lọc loại MUA", "$('#fSan').value = ''; $('#fLoai').value = 'MUA'"), ("lọc tháng 2026-10", "$('#fLoai').value = ''; $('#fMonth').value = '2026-10'"),
            ("lọc cảnh báo", "$('#fMonth').value = ''; $('#fFlag').checked = true"), ("bỏ lọc", "$('#fFlag').checked = false"),
        ]:
            c.js(js + "; renderTable()"); snap["2 " + label] = tbl()
        for k in ["no", "no", "time", "time"]:
            p.click(f".th-sort[data-sort={k}]"); snap.setdefault("3 sắp xếp", []).append(tbl())
        snap["3 nút lọc"] = [T(".toolbar .dd:has(#fSan) .dd-btn"), T(".toolbar .dd:has(#fLoai) .dd-btn"), T(".dd-month .dd-btn")]
        p.click(".dd-month .dd-btn"); snap["3 bảng tháng"] = [T(".ac.open"), c.js("[...document.querySelectorAll('.ac.open .mon.has')].map(b=>b.dataset.k)")]
        p.keyboard.press("Escape")
        for i in range(5):
            c.js(f"openOrder({i})")
            snap[f"4 chi tiết {i}"] = [T("#odTitle"), T("#odSub"), T("#odBody"), c.js("$('#odEdit').className + '|' + $('#odDel').className")]
            c.js("dlgOrder.close()")
        snap["5 kiểm tra"] = c.js("T.verify()")
        for i in [0, 2]:
            c.js(f"openView({i})"); p.wait_for_timeout(300)
            snap[f"5 xem {i}"] = [T("#viewTitle"), T("#gallery"), c.js("document.querySelectorAll('#gallery img').length")]
            c.js("dlgView.close()"); p.wait_for_timeout(300)
        c.js("startEdit(2)")
        snap["6 sửa"] = {
            "form": c.js("Object.fromEntries([...new FormData(form)])"),
            "banks": c.js("[...form.querySelectorAll('.dd > select:not([name])')].map(s => s.value)"),
            "picker": T("#evPickerMain"), "head": [T("#formTitle"), T("#formSub"), T("#tabFormLabel"), T("#btnAdd"), T("#formMsg")],
            "nút": c.js("[$('#btnReset').className, $('#btnCancelEdit').className, $('#formCard').className]"),
            "bắt buộc": c.js("[...form.querySelectorAll('[required]')].map(e => e.name || e.className)"),
        }
        c.js("cancelEdit()"); c.js("showTab('them')")
        for name, sel, text in [("nick 'an'", "input[name=doi_tac_nick]", "an"), ("tên 'pham'", "input[name=doi_tac_ten]", "pham")]:
            p.click(sel); p.keyboard.type(text); snap["7 gợi ý " + name] = T(".sug .ac.open"); p.keyboard.press("Escape")
        c.js("form.reset()"); p.wait_for_timeout(50)
        p.click("input[name=doi_tac_nick]"); p.keyboard.type("AnTrader"); p.keyboard.press("Tab")
        p.click("input[name=doi_tac_stk]"); snap["7 gợi ý STK thương nhân"] = T(".sug .ac.open"); p.keyboard.press("Escape")
        p.click("input[name=tk_cua_toi]"); snap["7 gợi ý STK của tôi"] = T(".sug .ac.open"); p.keyboard.press("Escape")
        for q in ["", "mb", "vcb", "xyz"]:
            p.click("label:has(input[name=doi_tac_nh]) .dd-btn"); p.keyboard.type(q)
            snap[f"8 ngân hàng '{q}'"] = T("label:has(input[name=doi_tac_nh]) .ac.open")
            p.keyboard.press("Escape")
        p.click("label:has(select[name=trang_thai]) .dd-btn"); snap["8 trạng thái"] = T(".ac.open"); p.keyboard.press("Escape")
        c.js("form.trang_thai.value = 'Đã huỷ'; form.trang_thai.dispatchEvent(new Event('change'))")
        snap["8 đã huỷ"] = c.js("[...form.querySelectorAll('span[data-pay]')].map(s => s.className)")
        c.js("form.reset()"); p.wait_for_timeout(50)
        # Thêm, sửa, xoá
        c.js("T.fill(T.full({ma_lenh:'SNAP1', thoi_gian:'2026-11-20T10:00'}))")
        out = c.js("async () => { T.drop(1, [await T.png('a.png')]); T.drop(3, [await T.png('b.png')]); return T.submit(); }")
        snap["9 thêm"] = [out["toast"], c.js("Object.fromEntries(Object.entries(rows.at(-1)).filter(([k]) => !k.startsWith('hash') && k !== 'ghi_luc' && k !== 'chung_cu_sha256'))")]
        c.js("startEdit(5)"); c.js("form.thoi_gian.value = '2026-12-01T10:00'")
        p.click("#evPickerMain .evcat:nth-child(3) .evitem button[data-rm]")
        out = c.js("T.submit()")
        snap["9 sửa"] = [out["toast"], T("#tbl"), sorted({re.sub(r"thung-rac/[^/]+ ", "thung-rac/<lúc> ", k) for k in c.js("T.ls()")})]
        c.js("deleteOrder(5)"); c.js("T.waitIdle()")
        snap["9 xoá"] = [T("#verifyMsg"), T("#stats"), sorted({re.sub(r"thung-rac/[^/]+ ", "thung-rac/<lúc> ", k) for k in c.js("T.ls()")})]
        snap["9 manifest"] = c.js("T.text(rows[0].chung_cu.split(' | ')[0].split('/').slice(0,4).join('/') + '/_danh-sach-chung-cu.txt')")
        c.js("""async () => { await T.flipByte(rows[0].chung_cu.split(' | ')[0]);
          const t = await T.text('so-chung-cu-p2p.csv'); await T.writeFile('so-chung-cu-p2p.csv', t.replace(',9994000000,', ',9994000001,')); await T.open(); }""")
        snap["10 bị sửa ngoài"] = [c.js("T.verify()"), T("#tbl"), T("#stats"), T("#cntBad")]
        c.js("openOrder(3)"); snap["10 chi tiết dòng bị sửa"] = T("#odBody"); c.js("dlgOrder.close()")
        snap["lỗi trang"] = c.errors + c.js("window.__csp")
        c.close()
        c = Ctx(pw, init="delete Window.prototype.showDirectoryPicker; delete window.showDirectoryPicker;").load()
        snap["11 không hỗ trợ"] = c.js("$('#bannerText').innerText")
        c.close()
    return norm(snap)


if __name__ == "__main__":
    if sys.argv[1] == "--diff":
        a, b = (json.load(open(f, encoding="utf-8")) for f in sys.argv[2:4])
        diffs = [k for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]
        for k in diffs:
            print(f"--- {k}\n  trước: {json.dumps(a.get(k), ensure_ascii=False)[:600]}\n  sau:   {json.dumps(b.get(k), ensure_ascii=False)[:600]}")
        print(f"{len(a)} vùng, {len(diffs)} khác")
        sys.exit(1 if diffs else 0)
    json.dump(capture(), open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("đã lưu", sys.argv[1])
