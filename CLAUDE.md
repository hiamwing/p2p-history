# Sổ chứng cứ P2P

Trang web offline lưu lịch sử giao dịch P2P (Binance, OKX) kèm chứng cứ: ảnh, video, PDF. Mục đích là có hồ sơ giải trình với ngân hàng, cơ quan thuế hoặc cơ quan điều tra khi cần.

Chỉ có một người dùng là chủ sổ. Giao diện và thông báo viết bằng tiếng Việt, ngắn gọn.

## Nguyên tắc bắt buộc

1. **Hoàn toàn offline, không phụ thuộc bên thứ ba.** Không server, cloud, CDN, thư viện ngoài, analytics. Không gọi mạng dưới bất kỳ hình thức nào (`fetch`, `<script src=http…>`, font web…).
2. **Ứng dụng là một file `so-chung-cu-p2p.html`** (HTML, CSS, JS chung một file, khoảng 690 KB). Người dùng nhấp đúp để mở, không build hay cài gì. Thư mục `design/` chỉ chứa công cụ vẽ tranh nền; `tests/` và `docs/` chỉ dùng khi phát triển.
3. **Được sửa và xoá lệnh, nhưng không bao giờ mất tệp chứng cứ.** Tệp bị bỏ khi sửa, hoặc tệp của lệnh bị xoá, luôn được chuyển vào `thung-rac/`, không xoá hẳn (chủ sổ quyết định 15/11/2026).
4. **Không phá sổ cũ.** Sổ tạo bằng phiên bản trước vẫn phải mở được và kiểm tra là nguyên vẹn (xem "Tương thích ngược").
5. **Chỉ hỗ trợ Chrome và Edge trên máy tính** (cần `showDirectoryPicker`). Trình duyệt khác chỉ thấy thông báo yêu cầu đổi trình duyệt.
6. **Mọi chuỗi đưa vào `innerHTML` phải đi qua `html()`.** Dữ liệu trong CSV và tên tệp là không tin cậy.

## Thư mục sổ

**Mở sổ (`openRoot`) không bao giờ ghi đè sổ đang có.** Chỉ tạo `so-chung-cu-p2p.csv` rỗng khi trình duyệt báo `NotFoundError`; lỗi khác thì dừng và báo lỗi. Thư mục đã có `chung-cu/` mà mất CSV thì hỏi trước khi tạo. `dir` và `rows` chỉ đổi sang sổ mới sau khi đọc xong. Lý do: 16/11/2026 sổ thử trong OPFS bị mất tệp (kho của khung trình duyệt không bền, trình duyệt xoá hết tệp, chỉ còn khung thư mục), và bản cũ âm thầm tạo sổ rỗng thay vào. Không dùng `exists()` (nuốt mọi lỗi) để quyết định ghi đè.

Người dùng chọn thư mục một lần. Handle được nhớ trong IndexedDB (`so-chung-cu-p2p` / `kv` / `lastDir`). Trình duyệt không cho tự đọc lại thư mục khi vừa mở trang, nên lần sau trang hiện nút xanh nhấp nháy "Mở lại sổ “<tên>”" (`#btnReopen` trên thanh trên, `#btnReopen2` trong khung thông báo). Chủ sổ muốn tự bấm.

```
<thư mục sổ>/
├── so-chung-cu-p2p.csv                    # sổ, UTF-8 có BOM, CRLF
├── chung-cu/<YYYY>/<MM>/<Sàn>_<Mã lệnh>/
│   ├── thong-tin-lenh/                    # mỗi loại trong EV_CATS một thư mục con
│   ├── bien-lai-giao-dich/
│   ├── doan-chat/
│   ├── bien-nhan-ngan-hang-cua-toi/
│   ├── bang-chung-giao-dich/
│   ├── khac/                              # trùng tên thì thêm " (2)", " (3)"…
│   └── _danh-sach-chung-cu.txt            # tên tệp, loại, SHA-256; ghi lại mỗi lần lưu
└── thung-rac/<thời điểm> <Sàn>_<Mã lệnh>/<loại>/
```

- Năm, tháng lấy từ `thoi_gian`. Sửa thời gian, sàn, mã lệnh hoặc loại tệp thì tệp được chuyển sang đúng thư mục; thư mục rỗng được dọn (`pruneOrder`).
- Sổ cũ có tệp nằm phẳng trong thư mục lệnh. Tệp giữ nguyên chỗ đến lần sửa đầu tiên, lúc đó mới được sắp vào thư mục loại.
- Tên thư mục qua `safeName()` (bỏ ký tự cấm, giữ tiếng Việt NFC, tối đa 120 ký tự). **Không được đổi kết quả của `safeName`** cho chuỗi đã có. Tên tệp qua `safeFileName()` (như trên, nhưng cắt phần tên và giữ đuôi).
- Tệp được chép nguyên từng byte, không nén, không đổi định dạng.
- Đường dẫn trong CSV là tương đối, phân cách `/`, ví dụ `chung-cu/2026/11/Binance_22450001/thong-tin-lenh/a.jpg`.

## Dữ liệu (CSV)

`COLS` khai báo cột theo cặp `[key, nhãn tiếng Việt]`. Tiêu đề CSV dùng nhãn; khi đọc, `LABEL_TO_KEY` nhận cả nhãn lẫn key.

