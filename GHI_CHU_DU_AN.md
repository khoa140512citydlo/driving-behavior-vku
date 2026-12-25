# Driving Behavior V2

**Phân tích chuỗi thời gian cảm biến điện thoại để nhận dạng sự kiện lái xe và dự báo ngắn hạn tín hiệu chuyển động**

Tại mốc đang xem, liệu người lái đang phanh? Sau một giây, gia tốc X của điện thoại là bao nhiêu? Website cho phép đối chiếu cả hai câu trả lời trên một chuyến đi. Dữ liệu và dự đoán được tính trước. Máy chủ chỉ phục vụ tệp trên chính máy người dùng.

## V2.4 · Bản dùng để bảo vệ

[Mở 7 màn trình bày](http://127.0.0.1:8774/#story) · [Kịch bản 5 phút](HUONG_DAN_BAO_VE_V24.md) · [Bản HTML mở trực tiếp](TRINH_BAY_V24.html) · Gói đầy đủ

**[So sánh mô hình](http://127.0.0.1:8774/#models)** mở hai bảng xếp hạng nhận dạng và dự báo. Nút cùng tên ở đầu bài trình bày cũng dùng được khi mở tệp HTML trực tiếp. Chọn **Biểu đồ**, **Bảng số liệu** hoặc **Cách đọc**. Dùng ← và → để đổi mốc dự báo, bấm mũi tên góc trên trái để trở về đúng bước.

Nhấp đúp **MO_TRINH_BAY.cmd** để mở website trên Windows có Python 3.9 trở lên. Nếu dùng máy khác, giải nén toàn bộ gói trước. Có thể mở riêng **TRINH_BAY_V24.html** khi thiếu Python hoặc mất mạng. Tệp này chứa 7 màn và các ví dụ tương tác. Lời dẫn và câu hỏi ôn tập nằm trong kịch bản riêng.

Dùng **←** và **→** để đi qua 10 bước. Ở màn 4, cho xem một lần phanh và **Ví dụ sai**. Ở màn 5, đọc dự báo trước khi bấm **Xem số đo thực tế**. Trong bản đầy đủ, **Mục lục** có thêm bài rút gọn. Chọn **Xem chi tiết** hoặc [Nghiên cứu](http://127.0.0.1:8774/#overview) để đối chiếu kết quả rồi **Về bài trình bày** để tiếp tục.

Các ví dụ phát lại từ chuyến 46680 thuộc Q-Motion V1. Mô hình và điểm đánh giá giữ nguyên từ V2.3. Xem [cách dựng và kiểm tra](website/README.md).

## V2.3 · Bản dự phòng

[Mở bài trình bày 3 phút](http://127.0.0.1:8773/#brief) · [Kết quả GRU và XGBoost](http://127.0.0.1:8773/#study) · [Kịch bản và câu hỏi](HUONG_DAN_BAO_VE_V23.md) · Gói ngoại tuyến

Nhấp đúp **MO_DU_AN.cmd**. Khi mang sang máy khác, giải nén toàn bộ ZIP trước. Nếu thiếu Python, mở **TRINH_BAY_NHANH.html** trong thư mục giải nén. Bài chính có 5 màn và lộ trình rút gọn 90 giây. **Nội dung** mở thêm bài chi tiết hoặc kết quả thăm dò.

Website có thêm dự báo GRU trên 80 chuyến, phân tích từng đoạn báo tăng tốc không khớp, so sánh XGB-hold và điều chỉnh ngưỡng ET-hold. Các thử nghiệm bổ sung dùng lại 5 người ở bộ dữ liệu cũ. Đọc [phương pháp và cách kiểm tra](PROTOCOL_23.md) trước khi diễn giải các chênh lệch nhỏ.

## V2.2 · Bản dự phòng đã lưu

Phần dưới mô tả bản cũ. Để dựng lại đúng V2.2, dùng bản sao mã trong `results/v22/source_v22.zip` và môi trường tương ứng ở thư mục riêng. Mã web hiện tại dựng V2.4 vào `website/dist24`.

[Mở bài trình bày](http://127.0.0.1:8772/#present) · [Luyện bảo vệ trong 3 phút hoặc 90 giây](HUONG_DAN_BAO_VE_V22.md) · Gói ngoại tuyến · [Kiểm chứng độc lập](results/v22/verification.json) · [Nhật ký](STATUS.md)

Giải nén ZIP vào thư mục trống hoặc dùng ngay thư mục V2 đã dựng. Trong PowerShell tại đó, chạy một lệnh và giữ cửa sổ mở. Máy trình chiếu cần Python 3.11 trong PATH và trình duyệt. Không cần tải dữ liệu hay huấn luyện.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start_website.ps1
```

Mở [Tổng quan](http://127.0.0.1:8772/) để bắt đầu lại hoặc chọn [Phát lại](http://127.0.0.1:8772/#replay), [So sánh](http://127.0.0.1:8772/#compare), [Thí nghiệm](http://127.0.0.1:8772/#lab). Chỉ phục vụ trên máy cục bộ. Nếu đã dùng cổng này, thêm `-Port 8773` và mở đúng cổng mới. Nhấn Ctrl+C để dừng máy chủ.

**Tái lập V2.2 trên thư mục nghiên cứu hiện có.** Giữ môi trường Python, các gói trong `website/node_modules`, Chrome hoặc Edge, kết quả `qmv1`, `qm21`, các bảng dẫn xuất, hai ZIP cũ và 82 tệp dữ liệu web gốc theo [danh sách mã băm](results/v22/before.json). Trong thư mục V2 chạy

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run_v22.ps1 -Package
```

Lệnh xuất riêng `v22.json`, chạy pytest, dựng trang, thử Chrome hoặc Edge, xác minh ZIP, giải nén sạch và chạy lại trên cổng tạm. Xem lệnh, mã thoát và thời gian trong `results/v22/runs/<id>/run.json`. Ảnh nằm trong `website/evidence/v22/<id>/app` và `unpacked`. Bỏ `-Package` nếu chỉ kiểm tra phần mềm. Một bản đã xuất chỉ được kiểm tra lại, nếu thay đổi nội dung thì dùng thêm `-Revision 2` hoặc một số chưa dùng để tạo tệp riêng.

**Phạm vi.** V2.2 sử dụng kết quả cũ đã khóa. Phần tái lập V2/V2.1 bên dưới lưu giao thức gốc và chỉ dành cho bản sao nghiên cứu độc lập. Không chạy lệnh xuất cũ vào thư mục này vì có thể thay đổi dữ liệu và ZIP dùng để đối chiếu.

## Thí nghiệm của V2.1 trên cùng bộ dữ liệu

**[Mở Thí nghiệm](http://127.0.0.1:8772/#lab)** · Gói trình diễn V2.1 · Mã nguồn V2.1 · [Notebook thứ hai](notebooks/02_Su_kien_va_do_phu.ipynb) · [Giao thức bổ sung](PROTOCOL_21.md)

Trang thứ tám đối chiếu bốn bộ nhận dạng trên 226 sự kiện, cho phép lọc theo tài xế, lớp và kết quả, chọn mô hình đối chứng rồi mở đúng thời điểm trong **Phát lại**. Tại **Dải dự báo** có thể đổi chuyến và chân trời để xem tỷ lệ quan sát nằm trong dải. Dữ liệu bổ sung ở `results/qm21` được kiểm tra với mã gốc `qmv1`. Cả hai dùng chung năm tài xế, nên V2.1 là đánh giá thăm dò sau khi đã xem kết quả V2.

| Mô hình | Macro-F1 sự kiện trung bình đều năm người | Ghép đúng trên 226 | Báo sai trên giờ đủ điều kiện chấm |
|---|---:|---:|---:|
| Random Forest | 0,1762 | 45 | 75,86 |
| Logistic Regression | 0,1771 | 96 | 481,20 |
| Extra Trees (ET) | 0,3270 | 103 | 204,69 |
| Extra Trees giữ trạng thái (ET-hold) | 0,4270 | 119 | 133,32 |

ET-hold giúp phát hiện thêm sự kiện, đồng thời báo sai nhiều hơn RF. [Bảng đối chiếu từng sự kiện](results/qm21/pairs.csv) cho biết lần nào được thêm hoặc mất khi đổi mô hình. Ở mốc 1 giây, dải sai số thực nghiệm của LSTM sáu kênh seed 42 phủ 89,10% mốc gộp và chỉ 47,10% mốc có nhãn phanh ở đích. Hai ví dụ về ranh giới · Độ phủ · [Giải thích các giới hạn](LEARNING_LOG.md).

**Tái lập V2.1** từ thư mục gốc sau khi đã có lần chạy đầy đủ tên `qmv1` và môi trường đã cài. Lệnh dưới đây kiểm chứng đầu vào, tái sử dụng checkpoint hợp lệ hoặc huấn luyện khi chưa có, đánh giá, dựng web, chạy cả hai bộ kiểm thử và tạo hai bản ZIP. Không cần lệnh này để mở website đã đóng gói.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run_upgrade.ps1 -Package
```

Trên máy mới, giải nén mã nguồn V2.1 và chạy `setup.ps1`, sau đó chạy `run_pipeline.ps1 -RunId qmv1` và cuối cùng `run_upgrade.ps1 -Package` trong thư mục đã giải nén. Với máy chỉ trình chiếu, giải nén gói ngoại tuyến V2.1, mở PowerShell ở đó và chạy `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start_website.ps1`. Lệnh khởi động dùng chung cho cả hai phiên bản.

## Kết quả chính của V2 trước khi mở rộng

Lần chạy chính `qmv1` có 5 lượt đánh giá chéo theo tài xế. Mỗi lượt có ba người để học, một người chọn cấu hình, một người chỉ để kiểm thử. Mỗi tài xế được kiểm thử một lần. Không có cửa sổ vượt phiên. [Bảng chia](results/qmv1/audit/split.csv) · [Quy tắc đã chốt](PROTOCOL.md) · Khóa trước kiểm thử.

**Dự báo.** RMSE tính bằng m/s², thấp hơn là tốt hơn. Bảng lấy trung bình đều giữa người. Với LSTM tính điểm riêng từng seed 42, 43, 44 rồi lấy trung bình. Hàng cuối cho biết số mốc cho mỗi mô hình và seed, các mốc liên tiếp có thể chồng lấn.

| Mô hình | 0,5 s | 1 s | 2 s |
|---|---:|---:|---:|
| Giữ giá trị cuối | 0,5160 | 0,7020 | 0,9137 |
| AR | 0,4887 | 0,6433 | 0,7799 |
| ARIMA | 0,5101 | 0,6752 | 0,8195 |
| LSTM một kênh | 0,4995 | 0,6372 | 0,7684 |
| LSTM sáu kênh | 0,4814 | 0,6186 | 0,7483 |
| Mốc hợp lệ | 470.180 | 469.780 | 468.980 |

Khi gộp mọi mốc, AR có RMSE thấp hơn LSTM sáu kênh ở 0,5 và 1 giây. [Bảng MAE, RMSE và độ lệch chuẩn](results/qmv1/forecast/summary.csv) · [Theo nhãn tại đích](results/qmv1/forecast/event_summary.csv) · [Theo kịch bản](results/qmv1/forecast/scenario_summary.csv).

**Nhận dạng.** Có 40.130 cửa sổ chấm được và 226 sự kiện tham chiếu. Tính trung bình đều giữa người, Macro-F1 sự kiện của lớp phổ biến, Logistic Regression và Random Forest lần lượt là 0,0000, 0,1771 và 0,1762. RF phát hiện 45 sự kiện, bỏ sót 181 và báo sai 169 lần trong 133,665 phút đủ điều kiện chấm. Kết quả còn yếu, đặc biệt với tăng tốc. [Điểm theo người](results/qmv1/recognition/scores_by_driver.csv) · [Số lượt phát hiện và độ trễ](results/qmv1/recognition/metrics.csv) · [Chi tiết từng lớp](results/qmv1/recognition/metrics_per_class.csv).

## Tái lập nghiên cứu V2 gốc trong bản sao riêng

Thư mục làm việc là thư mục gốc V2. Lần cài đầu cần Internet, Python 3.11 x64, Node và npm. Máy đã dùng Python 3.11.9, Node 26.13.1, npm 11.20.0. Các phiên bản nằm ở [requirements.txt](requirements.txt) và [package-lock.json](website/package-lock.json). `setup.ps1` tạo môi trường riêng, kiểm tra thư viện rồi dựng web. Không cần cài lại để mở bản đã đóng gói.

```powershell
# Mở PowerShell tại thư mục gốc của kho
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
```

**Trên máy đã có kết quả**, kiểm tra và tiếp tục `qmv1` bằng lệnh sau. Lệnh đối chiếu SHA-256, kiểm tra tệp đã khóa, tái sử dụng huấn luyện hợp lệ, tính lại các phép kiểm độc lập và đưa đúng dữ liệu lên web.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run_pipeline.ps1 -Resume -RunId qmv1
```

**Chạy mới** dùng một trong hai lệnh sau. Lệnh đầu thử trên dữ liệu phát triển, chỉ đánh giá D2 của lượt 1 ở bước xác thực. Lệnh sau chạy đầy đủ, tự tạo mã mới và cập nhật dữ liệu trình chiếu khi xuất thành công. Mỗi lệnh tự dùng lại ZIP hợp lệ hoặc tiếp tục tải nếu thiếu. Khi thiếu ZIP, cần Internet và đủ chỗ chứa tệp 5.052.927.416 byte cùng các kết quả phát sinh.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run_pipeline.ps1 -Smoke
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run_pipeline.ps1
```

Nếu bị ngắt, thêm `-Resume` và giữ đúng chế độ. Có thể thêm `-RunId` cùng tên lần chạy. Ví dụ đã thử là `-Smoke -Resume -RunId demo_check`. Xem mã gần nhất ở `results/latest_smoke.txt` hoặc `results/latest_full.txt`. Thử nghiệm ngắn xuất ra `results/<mã>/demo` khi đã có bản đầy đủ trên web. Để khôi phục màn hình của lần nghiên cứu chính, dùng lại lệnh tiếp tục `qmv1`. Nếu mã mô hình hoặc cấu hình đã khóa thay đổi, dùng mã mới. Không đổi mô hình theo điểm kiểm thử. Tệp ZIP nguồn có checksum sai được giữ để kiểm tra.

Từ bản sao mã nguồn trên máy mới, giải nén vào một thư mục trống, cài đặt và chạy đầy đủ với `-RunId qmv1` để notebook và kiểm thử tích hợp tìm được đường dẫn. Không trộn kết quả ở hai máy. Sai số số học có thể thay đổi theo phần cứng và thư viện.

### Kiểm thử và xuất lại bản trình chiếu

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pip check
.\.venv\Scripts\python.exe -X utf8 -m pytest -q
.\.venv\Scripts\python.exe -X utf8 -m src.evidence --run-dir results/qmv1
Push-Location website
npm.cmd run build
..\.venv\Scripts\python.exe -X utf8 check.py
Pop-Location
.\.venv\Scripts\python.exe -X utf8 -m src.package_demo
```

Playwright dùng trình duyệt Chromium tương thích đã cài trên máy. Các kiểm thử tích hợp `test_project.py` đọc trực tiếp kết quả `qmv1`, tự bỏ qua nếu thiếu lần chạy này. Khi sửa giao diện, dựng và kiểm thử trước khi đóng gói lại. Ảnh và nhật ký trình duyệt · Kiểm tra độc lập dữ liệu web.

## Dữ liệu và cách đọc bằng chứng

Mariana Fernandes và cộng sự, [Q-Motion V1 trên Mendeley Data](https://data.mendeley.com/datasets/p5376m6xfc/1), DOI `10.17632/p5376m6xfc.1`, 13/07/2026, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Tác giả công bố 81 phiên, 12,9 giờ và 233 km trên một Citroën Ami. Các số liệu sử dụng bên dưới được đo lại từ cặp gia tốc và con quay SMC của điện thoại. Bản phái sinh đã đồng bộ, lọc, lấy mẫu lại, ánh xạ nhãn và loại tọa độ khỏi giao diện. Chỉ dùng cho mục đích phi thương mại theo giấy phép.

| Phạm vi đo | Tài xế | Phiên | Thời lượng | Sự kiện tham chiếu |
|---|---:|---:|---:|---:|
| Giao thời gian của hai cảm biến thô | 5 | 80 | 793,50 phút | Chưa xét |
| Chuỗi sạch để tạo cửa sổ dự báo | 5 | 80 | 790,83 phút | Không cần nhãn |
| Mốc có nhãn mục tiêu hoặc nền rõ | 5 | 12 | 134,12 phút | 226 |
| Vùng nhận dạng sau điều kiện lịch sử và bước trượt | 5 | 12 | 133,665 phút | 226 |

Thời lượng đo từ timestamp gồm cả những lúc xe có thể đứng yên. Chưa xác định được lý do chênh so với số giờ công bố. Tổng 233 km là thông tin của tác giả. V2 không dùng GPS để tính lại quãng đường. Không có tệp Time-Tracker tách riêng trong `data.zip` đã kiểm tra. Nhận dạng được chấm theo chú thích có sẵn trong các tệp điện thoại. Mức đầy đủ của các nhãn chưa được đối chứng độc lập.

- [Nhật ký học](LEARNING_LOG.md) giải thích quyết định, giả thuyết bị bác bỏ, phép tính tay và câu hỏi phản biện. [Notebook](notebooks/01_Tu_mot_lan_phanh.ipynb) cho phép thực hành trên kết quả đã khóa. [Trạng thái bàn giao](STATUS.md) ghi các kiểm thử.
- `src/download.py`, `ingest.py`, `analysis.py` tải, đồng bộ và phân tích. [Kiểm kê phiên](results/qmv1/audit/sessions.csv), [phạm vi từng tài xế](results/qmv1/audit/coverage_by_driver.csv) và [đối chiếu nguồn](results/qmv1/audit/alignment_check.csv) giải thích số liệu.
- `src/recognition.py`, `forecast.py`, `fc_core.py`, `fc_neural.py`, `fc_eval.py` huấn luyện và đánh giá. `src/freeze.py` kiểm tra khóa chung. Trong mỗi thư mục kết quả, `predictions.parquet` chứa dự đoán chi tiết. Chỉ số `idx` là số bước 0,1 giây từ gốc phiên, `h` là số bước dự báo, `label=-1` là vùng chưa đủ thông tin. Luôn ghép theo phiên, đoạn, lượt, mô hình, seed và mốc tương ứng.
- `src/rc_verify.py`, `fc_verify.py`, `fc_cases.py`, `evidence.py` kiểm chứng độc lập. `src/export.py` xuất một danh mục và 80 tệp phiên. `src/stage.py` thêm các chỉ số nhận dạng và trường hợp sai lớn vào danh mục trình chiếu. `src/validate.py` kiểm tra bản sau bước này theo `staged.json`. Không có GPS, CAN, mã tài xế hoặc tên kịch bản làm đầu vào dự đoán.
