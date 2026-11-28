// Unit test cho các hàm thuần của so-chung-cu-p2p.html.
// Chạy: node --test tests/
"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const { load } = require("./load.js");

const A = load();
const eq = (a, b, msg) => assert.deepEqual(JSON.parse(JSON.stringify(a)), b, msg);

// Dòng mẫu cố định. Giá trị hash dưới đây được tính bằng phiên bản 16/11/2026 và KHÔNG được đổi:
// đổi là sổ cũ không còn kiểm tra được (xem "Tương thích ngược" trong CLAUDE.md).
function sampleRow(extra = {}) {
  return Object.assign(A.blankRow(), {
    loai_dong: "Lệnh", ma_lenh: "22450001", san: "Binance", loai: "BÁN", thoi_gian: "2026-11-14 16:00",
    coin: "USDT", so_luong: "500", don_gia: "26350", tong_vnd: "13175000", trang_thai: "Hoàn thành",
    doi_tac_ten: "NGUYỄN VĂN A",
  }, extra);
}
const GOLDEN_HASH = "508b3489201491aac1ddee917ee333d28d05302a9af0cedbe38b85fcd0681a20";

test("SHA-256 khớp node:crypto ở nhiều độ dài và cỡ chunk", () => {
  const lens = [0, 1, 55, 56, 57, 63, 64, 65, 119, 120, 121, 127, 128, 1000, 1e6 + 3];
  for (const n of lens) {
    const data = crypto.randomBytes(n);
    const want = crypto.createHash("sha256").update(data).digest("hex");
    for (const chunk of [1, 7, 63, 64, 65, 4096, n || 1]) {
      if (n > 5000 && chunk < 63) continue;   // chunk 1 byte với 1 MB quá chậm, không cần
      const h = new A.Sha256();
      for (let i = 0; i < n; i += chunk) h.update(new Uint8Array(data.subarray(i, i + chunk)));
      assert.equal(h.hex(), want, `len ${n}, chunk ${chunk}`);
    }
  }
});

test("SHA-256 chuỗi UTF-8 (tiếng Việt, emoji)", () => {
  for (const s of ["", "abc", "Sổ chứng cứ P2P", "😀 đ Đ ạ"]) {
    assert.equal(A.sha256Str(s), crypto.createHash("sha256").update(s, "utf8").digest("hex"));
  }
});

test("canonical và rowHash giữ nguyên giá trị cũ", () => {
  const r = sampleRow();
  assert.equal(A.canonical(r),
    '[["loai_dong","Lệnh"],["ma_lenh","22450001"],["san","Binance"],["loai","BÁN"],["thoi_gian","2026-11-14 16:00"],' +
    '["coin","USDT"],["so_luong","500"],["don_gia","26350"],["tong_vnd","13175000"],["trang_thai","Hoàn thành"],["doi_tac_ten","NGUYỄN VĂN A"]]');
  assert.equal(A.rowHash(A.GENESIS, r), GOLDEN_HASH);
  assert.equal(A.GENESIS, "0".repeat(64));
  assert.equal(A.SEP, " | ");
});

test("canonical bỏ ô rỗng và cột hash: thêm cột không đổi hash", () => {
  const r = sampleRow();
  const withExtra = { ...r, hash_truoc: "x", hash_dong: "y", cot_moi_chua_co: "" };
  assert.equal(A.canonical(withExtra), A.canonical(r));
  assert.equal(A.rowHash(A.GENESIS, { ...r, ten_cua_toi: "" }), GOLDEN_HASH);
});

function chain(list) {
  let prev = A.GENESIS;
  for (const r of list) { r.hash_truoc = prev; r.hash_dong = A.rowHash(prev, r); prev = r.hash_dong; }
  return list;
}

test("verifyChain: sổ sạch, rồi đánh dấu đúng dòng bị sửa", () => {
  const rows = chain([sampleRow(), sampleRow({ ma_lenh: "2" }), sampleRow({ ma_lenh: "3" })]);
  A.setState({ rows });
  assert.equal(A.verifyChain(), 0);
  rows[1].tong_vnd = "13175001";              // sửa ngoài trang (Excel)
  assert.equal(A.verifyChain(), 1);
  eq([...A.getState().brokenIdx], [1]);       // dòng 3 vẫn hợp lệ vì nối theo hash_dong đã lưu
  rows.splice(1, 1);                          // xoá hẳn một dòng giữa sổ
  A.verifyChain();
  eq([...A.getState().brokenIdx], [1]);
});

