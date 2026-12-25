# Driving Behavior V2 | Nhật ký tiến độ

## V2.4 · 25/12/2026 · So sánh mô hình

- [Trang tổng hợp](http://127.0.0.1:8774/#models) có sáu phương án nhận dạng và sáu phương pháp dự báo. Nút **So sánh mô hình** mở từ cả bảy màn của website và bản HTML. [Kịch bản](HUONG_DAN_BAO_VE_V24.md) có thêm phần so sánh trong 30 giây.
- Đã kiểm tra lại 42 ô số liệu, thứ hạng ở ba mốc dự báo và đường về bài trình bày. Cả 46 kiểm thử trình duyệt trên gói giải nén và 8 kiểm thử Python của bài trình bày đều đạt. [Ảnh kiểm tra tám kích thước](website/evidence/v24/20261225_071148_209832/unpacked/) và [đối chiếu 176 tệp đang chạy](results/v24/live.json). Gói ZIP giữ nguyên 166 tệp dữ liệu nghiên cứu.

## V2.4 · 24/12/2026 · Bài trình bày từ cảm biến đến dự báo

- [Bài 5 phút](http://127.0.0.1:8774/#story) có 7 màn, 10 bước, minh họa hai cảm biến, phát lại 4 tình huống và đối chiếu dự báo với số đo sau 1 giây. Số liệu lấy từ kết quả đã có, không huấn luyện lại. Lời dẫn và câu hỏi ôn tập nằm riêng trong [kịch bản](HUONG_DAN_BAO_VE_V24.md). Từ màn 2, nút **Xem chi tiết** mở phần nghiên cứu tương ứng.
- [Tệp HTML độc lập](TRINH_BAY_V24.html) dùng được khi tắt mạng. [ZIP đầy đủ](DrivingBehaviorV2_4_Offline.zip) có cả phần nghiên cứu và bài rút gọn. Đã [xác minh 176 tệp của máy chủ](results/v24/live.json) theo [danh mục trong ZIP](results/v24/package.json) và đối chiếu lại trang đầu V2.3 ở cổng 8773.
- [128 kiểm thử Python](results/v24/pytest.txt), [42 kiểm thử bản dựng](results/v24/pw-app.txt) và [42 kiểm thử gói giải nén](results/v24/pw-unpacked.txt) đều đạt. [Ảnh kiểm tra](website/evidence/v24/20261224_184227_155104/unpacked/) gồm 8 cỡ màn hình cho cả website và HTML mở độc lập.

## V2.3 · 24/12/2026 · Bản trình diễn và thí nghiệm bổ sung

- [Bài nói 3 phút](http://127.0.0.1:8773/#brief) có 5 màn, chế độ 90 giây, phần trả lời câu hỏi và liên kết tới bằng chứng. [Hướng dẫn](HUONG_DAN_BAO_VE_V23.md) và tệp HTML dự phòng đi kèm [ZIP ngoại tuyến](DrivingBehaviorV2_3_Offline.zip). Bản 2.2 vẫn ở cổng 8772.
- [Thí nghiệm](PROTOCOL_23.md) có 15 lượt huấn luyện GRU, 5 bộ XGB-hold, thử ngưỡng tăng tốc trên người xác thực và phân tích 158 đoạn báo tăng tốc không khớp. Xem [bảng so sánh](http://127.0.0.1:8773/#study). Không thay đổi qmv1 hay qm21.
- [120 kiểm thử Python](results/v23/pytest.txt), [35 kiểm thử bản dựng](results/v23/pw-final-app.txt) và [35 kiểm thử bản giải nén](results/v23/pw-final-unpacked.txt) đều đạt. Sau khi thử thay dữ liệu tương lai, đã tách việc kiểm tra tính hợp lệ của GRU khỏi giá trị dự báo LSTM. Mỗi dự báo phải khớp chỉ số thời gian và biên đoạn. [Bằng chứng trên trình duyệt](website/evidence/v23/20261224_174958_391543/unpacked/).
- [Bản dự phòng HTML](results/v23/standalone.txt) qua 56 trạng thái trên 8 kích thước, lộ trình rút gọn và toàn màn hình khi tắt mạng. [Đối chiếu HTTP](results/v23/live.json) xác nhận 176 tệp cục bộ trùng với [danh mục SHA-256](results/v23/package.json).

## V2.2 · 16/12/2026 · Cải thiện trình bày và khả năng kiểm chứng

- **Mốc 0.** Trước khi sửa, [bản chụp hiện trạng](website/evidence/v22/before/baseline.json) ghi nhận chọn ET-hold rồi sang Nhận dạng sẽ trở về RF. Tại 04:06,7 số 2,7889 thuộc lần phát 04:05,7, trong khi −1,8710 là dự báo mới cho 04:07,7. Đã lưu [mã băm 84 tệp](results/v22/before.json) và [bản sao mã V2.1](results/v22/v21_before.zip).
- **Mốc 1.** [Đối soát dẫn xuất](results/v22/verification.json) kiểm tra 12.680.460 dự báo và 1.182.650 quyết định nhận dạng. Đã bổ sung mã đoạn, ví dụ theo ma trận ET/ET-hold, số người thực của từng nhóm và tách đúng thời điểm phát với đích. Không học lại mô hình.
- **Mốc 2.** Năm cảnh thật trong React có mở bài, kết luận và bốn thời lượng. Có 40 thuật ngữ, hướng dẫn đọc, gợi ý nói, đối chiếu giao/hợp và quay về cảnh từ bằng chứng. [Kịch bản](planning/v2.2/KICH_BAN_BAO_VE.md) cũng dùng được với sổ tay dự phòng.
- **Mốc 3.** Đã sửa tám trang. Khi thiếu thí nghiệm tương thích vẫn có bảy trang gốc. Bản mới dùng cổng 8772, tách khỏi các máy chủ cũ ở 8765. Bằng chứng và nhật ký đặt riêng trong [website/evidence/v22](website/evidence/v22/) và [results/v22/runs](results/v22/runs/).
- **Mốc 4.** [Sáu bước nghiệm thu](results/v22/runs/20261215_182232_0083217/run.json) đều trả mã 0 trong 206,796 giây. Đã qua 93/93 bài pytest, 22/22 nhóm Playwright trên bản dựng và 22/22 trên [bản giải nén](results/v22/runs/20261215_182232_0083217/unpacked.json) khi chặn mạng ngoài. Mỗi lần lưu 68 ảnh. Đã thử quay lui trước mốc đích, thay dữ liệu tương lai trong bộ nhớ, hủy tải khi đổi chuyến, thiếu ví dụ ma trận và bộ lọc rỗng D3. Không sửa kết quả qmv1 hay qm21.

[Trình bày](http://127.0.0.1:8772/#present) · [ZIP ngoại tuyến](DrivingBehaviorV2_2_Offline.zip) · [Mã nguồn và kiểm thử](results/v22/source_v22.zip) · [Luyện bảo vệ](HUONG_DAN_BAO_VE_V22.md) · [Ảnh trước](website/evidence/v22/before/replay.png) · [Ảnh sau](website/evidence/v22/20261215_182232_0083217/unpacked/replay-1366.png) · [Mở đáp án](website/evidence/v22/20261215_182232_0083217/unpacked/present-target.png)

- [Biên nhận và mã băm](results/v22/package.json) ghi 75.176.574 byte. SHA-256 của ZIP V2.2 là `6a2085834ab7e895824a363e6dd2f0cabf9c3273c5080f34232f70c7e5b847db`. [Kiểm tra tại cổng 8772](results/v22/runs/20261215_182232_0083217/live.json) xác nhận đủ 93 tệp web từ gói giải nén và 84/84 mã băm trước nâng cấp còn khớp, gồm cả hai ZIP cũ. Máy chủ tạm của bài thử gói dùng cổng 53829 và đã tắt.
- [Kết quả bố cục](website/evidence/v22/20261215_182232_0083217/unpacked/layout.json) bao gồm 5 cảnh × 7 kích thước trình duyệt, bàn phím, giảm chuyển động, các nút và mẫu chữ đã đo. Đã xem [ảnh phóng 200%](website/evidence/v22/20261215_182232_0083217/unpacked/zoom-200.png) và màn hình nhỏ. Phóng to bằng CSS và mô phỏng kích thước trong Chrome trên máy Windows, chưa thử máy chiếu hay điện thoại vật lý.
- **Chưa xác nhận mức dễ hiểu với người thật**. [Phiếu thử](planning/v2.2/THU_DOC_BIEU_DO.md) còn trống. Mục tiêu là ít nhất 4 trong 5 người đúng từ 4 câu, đồng thời từng câu 1, 2, 4 có ít nhất 4 người đúng.

Các mục V2.1 và V2 dưới đây là nhật ký lịch sử. Cổng và tệp cũ chỉ áp dụng cho các bản đó.

## Bản 2.1 · Đã kiểm chứng ngày 15/12/2026

Mã lần chạy bổ sung `qm21` tham chiếu bộ kết quả đầy đủ `qmv1`. [Mở thí nghiệm](http://127.0.0.1:8765/#lab) · [Bản ngoại tuyến mới](DrivingBehaviorV2_1_Offline.zip) · [Mã nguồn mới](results/qm21/source.zip) · [Nhật ký lập luận](LEARNING_LOG.md) · [Notebook thực hành](notebooks/02_Su_kien_va_do_phu.ipynb).

1. **Trước đánh giá** đã ghi [giao thức bổ sung](PROTOCOL_21.md), giữ đúng 5 lượt chia. [Khóa nhận dạng](results/qm21/recognition/lock.json) bao gồm 5 bộ cây và 100 cấu hình ngưỡng xác thực của hai quy tắc. [Khóa dải sai số](results/qm21/bands/frozen.json) trước khi tính độ phủ. Toàn bộ mô hình và kết quả kiểm thử V2 đã được biết nên chỉ dùng V2.1 để phân tích thăm dò.
2. **Nhận dạng** đã kiểm tra [độc lập](results/qm21/verification.json) đúng 236.530 quyết định mỗi mô hình trên 80 phiên, 40.130 cửa sổ chấm được và 226 lần xảy ra. Macro-F1 sự kiện trung bình người của ET và ET-hold là 0,3270 và 0,4270. Từ ET sang ET-hold, báo sai từ 456 còn 297. RF gốc có ít báo sai hơn cả hai với 169. Có [72 dòng kiểm tra độ nhạy](results/qm21/sensitivity.csv) ở ba mức IoU.
3. **Dự báo** đã suy luận lại [1.408.940 điểm](results/qm21/bands/SUCCESS.json) của LSTM sáu kênh seed 42 trên 80 phiên, lệch lớn nhất bằng 0 so với dự báo gốc. Dải dựa trên phân vị 90% của lỗi xác thực chỉ phủ 47,10% mốc phanh ở đích 1 giây. Không dùng dải để hứa độ tin cậy cho một tình huống mới.
4. **Tính nhân quả và tái lập** đã kiểm tra [sáu mốc](results/qm21/causality.json) trên bản ghi thô của D1, gồm sát biên và hai bên một khoảng mất mẫu chỉ tạo trong bộ nhớ. Cả 117 đặc trưng và quyết định đến t giữ nguyên. [Huấn luyện lại riêng](results/qm21/replication.json) trong `replica21` tái hiện 473.060 quyết định và toàn bộ 24 hàng chỉ số. Lệch xác suất lớn nhất khoảng 3,33 × 10⁻¹⁶.
5. **Sản phẩm** đã chạy [quy trình đầy đủ](results/qm21/run.log) từ môi trường đã cài, gồm [80/80 pytest](results/qm21/pytest.log) và 7/7 nhóm Playwright. Đã đối chiếu [dữ liệu web](results/qm21/web_check.json) gồm 226 sự kiện, 473.060 quyết định bổ sung và 15 dải theo người và khoảng dự báo. [Bản giải nén mới](website/evidence/qm21/original-demo-check.log) chạy đạt lại 7/7 nhóm, [bản cũ](website/evidence/qmv1/original-demo-check.log) đạt 4/4. Trình duyệt chặn truy cập ngoài địa chỉ cục bộ. ZIP mới 75.132.446 byte, CRC đạt 95 tệp, SHA-256 `13aafdfc31ae337398054873b5c15435acfbf8f217d03c96450cf20e3e618d34`. [Ảnh V2.1](website/evidence/qm21/) và ảnh V2 được lưu riêng theo bản.

Chạy lại từ thư mục gốc bằng `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run_upgrade.ps1 -Package`. Xem [README](README.md) để cài trên máy mới. Quy trình trên dùng lại các bộ mô hình có checksum hợp lệ. Để tái kiểm tra bằng một lần học riêng, chạy `.\.venv\Scripts\python.exe -X utf8 -m src.et21 --base results/qmv1 --out results/replica_moi` với tên thư mục chưa tồn tại, rồi so các cột dự đoán bằng cùng khóa phiên, đoạn, mốc và mô hình. Không sửa ngưỡng theo kết quả kiểm thử.

## Biên bản V2 gốc

**Trạng thái ngày 15/12/2026.** Đã chạy đầy đủ hai bài toán trên Q-Motion V1, kiểm chứng các sản phẩm và đóng gói website cục bộ. Mã chính `qmv1`. [Lệnh chạy và số liệu](README.md) · [Nhật ký kiến thức](LEARNING_LOG.md) · [Bản trình chiếu](DrivingBehaviorV2_Offline.zip) · [Mã nguồn](results/qmv1/source.zip). Đối chiếu theo tiêu chí nội bộ của Master Prompt. Không có thang điểm chính thức để suy ra điểm môn học.

**Mốc 1, 15/12/2026.** Đã đọc Master Prompt, V1 và kiểm tra môi trường. Không thấy thang điểm riêng của giảng viên trong hồ sơ dự án, dùng điều kiện nghiệm thu nội bộ của prompt. Đang xác minh Q-Motion v1 và thiết lập môi trường riêng. V1 được giữ nguyên.

Quy tắc thí nghiệm được ghi trước trong PROTOCOL.md. Mốc tiếp theo là đối chiếu đủ từng phiên với cặp cảm biến và nhãn, sau đó chạy thử trên dữ liệu phát triển.

**Mốc 2.** Đối chiếu tệp ZIP 5.052.927.416 byte với SHA-256 từ Mendeley. 81 phiên nguồn, 80 cặp điện thoại, 474.500 mốc sạch 10 Hz và 12 phiên có vùng nhãn sử dụng được. Bảng kiểm [từng người](results/qmv1/audit/coverage_by_driver.csv), [phiên loại](results/qmv1/audit/exclusions.csv), [nhãn và đơn vị](results/qmv1/audit/alignment_check.csv). Đã xem các hình chồng nhãn của tập học. Dùng nhận dạng liên tục có giới hạn trong vùng tham chiếu. Hai thư mục cũ và môi trường V1 không bị chỉnh sửa.

**Mốc 3.** Hoàn tất chạy thử từ tệp gốc đến trình duyệt. `preview` và `smoke` phục vụ phát triển, `demo_check` là lần chạy thử mới qua PowerShell đã kiểm chứng đến bước xuất web. Dữ liệu web thử nghiệm ở `results/demo_check/demo`. So sánh thiết bị trên cùng 8.192 cửa sổ, có tính truyền dữ liệu, một epoch và suy luận. Trung vị thời gian CPU 0,2214 giây, RTX 4060 Laptop CUDA 12.8 là 0,0393 giây. Dùng GPU cho LSTM, CPU cho thống kê và nhận dạng. [Kết quả đo](results/qmv1/forecast/benchmark.json).

**Mốc 4.** Mỗi lượt giữ một tài xế kiểm thử, một người xác thực và ba người huấn luyện. Riêng lượt 1, huấn luyện nhận dạng khoảng 5,19 giây, tổng thời gian các lượt LSTM chính và bổ sung khoảng 36,79 giây. Tổng nhánh huấn luyện dự báo 285,42 giây, đánh giá 22,77 giây. Đã lưu 30 mô hình LSTM chính và 10 mô hình đối chiếu lịch sử khác. [Khóa chung](results/qmv1/freeze.json) tại 13:15:26 UTC, trước khi mở kiểm thử. Không chọn lại cấu hình sau khi biết kết quả. [Kế hoạch](PROTOCOL.md) · [Kiểm tra dự báo](results/qmv1/forecast/qa.json) · [Kiểm tra nhận dạng](results/qmv1/recognition/verification/checks.json).

**Mốc 5.** LSTM sáu kênh ở 1 giây đạt RMSE trung bình đều theo người 0,6186 m/s². Khi gộp mốc ở 1 giây, AR có sai số thấp hơn. Macro-F1 sự kiện trung bình người của LR là 0,1771 và RF là 0,1762. Trình diễn một trường hợp phanh được phát hiện ở D1 lúc 246,7 giây, một trường hợp bỏ sót lúc 150,4 giây và lỗi dự báo lớn ở D2. Đã bàn giao đủ bảy màn hình và bản ZIP ngoại tuyến.

## Biên bản kiểm tra

| Hạng mục | Kết quả và bằng chứng |
|---|---|
| Thư viện và Python | `pip check` không có xung đột. [42/42 pytest](results/qmv1/pytest.log), gồm 8 kiểm thử tích hợp tính lại chuẩn hóa theo tập học và kiểm tra thời gian toàn bộ dự đoán. |
| Tính nhân quả | [Thay đổi mẫu tương lai](results/qmv1/forecast/qa/perturbation.json) tại 5 mốc gồm sát biên và hai bên khoảng mất mẫu. Không đổi ba kết quả nhận dạng. Chênh lệch dự báo lớn nhất bằng 0 trên chín cấu hình và ba chân trời. |
| Tính lại chỉ số | 1.919 bản ghi ghép sự kiện kiểm độc lập. Tái tính MAE và RMSE theo mô hình, seed, tài xế, sự kiện và kịch bản. [Notebook đã chạy](results/qmv1/notebook.log) kiểm tra IoU 0,30769, IoU hụt 0,14286 và phép tính tay sai số 1,775821 m/s². |
| Xuất dữ liệu | [Đối chiếu web](results/qmv1/website_verification.json) đạt trên 80 phiên, 140 ví dụ, 709.590 quyết định nhận dạng, 12.680.460 dự báo, 1.647 dòng chỉ số và 18 ma trận, sai số làm tròn cho phép 5,1 × 10⁻⁸. |
| Phục hồi | [Chạy đầy đủ từ cache](results/qmv1/resume.log) và [lần chạy thử](results/demo_check/resume.log) đều thành công. [Thử chủ động ngắt](results/recovery/recovery_test.json) ngay sau khi khóa một lần chạy thử riêng, tiếp tục bằng `-Smoke -Resume -RunId recovery`, giữ nguyên năm tệp mô hình và mã băm khóa. |
| Trình duyệt | [4/4 nhóm Playwright](website/evidence/qmv1/playwright.log) ở các chiều rộng 1.024, 1.440 và 390 px, có kiểm tra thêm bố cục. Đã chạy lại 4/4 trên máy chủ mặc định. Trình duyệt chặn mọi yêu cầu ngoài địa chỉ cục bộ trong các bài thử, không thay đổi kết nối mạng toàn máy. [Ảnh minh chứng](website/evidence/qmv1/). |
| Đóng gói | ZIP 75.079.134 byte, SHA-256 `30efd53d52e00f90de765c752ba5e0cdf96a1ad64494e220269953e25fdc37e5`. Đã kiểm tra CRC 94 tệp, SHA-256 của 81 JSON, giải nén và chạy với Python 3.11.9 không dùng môi trường V2. Đã xác nhận HTTP 200 cho trang và tài nguyên. |

## Giới hạn cần nói rõ

Nguồn công bố 12,9 giờ. Tổng thời gian giao hai cảm biến là 13,22 giờ và sau tiền xử lý còn 13,18 giờ. Không xác định được nguyên nhân chênh lệch, không tính lại 233 km từ GPS. Không có tệp Time-Tracker riêng trong ZIP để xác nhận chú thích đầy đủ. Nhận dạng được đánh giá trên 133,665 phút đủ điều kiện theo nhãn đã công bố, chưa thích hợp dùng để cảnh báo. Chưa có thử nghiệm trên xe mới. Cả ứng dụng và bộ kiểm thử đã được chạy tại máy hiện tại, chưa thử cài sạch trên một máy vật lý khác.

Muốn mở lại, xem [README](README.md). Khi dữ liệu đã có, lệnh `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run_pipeline.ps1 -Resume -RunId qmv1` chạy từ thư mục V2 để kiểm tra kết quả đã khóa và khôi phục dữ liệu cho web. Nhật ký từng công đoạn trong `results/qmv1/*.log`. Thời gian trong `pipeline.json` phản ánh lần tiếp tục gần nhất. Thời gian huấn luyện ban đầu ở `forecast/frozen.json`, `forecast/lstm.csv` và `recognition/fold_*.json`.