| key | Ý nghĩa |
|---|---|
| `loai_dong` | `Lệnh`. Sổ cũ còn có dòng `Bổ sung chứng cứ` |
| `ma_lenh`, `san` | Mã lệnh, sàn (`Binance`, `OKX`). Cặp `san` + `ma_lenh` là khoá, không được trùng (form chặn khi thêm và khi sửa) |
| `loai` | `MUA` (tôi trả VND) hoặc `BÁN` (tôi nhận VND). Giao diện hiện "Mua"/"Bán" |
| `thoi_gian` | `YYYY-MM-DD HH:mm`, giờ địa phương |
| `coin`, `so_luong`, `don_gia`, `tong_vnd`, `phi` | Số lưu dạng chuỗi số chuẩn JS (`"13175000"`, `"0.5"`) |
| `trang_thai` | `Hoàn thành`, `Đã huỷ`, `Khiếu nại` |
| `doi_tac_nick`, `doi_tac_ten`, `doi_tac_nh`, `doi_tac_stk` | Thương nhân P2P: nickname, tên KYC, ngân hàng, STK |
| `ten_thuc_te` | Tên người chuyển/nhận thực tế trên sao kê. **Đã bỏ khỏi form** (16/11/2026): dòng mới để trống; sửa dòng cũ thì `readForm` giữ nguyên giá trị đã lưu |
| `nh_cua_toi`, `tk_cua_toi`, `ten_cua_toi` | Ngân hàng, STK, tên chủ TK của tôi. `ten_cua_toi` thêm 16/11/2026, bắt buộc với dòng mới. Sổ cũ ghi chung `"VCB 1903…"` trong `tk_cua_toi`; trang tách ra khi bấm Sửa và khi gợi ý (`myAccount`) |
| `ma_gd_nh` | Mã giao dịch trên sao kê |
| `loi_nhan` | Lời nhắn (nội dung chuyển khoản), thêm 16/11/2026 |
| `txid` | Mã giao dịch on-chain (nếu có) |
| `chung_cu`, `chung_cu_loai`, `chung_cu_sha256` | Ba danh sách song song, phân cách `" \| "` (`SEP`) |
| `nguon_tien`, `ghi_chu` | Văn bản tự do |
| `thue_tncn` | **Không còn dùng** (bỏ tính thuế 15/11/2026). Giữ trong `COLS` để đọc sổ cũ và giữ hash; dòng mới để trống; không hiển thị |
| `ghi_luc`, `sua_luc` | Lúc ghi lần đầu (giữ khi sửa), lúc sửa lần cuối |
| `hash_truoc`, `hash_dong` | Chuỗi hash |

**Loại chứng cứ** (`EV_CATS`: `label`, `dir`, `hint`). Tra theo nhãn (`catByLabel`), không theo chỉ số; thêm loại mới ở vị trí nào cũng được. **Không đổi `label` hay `dir`** của loại đã có; `hint` đổi tự do.

| Loại | Thư mục | Dùng cho |
|---|---|---|
| Thông tin lệnh | `thong-tin-lenh` | Màn hình chi tiết lệnh |
| Biên lai giao dịch | `bien-lai-giao-dich` | Biên lai tải từ sàn |
| Đoạn chat | `doan-chat` | Tin nhắn với đối tác |
| Biên nhận ngân hàng của tôi | `bien-nhan-ngan-hang-cua-toi` | App ngân hàng của chủ sổ: đã nhận/đã chuyển tiền |
| Bằng chứng giao dịch | `bang-chung-giao-dich` | Biên lai đối tác gửi, sao kê |
| Khác | `khac` | Nguồn tiền, tài liệu khác |

- `catOf(nhãn)` đọc cả nhãn cũ qua `OLD_TYPES`; nhãn lạ rơi về Khác.
- `PAY_PROOF` = Biên nhận ngân hàng của tôi + Bằng chứng giao dịch. Lệnh hoàn thành thiếu cả hai thì cảnh báo "Thiếu chứng từ NH". Biên lai của sàn không tính.

**Ngân hàng** (`BANKS`, `BANK_ALIASES`, `bankKey`, `bankPicker`): ô `doi_tac_nh`, `nh_cua_toi` là ô chữ có `data-bank`; `bankPicker` chèn một `<select>` 5 nhóm (nhà nước, TMCP, số/đã chuyển giao, nước ngoài, ví điện tử) và "Khác (tự nhập)". Giá trị lưu là tên ngắn (`Vietcombank`, `MBBank`…) theo danh mục VietQR/NAPAS 11/2026 (OceanBank → MBV, CBBank → VCBNeo, DongA Bank → Vikki Bank). `bankKey` nhận tên viết tắt (VCB, TCB, CTG…). Thêm ngân hàng vào `BANKS`; **không đổi tên ngắn đã có**.

**Dòng `Bổ sung chứng cứ`** (chỉ có trong sổ cũ): sao chép định danh của lệnh gốc, để trống trường số. Thống kê và cảnh báo bỏ qua, chứng cứ gộp theo nhóm `san|ma_lenh` (`groupEvidence`). Sửa lệnh gốc thì tệp được gộp vào dòng lệnh và dòng bổ sung bị bỏ. Trang không tạo dòng bổ sung mới; thêm tệp cho lệnh đã có thì bấm Sửa.

## Toàn vẹn dữ liệu

**SHA-256**: lớp `Sha256` JS thuần, chạy theo luồng (không `crypto.subtle`), hash được video nhiều GB không cần đọc cả tệp vào RAM (~110 MB/giây). `streamHash()` vừa hash vừa ghi bản sao trong một lượt đọc `file.stream()`.

**Chuỗi hash của sổ**:
```
canonical(r) = JSON.stringify( [[key, value], …] )   // chỉ ô KHÁC RỖNG, theo thứ tự KEYS, bỏ hash_*
hash_dong    = sha256( hash_truoc + "|" + canonical(r) )
hash_truoc   = hash_dong của dòng trước; dòng đầu dùng GENESIS = "0" × 64
```
`verifyChain()` đánh dấu đúng dòng bị sửa (nối theo `hash_dong` đã lưu, nên dòng kế sau vẫn hợp lệ).

