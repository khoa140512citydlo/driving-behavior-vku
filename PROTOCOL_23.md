# Thí nghiệm bổ sung V2.3 · 24/12/2026

**Phạm vi.** Đây là báo cáo thăm dò sau lần đánh giá ban đầu trên Q-Motion V1. Dữ liệu và mô hình của qmv1, qm21 giữ nguyên. Mỗi lượt có ba tài xế để học, một để chọn cấu hình, một để kiểm thử. Không dùng các kết quả kiểm thử mới để chọn lại ngưỡng. Việc dùng lại cùng năm người và một xe giới hạn khả năng suy rộng. Đối chiếu [giao thức gốc](PROTOCOL.md) và [thí nghiệm V2.1](PROTOCOL_21.md).

## Dự báo gia tốc X của điện thoại

Mô hình GRU một lớp có 16 nút ẩn và 1.203 tham số. Từ 50 mẫu gần nhất ở 10 Hz trên sáu kênh, lớp tuyến tính dự báo trực tiếp ba giá trị cách mốc phát 5, 10 và 20 bước. Dùng cùng thống kê chuẩn hóa trên người học, thứ tự lô, hàm mất mát và quy tắc dừng sớm như LSTM. Chọn lần học theo RMSE trung bình ba khoảng trên tài xế xác thực. Khóa đủ 15 bộ trọng số trước khi tính điểm. Mỗi lượt dùng ba seed 42, 43 và 44.

| Khoảng | Mốc hợp lệ | GRU đều người | LSTM-6 đều người | GRU gộp mốc | LSTM-6 gộp mốc | AR gộp mốc |
|---|---:|---:|---:|---:|---:|---:|
| 0,5 giây | 470.180 | 0,4718 | 0,4814 | 0,5429 | 0,5603 | **0,5215** |
| 1 giây | 469.780 | 0,6122 | 0,6186 | **0,6811** | 0,6922 | 0,6841 |
| 2 giây | 468.980 | 0,7447 | 0,7483 | **0,8079** | 0,8131 | 0,8198 |

Các số là RMSE, đơn vị m/s². Với từng seed, cách đều người lấy trung bình năm RMSE. Cách gộp mốc cộng các bình phương sai số, chia cho tổng số mốc rồi mới lấy căn. Bình quân điểm trên ba seed sau cùng. Số mốc trong bảng chỉ đếm một lần. Kết quả một giây của GRU giảm 1,03% so với LSTM-6 theo cách đều người. GRU đạt RMSE thấp hơn ở D1–D4, cao hơn nhẹ ở D5 (0,50654 so với 0,50601). Không suy ra khác biệt có ý nghĩa thống kê. Dải dự báo ở phần trình bày vẫn thuộc LSTM-6 seed 42.

[Thiết lập GRU](results/v23/gru/plan.json) · [Mã băm mô hình](results/v23/gru/locked.json) · [Điểm từng người và seed](results/v23/gru/metrics.csv) · [So sánh sáu cấu hình](results/v23/gru/summary.json)

## Nhận dạng sự kiện

Chỉ chấm trên các vùng có nhãn và đủ lịch sử của 12 chuyến lái gấp, tổng cộng 133,665 phút. Ghép một đối một theo lớp và giao trên hợp từ 30%. Khi gộp 226 sự kiện, tính Recall theo số lần tìm thấy chia cho 226. Precision lấy số lần tìm thấy chia cho tổng số lần báo. Macro-F1 dưới đây cho mỗi tài xế trọng số bằng nhau sau khi tính trung bình F1 của các lớp có nhãn ở người đó.

| Phương án | Ghép được | Bỏ sót | Báo không khớp | Macro-F1 |
|---|---:|---:|---:|---:|
| ET-hold | 119 | 107 | 297 | 0,4270 |
| ET-hold chỉnh ngưỡng tăng tốc | 118 | 108 | 284 | 0,4289 |
| XGB-hold | 132 | 94 | 561 | 0,3322 |

- [Điều chỉnh ngưỡng](results/v23/thresholds/README.md) thử năm mức trên người xác thực cho mỗi lượt. Hai lượt thay đổi ngưỡng. Lợi ích nhỏ và có thêm một lần bỏ sót.
- [XGB-hold](results/v23/xgb/README.md) dùng cùng 117 đặc trưng và quy tắc giữ trạng thái. Năm lượt đều chọn ngưỡng 0,60, sát giới hạn trên của dải thử. Kết quả cho thấy tăng số sự kiện tìm thấy đi kèm nhiều báo không khớp hơn. Giữ nguyên ET-hold khi minh họa.
- [Đối chiếu lỗi tăng tốc](website/public/data/v23/error_cases23.json) chia 158 đoạn báo không khớp thành 115 đoạn không trùng sự kiện, 31 đoạn chỉ trùng lớp khác và 12 đoạn trùng tăng tốc dưới ngưỡng. Phân nhóm theo thời gian chưa cho biết nguyên nhân.

## Tái kiểm tra từ thư mục nghiên cứu

Để trình diễn chỉ cần [gói ngoại tuyến](DrivingBehaviorV2_3_Offline.zip). Phần dưới dùng môi trường Python 3.11, dữ liệu và kết quả các lần chạy hiện có, thư viện Node trong website, Chrome hoặc Edge. XGBoost 3.0.5 đặt riêng trong `results/v23/deps`. Khi thiếu, cài bằng `.\.venv\Scripts\python.exe -m pip install --no-deps --only-binary=:all: --target results\v23\deps xgboost==3.0.5`.

```powershell
$python = '.\.venv\Scripts\python.exe'
& $python -B -X utf8 -m src.gru23
& $python -B -X utf8 -m src.gru_export23
& $python -B -X utf8 -m src.threshold23
& $python -B -X utf8 -m src.xgb23
& $python -B -X utf8 -m src.study23
& $python -B -X utf8 -m src.error_cases23
& $python -B -X utf8 -m pytest -q -p no:cacheprovider
npm.cmd --prefix website run build
& $python -B -X utf8 website\check23.py
& $python -B -X utf8 -m src.package23 build
& $python -B -X utf8 -m src.package23 verify
& $python -B -X utf8 website\check23.py --bundle
node planning\v2.3\kiem_tra.cjs
```

Lệnh GRU xác minh tệp đã khóa nếu có sẵn. Khi dựng lại gói, cần ZIP V2.2 gốc để xác minh 83 JSON nền và sao chép giấy phép. Lệnh đóng gói thay thế ZIP V2.3 sau khi kiểm tra xong. [Danh mục kiểm chứng](results/v23/package.json) lưu mã băm từng tệp. Mô hình, dữ liệu huấn luyện và thư viện máy học nằm ngoài gói trình diễn.