test("CSV: ngoặc kép, dấu phẩy, xuống dòng trong ô, BOM, CRLF", () => {
  const r = sampleRow({ ghi_chu: 'Dòng 1\r\nDòng "2", có phẩy', nguon_tien: "a\nb" });
  const text = A.toCSV([r]);
  assert.ok(text.startsWith("﻿"));
  assert.ok(text.endsWith("\r\n"));
  assert.ok(text.split("\r\n")[0].includes("Mã lệnh"));
  const back = A.csvToRows(text);
  assert.equal(back.length, 1);
  eq(back[0], JSON.parse(JSON.stringify(r)));
  assert.equal(A.rowHash(A.GENESIS, back[0]), A.rowHash(A.GENESIS, r));
});

test("CSV: đọc tiêu đề bằng nhãn hoặc key, bỏ cột lạ, bỏ dòng trống", () => {
  const text = "ma_lenh,Sàn,loai,Cột lạ\n1,OKX,MUA,zzz\n\n,,,\n2,Binance,BÁN\n";
  const rows = A.csvToRows(text);
  assert.equal(rows.length, 2);
  assert.equal(rows[0].san, "OKX");
  assert.equal(rows[1].loai, "BÁN");
  assert.equal(rows[1].coin, "");
  assert.ok(!("Cột lạ" in rows[0]));
  eq(A.csvToRows(""), []);
});

test("CSV: thiếu cột bắt buộc thì báo lỗi", () => {
  assert.throws(() => A.csvToRows("Sàn,Loại\nOKX,MUA\n"), /thiếu cột: ma_lenh/);
});

test("COLS: key không trùng, nhãn không trùng, mọi nhãn tra được", () => {
  assert.equal(new Set(A.KEYS).size, A.KEYS.length);
  assert.equal(new Set(A.COLS.map(c => c[1])).size, A.COLS.length);
  for (const [k, l] of A.COLS) { assert.equal(A.LABEL_TO_KEY[l], k); assert.equal(A.LABEL_TO_KEY[k], k); }
});

test("num: chuỗi số chuẩn JS và dự phòng", () => {
  assert.equal(A.num("13175000"), 13175000);
  assert.equal(A.num("0.5"), 0.5);
  assert.equal(A.num("-12.25"), -12.25);
  assert.equal(A.num("1e3"), 1000);
  assert.equal(A.num("1.234.567"), 1234567);   // ô không chuẩn → parseAmount
  assert.ok(Number.isNaN(A.num("")));
});

test("parseAmount: kiểu Việt Nam và số dán kiểu Anh", () => {
  const cases = {
    "1.234.567": 1234567, "12.345": 12345, "0,5": 0.5, "1.234,56": 1234.56, "1,234.56": 1234.56,
    "1,234,567": 1234567, "0.5": 0.5, "0.500": 0.5, "12.3456": 12.3456, "500": 500, " 26 350 ": 26350,
    "-1.000": -1000, "0": 0, ",5": 0.5,
  };
  for (const [s, n] of Object.entries(cases)) assert.equal(A.parseAmount(s), n, s);
  for (const s of ["", "abc", "1.2.3", "1,23,4", "1..2", "1,2,3.4.5"]) assert.ok(Number.isNaN(A.parseAmount(s)), s);
});

test("fmtInput: viết số kiểu Việt Nam không sinh đuôi thập phân giả", () => {
  const cases = [[1234.5, "1.234,5"], [0.1, "0,1"], [13175000, "13.175.000"], [-1000, "-1.000"], [1e-7, "0,0000001"], [0, "0"]];
  for (const [n, s] of cases) assert.equal(A.fmtInput(n), s, String(n));
  assert.equal(A.fmtInput(""), "");
  assert.equal(A.fmtInput(NaN), "");
  // đi một vòng: fmtInput rồi parseAmount ra đúng số
  // ≥ 1e21 thì JS viết dạng mũ (fmtInput ra "1e+21"): ngoài phạm vi thực tế
  for (const n of [0.5, 26350, 123456789.123, 1e20]) assert.equal(A.parseAmount(A.fmtInput(n)), n);
});

