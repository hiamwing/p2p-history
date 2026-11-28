# Test plan: Sổ chứng cứ P2P

Cập nhật lần cuối: 28/11/2026.

Trang là một file `so-chung-cu-p2p.html`, không có backend. Thứ đóng vai "backend" là thư mục sổ, đọc ghi qua File System Access API. Khi test, thư mục đó được thay bằng **OPFS** (`navigator.storage.getDirectory()`). OPFS dùng cùng API với handle mà `showDirectoryPicker` trả về, nên mọi luồng đọc/ghi chạy y như trên máy chủ sổ, mà không chạm vào sổ thật.

## Cách chạy

| Tầng | Lệnh | Cần |
|---|---|---|
| 1. Unit | `node --test tests/` | Node ≥ 18 |
| 2 + 3. Giao diện, toàn luồng | `python3 tests/e2e.py` (hoặc `python3 tests/e2e.py add edit`, `--headed`) | Python Playwright + Chromium (`pip install playwright && playwright install chromium`) |
| H.264 | nằm trong `tests/e2e.py` (kịch bản `h264`) | Google Chrome cài trên máy; không có thì kịch bản tự bỏ qua |
| So trước/sau refactor | `python3 tests/snapshot.py truoc.json` → sửa mã → `python3 tests/snapshot.py sau.json` → `python3 tests/snapshot.py --diff truoc.json sau.json` | như trên |

Không cần server. Playwright tự trả trang cho `http://localhost:8765/` (OPFS cần `localhost`). Muốn thử một bản khác của trang: `SO_PAGE=/đường/dẫn/ban-cu.html python3 tests/e2e.py`.

## Các tệp test

| Tệp | Vai trò |
|---|---|
| `tests/load.js` | Đọc `<script>` chính của trang, nạp phần thuần (SHA-256, hằng số, CSV, chuỗi hash, tiện ích) và vài hàm theo tên (`orderFolder`, `groupEvidence`, `flagsOf`, `myAccount`, `kindOf`…) vào `node:vm`. Không sửa trang. |
| `tests/unit.test.js` | Unit test (`node:test`). |
| `tests/harness.js` | Công cụ nạp vào trang khi test (`window.T`): xoá/liệt kê/đọc/ghi OPFS, tạo tệp thử (PNG từ canvas, WebM từ `MediaRecorder`, PDF tối thiểu, tệp lớn), thả tệp vào ô loại, điền form, gửi form và chờ ghi xong, **giả lỗi** (`failWrites`, `failOpen`), và **sổ mẫu cố định** `T.seed()`. |
| `tests/e2e.py` | Các kịch bản toàn luồng. Theo dõi `pageerror`, lỗi console, vi phạm CSP (`securitypolicyviolation`), và mọi request ra ngoài `localhost`/`blob:`/`data:`. |
| `tests/snapshot.py` | Chụp chữ của mọi vùng hiển thị qua 38 trạng thái (bộ lọc, sắp xếp, hộp chi tiết, hộp xem, form sửa, gợi ý, dropdown ngân hàng, thêm/sửa/xoá, sổ bị sửa ngoài, trình duyệt không hỗ trợ). Thời điểm thay đổi theo lần chạy được thay bằng `<lúc>`. |

### Sổ mẫu `T.seed()`

5 lệnh, 6 tệp. Bao trùm các ca biên:

- mã lệnh Binance 14 số;
- tổng gần 10 tỷ, số lẻ `0.5`, phí `0.1`;
- Binance và OKX; MUA và BÁN; Hoàn thành, Khiếu nại, Đã huỷ;
- ba tháng (09, 10, 11/2026), có lệnh lúc 23:59;
- chuỗi có `<b>`, `<i>`, ngoặc kép, dấu phẩy và xuống dòng trong ô;
- dòng cũ có `ten_thuc_te` khác tên KYC (Bên thứ ba), có TXID;
- lệnh không có tệp, thiếu mã GD, thiếu chứng từ NH;
- một thương nhân dùng hai tài khoản.