- Thêm lệnh: `appendRow()` nối vào chuỗi; ghi CSV lỗi thì bỏ dòng khỏi `rows`.
- Sửa/xoá: `commitRows(next)` **tính lại toàn bộ chuỗi** rồi ghi cả file. Vì vậy chuỗi hash chỉ phát hiện việc sửa CSV **ngoài trang** (ví dụ Excel). Nếu sổ đang có dòng bị sửa ngoài, trang hỏi xác nhận trước khi sửa/xoá.
- **Thứ tự khi sửa lệnh** (lỗi giữa chừng không làm sổ trỏ tới tệp không tồn tại):
  1. Chép tệp mới và tệp cần chuyển chỗ. Tệp chuyển chỗ giữ **hash gốc** trong CSV, để tệp đã bị sửa từ trước vẫn bị phát hiện.
  2. Ghi CSV (`commitRows`). Lỗi thì xoá các bản chép ở bước 1.
  3. Xoá bản cũ của tệp đã chuyển, đưa tệp bị bỏ vào `thung-rac` (`cleanup`), ghi lại danh sách và dọn thư mục rỗng (`syncFolder`). Lỗi ở đây chỉ để lại tệp thừa.
- Xoá lệnh: ghi CSV trước, rồi mới chuyển tệp vào `thung-rac`.
- Ghi file bằng `createWritable()` (ghi ra tệp tạm, chỉ thay tệp thật khi `close()`), qua hai hàm `writeText` (CSV, danh sách chứng cứ) và `writeCopy` (chép tệp chứng cứ, vừa chép vừa hash). Lỗi thì `abort()` để bỏ tệp tạm.
- **Kiểm tra toàn vẹn** (nút trên giao diện): chạy lại chuỗi hash, tính lại SHA-256 từng tệp và so với CSV. Kết quả trong `evStatus` (chỉ số dòng → `{missing, changed}`).

## Tương thích ngược (quan trọng)

- **Thêm cột** không ảnh hưởng hash cũ vì `canonical` bỏ ô rỗng. Thêm vào `COLS` ở vị trí nào cũng được.
- **Đổi nhãn tiếng Việt** của cột thì giữ nhãn cũ trong `LABEL_TO_KEY`.
- **Không được** đổi tên `key`, định dạng giá trị đã lưu (số, ngày, `SEP`), `canonical`, `GENESIS`, `rowHash`. Buộc phải đổi thì thêm cột `phien_ban_hash` và giữ thuật toán cũ cho dòng cũ.
- **Không tự chuẩn hoá dòng cũ** khi mở sổ hay thêm lệnh. Chỉ dòng người dùng bấm Sửa mới được ghi lại. Chuẩn hoá cho dòng mới phải làm *trước* khi hash.
- Ô số không đổi khi sửa thì giữ nguyên chuỗi đã lưu (`readForm(orig)`, so bằng `num(orig[k]) === n`).

## Số và thời gian: lưu một kiểu, hiển thị một kiểu

| | Trong CSV (được hash, không đổi) | Trên giao diện |
|---|---|---|
| Số | Chuẩn JS, dấu chấm thập phân: `"1234.5"` | Kiểu Việt Nam: `1.234,5` |
| Thời gian | `2026-11-14 16:00` | `14/11/2026 16:00` (`fmtTime`) |

- `num(v)` đọc số trong CSV; ô không chuẩn thì rơi về `parseAmount`.
- `parseAmount(v)` đọc ô nhập kiểu Việt Nam (`1.234.567`, `12.345` = 12345, `0,5`), và nhận cả số dán từ sàn kiểu Anh: có hai loại dấu thì dấu sau cùng là thập phân (`1,234.56`); nhiều dấu phẩy là hàng nghìn; một dấu chấm không theo nhóm 3 là thập phân (`0.5`).
- `fmtInput(n)` đưa số vào ô nhập (dựa trên `String(n)`, không dùng `toLocaleString` với số lẻ dài).
- `liveFormat` + `onNumInput` định dạng 4 ô `NUM_INPUTS` (số lượng, đơn giá, tổng, phí) trong lúc gõ, giữ vị trí con trỏ; phím `.` đơn lẻ thành dấu phẩy. Mã lệnh, STK, TXID, mã GD là ô chữ.
- `fmtTime` chỉ dùng khi hiển thị. Sắp xếp, lọc tháng, tên thư mục, `_danh-sach-chung-cu.txt` vẫn dùng dạng lưu.

## Cảnh báo (`flagsOf`)

| Mức | Cảnh báo |
|---|---|
| Nặng (đỏ) | Dòng sổ bị sửa · Mất tệp · Tệp bị sửa · Bên thứ ba (tên trên sao kê khác tên KYC, so sau khi bỏ dấu bằng `normName`; chỉ còn xảy ra với dòng cũ có `ten_thuc_te`) · Khiếu nại |
| Nhẹ (cam) | Chưa có chứng cứ · Thiếu chứng từ NH (lệnh hoàn thành) · Thiếu mã GD NH · Thiếu nguồn tiền (lệnh MUA) · Tổng lệch số lượng × giá quá max(1.000 VND, 0,2%) |

Thẻ "Cảnh báo" trong Tổng quan và số đỏ trên tab (`#cntBad`) đếm số dòng có cảnh báo **nặng**.

## Bố cục mã

Thứ tự các khối trong `<script>` chính, mỗi khối mở bằng tiêu đề `/* ===== … ===== */`:

1. SHA-256 theo luồng
2. Cột CSV, hằng số (`COLS`, `EV_CATS`, `BANKS`…)
3. Trạng thái: `rows`, `dir`, `brokenIdx`, `evStatus`, `editIdx`
4. CSV: `parseCSV` (ngoặc kép, xuống dòng trong ô, BOM), `toCSV`, `csvToRows`
5. Chuỗi hash: `canonical`, `rowHash`, `verifyChain`
6. Tiện ích: `num`, `parseAmount`, `fmtInput`, `liveFormat`, `normName`, `safeName`, `html`, `fmtTime`, `exTag`, `nowStamp`, `splitList`, `evList` (ba cột chứng cứ song song của một dòng → `[{path, cat, hash}]`; mọi chỗ đọc tệp của dòng dùng hàm này)
7. Thư mục sổ và tệp: `getDir`, `getFileByPath`, `writeText`, `writeCopy`, `streamHash`, `orderFolder`, `copyEvidence`, `writeManifest`, `saveCSV`, `commitRows`, `removePath`, `moveFile`, `pruneOrder`, `groupEvidence`
8. IndexedDB: `kv()` (không bao giờ ném lỗi; lỗi thì trả `undefined`)
9. Mở thư mục sổ: `openRoot`, `reopen`, `setLink`, `connecting`
10. Dropdown tự vẽ: `popOpen`, `popClose` (mở/đóng mọi hộp bật lên, mỗi lúc một hộp qua `ddOpen`, tự mở lên trên khi thiếu chỗ), `listScroll`, `enhanceSelect`
11. Lịch ngày giờ, chọn tháng: `pickerShell`, `enhanceDateTime`, `enhanceMonth`
12. Bộ chọn tệp: `evPicker` (mục là tệp mới `{file, name, type}` hoặc tệp đã lưu `{path, hash, name, type}`; API `get`, `set`, `clear`)
13. Cảnh báo: `flagsOf`
14. Hiển thị: `renderAll`, `renderHeader`, `renderTable`, `sortTh`
15. Thêm lệnh: `bankPicker`, ô gợi ý (`suggestBox`, `groupRows`, `myAccount`), `readForm`, `appendRow`, `cleanup`, `syncFolder`
16. Sửa, xoá: `startEdit`, `cancelEdit`, `deleteOrder`
17. Xem chứng cứ: `openView` (`viewSeq`: vòng nạp tệp của lần mở cũ thì dừng; sự kiện `close` đến trễ thì không dọn hộp đã mở lại), `outsideClose`
18. Chi tiết lệnh: `openOrder`
19. Kiểm tra toàn vẹn
20. Hai trang: `showTab`, `toast`
21. Bộ lọc, khởi động: `init`

Tranh nền nằm ở `<script>` riêng đầu `<body>`, tách khỏi mã sổ (xem "Tranh nền").

## Giao diện

Học theo The Actionary (`~/Space/theactionary`, kiểu Apple). Biến màu ở `:root`, màu nhấn `--accent` `#0071e3`.

### Khung trang

- **Thanh trên** mờ kính, dính đầu trang:
  - Trái: logo kiểu The Actionary (ô vàng viền mực, dấu ✓, chấm đỏ cam, có hiệu ứng khi mở trang).
  - Giữa: tab viên thuốc.
  - Phải: nhãn sổ `#fileInfo` (tên và số lệnh, **chỉ hiện khi sổ đã mở**), nút "Đổi thư mục sổ"/"Chọn thư mục sổ", "Mở lại sổ". Tất cả theo kiểu `.pill` của The Actionary: cao 32px, chữ 13px đậm 500, viền `--line`.
- **Hai trang**, mỗi trang có hero tiêu đề lớn. Phím `1`/`2` để đổi; trang đang xem nhớ trong `kv` / `tab`.
  - **Sổ giao dịch** (`#tab-so`, mặc định): Tổng quan, Danh sách lệnh, giải thích thư mục.
  - **Thêm lệnh** (`#tab-them`): form. Bấm Sửa thì sang trang này, tab và tiêu đề đổi thành "Sửa lệnh". Lưu hoặc Huỷ sửa thì về Sổ giao dịch, kèm `toast`. Thêm mới thì ở lại trang này để nhập tiếp.
- **Khung thông báo `#banner`** chỉ hiện khi cần làm gì (chọn thư mục, mở lại sổ, đổi trình duyệt). `showTab` đặt nó ngay dưới hero của trang đang xem.
- **Hiệu ứng kết nối**, học theo nút đám mây của The Actionary. Biểu tượng `#i-folder` (`pathLength=100`) có 4 lớp `<use>`; trạng thái ở `data-link`: `sync` (xanh dương, vệt sáng chạy viền), `ok` (xanh lá, nảy rồi lơ lửng), `error` (đỏ, rung).
  - Mở sổ: nút thành "Đang kết nối…" (`connecting()`, ít nhất 700 ms), xong thì `#fileInfo` hiện `ok`.
  - Lưu/xoá lệnh: `setLink("sync")` (ít nhất 700 ms), rồi `ok` hoặc `error`.
  - Chữ nhãn sổ nằm trong `#fileText`; `renderHeader` chỉ ghi vào đó.
- **Toast** (`toast(text, kind)`, `kind` là `ok`, `warn` hoặc `err`): viên thuốc nền trắng viền `--line`, chữ màu mực, biểu tượng tròn bên trái (✓ xanh lá cho `ok`, ! cam cho `warn`, ! đỏ cho `err`). Nằm giữa đáy màn hình, tự tắt sau 6 giây, bấm vào là tắt. Chủ sổ yêu cầu nền trắng (16/11/2026).
- Thẻ trắng bo 24px, không viền, bóng `--shadow`. Nút viên thuốc: `primary` xanh đặc, thường nền trắng viền xám, `small` cao 28px, `danger` chữ đỏ. Ô nhập nền `--field`, bo 14px, focus thì nền trắng viền xanh có vòng sáng.

### Tổng quan

- 5 thẻ: Lệnh hoàn thành, Tổng mua (VND), Tổng bán (VND), Thiếu chứng từ NH, Cảnh báo. Màu nhạt xoay vòng `k1`–`k4`.
- Kiểu `.kpi` của The Actionary: nhãn 13px đậm 600, số đậm 600 tối đa 32px.
- **Mọi thẻ cùng một cỡ số, số luôn một dòng**: thẻ là container (`container-type:inline-size`), `renderAll` gán `--n` trên `#stats` = số ký tự của số dài nhất, cỡ chữ `clamp(14px, min(3vw, 100cqi / (n × 0.56)), 32px)`, dòng cao cố định 38px.

### Danh sách lệnh

