// Công cụ thử nạp vào trang (Playwright: page.add_script_tag / evaluate). Chỉ dùng khi test.
// "Backend giả" của trang là OPFS (navigator.storage.getDirectory()): cùng API với thư mục thật
// mà showDirectoryPicker trả về, nên mọi luồng đọc/ghi chạy y như trên máy chủ sổ.
// Giả lỗi: T.failWrites(tên tệp) làm createWritable() của tệp đó ném lỗi; T.failOpen(tên, lỗi) làm getFileHandle ném lỗi.
window.T = (() => {
  const root = () => navigator.storage.getDirectory();
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const origCW = FileSystemFileHandle.prototype.createWritable;
  const origGFH = FileSystemDirectoryHandle.prototype.getFileHandle;

  async function walk(d, pre, out) {
    for await (const [n, h] of d.entries()) {
      const p = pre ? pre + "/" + n : n;
      if (h.kind === "file") out[p] = (await h.getFile()).size;
      else { out[p + "/"] = -1; await walk(h, p, out); }
    }
    return out;
  }
  async function handleOf(path, create) {
    const parts = path.split("/"), name = parts.pop();
    let d = await root();
    for (const p of parts) d = await d.getDirectoryHandle(p, { create });
    return { d, name };
  }
  async function writeFile(path, data) {
    const { d, name } = await handleOf(path, true);
    const w = await origCW.call(await origGFH.call(d, name, { create: true }));
    await w.write(data); await w.close();
  }

  return {
    sleep,
    async wipe() { const r = await root(); for await (const [n] of r.entries()) await r.removeEntry(n, { recursive: true }); },
    ls: async () => walk(await root(), "", {}),
    async text(path) { const { d, name } = await handleOf(path, false); return (await (await d.getFileHandle(name)).getFile()).text(); },
    async bytes(path) { const { d, name } = await handleOf(path, false); return new Uint8Array(await (await (await d.getFileHandle(name)).getFile()).arrayBuffer()); },
    writeFile,
    async remove(path) { const { d, name } = await handleOf(path, false); await d.removeEntry(name); },
    // Sửa 1 byte của tệp (giả tệp chứng cứ bị chỉnh sửa ngoài trang)
    async flipByte(path, at = 10) { const b = await this.bytes(path); b[at] ^= 0xff; await writeFile(path, b); },
    async sha(path) { const { d, name } = await handleOf(path, false); return streamHash(await (await d.getFileHandle(name)).getFile(), null); },
    open: async () => openRoot(await root()),

    // Tệp thử
    async png(name, color = "#e33", w = 320, h = 200, label = name) {
      const c = document.createElement("canvas"); c.width = w; c.height = h;
      const g = c.getContext("2d"); g.fillStyle = color; g.fillRect(0, 0, w, h);
      g.fillStyle = "#fff"; g.font = "20px sans-serif"; g.fillText(label, 10, 40);
      const blob = await new Promise(r => c.toBlob(r, "image/png"));
      return new File([blob], name, { type: "image/png" });
    },
    big(name, mb, type = "video/mp4") {
      const chunk = new Uint8Array(1 << 20);
      const parts = [];
      for (let i = 0; i < mb; i++) { chunk.fill(i & 255); chunk[0] = i >> 8; parts.push(chunk.slice()); }
      return new File(parts, name, { type });
    },
    async webm(name, ms = 1200) {
      const c = document.createElement("canvas"); c.width = 160; c.height = 120;
      const g = c.getContext("2d"); const s = c.captureStream(25);
      const rec = new MediaRecorder(s, { mimeType: "video/webm" }); const parts = [];
      rec.ondataavailable = e => parts.push(e.data);
      let t = 0; const iv = setInterval(() => { g.fillStyle = `hsl(${t++ * 9},80%,50%)`; g.fillRect(0, 0, 160, 120); }, 40);
      rec.start(); await sleep(ms); rec.stop(); await new Promise(r => rec.onstop = r); clearInterval(iv);
      return new File(parts, name, { type: "video/webm" });
    },
    pdf(name) {
      const s = "%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj " +
        "3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF";
      return new File([s], name, { type: "application/pdf" });
    },
    // Thả tệp vào ô loại thứ k (1 = Thông tin lệnh … theo EV_CATS)
    drop(k, files) {
      const dt = new DataTransfer(); for (const f of files) dt.items.add(f);
      document.querySelector(`#evPickerMain .evcat:nth-child(${k}) .drop`).dispatchEvent(new DragEvent("drop", { dataTransfer: dt, bubbles: true, cancelable: true }));
    },
    catIndex: label => EV_CATS.findIndex(c => c.label === label) + 1,

    // Điền form bằng mã (ô chọn tự vẽ cập nhật qua setter; ngân hàng qua syncBanks)
    fill(o) {
      for (const [k, v] of Object.entries(o)) form[k].value = v;
      syncBanks(); syncPayRequired();
    },
    full(o = {}) {
      return Object.assign({
        san: "Binance", ma_lenh: "1001", loai: "BÁN", thoi_gian: "2026-10-05T08:15", coin: "USDT",
        so_luong: "500", don_gia: "26.350", tong_vnd: "13.175.000", phi: "", trang_thai: "Hoàn thành", txid: "",
        doi_tac_nick: "AnTrader", doi_tac_ten: "NGUYEN VAN AN", doi_tac_nh: "Vietcombank", doi_tac_stk: "0011223344",
        nh_cua_toi: "Techcombank", tk_cua_toi: "19031234567", ten_cua_toi: "TRAN THI BINH",
        ma_gd_nh: "FT2610001", loi_nhan: "AnTrader 1001", nguon_tien: "", ghi_chu: "",
      }, o);
    },
    // Gửi form và chờ đến khi trang ghi xong (busy = false)
    async submit() {
      const before = $("#formMsg").textContent;
      await sleep(0);
      form.requestSubmit();
      await sleep(30);
      for (let i = 0; i < 2000 && busy; i++) await sleep(25);
      return { msg: $("#formMsg").textContent, cls: $("#formMsg").className, toast: $("#toast").textContent, before };
    },
    async verify() {
      $("#btnVerify").click(); await sleep(30);
      for (let i = 0; i < 2000 && busy; i++) await sleep(25);
      return $("#verifyMsg").textContent;
    },
    async waitIdle() { await sleep(30); for (let i = 0; i < 2000 && busy; i++) await sleep(25); },

    // Giả lỗi ghi / mở
    failWrites(name) {
      FileSystemFileHandle.prototype.createWritable = function (...a) {
        if (this.name === name) return Promise.reject(new DOMException("Giả lỗi ghi", "NoModificationAllowedError"));
        return origCW.apply(this, a);
      };
    },
    failOpen(name, errName) {
      FileSystemDirectoryHandle.prototype.getFileHandle = function (n, ...a) {
        if (n === name) return Promise.reject(new DOMException("Giả lỗi mở", errName));
        return origGFH.call(this, n, ...a);
      };
    },
    restore() { FileSystemFileHandle.prototype.createWritable = origCW; FileSystemDirectoryHandle.prototype.getFileHandle = origGFH; },

    // Sổ mẫu cố định, bao trùm ca biên. Ghi thẳng bằng hàm của trang (copyEvidence, commitRows, writeManifest).
    async seed() {
      await this.wipe(); await this.open();
      const msg = document.createElement("span");
      const base = {
        loai_dong: "Lệnh", coin: "USDT", trang_thai: "Hoàn thành", nh_cua_toi: "Techcombank", tk_cua_toi: "19031234567",
        ten_cua_toi: "TRAN THI BINH", ghi_luc: "2026-11-01 10:00:00",
      };
      const R = [
        { san: "Binance", ma_lenh: "22450000000001", loai: "BÁN", thoi_gian: "2026-11-14 16:00", so_luong: "500", don_gia: "26350", tong_vnd: "13175000",
          doi_tac_nick: "AnTrader", doi_tac_ten: "NGUYEN VAN AN", doi_tac_nh: "Vietcombank", doi_tac_stk: "0011223344", ma_gd_nh: "FT1", loi_nhan: "AN 1",
          ev: [["Thông tin lệnh", "#36c"], ["Bằng chứng giao dịch", "#3a3"]] },
        { san: "OKX", ma_lenh: "OKX-77", loai: "MUA", thoi_gian: "2026-10-02 09:05", so_luong: "0.5", don_gia: "26400", tong_vnd: "13200",
          doi_tac_nick: "<b>Tran</b>", doi_tac_ten: "TRẦN THỊ <i>C</i>", doi_tac_nh: "MBBank", doi_tac_stk: "999", ma_gd_nh: "", loi_nhan: "",
          nguon_tien: "", ghi_chu: "Dòng 1\nDòng 2 có \"ngoặc\", phẩy", ev: [] },
        { san: "Binance", ma_lenh: "22450000000003", loai: "MUA", thoi_gian: "2026-10-20 21:30", so_luong: "1000", don_gia: "26500", tong_vnd: "26600000",
          doi_tac_nick: "AnTrader", doi_tac_ten: "NGUYEN VAN AN", doi_tac_nh: "ACB", doi_tac_stk: "5566", ma_gd_nh: "FT3", loi_nhan: "AN 3",
          nguon_tien: "Lương", trang_thai: "Khiếu nại", ten_thuc_te: "LE VAN D", txid: "0xabc123", phi: "0.1",
          ev: [["Đoạn chat", "#c3a"], ["Biên lai giao dịch", "#aa3"]] },
        { san: "Binance", ma_lenh: "22450000000004", loai: "BÁN", thoi_gian: "2026-09-30 23:59", so_luong: "380000", don_gia: "26300", tong_vnd: "9994000000",
          doi_tac_nick: "Whale", doi_tac_ten: "PHAM E", doi_tac_nh: "BIDV", doi_tac_stk: "12345678901234", ma_gd_nh: "FT4", loi_nhan: "W",
          ev: [["Biên nhận ngân hàng của tôi", "#39c"]] },
        { san: "OKX", ma_lenh: "OKX-99", loai: "BÁN", thoi_gian: "2026-11-15 07:00", so_luong: "10", don_gia: "26000", tong_vnd: "260000",
          trang_thai: "Đã huỷ", doi_tac_nick: "Cancel", doi_tac_ten: "HO F", doi_tac_nh: "VPBank", doi_tac_stk: "42", ma_gd_nh: "", loi_nhan: "", ev: [["Khác", "#777"]] },
      ];
      const next = [];
      for (const x of R) {
        const r = Object.assign(blankRow(), base, x); delete r.ev;
        const ev = [];
        for (const [type, color] of x.ev) {
          const cat = catByLabel(type);
          const [s] = await copyEvidence([{ file: await this.png(`${cat.dir}.png`, color), type }], [...orderFolder(r), cat.dir], msg);
          ev.push(s);
        }
        r.chung_cu = ev.map(e => e.path).join(SEP); r.chung_cu_loai = ev.map(e => e.type).join(SEP); r.chung_cu_sha256 = ev.map(e => e.hash).join(SEP);
        next.push(r);
      }
      await commitRows(next);
      for (const r of next) if (r.chung_cu) await writeManifest(groupKey(r));
      await this.open();
      return rows.length;
    },
  };
})();