## Tầng 1: unit test (29 ca)

- **SHA-256**: so với `node:crypto` ở độ dài 0, 1, 55, 56, 57, 63, 64, 65, 119, 120, 121, 127, 128, 1000, 1e6+3, mỗi độ dài với nhiều cỡ chunk. Chuỗi UTF-8 có tiếng Việt và emoji.
- **Tương thích ngược**: `canonical` và `rowHash` của một dòng mẫu khớp giá trị cố định (tính bằng phiên bản 16/11/2026). `GENESIS`, `SEP` không đổi. Thêm cột rỗng không đổi hash. Danh sách `label`/`dir` của `EV_CATS` không đổi. `safeName` giữ kết quả cũ.
- **Chuỗi hash**: sổ sạch; sửa một ô thì chỉ đúng dòng đó hỏng; xoá dòng giữa sổ.
- **CSV**: ngoặc kép, dấu phẩy, xuống dòng trong ô, BOM, CRLF; đọc tiêu đề bằng nhãn hoặc key; bỏ cột lạ và dòng trống; thiếu cột bắt buộc thì báo lỗi; key và nhãn trong `COLS` không trùng.
- **Số**: `num`, `parseAmount` (kiểu Việt Nam, số dán kiểu Anh, ca sai), `fmtInput` (đi một vòng với `parseAmount`), `liveFormat` (con trỏ, số 0 đầu, số âm, nhiều dấu phẩy).
- **Chuỗi**: `normName`, `safeName`, `safeFileName` (giữ đuôi, không cắt đôi emoji), `noFormula`, `fmtTime`, `html`, `exTag`, `fmtSize`, `fmtVND`, `fmtNum`, `nowStamp`.
- **Danh mục**: `catOf` với nhãn cũ và nhãn lạ, `isPayProof`, `bankKey` (viết tắt, tên cũ, chữ thường, khoảng trắng), tên ngắn ngân hàng không trùng.
- **Hàm nghiệp vụ thuần**: `orderFolder`, `myAccount`, `kindOf`, `evList`, `groupEvidence` (gộp dòng bổ sung), `flagsOf` (mọi cảnh báo nặng/nhẹ, ngưỡng lệch tổng, dòng bổ sung, tên chỉ khác dấu).

## Tầng 2: giao diện khi chưa mở sổ

Kịch bản `boot`, và các phần không có dữ liệu trong `layout`.

- Banner "Chọn thư mục sổ", form bị khoá, nhãn sổ ẩn, bảng nhắc chọn thư mục.
- Phím `1`/`2` đổi trang, banner đi theo trang đang xem, trang được nhớ qua lần tải lại.
- Trình duyệt không có `showDirectoryPicker`: banner yêu cầu Chrome/Edge, nút chọn thư mục bị khoá.
- Không `pageerror`, không vi phạm CSP, không request ra ngoài.
- Bề ngang 375px (điện thoại), 768px (máy tính bảng), 1130px: trang không cuộn ngang.

## Tầng 3: luồng có dữ liệu (trên OPFS)