- Bảng gọn, mỗi hàng: `#`, Thời gian, Sàn (`exTag`), Loại (kèm nhãn xám "Đã huỷ"), Mã lệnh, Tổng VND, Cảnh báo, nút Xem thêm / Sửa / Xoá. Ô căn giữa dọc, đệm ngang 7px (8px thì bảng tràn 7px ở cửa sổ 1130px, sửa 28/11/2026).
- **Nhãn sàn màu thương hiệu**: Binance nền `#fcd535` chữ `#1e2329`, OKX nền đen chữ trắng, sàn khác nền xám. Chữ vẫn là IBM Plex Sans; không dùng font hay logo của sàn. Thêm sàn thì thêm `.ex-<tên>` và nhánh trong `exTag`.
- **Cột Cảnh báo** hiện tối đa 2 cảnh báo (nặng trước), phần còn lại gộp thành nhãn xám "+N" (rê chuột xem). Ô rộng tối đa 210px, nhãn không ngắt giữa chừng. Mục đích là bảng không tràn ngang ở cửa sổ ~1130px với mã lệnh Binance 14 số.
- **Sắp xếp**: bấm tiêu đề "Thời gian" hoặc "#" (`.th-sort[data-sort]`), bấm lại để đảo chiều. **Mỗi lần mở trang luôn xếp theo thời gian, mới nhất trên cùng** (chủ sổ yêu cầu 16/11/2026); bấm cột `#` thì mặc định tăng dần. Lựa chọn chỉ giữ đến khi tải lại trang, không lưu vào `kv` (khoá cũ `sort` bị bỏ qua). Trạng thái ở `sortKey`, `sortAsc`. Chỉ đổi thứ tự hiển thị: `rows` và CSV giữ thứ tự nhập vì chuỗi hash nối theo thứ tự đó; nút trong bảng dùng chỉ số gốc.
- Bộ lọc: tìm chữ, sàn, loại, tháng, "Có cảnh báo".

### Hộp chi tiết lệnh (`#dlgOrder`, `openOrder(i)`)

Mở bằng "Xem thêm" hoặc bấm vào chỗ trống trên hàng. Đầu hộp có Sửa, Xoá, Đóng. Ô trống hiện "—". Các thẻ:

- **Cảnh báo**: đủ danh sách.
- **Lệnh trên sàn**: Sàn, Mã lệnh, Loại, Thời gian, Trạng thái, Số lượng ("700 USDT", đơn vị là `coin` nên không có dòng Coin riêng), Đơn giá ("26.450 VND"), Tổng ("18.515.000 VND"), Phí sàn (không ghi đơn vị). **TXID chỉ hiện khi lệnh có**.
- **Thương nhân P2P**: Nickname, Tên KYC, Tên trên sao kê (chỉ hiện khi dòng cũ có), Ngân hàng, STK.
- **Của tôi**: Ngân hàng, STK, Tên chủ TK, Mã GD ngân hàng, Lời nhắn.
- **Chứng cứ**: số tệp theo loại, nút mở hộp xem chứng cứ.
- **Nguồn tiền và ghi chú**; **Ghi sổ** (ghi lúc, sửa lúc, hai hash).

**Hộp xem chứng cứ** (`#dlgView`, `openView(i)`): tệp nhóm theo loại, mỗi loại một khối `.gal-sec`. Tiêu đề loại (`.gal-h`, "Đoạn chat (3)") **dính ở đầu vùng cuộn** khi cuộn qua khối đó (`position:sticky; top:-20px` vì `.dlg-body` có đệm trên 20px), sang khối sau thì tiêu đề mới thay vào. Chủ sổ yêu cầu 16/11/2026.

Mọi `<dialog>`:
- Chỉ thân `.dlg-body` cuộn; khung hộp `overflow:hidden`.
- Trang phía sau bị khoá cuộn (`html:has(dialog[open])`).
- Đóng bằng nút Đóng, Esc, hoặc bấm ra vùng tối (`outsideClose`: chỉ đóng khi cả lúc nhấn lẫn lúc thả chuột đều ở ngoài, để kéo chọn chữ không làm đóng hộp).

### Form thêm/sửa

Một form cho cả hai (`editIdx` khác `null` là đang sửa).

- **Lệnh trên sàn**: Sàn, Mã lệnh, Loại, Thời gian, Coin, Số lượng, Đơn giá, Tổng, Phí sàn, Trạng thái, TXID.
- Loại mặc định là **Bán** (chủ sổ yêu cầu 16/11/2026).
- **Đối tác và dòng tiền**: hai khung `.side` cạnh nhau (màn hẹp thì xếp chồng). **Mọi ô đều bắt buộc** (16/11/2026), trừ Mã GD ngân hàng và Lời nhắn khi trạng thái là "Đã huỷ" (`syncPayRequired`). Sửa dòng cũ cũng phải điền đủ.
  - **Thương nhân P2P** (chấm tím): Nickname, Tên KYC, Ngân hàng, STK.
  - **Của tôi** (chấm xanh): Ngân hàng, STK, Tên chủ TK, Mã GD ngân hàng, Lời nhắn.
- **Chứng cứ**: một ô kéo thả cho mỗi loại trong `EV_CATS`.
- Nguồn tiền, Ghi chú.
- Thêm xong: `toast` báo "Đã lưu lệnh <sàn> <mã> và N tệp chứng cứ." (màu cam kèm "Lưu ý: …" nếu lệnh có cảnh báo), rồi **xoá trắng toàn bộ form** về giá trị mặc định (sàn Binance, coin USDT, thời gian bây giờ) và cuộn lên đầu trang. Chủ sổ yêu cầu 16/11/2026; trước đó form giữ lại sàn, coin và tài khoản của tôi. Tài khoản của tôi điền lại nhanh bằng gợi ý ở ô STK.