test("liveFormat: thêm dấu chấm hàng nghìn, giữ con trỏ", () => {
  eq(A.liveFormat("1234", 4), { value: "1.234", caret: 5 });
  eq(A.liveFormat("1.2345", 6), { value: "12.345", caret: 6 });
  eq(A.liveFormat("0,5", 3), { value: "0,5", caret: 3 });
  eq(A.liveFormat("1234,5,6", 8), { value: "1.234,56", caret: 8 });
  eq(A.liveFormat("00012", 5), { value: "12", caret: 2 });
  eq(A.liveFormat("-1000", 5), { value: "-1.000", caret: 6 });
  eq(A.liveFormat("12a34", 2), { value: "1.234", caret: 3 });
  eq(A.liveFormat("", 0), { value: "", caret: 0 });
});

test("normName bỏ dấu, viết hoa, gom khoảng trắng", () => {
  assert.equal(A.normName("  Nguyễn  Văn   Đức "), "NGUYEN VAN DUC");
  assert.equal(A.normName("đặng-thị.ánh"), "DANG THI ANH");
  assert.equal(A.normName(null), "");
});

test("safeName giữ nguyên kết quả cũ (tên thư mục lệnh)", () => {
  const cases = {
    "Binance_22450001": "Binance_22450001",
    "Binance_2245 ?:<x>": "Binance_2245 ___x_",
    "  ..Đặng  Thị/Ánh ": "Đặng Thị_Ánh",
    "...": "tep",
    "OKX_a\\b|c*d": "OKX_a_b_c_d",
    "é": "é",   // NFD → NFC
  };
  for (const [s, want] of Object.entries(cases)) assert.equal(A.safeName(s), want, s);
  assert.equal(A.safeName("x".repeat(200)).length, 120);
});

test("safeFileName cắt phần tên, giữ đuôi, không cắt đôi emoji", () => {
  assert.equal(A.safeFileName("anh.jpg"), "anh.jpg");
  const long = A.safeFileName("a".repeat(130) + ".jpeg");
  assert.equal(long.length, 120); assert.ok(long.endsWith(".jpeg"));
  const emo = A.safeFileName("a".repeat(114) + "😀😀😀.png");
  assert.ok(emo.endsWith(".png")); assert.ok(!/[\uD800-\uDBFF]\./.test(emo));
  assert.equal(A.safeFileName("x".repeat(150)).length, 120);   // không có đuôi
});

test("noFormula chặn công thức Excel", () => {
  for (const s of ["=1+1", "+84", "-5", "@SUM", "\tx", "\rx"]) assert.equal(A.noFormula(s), "'" + s);
  for (const s of ["abc", "1903", "", "a=b"]) assert.equal(A.noFormula(s), s);
});

test("fmtTime chỉ đổi cách hiển thị", () => {
  assert.equal(A.fmtTime("2026-11-14 16:00"), "14/11/2026 16:00");
  assert.equal(A.fmtTime("2026-11-14T16:00"), "14/11/2026 16:00");
  assert.equal(A.fmtTime("2026-11-14 16:00:05"), "14/11/2026 16:00:05");
  assert.equal(A.fmtTime("2026-11-14"), "14/11/2026");
  assert.equal(A.fmtTime("lạ"), "lạ");
  assert.equal(A.fmtTime(null), "");
});