| Kịch bản | Nội dung chính |
|---|---|
| `add` | **Thao tác thật** (click, gõ phím): chọn sàn bằng dropdown; lịch "Hôm qua" và gõ giờ `930` → `09:30`; ô số định dạng khi gõ, tự tính tổng, phím `.` thành dấu phẩy; tìm ngân hàng "vcb", "mb", "tcb"; thả tệp vào đúng ô loại; bấm Thêm. Kiểm tra: CSV lưu số chuẩn JS, thời gian dạng lưu, tên ngắn ngân hàng; tệp đúng thư mục loại; có `_danh-sach-chung-cu.txt` chứa SHA-256; toast; form xoá trắng về mặc định. Gợi ý thương nhân và STK của tôi (gõ, ↓, Enter). **Ca biên và ca lỗi**: trùng sàn + mã lệnh; ngân hàng bắt buộc chưa chọn (viền đỏ); Đã huỷ thì mã GD/lời nhắn không bắt buộc; số lượng 0; không có tệp (hỏi xác nhận, huỷ thì không thêm). |
| `big` | Tệp 85 MB: kích thước và SHA-256 khớp bản gốc (khoảng 1,4 giây). |
| `edit` | Trùng mã khi sửa. Sửa bằng giao diện: đổi tháng, đổi loại một tệp qua dropdown của tệp, bỏ một tệp, thêm một tệp. Tệp sang thư mục mới, thư mục tháng cũ bị dọn, tệp bỏ nằm trong `thung-rac/<lúc> Binance_E1/khac/`, giữ `ghi_luc` và chuỗi số cũ, kiểm tra toàn vẹn sạch. Huỷ sửa. Xoá lệnh: dòng mất, thư mục được dọn, tệp vào `thung-rac`, kiểm tra sạch. |
| `tamper` | Sửa 1 byte một tệp, xoá một tệp, sửa một số tiền trong CSV: báo đúng 1 dòng bị sửa, 1 tệp mất, 1 tệp bị sửa; cảnh báo nằm đúng dòng; hàng tô đỏ; số đỏ trên tab. Sửa lệnh khi sổ có dòng bị sửa ngoài thì hỏi xác nhận. Tệp bị sửa rồi đổi loại: vẫn báo "1 tệp bị sửa". Hộp xem có nhãn Mất tệp / Khớp hash. |
| `old` | Sổ cũ: nhãn loại cũ, tệp nằm phẳng, dòng `Bổ sung chứng cứ`, `tk_cua_toi = "VCB 1903 5555"`, thiếu các cột mới, có `thue_tncn`. Mở ra sạch, kiểm tra toàn vẹn sạch. Bấm Sửa: tách được ngân hàng/STK, tệp vào đúng ô loại; lưu thì tệp được sắp vào thư mục loại, dòng bổ sung được gộp, giữ `ten_thuc_te`, bỏ `thue_tncn`, kiểm tra sạch. |
| `failure` | **Giả lỗi**: ghi CSV lỗi khi thêm (báo lỗi kèm gợi ý Excel, `rows` không đổi, tệp vừa chép bị xoá, biểu tượng sổ đỏ) và khi sửa (tệp cũ giữ nguyên, bản chép bị xoá). Mở sổ bị lỗi khác `NotFoundError`: báo lỗi, không ghi đè. Thư mục có `chung-cu/` mà mất CSV: hỏi trước, từ chối thì không tạo. CSV sai mẫu: báo thiếu cột, không ghi đè. |
| `view` | Hộp chi tiết (đơn vị, TXID, "—"), khoá cuộn trang, Esc. Hộp xem: 4 ảnh, 1 PDF, video WebM phát được (`readyState` 4), tệp khác có nút tải, nhóm theo loại đúng thứ tự, tiêu đề loại dính khi cuộn. Kéo chọn chữ ra ngoài không đóng hộp; bấm vùng tối thì đóng và thu hồi URL `blob:`. Đóng rồi mở lại ngay cho lệnh khác. |
| `table` | Sắp xếp (mặc định, đảo chiều, cột `#`, về mặc định sau khi tải lại); tìm chữ bỏ dấu; lọc sàn, loại, tháng (bảng tháng có chấm), có cảnh báo; XSS trong bảng và hộp chi tiết; cảnh báo dư gộp "+N"; Tổng quan; số đỏ trên tab. |
| `reopen` | Handle nhớ trong IndexedDB; tải lại thì có nút "Mở lại sổ" nhấp nháy; bấm thì "Đang kết nối…" rồi mở được sổ. |
| `layout` | Cửa sổ 1130px, 768px, 375px với 17 lệnh, mã 14 số, tổng ~99 tỷ: trang không cuộn ngang, bảng không tràn ngang (1130px), số Tổng quan không bị cắt, danh sách ngân hàng và hộp chi tiết nằm trong màn hình. |
| `h264` | Video H.264 thật (MP4 `avc1`, ghi bằng `MediaRecorder` của Chrome) phát được trong hộp xem. |