**Ô gợi ý từ lệnh đã nhập** (`suggestBox`). Chỉ đọc `rows`, dùng kiểu danh sách `.ac` của dropdown.
- `groupRows(keyOf)` gom dòng theo khoá (bỏ dòng bổ sung và dòng đang sửa), giữ lệnh gần nhất, đếm số lệnh.
- Tìm sau khi bỏ dấu. Xếp: khớp đầu chuỗi trước, rồi cùng sàn đang chọn, rồi lệnh gần nhất. Tối đa 8 mục. Phím ↑ ↓ Enter Esc.
- Ô sát mép phải thì danh sách canh theo mép phải (`.sug.rt`). Khi đang điền từ một mục (`suggestFilling`), ô gợi ý khác không tự mở.

| Ô | Gom theo | Chọn thì điền |
|---|---|---|
| Nickname, Tên KYC | sàn + nickname + tên KYC + tài khoản (`accKey`): **mỗi tài khoản của một thương nhân là một mục riêng** | Nickname, tên KYC, ngân hàng, STK |
| STK thương nhân | ngân hàng + STK, chỉ của thương nhân đang nhập (cùng sàn) | Ngân hàng, STK |
| STK của tôi | ngân hàng + STK (`myAccount` tách dạng cũ "VCB 1903…") | Ngân hàng, STK, tên chủ TK |

Mã GD ngân hàng, Lời nhắn và TXID mỗi lệnh một giá trị nên không gợi ý.

### Điều khiển tự vẽ

**Không dùng ô chọn, lịch hay ô tháng mặc định của trình duyệt.**

- **Dropdown** (`enhanceSelect(sel, {search, mini})`). **Mọi `<select>` mới phải gọi hàm này.** Đang dùng cho: sàn, loại, trạng thái, hai ô ngân hàng (có ô tìm), loại của từng tệp (gọi lại sau mỗi `draw()`), bộ lọc sàn và loại (`mini`).
  - `<select>` gốc vẫn giữ giá trị trong form, ẩn bằng `opacity:0` (không `display:none`) để trình duyệt vẫn báo ô bắt buộc; chưa chọn thì viền đỏ `.dd.bad`.
  - Setter `value`/`selectedIndex` được ghi đè, nên gán bằng mã thì nút tự cập nhật; form reset cũng vẽ lại. Chọn mục thì phát `input` và `change`.
  - `<option>`: `data-sub` (chữ phụ), `data-alias` (từ khoá tìm thêm), `data-keep` (luôn hiện, cuối danh sách), `data-ph` (dòng "chưa chọn").
  - Tìm bằng `ddCompact` (bỏ dấu), xếp: trùng tên/viết tắt, bắt đầu bằng, chứa, khớp tên đầy đủ ("mb" ra MBBank trước Vietcombank).
  - Cuộn danh sách bằng `scrollTop`, không `scrollIntoView` (làm cả trang cuộn).
  - Tự mở lên trên khi phía dưới thiếu chỗ. Phím ↑ ↓ Home End Enter Esc.
- **Lịch ngày giờ** (`enhanceDateTime(form.thoi_gian)`): nút mở lịch tháng + ô giờ `HH:mm`.
  - Nút nhanh "Hôm nay", "Hôm qua", "Bây giờ"; tuần bắt đầu thứ Hai; ngày tương lai chữ xám.
  - Phím ← → ↑ ↓, PageUp/PageDown, Home, Enter, Esc.
  - Ô giờ chỉ nhận số, tự thêm `:`; rời ô thì `930` → `09:30`, `9` → `09:00`.
  - Ô gốc (`type=text`, `opacity:0`) giữ giá trị `YYYY-MM-DDTHH:mm` như `datetime-local`; giờ chưa hợp lệ thì rỗng. Ngày đang chọn giữ riêng trong biến `day`.
- **Chọn tháng** (`enhanceMonth($("#fMonth"), {marks})`): bảng 12 tháng, chuyển năm, nút "Mọi tháng", "Tháng này"; tháng có lệnh có chấm xanh. Giá trị `YYYY-MM` hoặc rỗng.
- Ô tick (`input[type=checkbox]`) phải đặt lại `appearance:auto` vì quy tắc chung cho `input` là `appearance:none`.
- Style tĩnh viết bằng class trong `<style>`, không viết `style="…"` trong HTML hay chuỗi JS. Chỉ giá trị tính lúc chạy (`--n` của `#stats`, ảnh nền tranh) mới gán bằng JS.
- CSP không cho ảnh `data:`: biểu tượng dùng `<svg>` nội tuyến hoặc gradient.

### Tranh nền: trung tâm TP.HCM buổi sáng sớm

- Nhìn từ bờ Thủ Thiêm: mặt trời mới lên bên trái, tia nắng; Bitexco, Landmark 81, Vietcombank, Saigon Centre bắt nắng; hàng cây Bạch Đằng; cầu Ba Son; sông lấp lánh có tàu du lịch và thuyền gỗ; ba máy bay có vệt khói, đàn chim; bờ cỏ có cây, dừa, hoa giấy.
- **Cờ đỏ sao vàng** (`vnflag()`, `flagpole()`; đỏ `#da251d`, sao `#ffcd00`): mái vài toà nhà, hàng cờ bờ Bạch Đằng, chóp Landmark 81, hai cột đèn, tàu thuyền, cột cờ lớn bên phải. Cờ ở chóp L81, cột đèn và cột cờ lớn có hiệu ứng bay (`flutter`).
- Vẽ theo cách tranh hồ của The Actionary: nét bút chì màu (bộ lọc `wob`/`wobS`), gạch bóng bằng `pattern`, chia lớp `.fl-sky`, `.fl-city`, `.fl-mist`, `.fl-front`. Các lớp trôi nhẹ và trượt khi cuộn (`animation-timeline: scroll()`), lớp gần trượt nhiều hơn. Bật "giảm chuyển động" thì đứng yên.
- **Sinh bằng `python3 design/build_morning.py`, không sửa tay.** Script thay phần giữa `BG:START` / `BG:END` (CSS cuối `<style>`; khối `#bg` và `<script>` riêng đầu `<body>`), và ghi `design/morning-preview.svg`. `design/build_night.py` là bản đêm cũ; chạy nó thì phải đổi chữ hero sang màu sáng.
- SVG nằm trong chuỗi `BG_ART`, gắn làm `background-image` qua URL `blob:` (CSP chỉ cho ảnh `blob:`).
- Trên MacBook 16:10, thẻ trắng che gần hết mặt sông, nên hình chuyển động dễ thấy nhất đặt ở vùng trời (máy bay).
- Chữ hero màu tối, có quầng sáng (`text-shadow`).

