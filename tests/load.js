// Nạp các hàm thuần của so-chung-cu-p2p.html vào một vm của Node để unit test.
// Không sửa trang: đọc <script> chính, lấy phần từ đầu đến hết khối "Tiện ích"
// (SHA-256, hằng số, trạng thái, CSV, chuỗi hash, tiện ích), rồi lấy thêm vài hàm
// thuần ở các khối sau theo tên. DOM được thay bằng bản giả tối thiểu.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const HTML = path.join(__dirname, "..", "so-chung-cu-p2p.html");

// Lấy nguyên văn một khai báo `function name(` hoặc `const name =` (đếm ngoặc, bỏ qua chuỗi và regex đơn giản).
function extract(src, name) {
  const re = new RegExp(`^(?:async\\s+)?function ${name}\\(|^const ${name}\\s*=`, "m");
  const m = re.exec(src);
  if (!m) throw new Error(`Không thấy ${name} trong trang`);
  const isFn = /^(async\s+)?function/.test(m[0]);
  // function: bỏ qua danh sách tham số, đếm ngoặc từ dấu { đầu tiên của thân hàm
  let i = isFn ? src.indexOf("{", src.indexOf(")", m.index)) : m.index, depth = 0, started = false, q = null;
  for (; i < src.length; i++) {
    const c = src[i];
    if (q) { if (c === "\\") { i++; continue; } if (c === q) q = null; continue; }
    if (c === '"' || c === "'" || c === "`") { q = c; continue; }
    if (c === "{" || c === "(" || c === "[") { depth++; started = true; }
    else if (c === "}" || c === ")" || c === "]") depth--;
    if (started && depth === 0) {
      // khai báo `const` kết thúc ở dấu ; hoặc xuống dòng; function kết thúc ở }
      if (isFn) return src.slice(m.index, i + 1);
      const end = src.slice(i + 1).search(/[;\n]/);
      return src.slice(m.index, i + 1 + (end < 0 ? 0 : end + 1));
    }
  }
  throw new Error(`Không đọc hết được ${name}`);
}

function mainScript() {
  const html = fs.readFileSync(HTML, "utf8");
  const parts = html.split(/<script>/);
  const main = parts[parts.length - 1].split("</script>")[0];
  if (!main.includes("class Sha256")) throw new Error("Không thấy script chính");
  return main;
}

const PURE_EXTRA = ["orderFolder", "groupEvidence", "groupEvidenceTypes", "flagsOf", "myAccount", "kindOf", "accKey"];

function load() {
  const src = mainScript();
  const cut = src.indexOf("Thư mục sổ và tệp");
  const head = src.slice(0, src.lastIndexOf("/*", cut));
  const extra = PURE_EXTRA.map(n => extract(src, n)).join("\n");
  const ctx = vm.createContext({
    window: {}, document: { querySelector: () => null }, TextEncoder, console,
  });
  vm.runInContext(head + "\n" + extra, ctx, { filename: "so-chung-cu-p2p.html" });
  // let/const của script nằm trong phạm vi chung của context: đọc ra bằng một script khác.
  const api = vm.runInContext(`({
    Sha256, sha256Str, COLS, KEYS, LABEL_TO_KEY, GENESIS, SEP, ORDER, SUPP, EV_CATS, OLD_TYPES, PAY_PROOF, BANKS,
    catByLabel, catOf, isPayProof, bankKey, BANK_ALIAS_OF, NUM_KEYS,
    parseCSV, esc, toCSV, blankRow, csvToRows, canonical, rowHash, verifyChain,
    num, parseAmount, fmtInput, liveFormat, fmtVND, fmtNum, fmtSize, normName, safeName, safeFileName, noFormula,
    fmtTime, exTag, nowStamp, html, splitList, evList, groupKey, isSupp,
    ${PURE_EXTRA.join(", ")},
    setState(s){ if ("rows" in s) rows = s.rows; if ("brokenIdx" in s) brokenIdx = s.brokenIdx; if ("evStatus" in s) evStatus = s.evStatus; if ("editIdx" in s) editIdx = s.editIdx; },
    getState(){ return {rows, brokenIdx, evStatus}; },
  })`, ctx);
  return api;
}

module.exports = { load, extract, mainScript };