test("html thoát ký tự và exTag theo sàn", () => {
  assert.equal(A.html('<b a="1">&</b>'), "&lt;b a=&quot;1&quot;&gt;&amp;&lt;/b&gt;");
  assert.equal(A.html(null), "");
  assert.match(A.exTag("Binance"), /ex-binance/);
  assert.match(A.exTag(" okx "), /ex-okx/);
  assert.match(A.exTag("<b>Bybit</b>"), /ex-other">&lt;b&gt;Bybit/);
});

test("fmtSize, fmtVND, fmtNum", () => {
  assert.equal(A.fmtSize(10), "10 B");
  assert.equal(A.fmtSize(2048), "2 KB");
  assert.equal(A.fmtSize(5 * 1048576), "5.0 MB");
  assert.equal(A.fmtSize(3 * 1073741824), "3.00 GB");
  assert.equal(A.fmtVND(13175000.4), "13.175.000");
  assert.equal(A.fmtVND(NaN), "");
  assert.equal(A.fmtNum(0.123456789), "0,12345679");
});

test("Loại chứng cứ: nhãn cũ, nhãn lạ, chứng từ NH", () => {
  assert.equal(A.catOf("Đoạn chat").dir, "doan-chat");
  assert.equal(A.catOf("Tin nhắn với đối tác").label, "Đoạn chat");
  assert.equal(A.catOf("Sao kê ngân hàng").label, "Bằng chứng giao dịch");
  assert.equal(A.catOf("???").label, "Khác");
  assert.ok(A.isPayProof("Biên nhận ngân hàng của tôi"));
  assert.ok(A.isPayProof("Chứng từ thanh toán của tôi"));
  assert.ok(!A.isPayProof("Biên lai giao dịch"));
  // label và dir của loại đã có không được đổi
  eq(A.EV_CATS.map(c => [c.label, c.dir]), [
    ["Thông tin lệnh", "thong-tin-lenh"], ["Biên lai giao dịch", "bien-lai-giao-dich"], ["Đoạn chat", "doan-chat"],
    ["Biên nhận ngân hàng của tôi", "bien-nhan-ngan-hang-cua-toi"], ["Bằng chứng giao dịch", "bang-chung-giao-dich"], ["Khác", "khac"],
  ]);
});

test("bankKey nhận tên ngắn, viết tắt, tên cũ", () => {
  const cases = { VCB: "Vietcombank", vcb: "Vietcombank", "Viet com bank": "Vietcombank", TCB: "Techcombank", CTG: "VietinBank",
    OceanBank: "MBV", "DongA Bank": "Vikki Bank", "mb": "MBBank", "Nam A Bank": "Nam A Bank", MoMo: "MoMo" };
  for (const [s, k] of Object.entries(cases)) assert.equal(A.bankKey(s), k, s);
  assert.equal(A.bankKey("Ngân hàng lạ"), "");
  const shorts = A.BANKS.flatMap(([, l]) => l.map(x => x[0]));
  assert.equal(new Set(shorts).size, shorts.length, "tên ngắn không trùng");
  assert.match(A.BANK_ALIAS_OF.get("Vietcombank"), /VCB/);
});

test("orderFolder: năm, tháng từ thời gian; thời gian lạ", () => {
  eq(A.orderFolder(sampleRow()), ["chung-cu", "2026", "11", "Binance_22450001"]);
  eq(A.orderFolder(sampleRow({ thoi_gian: "lạ", san: "OKX", ma_lenh: "a/b" })), ["chung-cu", "khong-ro-nam", "00", "OKX_a_b"]);
  eq(A.orderFolder(sampleRow({ thoi_gian: "2026" })), ["chung-cu", "2026", "00", "Binance_22450001"]);
});

test("myAccount tách dạng cũ 'VCB 1903…'", () => {
  eq(A.myAccount({ tk_cua_toi: "VCB 1903 1234" }), { nh: "Vietcombank", tk: "1903 1234" });
  eq(A.myAccount({ tk_cua_toi: "Techcombank: 1903-55" }), { nh: "Techcombank", tk: "1903-55" });
  eq(A.myAccount({ nh_cua_toi: "ACB", tk_cua_toi: " 123 " }), { nh: "ACB", tk: "123" });
  eq(A.myAccount({ tk_cua_toi: "Lạ 123" }), { nh: "", tk: "Lạ 123" });
  eq(A.myAccount({}), { nh: "", tk: "" });
});

test("kindOf theo MIME hoặc đuôi", () => {
  assert.equal(A.kindOf("a.JPG", ""), "img");
  assert.equal(A.kindOf("a.bin", "image/heic"), "img");
  assert.equal(A.kindOf("a.mov", ""), "video");
  assert.equal(A.kindOf("a.pdf", ""), "pdf");
  assert.equal(A.kindOf("a.txt", "text/plain"), "other");
});

test("evList đọc ba cột song song; thiếu loại/hash thì rơi về Khác / rỗng", () => {
  const r = sampleRow({ chung_cu: "a/x.png | a/y.pdf | a/z.mp4", chung_cu_loai: "Đoạn chat | Sao kê ngân hàng", chung_cu_sha256: "h1" });
  eq(A.evList(r).map(e => [e.path, e.cat.label, e.hash]), [
    ["a/x.png", "Đoạn chat", "h1"], ["a/y.pdf", "Bằng chứng giao dịch", ""], ["a/z.mp4", "Khác", ""]]);
  eq(A.evList(sampleRow()), []);
  eq(A.splitList(""), []);
  eq(A.splitList("a | b"), ["a", "b"]);
});

test("groupEvidence gộp dòng bổ sung của sổ cũ", () => {
  const rows = [
    sampleRow({ chung_cu: "chung-cu/2026/11/Binance_22450001/a.jpg", chung_cu_loai: "Tin nhắn với đối tác", chung_cu_sha256: "h1" }),
    sampleRow({ ma_lenh: "999", chung_cu: "x.jpg", chung_cu_loai: "Khác", chung_cu_sha256: "h9" }),
    Object.assign(A.blankRow(), { loai_dong: "Bổ sung chứng cứ", san: "Binance", ma_lenh: "22450001",
      chung_cu: "p/b.pdf | p/c.mp4", chung_cu_loai: "Sao kê ngân hàng | Ảnh/video màn hình lệnh", chung_cu_sha256: "h2 | h3" }),
  ];
  A.setState({ rows });
  eq(A.groupEvidence(0), [
    { path: "chung-cu/2026/11/Binance_22450001/a.jpg", hash: "h1", type: "Đoạn chat", name: "a.jpg" },
    { path: "p/b.pdf", hash: "h2", type: "Bằng chứng giao dịch", name: "b.pdf" },
    { path: "p/c.mp4", hash: "h3", type: "Thông tin lệnh", name: "c.mp4" },
  ]);
  eq(A.groupEvidence(1).map(x => x.name), ["x.jpg"]);
});

test("flagsOf: các cảnh báo nặng và nhẹ", () => {
  const ok = sampleRow({ ma_gd_nh: "FT1", chung_cu: "a", chung_cu_loai: "Bằng chứng giao dịch" });
  const rows = [
    ok,
    sampleRow({ ma_lenh: "2" }),                                                        // chưa có chứng cứ, thiếu mã GD
    sampleRow({ ma_lenh: "3", ma_gd_nh: "x", chung_cu: "a", chung_cu_loai: "Biên lai giao dịch" }),   // thiếu chứng từ NH
    sampleRow({ ma_lenh: "4", loai: "MUA", ma_gd_nh: "x", chung_cu: "a", chung_cu_loai: "Khác", trang_thai: "Khiếu nại",
      ten_thuc_te: "TRAN B", tong_vnd: "13300000" }),
    sampleRow({ ma_lenh: "5", ma_gd_nh: "x", chung_cu: "a", chung_cu_loai: "Khác", trang_thai: "Đã huỷ", tong_vnd: "13176000" }),
    Object.assign(A.blankRow(), { loai_dong: "Bổ sung chứng cứ", san: "Binance", ma_lenh: "2" }),
  ];
  A.setState({ rows, brokenIdx: new Set([4]), evStatus: new Map([[0, { missing: ["a"], changed: [] }]]) });
  const g = A.groupEvidenceTypes();
  const f = i => A.flagsOf(rows[i], i, g).map(x => (x[0] === "bad" ? "!" : "") + x[1]);
  eq(f(0), ["!Mất 1 tệp"]);
  eq(f(1), ["Chưa có chứng cứ", "Thiếu mã GD NH"]);
  eq(f(2), ["Thiếu chứng từ NH"]);
  eq(f(3), ["!Bên thứ ba", "Thiếu nguồn tiền", "Tổng lệch SL×giá", "!Khiếu nại"]);
  eq(f(4), ["!Dòng sổ bị sửa"]);                 // lệch 1.000 VND chưa vượt ngưỡng; Đã huỷ không cần chứng từ NH
  eq(f(5), []);                                  // dòng bổ sung: bỏ qua cảnh báo nghiệp vụ
  // Tên giống nhau sau khi bỏ dấu thì không phải bên thứ ba
  A.setState({ rows: [sampleRow({ ten_thuc_te: "nguyen van a", ma_gd_nh: "x", chung_cu: "a", chung_cu_loai: "Khác" })], brokenIdx: new Set(), evStatus: new Map() });
  eq(A.flagsOf(A.getState().rows[0], 0, A.groupEvidenceTypes()).map(x => x[1]), ["Thiếu chứng từ NH"]);
});

test("nowStamp đúng dạng lưu", () => {
  assert.match(A.nowStamp(), /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/);
});