### Font

- **IBM Plex Sans nhúng sẵn**: 9 khối `@font-face` đầu `<style>` (cỡ 400, 500, 600 × Latin, Latin mở rộng, tiếng Việt), woff2 base64, kèm `unicode-range`. Khoảng 230 KB. Nguồn Google Fonts (tải 15/11/2026), giấy phép SIL OFL 1.1.
- Cần cỡ khác thì tải đúng cỡ đó; không dùng cỡ giả lập của trình duyệt.
- **Không lấy font từ bộ nhớ đệm của ứng dụng khác** (Binance, Notion…).
- IBM Plex Mono (mã hash) không nhúng; máy không có thì dùng font mono hệ thống.

### Văn phong

Chủ sổ muốn ít chữ.
- Nhãn, gợi ý, thông báo ngắn; viết tắt `NH` ở chỗ hẹp. Placeholder viết hoa chữ đầu.
- Không thêm đoạn giải thích dài lên giao diện. Giải thích thuộc về tài liệu này hoặc mục "Cấu trúc thư mục sổ".

## Bảo mật

- **CSP** trong `<head>`: `default-src 'none'`; chỉ script/style nội tuyến, ảnh/video/iframe từ `blob:`, font từ `data:`. Cần nguồn mới thì mở đúng directive đó, không nới `default-src`.
- **Chặn công thức Excel**: `noFormula()` thêm `'` vào đầu ô chữ bắt đầu bằng `= + - @`, tab, CR. Áp dụng trong `readForm` (mọi dòng thêm/sửa), trừ cột số (`NUM_KEYS`). Dòng cũ chưa sửa giữ nguyên.
- Đường dẫn chứng cứ từ CSV không thoát ra ngoài thư mục sổ (`getDirectoryHandle("..")` bị từ chối).
- Hạn chế đã biết: chuỗi hash không có khoá bí mật và chính trang tính lại chuỗi khi sửa/xoá. Thứ có giá trị chứng cứ là SHA-256 từng tệp, giữ nguyên qua mọi lần sửa.

## Kiểm thử

Test plan, cách chạy và kết quả gần nhất: `docs/test-plan.md`. Chạy cả hai lệnh trước khi giao:

```bash
node --test tests/          # unit test các hàm thuần (node:test, không cài gói)
python3 tests/e2e.py        # toàn luồng trên OPFS bằng Python Playwright (Chromium headless), ~30 giây
```

- `tests/load.js` nạp phần thuần của `<script>` chính vào `node:vm` (từ đầu đến hết khối "Tiện ích", cộng vài hàm theo tên trong `PURE_EXTRA`). Thêm hàm thuần ở khối sau mà muốn test thì thêm tên vào đó. Đổi tiêu đề khối "Thư mục sổ và tệp" thì sửa `load.js`.
- `tests/unit.test.js` có **giá trị hash cố định** của một dòng mẫu và kết quả cũ của `safeName`, `EV_CATS`. Test đó trượt nghĩa là sổ cũ sẽ hỏng: sửa mã, đừng sửa test.
- `tests/harness.js` (`window.T`) là "backend giả": OPFS thay thư mục sổ, tệp thử (PNG, WebM, PDF, tệp lớn), thả tệp, điền form, **giả lỗi** (`T.failWrites(tên)`, `T.failOpen(tên, lỗi)`), sổ mẫu cố định `T.seed()`.
- `tests/snapshot.py` chụp chữ của mọi vùng hiển thị qua 38 trạng thái để so trước/sau refactor (`--diff`).
- `SO_PAGE=<file khác> python3 tests/e2e.py` chạy test trên một bản khác của trang (ví dụ bản cũ, để chắc kịch bản mới bắt được lỗi).
- Playwright không cần server: trang được trả cho `http://localhost:8765/` bằng `route` (OPFS cần `localhost`). `page.wait_for_function` bị CSP của trang chặn (dùng eval); dùng `Ctx.wait()` (hỏi lại bằng `evaluate`).
- OPFS của trình duyệt không bền: thấy sổ thử mất giữa các lần tải lại thì dựng lại, đừng vội kết luận là lỗi của trang.
- **Thư mục project đang chứa sổ thật** (`so-chung-cu-p2p.csv`, `chung-cu/`, `thung-rac/`). Test không bao giờ ghi vào đó. Muốn kiểm sổ thật thì chỉ đọc (xem test plan).

**Kịch bản cần pass trước khi giao**:
- Thêm lệnh kèm ảnh và video lớn (≥ 80 MB); tệp nằm đúng thư mục loại.
- Sửa lệnh: đổi tháng, đổi loại một tệp, bỏ một tệp, thêm một tệp. Tệp sang thư mục mới, thư mục cũ rỗng bị dọn, tệp bỏ nằm trong `thung-rac`, chuỗi hash sạch.
- Xoá lệnh: tệp vào `thung-rac`, thư mục lệnh bị dọn.
- Trùng `san` + `ma_lenh` bị chặn khi thêm và khi sửa.
- Sổ cũ (nhãn loại cũ, tệp nằm phẳng, dòng `Bổ sung chứng cứ`) mở ra sạch; sửa thì tệp được sắp lại và dòng bổ sung được gộp.
- Sửa nội dung một tệp rồi đổi loại nó: kiểm tra toàn vẹn vẫn báo "1 tệp bị sửa".
- Sửa 1 byte một tệp, xoá một tệp, sửa một số tiền trong CSV: báo đúng 1 dòng bị sửa, 1 tệp mất, 1 tệp bị sửa.
- Video H.264 thật phát được trong hộp xem (`readyState` = 4). Chromium của Playwright không có H.264: kịch bản `h264` dùng Google Chrome (`channel="chrome"`) và ghi MP4 bằng `MediaRecorder` với `video/mp4;codecs=avc1`.
- Không `pageerror`, không vi phạm CSP (`securitypolicyviolation`). Ảnh, video, PDF hiện trong hộp xem.
- Bảng và Tổng quan không tràn ngang ở cửa sổ 1130px với mã lệnh 14 số và tổng tiền hàng chục tỷ.

