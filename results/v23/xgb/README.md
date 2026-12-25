# XGB-hold có tìm được nhiều sự kiện hơn?

**Có thêm 13 sự kiện khớp nhãn, nhưng cũng có thêm 264 lần báo không khớp.** Khi chấm trên cùng 226 sự kiện, XGB-hold phát hiện nhiều hơn ET-hold. Đổi lại, cả năm tài xế đều có Macro-F1 sự kiện thấp hơn ET-hold. Giữ ET-hold làm đối chứng.

| Chỉ số sự kiện | ET-hold | XGB-hold |
|---|---:|---:|
| Phát hiện trên 226 sự kiện | 119 | 132 |
| Bỏ sót | 107 | 94 |
| Báo không khớp | 297 | 561 |
| Tổng số lần báo | 416 | 693 |
| Recall gộp | 52,65% | 58,41% |
| Precision gộp | 28,61% | 19,05% |
| Báo không khớp mỗi giờ chấm | 133,32 | 251,82 |
| Macro-F1 trung bình đều người | 0,4270 | 0,3322 |
| Macro-F1 gộp sự kiện | 0,3847 | 0,3078 |
| Trễ trung vị trên sự kiện ghép được | 0,80 giây | 0,60 giây |

Độ trễ được tính trên tập các sự kiện khớp riêng của từng mô hình. Số sự kiện và loại sự kiện khớp có thể khác nhau. Kết quả này chưa cho biết hệ thống nào phát hiện nhanh hơn trên cùng từng sự kiện.

## Cách kiểm tra

Đây là phân tích thăm dò trên cùng Q-Motion V1 đã dùng ở V2.1. Mỗi lượt giữ ba người học, một người chọn ngưỡng và một người kiểm thử. Có năm lượt. XGBoost 3.0.5 chạy bằng CPU ba luồng, 160 vòng tăng cường, độ sâu tối đa 5, tốc độ học 0,07, seed 42. Giữ 117 đặc trưng tín hiệu từ cửa sổ hai giây và cách cân trọng số mẫu của ET. Quy tắc giữ trạng thái, bộ ghép một đối một cùng lớp với IoU tối thiểu 30% và thời lượng chấm 133,665 phút cũng được giữ nguyên.

Mỗi lượt thử mười ngưỡng từ 0,15 tới 0,60 với bước 0,05. Trên người xác thực, chọn Macro-F1 sự kiện lớn nhất, khi hòa chọn ít báo không khớp hơn rồi chọn ngưỡng lớn hơn. Cả năm lượt cùng chọn 0,60. Đây là biên của lưới thí nghiệm, nên chưa thể kết luận 0,60 tối ưu ngoài phạm vi này. Không đổi lưới sau khi xem kết quả kiểm thử.

| Kiểm thử | Xác thực | Đúng | Báo không khớp | Macro-F1 |
|---|---|---:|---:|---:|
| D1 | D2 | 34 | 56 | 0,4547 |
| D2 | D3 | 57 | 361 | 0,2541 |
| D3 | D4 | 18 | 84 | 0,2555 |
| D4 | D5 | 7 | 29 | 0,2083 |
| D5 | D1 | 16 | 31 | 0,4884 |

Các bảng [giao thức](protocol.json), [xác thực](validation.json), [khóa mô hình](lock.json), [lần mở kiểm thử](opened.json), [dự đoán](predictions.parquet) và [kết quả](summary.json) lưu riêng với V2.1. Tệp `attempt-before-ubj-fix.json` ghi cấu hình lần đầu bị dừng ở bước lưu do lớp bao thư viện không còn thuộc tính `_estimator_type`. Bản chạy thành công lưu mô hình ở định dạng UBJ gốc của XGBoost và kiểm tra điểm xác thực sau khi đọc lại.

## Lệnh chạy từ thư mục dự án V2

Đã có môi trường Python, thư viện XGBoost 3.0.5 trong `results/v23/deps` và dữ liệu qmv1, qm21. Cần cả mã nguồn chấm điểm trong `src/threshold23.py`. Các bước này chỉ cần thiết để tái lập nghiên cứu.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m src.xgb23 --phase train
.\.venv\Scripts\python.exe -B -X utf8 -m src.xgb23 --phase test
.\.venv\Scripts\python.exe -B -X utf8 -m pytest -q -p no:cacheprovider tests/test_xgb23.py
```

Chạy `--phase all` để thực hiện cả hai giai đoạn. Đã chạy lại toàn bộ năm lượt, kiểm tra mã băm từng bộ cây và đối chiếu lại 236.530 quyết định. Tập kiểm thử có 80 chuyến, chỉ 12 chuyến lái gấp có nhãn. Có 40.130 cửa sổ chấm được. Hệ thống sẽ dừng khi thấy kết quả đã lưu khác với lần chạy lại.