## Kết quả 28/11/2026

| Tầng | Kết quả |
|---|---|
| 1. Unit | **29/29 đạt** |
| 2 + 3. Giao diện, toàn luồng | **152/152 đạt** (kể cả `h264` trên Google Chrome) |
| So trước/sau refactor | 38/38 vùng giống hệt. Computed style của mọi phần tử đã chuyển từ `style=""` sang class giống hệt; chỉ khác đệm ngang ô bảng (8 → 7px, cố ý, xem bên dưới). |
| Sổ thật trong thư mục project | Kiểm tra chỉ đọc bằng mã mới (`tests/load.js` + `node:crypto`): 3 dòng, chuỗi hash sạch, 19 tệp, không mất, không sửa. |

### Lỗi tìm thấy và đã sửa

1. **Bảng tràn ngang ở 1130px** (có từ trước). Lệnh "Đã huỷ" + mã 14 số + tổng hàng chục tỷ + 2 cảnh báo làm bảng rộng 1020px trong khung 1013px. Sửa: đệm ngang ô bảng 8 → 7px (dư 9px). Bản cũ trượt kịch bản `layout`, bản mới đạt.
2. **Hộp xem chứng cứ bị xoá trắng khi đóng rồi mở lại ngay** (có từ trước). Sự kiện `close` của `<dialog>` đến ở nhịp sau, trễ hơn khi hộp có video, nên có thể xoá hộp vừa mở cho lệnh khác. Vòng nạp tệp của lần mở cũ cũng chạy tiếp vào hộp mới. Sửa: bỏ qua dọn dẹp nếu hộp đã mở lại; mỗi lần mở có số thứ tự `viewSeq`, vòng cũ thì dừng. Bản cũ trượt kịch bản `view`, bản mới đạt.
3. Khi ghi CSV hoặc danh sách chứng cứ bị lỗi giữa chừng, tệp tạm của `createWritable()` không được `abort()`. Nay `writeText` luôn `abort()` khi lỗi, như khi chép tệp.

### Hạn chế đã biết, chưa sửa

- `fmtInput` với số ≥ 1e21 ra dạng mũ (`"1e+21"`), vì JS viết số đó như vậy. Ngoài phạm vi thực tế (10²¹ VND).
- Ô tìm chữ bỏ thẻ HTML thành chữ khi so (`"TRẦN THỊ <i>C</i>"` thành `TRAN THI I C I`). Chỉ xảy ra với dữ liệu có thẻ HTML.

### Chưa kiểm được

- **Thư mục thật qua `showDirectoryPicker`** và **hộp hỏi quyền** của trình duyệt: Playwright không bấm được hộp chọn thư mục của hệ điều hành. OPFS dùng cùng API, nhưng quyền (`queryPermission`/`requestPermission`) chỉ thử được bằng tay.
- **Edge** và **Windows** (thanh cuộn chiếm chỗ, ổ NTFS, tệp CSV đang mở trong Excel bị khoá): chưa chạy. Kịch bản `failure` chỉ giả lỗi khoá tệp.
- **Video HEVC từ iPhone** (nhánh "trình duyệt không phát được"): không có tệp mẫu.
- **Hiệu ứng chuyển động** (logo, nút kết nối, tranh nền, `prefers-reduced-motion`): chỉ xem bằng mắt, không có kịch bản.

## Thử bằng tay trước khi giao (thư mục thật)

1. Mở `so-chung-cu-p2p.html` bằng nhấp đúp trong Chrome, chọn một thư mục trống, cho phép quyền. Thêm một lệnh kèm ảnh.
2. Tải lại trang, bấm "Mở lại sổ", cho phép quyền.
3. Mở `so-chung-cu-p2p.csv` bằng Excel, giữ mở, rồi thử thêm lệnh: trang phải báo lỗi kèm gợi ý Excel, sổ không đổi.
4. Làm lại các bước trên với Edge (Windows nếu có).