**Mẹo tự động hoá**:
- Thả tệp: `DragEvent("drop", {dataTransfer, bubbles:true})` lên `#evPickerMain .evcat:nth-child(k) .drop` (k theo thứ tự `EV_CATS`). Tệp thử tạo bằng canvas → PNG hoặc `MediaRecorder` → WebM.
- Sau `form.reset()` chờ một nhịp (`setTimeout`) trước `requestSubmit()`, vì ô thời gian được điền lại bất đồng bộ.
- Đặt thời gian: `form.thoi_gian.value = "2026-10-05T08:15"`. Gõ ô giờ: `InputEvent("input", {inputType:"insertText", data})` từng ký tự lên `.dt-time`. Lịch và bảng tháng nhận `mousedown`, không nhận `click`.
- Ô ngân hàng bắt buộc là `<select>`: gán giá trị cho `<select>` hoặc gọi `syncBanks()` sau khi gán ô chữ.
- Lệnh không có tệp thì trang hỏi `confirm()`; tự động hoá phải thả ít nhất một tệp.
- Ảnh chụp màn hình có thể chậm một nhịp (nhất là khi giả lập cỡ màn hình): kiểm tra bằng DOM, hoặc chụp lại.
- Sự kiện `close` của `<dialog>` đến ở nhịp sau, trễ hơn khi hộp có video: chờ điều kiện (`c.wait("urls.length === 0")`), đừng chờ một khoảng cố định.
- Trên macOS, chọn hết trong ô là `Meta+A`, không phải `Control+A`; xoá ô bằng `page.fill(sel, "")`.

## Bối cảnh pháp lý (để thiết kế đúng, không phải tư vấn pháp lý)

- **Nghị quyết 05/2025/NQ-CP** (hiệu lực 9/9/2025): thí điểm thị trường tài sản mã hoá 5 năm, giao dịch phải qua tổ chức được Bộ Tài chính cấp phép. Sổ giúp giải trình nhưng không làm giao dịch trên sàn nước ngoài trở thành hợp lệ.
- **Thuế**: Thông tư 32/2026/TT-BTC (hiệu lực 27/3/2026) và Luật Thuế TNCN sửa đổi (hiệu lực 1/7/2026): 0,1% trên giá trị từng lần chuyển nhượng; Thông tư 41/2026/TT-BTC hướng dẫn kê khai.
  - Chủ sổ cho biết (15/11/2026) thực tế **chưa thu** với giao dịch trên sàn nước ngoài.
  - **Đã bỏ hẳn tính thuế khỏi trang** (15/11/2026, "sau này khi cần sẽ code lại"). Khi làm lại: tính lúc hiển thị từ `tong_vnd` của lệnh `BÁN` + `Hoàn thành`, không đọc cột `thue_tncn` cũ, không trừ thuế vào số tiền của lệnh.
- **Nghị định 284/2026** (theo báo chí, hiệu lực 1/9/2026, chưa đối chiếu văn bản gốc): phạt 30–50 triệu đồng nếu nhà đầu tư trong nước giao dịch không qua tổ chức được cấp phép; chưa rõ có áp cho P2P trên sàn nước ngoài. Sổ vừa là hồ sơ giải trình, vừa có thể là bằng chứng giao dịch ngoài sàn được cấp phép. Không đưa tư vấn pháp lý lên giao diện.
- **Không có mẫu bắt buộc cho cá nhân lưu hồ sơ P2P** (tra cứu 15/11/2026). Nghĩa vụ lưu 10 năm (Thông tư 165/2026/TT-BTC) là của tổ chức cung cấp dịch vụ. Sổ thiết kế theo những gì ngân hàng và công an thường yêu cầu.
- **Rủi ro chính là tài khoản bị phong toả** vì dòng tiền của đối tác. Hồ sơ giải trình thường gồm: sao kê, lịch sử lệnh, mã lệnh, TXID và địa chỉ ví, tin nhắn, tài khoản đối tác, chứng từ nguồn tiền. Các trường của sổ theo danh sách này.
- Sổ chứa dữ liệu cá nhân của đối tác và chỉ lưu trên máy người dùng. Khuyến nghị mã hoá ổ đĩa (BitLocker, FileVault, VeraCrypt).

## Việc tiếp theo (chưa làm)

1. **Nhập hàng loạt từ file xuất của sàn** (Binance, OKX, CSV/XLSX). Cần file mẫu thật để ánh xạ cột. Dòng nhập phải qua `appendRow()` và bỏ qua mã lệnh đã có.
2. **Nhập sao kê ngân hàng và đối soát**: khớp `tong_vnd`, thời gian, `ma_gd_nh`; báo lệnh không có dòng sao kê khớp và ngược lại.
3. **Xuất hồ sơ giải trình**: trang in được (Ctrl+P ra PDF) cho một lệnh hoặc một kỳ: thông tin lệnh, danh sách chứng cứ, hash, ảnh thu nhỏ.
4. ~~Sao lưu nhanh~~: không làm, chủ sổ tự sao lưu thư mục (15/11/2026).
5. (Có thể) Cảnh báo nhẹ "TK đối tác mới" khi thương nhân đã có trong sổ dùng STK chưa từng thấy. Đã đề xuất 16/11/2026, chủ sổ chưa chọn làm.
